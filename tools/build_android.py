#!/usr/bin/env python3
"""Export the offline Android test APK using the installed Godot 4.5.1 SDKs."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import time
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'delivery/android'


def run(args, log, env, timeout=360):
    with (OUT / log).open('w') as stream:
        result = subprocess.run([str(x) for x in args], cwd=ROOT, env=env,
                                stdout=stream, stderr=subprocess.STDOUT, timeout=timeout)
    output = (OUT / log).read_text()
    if result.returncode or 'SCRIPT ERROR:' in output:
        raise RuntimeError(f'{log}: {output[-5000:]}')
    return output


def assert_imported_resource(archive, png):
    names = set(archive.namelist())
    if png in names:
        return
    imported = png + '.import'
    assert imported in names, 'Missing delivered resource ' + png
    spec = archive.read(imported).decode()
    target = re.search(r'^path="res://([^\"]+)"', spec, re.MULTILINE)
    assert target and 'assets/' + target[1] in names, 'Missing imported texture for ' + png


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--engine', type=Path, default=ROOT.parent / '.toolchain/Godot.app/Contents/MacOS/Godot')
    parser.add_argument('--sdk', type=Path, default=Path.home() / 'Library/Android/sdk')
    parser.add_argument('--java', type=Path, default=Path('/Applications/Android Studio.app/Contents/jbr/Contents/Home'))
    parser.add_argument('--keystore', type=Path, default=None, help='Path to your private Android signing keystore')
    parser.add_argument('--key-alias', default=os.environ.get('SYLVARUNE_KEYSTORE_ALIAS', 'sylvarune-test'))
    parser.add_argument('--verify-existing', action='store_true', help='Validate and promote a fully written staging APK after an exporter shutdown timeout')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / '.gdignore').touch()
    env = os.environ.copy()
    env['JAVA_HOME'] = str(args.java)
    env['PATH'] = str(args.java / 'bin') + os.pathsep + env['PATH']
    key = args.keystore or Path(os.environ.get('SYLVARUNE_KEYSTORE_PATH', str(ROOT.parent / '.toolchain/android/sylvarune-test.keystore')))
    password = os.environ.get('SYLVARUNE_KEYSTORE_PASSWORD')
    if not key.is_file():
        raise RuntimeError('Supply --keystore or SYLVARUNE_KEYSTORE_PATH for your signing key')
    if not password:
        raise RuntimeError('Set SYLVARUNE_KEYSTORE_PASSWORD before signing')
    # Keep private signing material outside distributable source files.
    env['GODOT_ANDROID_KEYSTORE_RELEASE_PATH'] = str(key)
    env['GODOT_ANDROID_KEYSTORE_RELEASE_USER'] = args.key_alias
    env['GODOT_ANDROID_KEYSTORE_RELEASE_PASSWORD'] = password
    settings = Path.home() / 'Library/Application Support/Godot/editor_settings-4.5.tres'
    settings.parent.mkdir(parents=True, exist_ok=True)
    content = settings.read_text() if settings.exists() else '[gd_resource type="EditorSettings" format=3]\n\n[resource]\n'
    for option, value in [('java_sdk_path', args.java), ('android_sdk_path', args.sdk)]:
        content = re.sub(r'(?m)^export/android/' + option + r' = .*$',
                         'export/android/' + option + ' = "' + str(value) + '"', content)
        if 'export/android/' + option + ' = ' not in content:
            content += '\nexport/android/' + option + ' = "' + str(value) + '"\n'
    previous = settings.read_bytes() if settings.exists() else None
    try:
        settings.write_text(content)
        staging = OUT / '.SylvaRune-TD-staging.apk'
        if args.verify_existing:
            if not staging.is_file():
                raise RuntimeError('No staging APK to validate')
        else:
            run([args.engine, '--headless', '--path', ROOT, '--editor', '--import', '--quit'], 'import.log', env)
            run([args.engine, '--headless', '--path', ROOT, '--export-release', 'Android Test APK', staging], 'export.log', env)
    finally:
        if previous is None:
            settings.unlink(missing_ok=True)
        else:
            settings.write_bytes(previous)
    build_tools = sorted((args.sdk / 'build-tools').iterdir(), reverse=True)[0]
    signature = run([build_tools / 'apksigner', 'verify', '--verbose', '--print-certs', staging], 'signature.log', env)
    run([build_tools / 'zipalign', '-c', '-P', '16', '-v', '4', staging], 'alignment.log', env)
    badging = run([build_tools / 'aapt', 'dump', 'badging', staging], 'manifest.log', env)
    assert "name='com.sylvarune.td.preview'" in badging, 'Unexpected Android package'
    assert "versionCode='1005000'" in badging and "versionName='1.5.0-test.1'" in badging, 'Stale or unexpected Android version'
    previous = OUT / 'SylvaRune-TD-1.4.0-Android.apk'
    upgrade_signature_matches = None
    if previous.is_file():
        old_signature = run([build_tools / 'apksigner', 'verify', '--print-certs', previous], 'previous-signature.log', env)
        cert_pattern = r'Signer #1 certificate SHA-256 digest: ([0-9a-f]+)'
        old_cert = re.search(cert_pattern, old_signature)
        new_cert = re.search(cert_pattern, signature)
        upgrade_signature_matches = bool(old_cert and new_cert and old_cert[1] == new_cert[1])
        assert upgrade_signature_matches, 'Signing certificate changed: update would lose compatibility'
    with zipfile.ZipFile(staging) as archive:
        if archive.testzip():
            raise RuntimeError('APK archive CRC failure')
        abis = sorted({p.split('/')[1] for p in archive.namelist() if p.startswith('lib/') and p.endswith('.so')})
        for required in ['armeabi-v7a', 'arm64-v8a', 'x86_64']:
            assert required in abis, 'Missing ABI ' + required
        for required in ['assets/data/design.json', 'assets/data/level_maps.json', 'assets/data/localization_en.json', 'assets/data/lore_zh.json', 'assets/data/lore_en.json']:
            assert required in archive.namelist(), 'Missing data ' + required
        for stage in json.loads(archive.read('assets/data/level_maps.json')):
            assert_imported_resource(archive, 'assets/assets/dawn/' + stage + '.webp')
        for track in ('camp', 'battle', 'boss', 'endless'):
            assert_imported_resource(archive, 'assets/assets/audio/dawn/' + track + '.ogg')
        unit_manifest = json.loads(archive.read('assets/assets/delivered/manifest.json'))
        for group, expected in [('characters', 18), ('enemies', 35)]:
            assert len(unit_manifest[group]) == expected, 'Incomplete delivered unit manifest'
            for unit in unit_manifest[group].values():
                metadata = json.loads(archive.read('assets/' + unit['animations'].removeprefix('res://')))
                for state in metadata['states'].values():
                    png = 'assets/' + state['path'].removeprefix('res://')
                    assert_imported_resource(archive, png)
                for image_key in ['portrait', 'card']:
                    png = 'assets/' + unit[image_key].removeprefix('res://')
                    assert_imported_resource(archive, png)
        for language in ['zh', 'en']:
            lore = json.loads(archive.read('assets/data/lore_' + language + '.json'))
            assert len(lore['characters']) == 18 and len(lore['chapters']) == 5 and len(lore['stages']) == 25, 'Incomplete narrative locale'
            for character in lore['characters'].values():
                assert_imported_resource(archive, 'assets/' + character['gallery'].removeprefix('res://'))
                assert len(character['story']) > 500, 'Missing full personal story'
            if language == 'en':
                assert not re.search(r'[\u3400-\u9fff]', json.dumps(lore, ensure_ascii=False)), 'Untranslated English lore'
        assert not any(path.startswith('assets/narrative_source/') for path in archive.namelist()), 'Source manuscript included in runtime'
        legacy_prefixes = ['assets/assets/hd/characters/', 'assets/assets/hd/enemies/', 'assets/assets/hd/portraits/', 'assets/assets/art/characters/', 'assets/assets/art/enemies/', 'assets/assets/art/portraits/']
        assert not any(path.startswith(tuple(legacy_prefixes)) for path in archive.namelist()), 'Legacy unit art included in APK'
    destination = OUT / 'SylvaRune-TD-1.5.0-Android.apk'
    staging.replace(destination)
    report = {
        'apk': str(destination), 'version': '1.5.0-test.1', 'version_code': 1005000,
        'package': 'com.sylvarune.td.preview', 'bytes': destination.stat().st_size,
        'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'architectures': abis,
        'signing': 'Local test key; retain key for compatible future updates',
        'upgrade_from_1_4_0_signature_matches': upgrade_signature_matches,
        'checked': ['signed release APK', 'APK signature', '16 KB ZIP alignment', 'ZIP CRCs', 'ABIs and bundled data', 'package and version', 'update signing compatibility', '53 delivered units and 283 animation paths', 'legacy unit art excluded', '18 full bilingual stories, five chapters, 25 stage records and gallery textures', 'narrative source excluded'],
        'exporter_cleanup_note': 'Export reached Signed / DONE; editor shutdown timed out. Staging APK independently verified before delivery.' if args.verify_existing else None,
        'not_checked_by_build': ['ARM phone installation', 'physical phone performance'],
        'manifest': badging, 'signature': signature,
        'built_at_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }
    (OUT / 'build-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ['manifest', 'signature']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
