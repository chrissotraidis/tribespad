#!/usr/bin/env python3
"""Verify Starsiege's four datablock NULL-guard instruction replacements in lift-fixups.json."""
import ctypes, json, os, pathlib, re, struct, subprocess, tempfile

R = pathlib.Path(__file__).resolve().parents[1]
FIXUPS = json.loads((R / 'config/starsiege/lift-fixups.json').read_text())
ENGINE_LL = R / 'generated/starsiege/lift/engine.ll'

# 1. Always validate lift-fixups.json entries.
by_addr = {x['address'].upper(): x for x in FIXUPS['instruction_replacements']}
for addr in ['0X4899BE', '0X489B3E', '0X4343F7', '0X434448']:
    assert addr in by_addr, f'Missing {addr} in lift-fixups.json'
    assert by_addr[addr]['length'] == 3, addr

assert ENGINE_LL.exists(), f'Run scripts/starsiege/lift_preview.py first ({ENGINE_LL})'
source = ENGINE_LL.read_text()

def grab(name):
    m = re.search(rf'^define [^\n]*@{name}\([^\n]*\n.*?\n\}}\n', source, re.M | re.S)
    assert m, name
    return m.group(0)

cpu_type = next(l for l in source.splitlines() if l.startswith('%_cpu = type'))

with tempfile.TemporaryDirectory(prefix='tribespad-ss-db-') as td:
    out = pathlib.Path(td)
    parts = [
        cpu_type,
        '@route = global i32 0\n',
        grab('loc_4899BE'), grab('hp_loc_4899BE_load'),
        grab('loc_489B3E'), grab('hp_loc_489B3E_load'),
        grab('loc_4343F7'), grab('hp_loc_4343F7_load'),
        grab('loc_434448'), grab('hp_loc_434448_load'),
        '''define private fastcc void @loc_4899CF(%_cpu* %cpu) { store i32 10, i32* @route\n ret void }
define private fastcc void @hp_loc_4899C1(%_cpu* %cpu) { store i32 11, i32* @route\n ret void }
define private fastcc void @loc_489B42(%_cpu* %cpu) { store i32 20, i32* @route\n ret void }
define private fastcc void @hp_loc_489B41(%_cpu* %cpu) { store i32 21, i32* @route\n ret void }
define private fastcc void @loc_4343FD(%_cpu* %cpu) { store i32 30, i32* @route\n ret void }
define private fastcc void @hp_loc_4343FA(%_cpu* %cpu) { store i32 31, i32* @route\n ret void }
define private fastcc void @loc_434459(%_cpu* %cpu) { store i32 40, i32* @route\n ret void }
define private fastcc void @hp_loc_43444B(%_cpu* %cpu) { store i32 41, i32* @route\n ret void }
define void @run_4899BE(%_cpu* %cpu) { call fastcc void @loc_4899BE(%_cpu* %cpu)\n ret void }
define void @run_489B3E(%_cpu* %cpu) { call fastcc void @loc_489B3E(%_cpu* %cpu)\n ret void }
define void @run_4343F7(%_cpu* %cpu) { call fastcc void @loc_4343F7(%_cpu* %cpu)\n ret void }
define void @run_434448(%_cpu* %cpu) { call fastcc void @loc_434448(%_cpu* %cpu)\n ret void }
''',
    ]
    ir = out / 'blocks.ll'
    ir.write_text('\n'.join(parts) + '\n')
    sdk = subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()
    dylib = out / 'ss_db.dylib'
    subprocess.run([
        'clang', '-target', 'arm64-apple-macos12', '-isysroot', sdk, '-O2',
        '-Wno-override-module', '-dynamiclib', str(ir), '-o', str(dylib)
    ], check=True)

    lib = ctypes.CDLL(str(dylib))
    native = ctypes.CDLL(None)
    native.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
    native.mmap.restype = ctypes.c_void_p
    native.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    native.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]

    # Map 0x100000 bytes with page 0 left PROT_NONE (so any NULL+0x20 or NULL+0x4 read traps!).
    page = os.sysconf('SC_PAGE_SIZE')
    size = 0x100000
    base = native.mmap(None, size, 0, 0x1002, -1, 0)
    assert base and base != ctypes.c_void_p(-1).value
    obj_va = 0x20000
    assert native.mprotect(base + obj_va, page, 3) == 0

    route = ctypes.c_uint32.in_dll(lib, 'route')
    for fn in [lib.run_4899BE, lib.run_489B3E, lib.run_4343F7, lib.run_434448]:
        fn.argtypes = [ctypes.c_void_p]

    def make_cpu(eax=0, ecx=0, edx=0):
        buf = bytearray(512)
        struct.pack_into('<III', buf, 0, eax, ecx, edx)
        struct.pack_into('<Q', buf, 112, base)  # _pointer_offset at offset 112 in %_cpu
        return buf

    # Determine exact offset of _pointer_offset (field 13 of %_cpu = 13*4 = 52 -> aligned 8 = 56).
    # Verify: %_cpu has 13 i32 fields before i64 _pointer_offset -> offset 56.
    def reg(buf, idx):
        return struct.unpack_from('<I', buf, idx * 4)[0]

    def store(va, val):
        ctypes.memmove(base + va, struct.pack('<I', val), 4)

    # 1. loc_4899BE (findItemByDescription): eax=0 -> skip (10); [eax+0x20]=0 -> skip (10); [eax+0x20]=str -> load ecx & continue (11)
    c = ctypes.create_string_buffer(bytes(make_cpu(eax=0, ecx=0xdeadbeef)), 512)
    route.value = 0; lib.run_4899BE(c)
    assert route.value == 10

    store(obj_va + 0x20, 0)
    c = ctypes.create_string_buffer(bytes(make_cpu(eax=obj_va)), 512)
    route.value = 0; lib.run_4899BE(c)
    assert route.value == 10 and reg(c.raw, 1) == 0

    store(obj_va + 0x20, 0x00651234)
    c = ctypes.create_string_buffer(bytes(make_cpu(eax=obj_va)), 512)
    route.value = 0; lib.run_4899BE(c)
    assert route.value == 11 and reg(c.raw, 1) == 0x00651234

    # 2. loc_489B3E (getItemDesc): eax=0 -> empty (20); [eax+0x20]=0 -> empty (20); [eax+0x20]=str -> load eax & ret (21)
    c = ctypes.create_string_buffer(bytes(make_cpu(eax=0)), 512)
    route.value = 0; lib.run_489B3E(c)
    assert route.value == 20

    store(obj_va + 0x20, 0)
    c = ctypes.create_string_buffer(bytes(make_cpu(eax=obj_va)), 512)
    route.value = 0; lib.run_489B3E(c)
    assert route.value == 20 and reg(c.raw, 0) == 0

    store(obj_va + 0x20, 0x00655678)
    c = ctypes.create_string_buffer(bytes(make_cpu(eax=obj_va)), 512)
    route.value = 0; lib.run_489B3E(c)
    assert route.value == 21 and reg(c.raw, 0) == 0x00655678

    # 3. loc_4343F7 (getDataBlockName): edx=0 -> return NULL (30); [edx+4]=name -> load eax & ret (31)
    c = ctypes.create_string_buffer(bytes(make_cpu(edx=0)), 512)
    route.value = 0; lib.run_4343F7(c)
    assert route.value == 30

    store(obj_va + 0x4, 0x00659abc)
    c = ctypes.create_string_buffer(bytes(make_cpu(edx=obj_va)), 512)
    route.value = 0; lib.run_4343F7(c)
    assert route.value == 31 and reg(c.raw, 0) == 0x00659abc

    # 4. loc_434448 (findDataBlockByName): edx=0 -> skip (40); [edx+4]=0 -> skip (40); [edx+4]=name -> load eax & continue (41)
    c = ctypes.create_string_buffer(bytes(make_cpu(edx=0)), 512)
    route.value = 0; lib.run_434448(c)
    assert route.value == 40

    store(obj_va + 0x4, 0)
    c = ctypes.create_string_buffer(bytes(make_cpu(edx=obj_va)), 512)
    route.value = 0; lib.run_434448(c)
    assert route.value == 40 and reg(c.raw, 0) == 0

    store(obj_va + 0x4, 0x0065def0)
    c = ctypes.create_string_buffer(bytes(make_cpu(edx=obj_va)), 512)
    route.value = 0; lib.run_434448(c)
    assert route.value == 41 and reg(c.raw, 0) == 0x0065def0

    assert native.munmap(base, size) == 0

print('PASS Starsiege datablock NULL-guard regression test (11 cases across 4 sites)')
