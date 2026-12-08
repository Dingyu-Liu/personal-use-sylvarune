#!/usr/bin/env python3
"""Inspect all exported v2 art, including exports from earlier incremental builds."""
from pathlib import Path
from PIL import Image
import hashlib
import json


def audit(root):
    root = Path(root)
    out = root / 'assets/hd'
    source = root / 'art_source/v2'
    frame_qa, errors, warnings, portraits, expressions = {}, [], [], {}, {}
    manifest = []
    frame_count = 0
    for category, prefix in [('characters', 'hero'), ('enemies', 'enemy')]:
        for metadata in sorted((out / category).glob('*/animations.json')):
            info = json.loads(metadata.read_text())
            identity = info['id']
            rows = []
            for animation in info['animations']:
                image = Image.open(root / animation['path']).convert('RGBA')
                width, height = animation['cell']
                columns, directions = animation['columns'], animation['rows']
                expected = (width * columns, height * directions)
                if image.size != expected:
                    errors.append(f'{identity}/{animation["state"]}: size {image.size} != {expected}')
                hashes, edges, unique_by_direction = [], [], []
                for direction in range(directions):
                    direction_hashes = []
                    for frame in range(columns):
                        cell = image.crop((frame * width, direction * height, (frame + 1) * width, (direction + 1) * height))
                        bounds = cell.getchannel('A').getbbox()
                        if bounds is None:
                            errors.append(f'{identity}/{animation["state"]}/{direction}/{frame}: empty frame')
                        elif bounds[0] <= 0 or bounds[1] <= 0 or bounds[2] >= width or bounds[3] >= height:
                            edges.append([direction, frame, list(bounds)])
                        digest = hashlib.sha256(cell.tobytes()).hexdigest()
                        hashes.append(digest)
                        direction_hashes.append(digest)
                        frame_count += 1
                    unique_by_direction.append(len(set(direction_hashes)))
                if min(unique_by_direction) < 2:
                    warnings.append(f'{identity}/{animation["state"]}: one or more directions have static frames')
                rows.append(dict(state=animation['state'], frames=columns * directions, unique_frames=len(set(hashes)), unique_by_direction=unique_by_direction, edge_frames=edges))
            frame_qa[f'{prefix}.{identity}'] = rows
            alias = out / f'{prefix}_{identity}.png'
            if not alias.exists():
                errors.append(f'Missing runtime fallback alias: {alias.name}')
            elif Image.open(alias).tobytes() != Image.open(metadata.parent / 'idle.png').tobytes():
                errors.append(f'Runtime fallback alias differs from idle: {alias.name}')
            if category == 'characters':
                full = Image.open(metadata.parent / 'fullbody.png')
                box = full.getchannel('A').getbbox()
                margins = [box[0], box[1], full.width - box[2], full.height - box[3]]
                portraits[identity] = dict(size=list(full.size), alpha_bounds=list(box), margins=margins, edge_pixels_clear=min(margins) > 0)
                if full.size != (512, 768) or min(margins) <= 0:
                    errors.append(f'{identity}: fullbody dimensions or clear border invalid')
                face_hashes = {}
                for expression in ['neutral', 'happy', 'alert', 'hurt', 'focus']:
                    face = Image.open(metadata.parent / f'face_{expression}.png').convert('RGBA')
                    face_hashes[expression] = hashlib.sha256(face.tobytes()).hexdigest()
                    if face.size != (280, 320):
                        errors.append(f'{identity}/{expression}: invalid face dimensions')
                expressions[identity] = dict(distinct=len(set(face_hashes.values())), hashes=face_hashes)
                if len(set(face_hashes.values())) != 5:
                    errors.append(f'{identity}: expressions must all differ')
                source_files = ['identity.json', 'palette.json', 'character_brief.md', 'reference_front.png', 'reference_left.png', 'reference_back.png']
                source_files += [f'layers/{layer}.png' for layer in ['shadow', 'back', 'body', 'head', 'equipment', 'light']]
                for filename in source_files:
                    if not (source / 'characters' / identity / filename).is_file():
                        errors.append(f'{identity}: missing source {filename}')
    for path in sorted(out.rglob('*.png')):
        relative = path.relative_to(out)
        if relative.parts[0] not in ['characters', 'enemies', 'portraits'] and not (path.parent == out and path.name.startswith(('hero_', 'enemy_'))):
            continue
        image = Image.open(path)
        manifest.append(dict(path=str(path.relative_to(root)), size=list(image.size), mode=image.mode, sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source='tools/generate_art_v2.py', rights='Original authored procedural project artwork; no third-party pixels copied'))
    edge_count = sum(len(state['edge_frames']) for states in frame_qa.values() for state in states)
    summary = dict(heroes=len(portraits), enemies=len(frame_qa) - len(portraits), sheets=sum(len(states) for states in frame_qa.values()), frames=frame_count, edge_touch_frames=edge_count, png_assets=len(manifest), portraits=portraits, expressions=expressions, errors=errors, warnings=warnings)
    (source / 'frame-qa.json').write_text(json.dumps(frame_qa, indent=2))
    (source / 'delivery-qa.json').write_text(json.dumps(summary, indent=2))
    (source / 'asset_manifest_v2.json').write_text(json.dumps(dict(version='anime_pixel_v2', assets=manifest), indent=2))
    return summary


if __name__ == '__main__':
    report = audit(Path(__file__).resolve().parents[1])
    print(json.dumps({key: report[key] for key in ['heroes', 'enemies', 'sheets', 'frames', 'edge_touch_frames', 'png_assets', 'errors', 'warnings']}, ensure_ascii=False, indent=2))
    raise SystemExit(bool(report['errors'] or report['edge_touch_frames']))
