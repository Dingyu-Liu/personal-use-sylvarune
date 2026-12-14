# SylvaRune 1.5.0 · First Light

Download the [Android and macOS builds](https://github.com/Dingyu-Liu/personal-use-sylvarune/releases/tag/v1.5.0) or check the [file sizes and SHA-256 hashes](download-manifest.json).

First Light uses Godot 4.5.1. The Android test APK has version code 1005000, the signed bundle has version code 1005001, and the universal Mac app has build number 9. The game retains the application ID, save path and language preference from 1.4.0.

The camp opens the next available stage with one tap. Each chapter has a new panorama and illustration. The 25 route and platform overlays come from the actual level data. A wave can be called early between groups for up to 5 DP. The action advances the spawn schedule alone. Placement previews count road tiles or allies for healers. Settings offer a choice of soundtrack and reduced movement.

Select Standard or Relaxed on the squad screen. Standard is the default. Relaxed grants 28 extra starting DP, 48% faster recovery, four more HP per heart and one more tile of night vision. Enemy speed is 78% of its usual value, HP is 60% and attack and defense are 65%. The selection persists across sessions. Campaign rewards work as usual. Practice remains open and grants no rewards. Endless ignores this setting.

## Art and audio

The original supplied portraits and 283 animation sheets are preserved. [Scene prompts](../../../art_source/dawn/prompts.json) describe the original illustrations. Rebuild overlays by running `python3 art_source/dawn/render_terrain.py` with Pillow available. The title uses Cinzel under the included SIL Open Font License.

Four new arrangements share themes for camp, ordinary combat, bosses and endless expeditions. [The score](../../../audio_source/dawn/score.py) uses 51 CC0 recordings from [VS Chamber Orchestra Community Edition](https://github.com/sgossner/VSCO-2-CE). Sam Gossner and Simon Dalzell recorded the samples. Elan Hickler / Soundemote edited the samples. The game plays the bundled tracks offline.

To rebuild the music with Python 3.10+, NumPy and SoundFile, run these commands from the repository root. Only the first command requires a network connection.

```sh
python3 audio_source/dawn/fetch_samples.py /tmp/sylvarune-instruments
python3 audio_source/dawn/score.py /tmp/sylvarune-instruments
```

## Validation

The exported universal Mac app passed 611 resource and scene checks with the Dummy audio driver. CoreAudio could not start on this machine during headless testing. Audio checks covered decoding, loop flags, four volume buses, crossfades and pause state. Hardware audio quality has not been assessed. The Mac app is locally signed and has no Apple notarization.

The Android test APK passed signing, ZIP alignment, archive, resource and version checks. Its signing certificate matches 1.4.0. An x86_64 Android 37 emulator accepted the update and cold-started the game before the last squad-screen and difficulty changes. The final rebuild passed package checks. The new difficulty controls were exercised on desktop. Android launcher and system UI timeouts occurred during emulator startup. Godot desktop input tests used emulated touch events at 16:9, 20:9 and 4:3. No physical phone test was performed. The AAB passed bundletool validation and signature verification.

[Simulation measurements and stage results](simulation.json) contain three runs per version of the same 400-tick, 120-enemy, eight-hero fixture. Median mean cost dropped from 3.275215 to 1.580445 milliseconds per tick. This measures simulation CPU time. Each run ended with 21 enemies and two heroes.

The wave, occupancy and difficulty suite passed 300 checks. The squad flow passed 23 checks, including save and reload, difficulty toggles and combat startup. The automated strategy cleared 7 of 25 layouts with the initial squad and 6 of 25 with the scripted unlock order. With that same order, Relaxed cleared 15 of 25. The script did not defeat a chapter boss on either difficulty. The bot makes static placement decisions, uses automatic skills and does not tailor its strategy to bosses. These probes verify that every map runs and allow failures to be examined. They do not establish that every campaign stage is balanced or beatable. Replay with `godot --headless --path . --script tests/sim_strategy.gd` or append `-- --unlocks` for normal unlock progression or `-- --unlocks --assist` for the Relaxed comparison.
