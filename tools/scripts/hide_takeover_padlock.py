"""Reversible, build-guarded cosmetic suppression of Takeover type 5 artwork.

Default is read-only inspection. --apply changes only one in-memory image-table
dword; --restore reverses it. No executable instructions, save, or disk game
assets are changed. The effect lasts until restore or game exit.
"""
import argparse
import ctypes as c
import hashlib
import json
from pathlib import Path
import struct

BUILD_SHA256 = 'cdd757a2f3f123864539750c0dd194c76901eb997e66bc6cd5ec09d69a59c73a'
IMAGE_TABLE_RVA = 0x26C25A8
LOOKUP_RVA = 0xCD69E0
IMAGE_IDS = (0x494195C3, 0x90B2C601, 0xA3D265DD, 0x4027C400,
             0xDA1925B5, 0x3436B560, 0x3E3965E1, 0x5DBC63BF, 0)


def run(args):
    if not hasattr(c, 'WinDLL'):
        raise RuntimeError('Windows only')
    exe = args.exe.resolve(strict=True)
    if hashlib.sha256(exe.read_bytes()).hexdigest() != BUILD_SHA256:
        raise ValueError('unsupported executable build')
    k = c.WinDLL('kernel32', use_last_error=True)
    ptr, size = c.c_void_p, c.c_size_t
    k.OpenProcess.argtypes = [c.c_uint32, c.c_int, c.c_uint32]
    k.OpenProcess.restype = ptr
    k.CloseHandle.argtypes = [ptr]
    k.ReadProcessMemory.argtypes = [ptr, ptr, ptr, size, c.POINTER(size)]
    k.WriteProcessMemory.argtypes = [ptr, ptr, ptr, size, c.POINTER(size)]
    k.QueryFullProcessImageNameW.argtypes = [ptr, c.c_uint32, c.c_wchar_p, c.POINTER(c.c_uint32)]
    k.VirtualProtectEx.argtypes = [ptr, ptr, size, c.c_uint32, c.POINTER(c.c_uint32)]
    k.VirtualQueryEx.argtypes = [ptr, ptr, ptr, size]
    k.VirtualQueryEx.restype = size
    mutate = args.apply or args.restore
    handle = k.OpenProcess(0x438 if mutate else 0x410, False, args.pid)
    if not handle:
        raise OSError('process access failed')

    def read(address, length):
        buffer, got = c.create_string_buffer(length), size()
        if not k.ReadProcessMemory(handle, address, buffer, length, c.byref(got)) or got.value != length:
            raise OSError('memory read failed')
        return buffer.raw

    def write(address, data):
        buffer, written = c.create_string_buffer(data), size()
        if not k.WriteProcessMemory(handle, address, buffer, len(data), c.byref(written)) or written.value != len(data):
            raise OSError('image-table write failed')

    try:
        path, length = c.create_unicode_buffer(32768), c.c_uint32(32768)
        if not k.QueryFullProcessImageNameW(handle, 0, path, c.byref(length)) or Path(path.value).resolve() != exe:
            raise ValueError('process executable mismatch')
        if read(args.base, 2) != b'MZ':
            raise ValueError('module base mismatch')
        # Confirm the reviewed lookup still uses the table and its zero-ID path.
        signature = bytes.fromhex('40534883ec404863c2488d0db8bb9e018b1c8185db750833c04883c4405bc3')
        prefix = read(args.base + LOOKUP_RVA, len(signature))
        if prefix != signature:
            # Exact length/signature is checked before any protection or write.
            raise ValueError('image lookup signature mismatch')
        before = struct.unpack('<9I', read(args.base + IMAGE_TABLE_RVA, 36))
        hidden = IMAGE_IDS[:5] + (0,) + IMAGE_IDS[6:]
        if before not in (IMAGE_IDS, hidden):
            raise ValueError('unexpected image table; refusing to modify')
        if not mutate:
            return {'event': 'PADLOCK_PREFLIGHT', 'supported_build': True,
                    'hidden': before == hidden, 'dry_run': True}
        if args.apply:
            if args.backup_manifest is None:
                raise ValueError('verified backup manifest required')
            manifest_path = args.backup_manifest.resolve(strict=True)
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            if manifest.get('verified') is not True or not manifest.get('files'):
                raise ValueError('backup manifest is not verified')
            for item in manifest['files']:
                target = (manifest_path.parent / item['root'] / item['relative']).resolve(strict=True)
                if not target.is_relative_to(manifest_path.parent) or hashlib.sha256(target.read_bytes()).hexdigest() != item['sha256']:
                    raise ValueError('backup content verification failed')
        desired = hidden if args.apply else IMAGE_IDS
        if before == desired:
            return {'event': 'PADLOCK_ALREADY_HIDDEN' if args.apply else 'PADLOCK_ALREADY_RESTORED'}

        class Region(c.Structure):
            _fields_ = [('BaseAddress', ptr), ('AllocationBase', ptr),
                        ('AllocationProtect', c.c_uint32), ('PartitionId', c.c_ushort),
                        ('RegionSize', size), ('State', c.c_uint32),
                        ('Protect', c.c_uint32), ('Type', c.c_uint32)]

        address = args.base + IMAGE_TABLE_RVA + 20
        region = Region()
        if k.VirtualQueryEx(handle, address, c.byref(region), c.sizeof(region)) != c.sizeof(region):
            raise OSError('image region query failed')
        if (region.AllocationBase != args.base or region.Type != 0x1000000
                or region.State != 0x1000 or region.Protect & 0x1F0
                or not region.BaseAddress <= address <= region.BaseAddress + region.RegionSize - 4):
            raise ValueError('image table is not in reviewed non-executable memory')
        old = c.c_uint32()
        if not k.VirtualProtectEx(handle, address, 4, 0x04, c.byref(old)):
            raise OSError('temporary image-table protection failed')
        try:
            if struct.unpack('<9I', read(args.base + IMAGE_TABLE_RVA, 36)) != before:
                raise ValueError('table changed before write')
            try:
                write(address, struct.pack('<I', desired[5]))
                if struct.unpack('<9I', read(args.base + IMAGE_TABLE_RVA, 36)) != desired:
                    raise ValueError('image-table readback mismatch')
            except BaseException:
                write(address, struct.pack('<I', before[5]))
                raise
        finally:
            ignored = c.c_uint32()
            if not k.VirtualProtectEx(handle, address, 4, old.value, c.byref(ignored)):
                raise OSError('original image-table protection restore failed')
            restored_region = Region()
            if (k.VirtualQueryEx(handle, address, c.byref(restored_region), c.sizeof(restored_region)) != c.sizeof(restored_region)
                    or restored_region.Protect != old.value):
                raise OSError('original image-table protection readback failed')
        return {'event': 'PADLOCK_HIDDEN' if args.apply else 'PADLOCK_RESTORED',
                'changed_bytes': 4, 'other_image_ids_unchanged': True,
                'disk_game_files_changed': False, 'save_fields_changed': False}
    finally:
        k.CloseHandle(handle)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pid', type=int)
    parser.add_argument('base', type=lambda value: int(value, 16))
    parser.add_argument('--exe', type=Path, default=Path(r'D:\SteamLibrary\steamapps\common\NBA 2K20\NBA2K20.exe'))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--restore', action='store_true')
    parser.add_argument('--backup-manifest', type=Path)
    print(json.dumps(run(parser.parse_args())))


if __name__ == '__main__':
    main()
