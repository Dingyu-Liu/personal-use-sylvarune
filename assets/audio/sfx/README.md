# Sound effects

Use these stable names with `play_sfx(name)`:

| Purpose | IDs |
|---|---|
| Interface | ui_confirm, ui_cancel, ui_page |
| Deployment | deploy, insufficient, retreat, down |
| Physical weapons | bow, crossbow, blade, shield |
| Magic and support | fireball, ice, lightning, wind_blade, heal, buff |
| Enemies | enemy_spawn, elite_warning, boss_cast |
| Outcomes | core_damage, victory, defeat, unlock |

These 24 effects use distinct synthesis envelopes, pitched layers, noise bands,
attack lengths and arrangements. Critical warnings can preempt lower-priority
attacks when the 12-voice limit is reached. Repeated basic attacks are throttled
at 85 ms per effect; UI at 45 ms; warnings at 220 ms.
