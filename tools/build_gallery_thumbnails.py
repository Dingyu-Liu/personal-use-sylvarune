#!/usr/bin/env python3
"""Small full-body gallery textures; preserve the original portraits for reading."""
from pathlib import Path
import json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'assets/delivered/manifest.json').read_text())
for id,unit in manifest['characters'].items():
    path=ROOT/unit['portrait'].removeprefix('res://')
    with Image.open(path) as source:
        image=source.convert('RGBA').crop(tuple(unit['portrait_bounds']))
        image.thumbnail((384,512),Image.Resampling.NEAREST)
        image.save(path.with_name('gallery.png'),optimize=True)
print('Built 18 full-body gallery thumbnails; original portraits unchanged.')
