# Audio integration and maintenance

The module is `game/services/audio_manager.gd`, class `ForestAudio`. Instantiate
it and add it to the scene tree before calling the public methods:

```gdscript
var audio = preload("res://game/services/audio_manager.gd").new()
add_child(audio)
audio.start_music("camp")
audio.set_environment("forest")
audio.play_sfx("deploy")
audio.set_volume("Music", 0.6)
audio.set_paused(true)
```

The four buses are `Music`, `Ambience`, `SFX`, `UI`. Values are linear 0–1;
zero mutes. Individual bus values persist in `user://audio_settings.cfg`.
Music and ambience change with independent 600 ms crossfades. The same score
ID does not restart music during boss phase changes. Pause freezes score and
environment playback and stops transient combat voices; UI sounds can still
play. Resume continues at the saved playback position. `stop_all()` clears the
active track identities and stops every voice.

Weapon/skill event-to-sound mapping belongs in presentation code, not in the
deterministic simulation. Call core damage and boss warnings at their real
events, not at every visual frame. Pools reserve priority through preemption:
critical cues can replace regular attacks, while regular attacks cannot replace
critical alerts. At most 12 effects play concurrently.

## Replace an asset

1. Keep its semantic name and folder from `assets/audio/manifest.json`.
2. Export a clean PCM WAV, mono or stereo at 44.1/48 kHz; loopable music must
   include its complete release tails and a seamless musical boundary.
3. For generated assets, edit the source arrangement/instrument in
   `audio_source/render_audio.py`, then regenerate. Update the index and hashes.
4. Run `audio_source/validate_audio.py`; import in Godot 4.5.1 and listen through
   two loops on each target platform. The manager infers loop frame count.
5. Check volume zero, restart persistence, rapid scene changes, pause/resume
   and dense combat. A file replacement should not require simulation edits.

## Evidence and limits

Produced four music loops, five environment loops and 24 effects; 33 actual WAV
files. Source includes all note-event scores and sixteen aligned stems. Godot
4.5.1 on macOS x86_64 decoded every file and passed 53 checks for bus setup,
durations, loop flags, effect availability, volume and pause/resume behavior.
Numerical validation checked all SHA-256 values, PCM formats, durations, peaks
and nine loop boundaries. Peaks have ample headroom; loudness values in the
manifest are RMS dBFS, not a certified integrated LUFS measurement.

Android device playback and subjective two-loop listening are not claimed by
these automated checks. No paid tools, external recordings or existing game
music were used. Original assets permit project use, modification and
redistribution. `audio_source/.gdignore` prevents source stems entering runtime
imports; export source bundles separately.
