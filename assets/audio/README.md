# Runtime audio

Original local assets, mono 44.1 kHz PCM16 WAV, 46,855,734 bytes total at first
render. `manifest.json` provides stable IDs, SHA-256, source and license records.
Godot imports these files and `game/services/audio_manager.gd` enables explicit
sample-perfect loop bounds. Replacing a file keeps gameplay code unchanged.

- `music/`: four complete 92–100 second score loops.
- `ambience/`: five 24-second environment loops.
- `sfx/`: 24 separate action, weapon, skill and alert cues.

All sounds are original synthesis made for this project. No remote assets or
sample libraries are required at runtime or during rendering.
