"""Read-only checks for one recorded NBA2K20 PC build; no online-state forcing."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import struct

BUILD = 'cdd757a2f3f123864539750c0dd194c76901eb997e66bc6cd5ec09d69a59c73a'


def inspect(pid, base):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    pointer = ctypes.c_void_p
    size = ctypes.c_size_t
    kernel.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel.OpenProcess.restype = pointer
    kernel.QueryFullProcessImageNameW.argtypes = [pointer, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    kernel.ReadProcessMemory.argtypes = [pointer, pointer, pointer, size, ctypes.POINTER(size)]
    kernel.CloseHandle.argtypes = [pointer]
    handle = kernel.OpenProcess(0x410, False, pid)
    if not handle: raise OSError('cannot open process read-only')
    def read(address, count):
        if not 1 <= count <= 16: raise ValueError('metadata read bound')
        buffer = ctypes.create_string_buffer(count); actual = size()
        if not kernel.ReadProcessMemory(handle, address, buffer, count, ctypes.byref(actual)) or actual.value != count:
            raise OSError('bounded metadata read failed')
        return buffer.raw
    q = lambda address: struct.unpack('<Q', read(address, 8))[0]
    u = lambda address: struct.unpack('<I', read(address, 4))[0]
    try:
        path = ctypes.create_unicode_buffer(32768); length = ctypes.c_uint32(len(path))
        if not kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(length)):
            raise OSError('cannot validate process')
        executable = Path(path.value)
        if executable.name.lower() != 'nba2k20.exe' or hashlib.sha256(executable.read_bytes()).hexdigest() != BUILD:
            raise ValueError('unsupported executable build')
        if read(base, 2) != b'MZ': raise ValueError('invalid module base')
        account = q(base+0x59050E8)
        manager = q(base+0x680BA88)
        platform = q(manager+0x80) if manager else 0
        library = q(base+0x66A7C58)
        session = q(base+0x68106F0)
        career_runtime = q(base+0x59E8F60)
        session_state = {
            "present": bool(session),
            "key_present": bool(session) and bool(q(session+0x1B0)),
            "pending_request": bool(session) and bool(q(session+0x168)),
            "last_error": hex(u(session+0x1240)) if session else None,
        }
        checks = {
            'primary_userdata_present': u(base+0x5067A00) != 0xFFFFFFFF,
            'account_state_2': bool(account) and u(account+0x58) == 2,
            'platform_user_state_1': bool(platform) and u(platform+8) == 1,
            'library_connected': bool(library) and u(library+0xD0) == 0x5E75065A,
            'frontend_sync_nonzero': u(base+0x2E097A0) != 0,
        }
        primary = u(base+0x5067A00) != 0xFFFFFFFF
        profile_entry_field = bool(u(base+0x4B79990+0x28558)) if primary else None
        # 163D840 requires library-connected plus account/platform checks above.
        return {'build_match': True, 'read_only': True, 'checks': checks,
                'composite_1317f80_expected': all(checks.values()),
                'security_session': session_state,
                'mycareer_profile_entry_field_nonzero': profile_entry_field,
                'mycareer_gate_fully_sampled': False,
                'attribute_pricing': {
                    'native_state': u(base+0x48E0AD0),
                    'server_career_id_present': bool(career_runtime) and bool(q(career_runtime+0x118)),
                    'request_execution_or_completion_verified': False,
                },
                'career_start': {
                    'can_skip_prelude_story': bool(u(base+0x4B79990+0x27C1C)) if primary else None,
                    'start_mode_is_1': u(base+0x3159858) == 1,
                    'skip_blocker_73d4b0_is_zero': u(base+0x4A04D74) == 0,
                    'prompt_conditions_fully_sampled': False,
                    'skip_team_picker_save_reload_verified': False,
                },
                'e4cae0_words_equal': read(base+0x59050FC,2) == read(base+0x59050FE,2),
                'staged_userdata_present': bool(q(base+0x2E09838)),
                'limitation': 'metadata-derived expectation; not an observed function return or proof of MyCAREER entry'}
    finally:
        kernel.CloseHandle(handle)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pid', type=int)
    parser.add_argument('base', type=lambda value: int(value,16))
    args = parser.parse_args()
    print(json.dumps(inspect(args.pid, args.base), indent=2))
