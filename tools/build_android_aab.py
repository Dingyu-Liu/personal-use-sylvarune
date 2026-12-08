#!/usr/bin/env python3
"""Build a signed Android App Bundle from Godot's official release APK template.

Godot exports the release game; Android aapt2 converts its resources to protobuf;
Google bundletool creates/validates the base module; jarsigner signs the AAB.
The intermediate APK is private build output, never a renamed AAB.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = '1.4.0'
CODE = 1004001
PACKAGE = 'com.sylvarune.td.preview'
PRESET = 'Android Release AAB'
TEMP_PRESET = 'Android Bundle Base APK'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', type=Path, required=True)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--java', type=Path, required=True)
    parser.add_argument('--bundletool', type=Path, required=True)
    parser.add_argument('--release-template', type=Path, required=True,
                        help='android_release.apk from the SAME Godot version')
    parser.add_argument('--keystore', type=Path, required=True)
    parser.add_argument('--key-alias', required=True)
    parser.add_argument('--output', type=Path, default=ROOT / 'delivery/android')
    parser.add_argument('--skip-import', action='store_true',
                        help='Only when this project has already finished importing')
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / '.gdignore').touch()
    password = os.environ.get('SYLVARUNE_KEYSTORE_PASSWORD')
    if not password:
        parser.error('Set SYLVARUNE_KEYSTORE_PASSWORD in the local environment')
    for path in [args.engine, args.bundletool, args.release_template, args.keystore]:
        if not path.is_file():
            parser.error('Missing required file: ' + str(path))
    env = os.environ.copy()
    env['JAVA_HOME'] = str(args.java.resolve())
    env['PATH'] = str(args.java / 'bin') + os.pathsep + env['PATH']
    env['GODOT_ANDROID_KEYSTORE_RELEASE_PATH'] = str(args.keystore.resolve())
    env['GODOT_ANDROID_KEYSTORE_RELEASE_USER'] = args.key_alias
    env['GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD'] = password
    # The engine reads these paths from its editor settings. Restore them on exit.
    settings = Path.home() / 'Library/Application Support/Godot/editor_settings-4.5.tres'
    if os.name == 'nt':
        settings = Path(os.environ['APPDATA']) / 'Godot/editor_settings-4.5.tres'
    elif not __import__('sys').platform.startswith('darwin'):
        settings = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'godot/editor_settings-4.5.tres'
    previous_settings = settings.read_bytes() if settings.exists() else None
    content = previous_settings.decode() if previous_settings else '[gd_resource type="EditorSettings" format=3]\n\n[resource]\n'
    for option, value in [('java_sdk_path', args.java), ('android_sdk_path', args.sdk)]:
        field = 'export/android/' + option
        line = field + ' = ' + json.dumps(str(value.resolve()), ensure_ascii=False)
        if re.search(r'(?m)^' + re.escape(field) + r' = .*$', content):
            content = re.sub(r'(?m)^' + re.escape(field) + r' = .*$', lambda _: line, content)
        else:
            content += '\n' + line + '\n'
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(content)
    presets = ROOT / 'export_presets.cfg'
    previous_presets = presets.read_bytes()
    preset_text = previous_presets.decode()
    sections = re.split(r'(?=^\[preset\.\d+\]\s*$)', preset_text, flags=re.MULTILINE)
    selected = next(section for section in sections if f'name="{PRESET}"' in section)
    next_index = max(int(n) for n in re.findall(r'^\[preset\.(\d+)\]', preset_text, re.MULTILINE)) + 1
    temporary_preset = re.sub(r'\[preset\.\d+(\.options)?\]', lambda m: f'[preset.{next_index}{m[1] or ""}]', selected)
    temporary_preset = temporary_preset.replace(f'name="{PRESET}"', f'name="{TEMP_PRESET}"')
    temporary_preset = temporary_preset.replace('gradle_build/use_gradle_build=true', 'gradle_build/use_gradle_build=false')
    temporary_preset = temporary_preset.replace('gradle_build/export_format=1', 'gradle_build/export_format=0')
    temporary_preset = temporary_preset.replace('gradle_build/min_sdk="24"', 'gradle_build/min_sdk=""')
    temporary_preset = temporary_preset.replace('gradle_build/target_sdk="36"', 'gradle_build/target_sdk=""')
    build_tools = args.sdk / 'build-tools/36.0.0'
    java = args.java / 'bin/java'
    bundle = [java, '-jar', args.bundletool]

    def run(command, name, timeout=600, accept_complete_archive=None):
        print(name, flush=True)
        timed_out = False
        try:
            result = subprocess.run([str(x) for x in command], cwd=ROOT, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=timeout)
            output = result.stdout.decode(errors='replace')
            code = result.returncode
        except subprocess.TimeoutExpired as error:
            output = (error.stdout or b'').decode(errors='replace')
            code = -1
            timed_out = True
        # Redact named password fields even if their value happens to be "android".
        output = re.sub(r'(?i)((?:release_keystore_password|storepass|keypass)[=: ]+)\S+', r'\1[redacted]', output)
        (args.output / name).write_text(output)
        if code or 'SCRIPT ERROR:' in output:
            if timed_out and accept_complete_archive and accept_complete_archive.is_file():
                with zipfile.ZipFile(accept_complete_archive) as archive:
                    if archive.testzip() is None:
                        return output, True
            raise RuntimeError(name + ': ' + output[-3500:])
        return output, timed_out

    try:
        if not args.skip_import:
            run([args.engine, '--headless', '--path', ROOT, '--editor', '--import', '--quit'], 'aab-import.log')
        presets.write_text(preset_text + '\n' + temporary_preset)
        with tempfile.TemporaryDirectory(prefix='sylvarune-aab-') as folder:
            work = Path(folder)
            apk = work / 'release.apk'
            _, cleanup_timeout = run([args.engine, '--headless', '--path', ROOT,
                                      '--export-release', TEMP_PRESET, apk],
                                     'aab-godot-export.log', timeout=240,
                                     accept_complete_archive=apk)
            badging, _ = run([build_tools / 'aapt', 'dump', 'badging', apk], 'aab-base-manifest.log')
            for expected in [f"name='{PACKAGE}'", f"versionCode='{CODE}'", f"versionName='{VERSION}'"]:
                assert expected in badging, 'Unexpected manifest: ' + expected
            # Godot 4.5.1 removes an unused themed_icon XML while retaining its
            # resource-table entry. Restore that official template resource before
            # aapt2 conversion. Existing launcher icons are never overwritten.
            complete = work / 'complete-resources.apk'
            restored = []
            with zipfile.ZipFile(apk) as original, zipfile.ZipFile(args.release_template) as template, zipfile.ZipFile(complete, 'w') as output:
                present = set(original.namelist())
                for info in original.infolist():
                    if not info.filename.startswith('META-INF/'):
                        output.writestr(info, original.read(info))
                for info in template.infolist():
                    if info.filename.startswith('res/') and info.filename not in present:
                        output.writestr(info, template.read(info))
                        restored.append(info.filename)
            proto = work / 'protobuf-resources.apk'
            run([build_tools / 'aapt2', 'convert', '--output-format', 'proto', '-o', proto, complete], 'aab-resource-conversion.log')
            raw_manifest = work / 'AndroidManifest.pb'
            with zipfile.ZipFile(proto) as source:
                raw_manifest.write_bytes(source.read('AndroidManifest.xml'))
            # The APK-only exporter cannot override SDK values. Set the final
            # target on the protobuf manifest using Android's own schema classes.
            run([java, '--class-path', args.bundletool, ROOT / 'tools/SetBundleTargetSdk.java',
                 raw_manifest, '36'], 'aab-target-sdk.log')
            module = work / 'base.zip'
            with zipfile.ZipFile(proto) as source, zipfile.ZipFile(module, 'w', compression=zipfile.ZIP_STORED) as target:
                for info in source.infolist():
                    name = info.filename
                    if name.startswith('META-INF/') or name.endswith('/'):
                        continue
                    if name == 'AndroidManifest.xml':
                        name = 'manifest/AndroidManifest.xml'
                    elif re.fullmatch(r'classes\d*\.dex', name):
                        name = 'dex/' + name
                    elif name != 'resources.pb' and not name.startswith(('assets/', 'res/', 'lib/')):
                        name = 'root/' + name
                    data = raw_manifest.read_bytes() if name == 'manifest/AndroidManifest.xml' else source.read(info)
                    target.writestr(name, data)
            destination = args.output / f'SylvaRune-{VERSION}-code{CODE}-Android.aab'
            unsigned = work / 'unsigned.aab'
            run(bundle + ['build-bundle', '--modules=' + str(module), '--output=' + str(unsigned)], 'aab-bundle-build.log')
            run([args.java / 'bin/jarsigner', '-keystore', args.keystore,
                 '-storepass:env', 'SYLVARUNE_KEYSTORE_PASSWORD',
                 '-keypass:env', 'SYLVARUNE_KEYSTORE_PASSWORD',
                 '-sigalg', 'SHA256withRSA', '-digestalg', 'SHA-256',
                 '-signedjar', destination, unsigned, args.key_alias], 'aab-signing.log')
            run(bundle + ['validate', '--bundle=' + str(destination)], 'aab-bundletool-validation.log')
            run([args.java / 'bin/jarsigner', '-verify', '-verbose', '-certs', destination], 'aab-signature-validation.log')
            manifest, _ = run(bundle + ['dump', 'manifest', '--bundle=' + str(destination)], 'aab-manifest.xml')
            for expected in [f'package="{PACKAGE}"', f'android:versionCode="{CODE}"', f'android:versionName="{VERSION}"', 'android:targetSdkVersion="36"']:
                assert expected in manifest, expected
            with zipfile.ZipFile(destination) as archive:
                assert archive.testzip() is None
                abis = sorted({n.split('/')[2] for n in archive.namelist() if n.startswith('base/lib/') and n.endswith('.so')})
                assert abis == ['arm64-v8a', 'armeabi-v7a', 'x86_64']
                for filename in ['design.json', 'level_maps.json', 'lore_en.json', 'lore_zh.json']:
                    assert 'base/assets/data/' + filename in archive.namelist()
            report = dict(version_name=VERSION, version_code=CODE, application_id=PACKAGE,
                          aab=destination.name, bytes=destination.stat().st_size,
                          sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                          architectures=abis, min_sdk=24, target_sdk=36,
                          method='Godot official release template + Android aapt2 protobuf conversion + Google bundletool + jarsigner',
                          restored_official_unused_resources=restored,
                          godot_cleanup_timeout=cleanup_timeout,
                          checked=['release manifest', 'bundletool validate', 'signed JAR verification', 'bundle manifest', 'ZIP CRCs', 'three native ABIs', 'bundled game and bilingual narrative data'],
                          private_key_included=False, uploaded_to_google_play=False,
                          built_at_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
            (args.output / 'aab-build-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    finally:
        presets.write_bytes(previous_presets)
        if previous_settings is not None:
            settings.write_bytes(previous_settings)
        elif settings.exists():
            settings.unlink()


if __name__ == '__main__':
    main()
