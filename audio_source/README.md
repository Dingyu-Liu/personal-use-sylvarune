# Original audio source

All 33 runtime audio assets were composed and synthesized for this tower-defense
demo. No third-party recordings, soundfonts, samples, or puzzle-demo music were
reused. The melodic lines, harmonic arrangements and weapon/skill effects are
new. They may be used, modified and redistributed with this project.

## Rebuild

From the demo root, run Python 3 with NumPy:

```sh
python3 audio_source/render_audio.py
python3 audio_source/validate_audio.py
godot --headless --path . --script audio_source/verify_runtime.gd
```

The workstation's bundled interpreter is
`/Users/edy/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3`.
The renderer fixes seed `20261202` and stores the note-event scores, synthesis
parameters, aligned instrument stems, runtime WAV masters and checksummed index.
Source and stems are excluded from Godot by `.gdignore`. Do not remove that file
or include this directory in export filters.

## Editable arrangement

Each `<track>_events.json` contains tempo, meter, scale, note time, MIDI pitch,
duration, velocity, instrument and stem. The four aligned stems are woodwind,
harp/rune bells, low strings/bass, and frame drums. Stem sums reconstruct each
master to PCM16 rounding tolerance. Masters are the lossless files in
`assets/audio/music/`; they are also the runtime format, so no duplicate master
folder is needed. The source deliberately avoids claiming MIDI files that were
not generated.

Camp: 96 s / 80 BPM. Battle: 100 s / 96 BPM. Boss: 92.3077 s / 104 BPM.
Endless/final rift: 100 s / 96 BPM. All are 4/4 original modal compositions.
Release tails and reverberation wrap around musical loop boundaries. Five
24-second environment loops distinguish cave drips, marsh rain, forest wind,
grave mist and rift pulses.

`render_report.json` records SHA-256, format, duration, sample peak and RMS.
`validation_report.json` records PCM decode, duration, checksum, approximate
4× interpolated true peak and numerical loop checks. RMS is not LUFS. The
numerical loop test is not a claim of two-loop human listening. Android output
and final listening/mastering remain platform acceptance work.

`verify_runtime.gd` is the reproducible 53-check Godot decode / mixer lifecycle
smoke test; `godot_audio_test.log` is the successful macOS Godot 4.5.1 run.


## 1.2 interface sounds

Nine additional original UI sounds are synthesized by render_ui_v12.py, with no ElevenLabs call or recording. See ui_v12_validation.json and assets/audio/manifest.json for waveform metrics and provenance. Existing music, ambience and combat sounds are retained.
