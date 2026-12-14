#!/usr/bin/env python3
"""Build a self-contained native .app using the pinned official Godot binary.

The editor binary can run an exported PCK directly; this avoids requiring
separate export templates while retaining exactly the same Godot scene/runtime.
Build needs macOS clang/iconutil/codesign and the existing Godot toolchain.
The resulting app needs none of those tools, no Python, and no local server.
"""
from pathlib import Path
import argparse, hashlib, json, os, platform, plistlib, shutil, subprocess, time

ROOT=Path(__file__).resolve().parents[1]
DEFAULT_ENGINE=ROOT.parent/'.toolchain/Godot.app/Contents/MacOS/Godot'
OUT=ROOT/'delivery/macos'
APP_NAME='SylvaRune TD Preview.app'

def run(args, log=None, timeout=600):
    result=subprocess.run([str(a) for a in args],cwd=ROOT,capture_output=True,text=True,timeout=timeout)
    if log: Path(log).write_text(result.stdout+result.stderr)
    if result.returncode:
        print(result.stdout[-6000:]); print(result.stderr[-6000:])
        raise RuntimeError(f'Command failed ({result.returncode}): {args[0]}')
    return result

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def make_icon(source, target, build):
    iconset=build/'SylvaRune.iconset'; iconset.mkdir(parents=True,exist_ok=True)
    for size in [16,32,128,256,512]:
        for scale in [1,2]:
            name=f'icon_{size}x{size}'+('@2x' if scale==2 else '')+'.png'
            run(['sips','-z',size*scale,size*scale,source,'--out',iconset/name])
    run(['iconutil','-c','icns',iconset,'-o',target])

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--engine',type=Path,default=DEFAULT_ENGINE)
    parser.add_argument('--arch',choices=['native','x86_64','arm64','universal'],default='native')
    parser.add_argument('--skip-import',action='store_true')
    parser.add_argument('--smoke-audio',choices=['CoreAudio','Dummy'],default='CoreAudio',
                        help='Audio backend for the test process only. Use Dummy on hosts without an output device.')
    parser.add_argument('--zip',action='store_true',help='Also produce a portable app ZIP')
    args=parser.parse_args()
    if platform.system()!='Darwin': raise SystemExit('This build tool requires macOS.')
    engine=args.engine.resolve()
    if not engine.exists(): raise SystemExit(f'Pinned Godot runtime missing: {engine}')
    version=run([engine,'--version']).stdout.strip()
    if not version.startswith('4.5.1.'): raise SystemExit(f'Expected Godot 4.5.1; found {version}')
    arch=platform.machine() if args.arch=='native' else args.arch
    OUT.mkdir(parents=True,exist_ok=True)
    build=OUT/'.build'; build.mkdir(exist_ok=True)
    (OUT/'.gdignore').write_text('')
    if not args.skip_import:
        imported=run([engine,'--headless','--path',ROOT,'--editor','--import','--quit'],OUT/'import.log')
        if 'SCRIPT ERROR:' in imported.stdout+imported.stderr:
            raise RuntimeError('Project import reported script errors; inspect delivery/macos/import.log')
    pack=build/'game.pck'
    exported=run([engine,'--headless','--path',ROOT,'--export-pack','macOS Preview Pack',pack],OUT/'export.log')
    if not pack.exists() or pack.stat().st_size<1000:
        raise RuntimeError('Export did not create a valid PCK.')
    # Build in a staging app, then replace the prior build only after signing.
    staged=build/APP_NAME
    if staged.exists(): shutil.rmtree(staged)
    mac=staged/'Contents/MacOS'; resources=staged/'Contents/Resources'
    mac.mkdir(parents=True); resources.mkdir(parents=True)
    shutil.copy2(pack,resources/'game.pck')
    runtime=mac/'GodotRuntime'
    if arch=='universal': shutil.copy2(engine,runtime)
    else: run(['lipo',engine,'-thin',arch,'-output',runtime])
    runtime.chmod(0o755)
    compiler=['clang','-Os','-mmacosx-version-min=11.0']
    for target in (['x86_64','arm64'] if arch=='universal' else [arch]): compiler+=['-arch',target]
    compiler += [ROOT/'tools/macos_launcher.c','-o',mac/'SylvaRuneTD']
    run(compiler)
    make_icon(ROOT/'assets/art/app-icon.png',resources/'SylvaRune.icns',build)
    license_dir=resources/'Licenses'; license_dir.mkdir()
    for path in (ROOT/'tools/godot_licenses').glob('*'):
        if path.is_file(): shutil.copy2(path,license_dir/path.name)
    if (ROOT/'assets/fonts/OFL.txt').exists():
        shutil.copy2(ROOT/'assets/fonts/OFL.txt',license_dir/'NOTO_FONT_OFL.txt')
    shutil.copy2(ROOT/'assets/fonts/cinzel/OFL.txt',license_dir/'CINZEL_FONT_OFL.txt')
    shutil.copy2(ROOT/'audio_source/dawn/VSCO-LICENSE.txt',license_dir/'VSCO_CC0.txt')
    if (ROOT/'audio_source/LICENSE.txt').exists():
        shutil.copy2(ROOT/'audio_source/LICENSE.txt',license_dir/'ORIGINAL_AUDIO.txt')
    info={'CFBundleDevelopmentRegion':'en','CFBundleExecutable':'SylvaRuneTD',
        'CFBundleIdentifier':'com.sylvarune.td.preview','CFBundleInfoDictionaryVersion':'6.0',
        'CFBundleName':'SylvaRune TD Preview','CFBundleDisplayName':'SylvaRune TD Preview',
        'CFBundlePackageType':'APPL','CFBundleShortVersionString':'1.5.0','CFBundleVersion':'9',
        'CFBundleIconFile':'SylvaRune.icns','NSHighResolutionCapable':True,
        'LSMinimumSystemVersion':'11.0','LSApplicationCategoryType':'public.app-category.strategy-games',
        'NSHumanReadableCopyright':'Original SylvaRune project. Godot Engine contributors (MIT).',
        'NSAppTransportSecurity':{'NSAllowsArbitraryLoads':False}}
    with (staged/'Contents/Info.plist').open('wb') as f: plistlib.dump(info,f)
    (staged/'Contents/PkgInfo').write_bytes(b'APPL????')
    # Local ad-hoc signatures only; no identity, Gatekeeper or quarantine changes.
    run(['codesign','--force','--sign','-',runtime])
    run(['codesign','--force','--sign','-',mac/'SylvaRuneTD'])
    run(['codesign','--force','--sign','-',staged])
    run(['codesign','--verify','--deep','--strict','--verbose=2',staged],OUT/'codesign.log')
    # The application itself continues to use the normal system audio driver.
    smoke=run([mac/'SylvaRuneTD','--headless','--audio-driver',args.smoke_audio,'--script',ROOT/'tools/verify_packaged_art.gd'],OUT/'headless-smoke.log',timeout=90)
    if 'SCRIPT ERROR:' in smoke.stdout+smoke.stderr or 'ERROR:' in smoke.stderr:
        raise RuntimeError('Packaged runtime emitted errors; inspect headless-smoke.log')
    app=OUT/APP_NAME
    if app.exists(): shutil.rmtree(app)
    shutil.move(staged,app)
    report={'app':str(app),'smoke_audio':args.smoke_audio,'version':version,'architecture':arch,'host':platform.platform(),
        'signed':'local ad-hoc, not notarized','pck_sha256':sha(app/'Contents/Resources/game.pck'),
        'runtime_sha256':sha(app/'Contents/MacOS/GodotRuntime'),
        'launcher_sha256':sha(app/'Contents/MacOS/SylvaRuneTD'),
        'runtime_bytes':sum(p.stat().st_size for p in app.rglob('*') if p.is_file()),
        'checks':['codesign --verify --deep --strict','bundled launcher runs exported camp and battle with isolated progress','53 delivered units and 283 animation textures resolve in exported pack', '18 full bilingual character dossiers, five chapters, 25 stage stories and gallery thumbnails', 'source manuscripts and translation cache excluded'],
        'app_version':'1.5.0','not_checked':['Apple notarization','Physical Android phone performance'],
        'built_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    if args.zip:
        archive=OUT/'SylvaRune-TD-Preview-macOS.zip'
        if archive.exists(): archive.unlink()
        run(['ditto','-c','-k','--sequesterRsrc','--keepParent',app,archive])
        report['zip']=str(archive); report['zip_sha256']=sha(archive)
    (OUT/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__': main()
