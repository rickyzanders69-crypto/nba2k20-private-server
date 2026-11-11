"""Install original category PNGs and bind a private Swags layout to them."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import shutil


def install(game_root, layout_path, output_path, manifest_path, *, layout_root="SWAGS"):
    if layout_root not in ("SWAGS","NBASTORE","WHEELZ"):
        raise ValueError("unsupported artwork layout root")
    game_root = Path(game_root).resolve(strict=True)
    manifest_path = Path(manifest_path).resolve(strict=True)
    layout = json.loads(Path(layout_path).read_text(encoding='utf-8-sig'))
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    art = manifest['categories']
    parts = manifest.get('parts', [])
    by_tag = {entry['tag']: entry for entry in parts}
    def descendants(cell):
        yield cell
        for child in cell.get('children', []):
            yield from descendants(child)
    tags = {node['tag'] for cell in [c for p in layout[layout_root] for r in p for c in r]
            for node in descendants(cell)}
    if parts and (layout_root != 'WHEELZ' or len(by_tag) != len(parts) or not set(by_tag) <= tags):
        raise ValueError('part artwork must match unique Wheels category tags')
    cells = [cell for page in layout[layout_root] for row in page for cell in row]
    by_title = {entry['title']: entry for entry in art}
    if len(by_title) != len(art) or set(by_title) != {c['title'] for c in cells}:
        raise ValueError('artwork must cover every category exactly once')
    if Path(output_path).exists():
        raise ValueError('refusing to overwrite a layout')
    pending = []
    for entry in art + parts:
        if not re.fullmatch(r'[a-z0-9-]+\.png', entry['file']):
            raise ValueError('invalid artwork filename')
        if not re.fullmatch(r'store/image/private_(?:swags|wheels)_[a-z0-9_]+\.png', entry['logo_guid']):
            raise ValueError('invalid game artwork path')
        source = manifest_path.parent / entry['file']
        data = source.read_bytes()
        if data[:8] != b'\x89PNG\r\n\x1a\n' or hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError('artwork integrity check failed')
        target = (game_root / entry['logo_guid']).resolve()
        if not target.is_relative_to(game_root / 'store' / 'image'):
            raise ValueError('artwork destination escaped its folder')
        if target.exists() and target.read_bytes() != data:
            raise ValueError('refusing to replace different installed artwork')
        pending.append((source, target))
    result = copy.deepcopy(layout)
    for page in result[layout_root]:
        for row in page:
            for cell in row:
                cell['logo_guid'] = by_title[cell['title']]['logo_guid']
                if layout_root == 'WHEELZ':
                    def bind_children(parent):
                        for child in parent.get('children', []):
                            child['logo_guid'] = by_tag.get(child['tag'], {}).get('logo_guid', parent['logo_guid'])
                            bind_children(child)
                    bind_children(cell)
    result['version'] += 1
    for source, target in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(source, target)
    with Path(output_path).open('x', encoding='utf-8') as out:
        json.dump(result, out, separators=(',', ':'))
    return len(pending)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game_root')
    parser.add_argument('layout')
    parser.add_argument('output')
    parser.add_argument('--manifest', default='assets/store-categories/styled-v2.json')
    args = parser.parse_args()
    print(f'Installed and bound {install(args.game_root, args.layout, args.output, args.manifest)} category pictures')
