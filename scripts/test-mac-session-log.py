#!/usr/bin/env python3
"""Verify macOS session log redirection, rotation, and TRIBESPAD_KEEP_STDIO opt-out."""
import os, pathlib, stat, subprocess, tempfile

R = pathlib.Path(__file__).resolve().parents[1]
SDK = subprocess.check_output(['xcrun', '--sdk', 'macosx', '--show-sdk-path'], text=True).strip()

with tempfile.TemporaryDirectory(prefix='tribespad-mac-log-') as td:
    tmp = pathlib.Path(td)
    unit = tmp / 'mac_session_log_test'
    subprocess.run([
        'clang', '-target', 'arm64-apple-macos12', '-isysroot', SDK, '-O2',
        '-Wall', '-Wextra', '-Werror', str(R / 'tests/mac_session_log_test.c'), '-o', str(unit)
    ], check=True)

    logs = tmp / 'unit-logs'
    logs.mkdir()
    base_env = {k: v for k, v in os.environ.items() if k != 'TRIBESPAD_KEEP_STDIO'}

    # Session 1 creates TribesPad.log with both stdout and stderr preserved.
    r1 = subprocess.run([str(unit), str(logs), 'TribesPad', 'session1'], env=base_env, capture_output=True, text=True, check=True)
    assert r1.stdout == '' and r1.stderr == ''
    cur = logs / 'TribesPad.log'
    prev = logs / 'TribesPad.previous.log'
    assert cur.exists() and not prev.exists()
    text1 = cur.read_text()
    assert 'stdout:session1\n' in text1 and 'stderr:session1\n' in text1

    # Session 2 rotates session 1 to TribesPad.previous.log and writes session 2 to TribesPad.log.
    r2 = subprocess.run([str(unit), str(logs), 'TribesPad', 'session2'], env=base_env, capture_output=True, text=True, check=True)
    assert r2.stdout == '' and r2.stderr == ''
    assert prev.read_text() == text1
    text2 = cur.read_text()
    assert 'stdout:session2\n' in text2 and 'stderr:session2\n' in text2
    assert 'session1' not in text2

    # TRIBESPAD_KEEP_STDIO leaves stdout/stderr on caller pipes and skips rotation.
    keep_env = dict(base_env, TRIBESPAD_KEEP_STDIO='1')
    r3 = subprocess.run([str(unit), str(logs), 'TribesPad', 'session3'], env=keep_env, capture_output=True, text=True, check=True)
    assert 'stdout:session3\n' in r3.stdout and 'stderr:session3\n' in r3.stderr
    assert cur.read_text() == text2 and prev.read_text() == text1

    # Missing directory fails cleanly with return value 0.
    subprocess.run([str(unit), str(tmp / 'no-such-dir'), 'TribesPad', 'bad-dir'], env=base_env, check=True)

    # End-to-end launcher_mac.m check inside a minimal .app bundle.
    app = tmp / 'TribesPad.app/Contents/MacOS'
    app.mkdir(parents=True)
    launcher = app / 'TribesPad'
    subprocess.run([
        'clang', '-target', 'arm64-apple-macos12', '-isysroot', SDK, '-fobjc-arc', '-O2',
        '-Wall', '-Wextra', '-Werror',
        str(R / 'port/apple/launcher_mac.m'),
        str(R / 'port/apple/starsiege_paths.m'),
        str(R / 'port/apple/vengeance_paths.m'),
        str(R / 'port/apple/t1_live.c'),
        '-framework', 'AppKit', '-framework', 'QuartzCore', '-framework', 'GameController',
        '-o', str(launcher)
    ], check=True)
    stub = app / 'TribesPadEngine'
    stub.write_text('#!/bin/sh\necho "engine-out:$TEST_TAG"\necho "engine-err:$TEST_TAG" >&2\n')
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR)

    fake_home = tmp / 'home'
    fake_home.mkdir()
    e1 = dict(base_env, HOME=str(fake_home), CFFIXED_USER_HOME=str(fake_home), TRIBESPAD_PICK='tribes2', TEST_TAG='run1')
    p1 = subprocess.run([str(launcher)], env=e1, capture_output=True, text=True, check=True)
    assert p1.stdout == '' and p1.stderr == ''
    t2_log = fake_home / 'Library/Logs/TribesPad/TribesPad.log'
    t2_prev = fake_home / 'Library/Logs/TribesPad/TribesPad.previous.log'
    assert t2_log.exists() and not t2_prev.exists()
    log1 = t2_log.read_text()
    assert 'engine-out:run1\n' in log1 and 'engine-err:run1\n' in log1

    e2 = dict(base_env, HOME=str(fake_home), CFFIXED_USER_HOME=str(fake_home), TRIBESPAD_PICK='tribes2', TEST_TAG='run2')
    p2 = subprocess.run([str(launcher)], env=e2, capture_output=True, text=True, check=True)
    assert p2.stdout == '' and p2.stderr == ''
    assert t2_prev.read_text() == log1
    log2 = t2_log.read_text()
    assert 'engine-out:run2\n' in log2 and 'engine-err:run2\n' in log2

    e3 = dict(base_env, HOME=str(fake_home), CFFIXED_USER_HOME=str(fake_home), TRIBESPAD_PICK='tribes2', TRIBESPAD_KEEP_STDIO='1', TEST_TAG='run3')
    p3 = subprocess.run([str(launcher)], env=e3, capture_output=True, text=True, check=True)
    assert 'engine-out:run3\n' in p3.stdout and 'engine-err:run3\n' in p3.stderr
    assert t2_log.read_text() == log2 and t2_prev.read_text() == log1

print('PASS macOS session log redirection, rotation, and TRIBESPAD_KEEP_STDIO')
