#!/usr/bin/env python3
"""Regression tests for DEVELOPER_DIR resolution in scripts/build-gl4es-mobile.py."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('build_gl4es_mobile', ROOT / 'scripts/build-gl4es-mobile.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class DeveloperDirTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_preserves_explicit_developer_dir(self):
        env = {'DEVELOPER_DIR': '/Custom/Xcode.app/Contents/Developer'}
        with mock.patch.object(MODULE.subprocess, 'check_output') as check_output:
            result = MODULE.configure_developer_dir(env)
        self.assertEqual(result['DEVELOPER_DIR'], '/Custom/Xcode.app/Contents/Developer')
        check_output.assert_not_called()

    def test_uses_xcode_bundle_from_xcode_select(self):
        xcode_beta = self.root / 'Xcode-beta.app/Contents/Developer'
        xcode_beta.mkdir(parents=True)
        missing_default = self.root / 'MissingXcode.app/Contents/Developer'
        with mock.patch.object(MODULE, 'DEFAULT_XCODE_DEVELOPER_DIR', str(missing_default)), \
                mock.patch.object(MODULE.subprocess, 'check_output', return_value=f'{xcode_beta}\n'):
            result = MODULE.configure_developer_dir({})
        self.assertEqual(result['DEVELOPER_DIR'], str(xcode_beta))

    def test_falls_back_to_default_xcode_when_present_and_clt_selected(self):
        default_xcode = self.root / 'Xcode.app/Contents/Developer'
        default_xcode.mkdir(parents=True)
        with mock.patch.object(MODULE, 'DEFAULT_XCODE_DEVELOPER_DIR', str(default_xcode)), \
                mock.patch.object(MODULE.subprocess, 'check_output', return_value='/Library/Developer/CommandLineTools\n'):
            result = MODULE.configure_developer_dir({'DEVELOPER_DIR': ''})
        self.assertEqual(result['DEVELOPER_DIR'], str(default_xcode))

    def test_leaves_developer_dir_unset_when_default_xcode_is_missing(self):
        missing_default = self.root / 'Xcode.app/Contents/Developer'
        with mock.patch.object(MODULE, 'DEFAULT_XCODE_DEVELOPER_DIR', str(missing_default)), \
                mock.patch.object(MODULE.subprocess, 'check_output', return_value='/Library/Developer/CommandLineTools\n'):
            result = MODULE.configure_developer_dir({'DEVELOPER_DIR': ''})
        self.assertNotIn('DEVELOPER_DIR', result)

    def test_handles_missing_xcode_select_without_hardcoding_missing_xcode(self):
        missing_default = self.root / 'Xcode.app/Contents/Developer'
        with mock.patch.object(MODULE, 'DEFAULT_XCODE_DEVELOPER_DIR', str(missing_default)), \
                mock.patch.object(
                    MODULE.subprocess,
                    'check_output',
                    side_effect=subprocess.CalledProcessError(2, ['xcode-select', '-p']),
                ):
            result = MODULE.configure_developer_dir({})
        self.assertNotIn('DEVELOPER_DIR', result)


if __name__ == '__main__':
    unittest.main()
