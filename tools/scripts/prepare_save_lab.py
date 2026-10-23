"""Stage verified backed-up saves for a VM; does not redirect or launch a game.

Run only after closing NBA2K20. Destination must be a new directory under
captures/test-lab. Raw save data and the output manifest stay ignored by Git.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil


def stage(backup: Path, destination: Path) -> dict:
    project = Path(__file__).resolve().parents[2]
    backup = backup.resolve(strict=True)
    destination = destination.resolve()
    if not backup.is_relative_to(project / 'captures/backups'):
        raise ValueError('Backup must be inside project captures/backups')
    if not destination.is_relative_to(project / 'captures/test-lab'):
        raise ValueError('Destination must be inside project captures/test-lab')
    if destination.exists():
        raise ValueError('Destination exists; refusing replacement')
    metadata = json.loads((backup / 'manifest.local.json').read_text(encoding='utf-8'))
    if metadata.get('verified') is not True:
        raise ValueError('Backup has not completed verification')
    selected = []
    for entry in metadata['files']:
        relative = Path(entry['relative'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Invalid manifest path')
        if entry['root'] == 'settings' or (entry['root'] == 'steam' and relative.parts[0] == 'remote'):
            source = backup / entry['root'] / relative
            if source.is_symlink() or not source.resolve(strict=True).is_relative_to(backup):
                raise ValueError('Unsafe source path')
            if source.stat().st_size != entry['bytes'] or hashlib.sha256(source.read_bytes()).hexdigest() != entry['sha256']:
                raise ValueError('Backup save checksum mismatch')
            selected.append((entry, source))
    if not selected:
        raise ValueError('No backed-up saves selected')
    destination.mkdir(parents=True, exist_ok=False)
    report = {'verified': False, 'purpose': 'Guest copy source only; not active save isolation',
              'cloud_sync_isolation_verified': False, 'files': []}
    try:
        for entry, source in selected:
            target = destination / entry['root'] / entry['relative']
            target.parent.mkdir(parents=True, exist_ok=True)
            with source.open('rb') as incoming, target.open('xb') as outgoing:
                shutil.copyfileobj(incoming, outgoing)
            if hashlib.sha256(target.read_bytes()).hexdigest() != entry['sha256']:
                raise ValueError('Staged save checksum mismatch')
            report['files'].append({key: entry[key] for key in ('root','relative','bytes','sha256')})
        report['verified'] = True
    finally:
        (destination / 'manifest.local.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return {'verified': report['verified'], 'files': len(report['files']),
            'bytes': sum(row['bytes'] for row in report['files']), 'active_isolation': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backup', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    print(json.dumps(stage(args.backup, args.destination)))
