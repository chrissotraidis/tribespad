#!/usr/bin/env python3
"""Verify Starsiege controller polling fallback, focus-loss reset, and iOS compile."""
from pathlib import Path
import subprocess
import tempfile

R = Path(__file__).resolve().parents[1]
sdl_candidates = [
    R / 'generated/sdl-backend/simulator/install/include',
    R / 'generated/sdl-backend/macos/install/include',
    Path('/opt/homebrew/include'),
    Path('/usr/local/include'),
]
sdl_include = next((str(p) for p in sdl_candidates if (p / 'SDL3/SDL.h').is_file()), None)
if not sdl_include:
    raise SystemExit('SDL3 headers not found; build sdl-backend or install sdl3')

with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp) / 'starsiege_controller_test'
    mac_sdk = subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()
    subprocess.run([
        'clang', '-target', 'arm64-apple-macos12', '-isysroot', mac_sdk,
        '-fobjc-arc', '-Wall', '-Wextra', '-Werror',
        '-I', sdl_include,
        str(R / 'tests/starsiege_controller_test.m'),
        str(R / 'port/starsiege/starsiege_controller.m'),
        str(R / 'port/core/input_buffer.c'),
        '-framework', 'Foundation', '-framework', 'GameController',
        '-o', str(out),
    ], check=True)
    result = subprocess.run([str(out)], capture_output=True, text=True, check=True)
    print(result.stdout, end='')

    for sdk, target in [('iphoneos', 'arm64-apple-ios16'), ('iphonesimulator', 'arm64-apple-ios16-simulator')]:
        sdk_path = subprocess.check_output(['xcrun', '--sdk', sdk, '--show-sdk-path'], text=True).strip()
        for src, name in [
            ('port/starsiege/starsiege_controller.m', f'ctrl-{sdk}.o'),
            ('port/apple/mobile_controls.m', f'mc-{sdk}.o'),
        ]:
            subprocess.run([
                'clang', '-target', target, '-isysroot', sdk_path,
                '-fobjc-arc', '-Wall', '-Wextra', '-Werror',
                '-I', sdl_include,
                '-c', str(R / src), '-o', str(Path(tmp) / name),
            ], check=True)
        subprocess.run([
            'clang', '-target', target, '-isysroot', sdk_path,
            '-DPTROFS_64BIT', '-Wall', '-Wextra', '-Werror',
            '-I', sdl_include,
            '-c', str(R / 'port/starsiege/starsiege_input.c'),
            '-o', str(Path(tmp) / f'si-{sdk}.o'),
        ], check=True)
    print('PASS: Starsiege controller and mobile_controls compile for iphoneos and iphonesimulator')
