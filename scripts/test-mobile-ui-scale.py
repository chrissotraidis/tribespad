#!/usr/bin/env python3
"""Verify mobile_ui_scale.py guards NULL g_textShader and g_guiShader in IFC22 setUIScale."""
import ctypes, hashlib, json, os, pathlib, random, struct, subprocess, sys
from mobile_ui_scale import translate, BODY_SHA
from console_fade_inputs import definition
from checked_support import compile_support
from guard_checked_link import guard_link

R = pathlib.Path(__file__).resolve().parents[1]
QOL = R / 'generated/srw/run-20261003T190924-ifc22/native-diagnostic/checked/bootstrap-published-ntdll-probe/qol-patched.ll'
out = R / 'generated/integration-review/mobile-ui-scale'
out.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

assert QOL.exists(), f'Missing lifted {QOL}'
source = QOL.read_text()
translated = translate(source)
# Ensure all three hashes matched and the two shader blocks changed as expected.
assert definition(translated, 'loc_1004584E') == definition(source, 'loc_1004584E')
assert '@loc_1004584E(%_cpu* %cpu)' in definition(translated, 'loc_100457D6')
assert '@loc_100457FF(%_cpu* %cpu)' not in definition(translated, 'loc_100457D6')
assert '@loc_100457D6(%_cpu* %cpu)' in definition(translated, 'loc_10045761')

if True:
    parts = [
        next(s for s in source.splitlines() if s.startswith('%_cpu = type')),
        '@route = global i32 0\n',
    ]
    for prefix, text in [('original', source), ('fixed', translated)]:
        b_text = definition(text, 'loc_100457D6')
        b_gui = definition(text, 'loc_10045761')
        for n in ['loc_10045761', 'loc_10045772', 'loc_10045787', 'loc_100457D6', 'loc_100457EA', 'loc_100457FF', 'loc_1004584E']:
            b_text = b_text.replace('@' + n + '(', '@' + prefix + '_' + n + '(')
            b_gui = b_gui.replace('@' + n + '(', '@' + prefix + '_' + n + '(')
        parts += [
            b_gui,
            b_text,
            f'''define hidden fastcc void @{prefix}_loc_10045772(%_cpu* %cpu) {{ store i32 1, i32* @route\n ret void }}
define hidden fastcc void @{prefix}_loc_10045787(%_cpu* %cpu) {{ store i32 2, i32* @route\n ret void }}
define hidden fastcc void @{prefix}_loc_100457EA(%_cpu* %cpu) {{ store i32 3, i32* @route\n ret void }}
define hidden fastcc void @{prefix}_loc_100457FF(%_cpu* %cpu) {{ store i32 4, i32* @route\n ret void }}
define hidden fastcc void @{prefix}_loc_1004584E(%_cpu* %cpu) {{ store i32 5, i32* @route\n ret void }}
define void @{prefix}_text(%_cpu* %cpu) {{ call fastcc void @{prefix}_loc_100457D6(%_cpu* %cpu)\n ret void }}
define void @{prefix}_gui(%_cpu* %cpu) {{ call fastcc void @{prefix}_loc_10045761(%_cpu* %cpu)\n ret void }}'''
        ]
    ir = out / 'blocks.ll'
    ir.write_text('\n'.join(parts) + '\n')
    barriers = [R / 'port/core/guest_memory_checks.c', R / 'port/core/guest_external_checks.c']
    objects, _ = compile_support([ir], out / 'checked', [])
    meta = json.loads((out / 'checked/result.json').read_text())
    entries = [
        dict(
            object=p,
            object_sha256=sha(pathlib.Path(p)),
            bitcode=str(pathlib.Path(p).with_suffix('.bc')),
            bitcode_sha256=meta['objects'][pathlib.Path(p).stem]['bitcode_sha256'],
        )
        for p in objects
    ]
    guarded, _ = guard_link(entries, out / 'guarded')
    sdk = subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()
    for mode, inputs in [('normal', [ir]), ('checked', guarded)]:
        subprocess.run(
            ['clang', '-target', 'arm64-apple-macos12', '-isysroot', sdk, '-O2', '-Wno-override-module', '-dynamiclib',
             *map(str, [*barriers, *inputs]), '-o', str(out / (mode + '.dylib'))],
            check=True,
        )

    def exercise(mode):
        lib = ctypes.CDLL(str(out / (mode + '.dylib')))
        native = ctypes.CDLL(None)
        native.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
        native.mmap.restype = ctypes.c_void_p
        native.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
        native.munmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
        size = 0x100000000
        base = native.mmap(None, size, 0, 0x1002, -1, 0)
        assert base and base != ctypes.c_void_p(-1).value
        page = os.sysconf('SC_PAGE_SIZE')
        start = 0x1046ce00 // page * page
        assert native.mprotect(base + start, page, 3) == 0
        lib.tribes_memory_checks_configure.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
        assert lib.tribes_memory_checks_configure(base, size)
        lib.tribes_memory_permissions_set.argtypes = [ctypes.c_uint32, ctypes.c_uint64, ctypes.c_uint32]
        assert lib.tribes_memory_permissions_set(0, size, 0)
        assert lib.tribes_memory_permissions_set(start, page, 3)
        fns = [lib.original_text, lib.fixed_text, lib.original_gui, lib.fixed_gui]
        for f in fns:
            f.argtypes = [ctypes.c_void_p]
        lib.tribes_memory_external_configure.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
        lib.tribes_memory_external_configure(base, size)
        targets = (ctypes.c_void_p * len(fns))(*(ctypes.cast(f, ctypes.c_void_p).value for f in fns))
        lib.tribes_memory_register_targets.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint64]
        lib.tribes_memory_register_targets(targets, len(fns))
        lib.tribes_memory_external_enable()
        route = ctypes.c_uint32.in_dll(lib, 'route')
        rng = random.Random(49001)
        def store(a, v): ctypes.memmove(base + a, struct.pack('<I', v), 4)
        def read(a): return struct.unpack('<I', ctypes.string_at(base + a, 4))[0]

        cases = 0
        # 1. Test loc_100457D6 (g_textShader at 0x1046cef8, g_currentShader at 0x1046ce54)
        for text_shader in [0, 0x34001234, 0x35abcdef]:
            for current_shader in [0, 0x34009999]:
                seed = bytearray(rng.getrandbits(8) for _ in range(440))
                struct.pack_into('<Q', seed, 112, base)
                store(0x1046cef8, text_shader)
                store(0x1046ce54, current_shader)
                orig = ctypes.create_string_buffer(bytes(seed), 440)
                route.value = 0
                lib.original_text(orig)
                orig_route = route.value
                assert read(0x1046ce54) == 0

                store(0x1046cef8, text_shader)
                store(0x1046ce54, current_shader)
                fixed = ctypes.create_string_buffer(bytes(seed), 440)
                route.value = 0
                lib.fixed_text(fixed)
                fixed_route = route.value
                assert read(0x1046ce54) == 0
                assert fixed.raw == orig.raw
                if text_shader == 0:
                    # Original crashed via loc_100457FF (4); fixed routes to epilogue loc_1004584E (5).
                    assert orig_route == 4 and fixed_route == 5
                else:
                    assert orig_route == 3 and fixed_route == 3
                cases += 1

        # 2. Test loc_10045761 (g_guiShader at 0x1046cefc)
        for gui_shader in [0, 0x34005555]:
            for text_shader in [0, 0x34006666]:
                for current_shader in [0, 0x34005555, 0x34007777]:
                    seed = bytearray(rng.getrandbits(8) for _ in range(440))
                    struct.pack_into('<Q', seed, 112, base)
                    store(0x1046cefc, gui_shader)
                    store(0x1046cef8, text_shader)
                    store(0x1046ce54, current_shader)
                    orig = ctypes.create_string_buffer(bytes(seed), 440)
                    route.value = 0
                    lib.original_gui(orig)
                    orig_route = route.value

                    store(0x1046cefc, gui_shader)
                    store(0x1046cef8, text_shader)
                    store(0x1046ce54, current_shader)
                    fixed = ctypes.create_string_buffer(bytes(seed), 440)
                    route.value = 0
                    lib.fixed_gui(fixed)
                    fixed_route = route.value

                    if gui_shader == 0:
                        # Fixed skips g_guiShader deref and chains into loc_100457D6:
                        # route 5 (epilogue) if text_shader == 0, else route 3 (loc_100457EA).
                        assert fixed_route == (5 if text_shader == 0 else 3)
                        assert read(0x1046ce54) == 0
                    else:
                        assert fixed.raw == orig.raw and fixed_route == orig_route
                        assert fixed_route == (2 if current_shader == gui_shader else 1)
                    cases += 1

        assert native.munmap(base, size) == 0
        return cases

    for mode in ['normal', 'checked']:
        n = exercise(mode)
        print(f'PASS {mode} {n} setUIScale shader-guard cases', flush=True)
