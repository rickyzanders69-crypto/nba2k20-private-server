"""Supply missing sock thumbnails from local assets; never modify packed files."""
import argparse
import io
import json
from pathlib import Path
import zipfile


def encode_thumbnail(png):
    from PIL import Image
    with Image.open(png) as source:
        image = source.convert('RGBA').resize((256, 256), Image.Resampling.LANCZOS)
        texture = io.BytesIO()
        image.save(texture, format='DDS', pixel_format='DXT5')
    metadata = {'Width': 256, 'Height': 256, 'Format': 'BC3_UNORM',
                'Min': [0.0]*4, 'Max': [1.0]*4, 'Mask': 4294967295,
                'HeaderSize': 128, 'Binary': 'thumbnail.dds'}
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, data in (('thumbnail.TXTR', ('"thumbnail": ' + json.dumps(metadata)).encode()),
                           ('thumbnail.dds', texture.getvalue())):
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return output.getvalue()


def repair_checkers(game_root, white_png, black_png, backup_dir):
    """Replace only the two failed aliases after verifying their native source."""
    root = Path(game_root).resolve(strict=True)
    entries = {p[1].lower(): p for line in (root/'manifest').read_text().splitlines()
               if len(p := line.split()) == 4}
    pending = []
    for color, png in (('wht', white_png), ('blk', black_png)):
        name = f'ACC_SOCK_2HRSET_CHECKER_{color.upper()}_CREW.iff'
        target = (root/'store/thumbnails'/name).resolve()
        if not target.is_relative_to(root/'store/thumbnails'):
            raise ValueError('thumbnail destination escaped folder')
        if ('store/thumbnails/'+name).lower() in entries:
            raise ValueError('refusing to replace mounted thumbnail')
        source = entries[f'store/thumbnails/acc_sock_2hrset_checker_{color}_crew_scrunch.iff']
        archive = (root/source[0]).resolve(strict=True)
        if not archive.is_relative_to(root):
            raise ValueError('archive outside game directory')
        with archive.open('rb') as stream:
            stream.seek(int(source[2])); original = stream.read(int(source[3]))
        replacement = encode_thumbnail(png)
        current = target.read_bytes()
        if current not in (original, replacement):
            raise ValueError('unexpected existing thumbnail; leaving it unchanged')
        pending.append((target, current, replacement))
    backup = Path(backup_dir)
    backup.mkdir(parents=True, exist_ok=True)
    for target, current, replacement in pending:
        saved = backup/target.name
        if saved.exists() and saved.read_bytes() != current:
            raise ValueError('existing backup differs')
    for target, current, replacement in pending:
        saved = backup/target.name
        if not saved.exists():
            saved.write_bytes(current)
        target.write_bytes(replacement)
    return len(pending)


def prepare(game_root, arrow_png):
    from PIL import Image
    root = Path(game_root).resolve(strict=True)
    mounted = {}
    for line in (root / 'manifest').read_text().splitlines():
        parts = line.split()
        if len(parts) == 4:
            mounted[parts[1].lower()] = parts
    pending = []
    for color in ('blk', 'wht'):
        source = f'store/thumbnails/acc_sock_2hrset_checker_{color}_crew_scrunch.iff'
        target = f'store/thumbnails/ACC_SOCK_2HRSET_CHECKER_{color.upper()}_CREW.iff'
        parts = mounted[source]
        archive = (root / parts[0]).resolve(strict=True)
        if not archive.is_relative_to(root):
            raise ValueError('archive outside game directory')
        offset, size = int(parts[2]), int(parts[3])
        if offset < 0 or not 0 < size <= 1048576:
            raise ValueError('invalid thumbnail bounds')
        with archive.open('rb') as stream:
            stream.seek(offset)
            data = stream.read(size)
        if len(data) != size:
            raise ValueError('truncated thumbnail')
        # Native IFFs can retain stale ZIP central-directory offsets. Preserve
        # the installed bytes verbatim rather than rewriting their container.
        if b'thumbnail.TXTR' not in data:
            raise ValueError('native thumbnail metadata missing')
        pending.append((target, data))
    # Encode the generated UI image into a texture container. This changes only
    # the thumbnail asset; equipment definitions and product identities are untouched.
    with Image.open(arrow_png) as source:
        image = source.convert('RGBA').resize((256, 256), Image.Resampling.LANCZOS)
        texture = io.BytesIO()
        image.save(texture, format='DDS', pixel_format='DXT5')
    metadata = {'Width': 256, 'Height': 256, 'Format': 'BC3_UNORM',
                'Min': [0.0]*4, 'Max': [1.0]*4, 'Mask': 4294967295,
                'HeaderSize': 128, 'Binary': 'thumbnail.dds'}
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('thumbnail.TXTR', '"thumbnail": ' + json.dumps(metadata))
        archive.writestr('thumbnail.dds', texture.getvalue())
    pending.append(('store/thumbnails/ACC_SOCK_2KTV_CREW.iff', output.getvalue()))
    for name, data in pending:
        target = (root / name).resolve()
        if not target.is_relative_to(root / 'store' / 'thumbnails') or name.lower() in mounted:
            raise ValueError('refusing to replace a mounted thumbnail')
        if target.exists() and target.read_bytes() != data:
            raise ValueError('refusing to replace different loose thumbnail')
    return [(root / name, data) for name, data in pending]


def install(game_root, arrow_png):
    pending = prepare(game_root, arrow_png)
    for target, data in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with target.open('xb') as stream:
                stream.write(data)
    return len(pending)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game_root')
    parser.add_argument('arrow_png')
    args = parser.parse_args()
    print('Thumbnail assets prepared:', install(args.game_root, args.arrow_png))
