# macOS offline preview build

The preview is a native `.app` containing a compiled launcher, an x86_64 Godot
4.5.1 runtime and one exported `game.pck`. Finder launches the bundled runtime
directly. No development server, installed Godot, Python, JavaScript runtime or
SDK is needed to play it. All pictures, fonts, audio, data and scripts are inside
the pack. Saves use Godot's standard per-user application data directory and
survive moving the app or replacing it with a newer build.

## Build on this Mac

```sh
python3 tools/build_macos.py --zip
```

Default engine:
`../.toolchain/Godot.app/Contents/MacOS/Godot`, verified against version
`4.5.1.stable.official.f62fdbde1`. An alternate path can be supplied with
`--engine /absolute/path/to/Godot`. `--arch native` is the default. The current
machine is x86_64 macOS 15.7.9, so the delivered app uses x86_64. `--arch universal`
builds both launcher architectures and retains the original universal runtime,
but that output is larger and its arm64 behavior has not been tested here.

Build prerequisites are the existing official Godot download and standard
macOS `clang`, `lipo`, `sips`, `iconutil`, `codesign` and `ditto` tools. The build
script does not download anything, need production identities or change any
macOS security setting. Separate Godot export templates are not required:
`--export-pack` exports the game data and the pinned editor binary runs that
pack in game mode. This is a local preview packaging route, not an App Store
release pipeline.

The script imports the project, exports the pack, creates the launcher/icon,
copies engine license notices, signs locally ad-hoc, verifies the signatures,
then starts the packaged launcher headlessly and exits through the normal audio cleanup path. It only replaces
the existing app after the staged app passes those checks. `--zip` makes a ZIP
with macOS bundle metadata preserved. Do not change game source during a final
build; rebuild after the final code or resource edit.

## Outputs

- `delivery/macos/SylvaRune TD Preview.app`
- `delivery/macos/SylvaRune-TD-Preview-macOS.zip` when `--zip` is used
- `delivery/macos/build-report.json`: version, architecture, hashes, size/checks
- `import.log`, `export.log`, `codesign.log`, `headless-smoke.log`

The 1.2.1 local demo build created on 2026-12-03 is about 222 MiB unpacked and
120 MiB zipped. The exported game pack is about 43 MiB. The largest component
is the official runtime, which contains editor functionality even though the
launcher always supplies `--main-pack`. Use a proper release export template
for a smaller later distribution. Runtime exports exclude art/audio source,
stems, tests, tools, docs, delivery outputs and scripts used to generate assets.

Local ad-hoc signing is intentional. This build is not notarized and does not
claim Developer ID or Apple distribution approval. Nothing disables Gatekeeper
or removes security attributes globally. The Android preview is delivered
separately; see [Android installation and validation](ANDROID_TEST.md).

## Native startup checks

LaunchServices uses the same app entry point as Finder:

```sh
open "delivery/macos/SylvaRune TD Preview.app"
```

The automated headless launch is useful for bundle/pack integrity, but does not
replace a visual gameplay check. Close the editor and development windows,
open the `.app`, play, quit and reopen to verify save behavior. Unzip the archive
to a separate folder and open that copy to verify independence from the source
tree. Keep final gameplay and save evidence separate from build success.

Godot's engine MIT license and bundled-component notices were fetched from the
official `godotengine/godot` tag `4.5.1-stable`; copies are vendored in
`tools/godot_licenses/` and included in the `.app` under `Contents/Resources/Licenses`.
