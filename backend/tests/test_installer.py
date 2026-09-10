import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import requests

from backend.installer import Installer, CreateServer, java_check, official_get
from backend.manager import Manager


class Response:
    def __init__(self, data):
        self.content = data
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass
    def json(self):
        return json.loads(self.content)
    def iter_content(self, size):
        yield self.content[:3]
        yield self.content[3:]


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manager = Manager(self.root / 'data/server.json')
        self.installer = Installer()
        self.payload = b'test server bytes'
        self.metadata = {'javaVersion': {'majorVersion': 21}, 'downloads': {'server': {
            'url': 'https://piston-data.mojang.com/server.jar',
            'sha1': hashlib.sha1(self.payload).hexdigest(), 'size': len(self.payload)}}}
        self.form = CreateServer(name='Fresh world', version='1.21.1', folder=str(self.root / 'fresh'), java=sys.executable)
        self.metadata_patch = patch.object(self.installer, 'metadata', return_value=self.metadata)
        self.java_patch = patch('backend.installer.java_check', return_value={'path': sys.executable, 'installed': 21, 'required': 21, 'warning': None})
        self.download_patch = patch('backend.installer.official_get', return_value=Response(self.payload))
        for item in (self.metadata_patch, self.java_patch, self.download_patch):
            item.start()
            self.addCleanup(item.stop)

    def tearDown(self):
        self.temp.cleanup()

    def test_creates_verified_jar_without_starting_or_accepting_eula(self):
        self.installer.create(self.form, self.manager)
        folder = Path(self.form.folder)
        self.assertEqual((folder / 'server.jar').read_bytes(), self.payload)
        self.assertIn('eula=false', (folder / 'eula.txt').read_text())
        self.assertFalse((folder / 'world').exists())
        self.assertIsNone(self.manager.process)
        self.assertFalse(self.manager.eula_accepted())
        restored = Manager(self.manager.config_path)
        self.assertEqual(restored.settings.minecraft_version, '1.21.1')
        self.assertEqual(restored.settings.java_major, 21)

    def test_existing_folder_never_modified(self):
        folder = Path(self.form.folder)
        folder.mkdir()
        (folder / 'world.txt').write_text('keep')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.installer.create(self.form, self.manager)
        self.assertEqual((folder / 'world.txt').read_text(), 'keep')

    def test_checksum_failure_rolls_back(self):
        self.metadata['downloads']['server']['sha1'] = 'bad'
        with self.assertRaisesRegex(ValueError, 'verification'):
            self.installer.create(self.form, self.manager)
        self.assertFalse(Path(self.form.folder).exists())
        self.assertIsNone(self.manager.settings)

    def test_interrupted_download_rolls_back(self):
        with patch('backend.installer.official_get', side_effect=requests.ConnectionError('offline')):
            with self.assertRaises(requests.ConnectionError):
                self.installer.create(self.form, self.manager)
        self.assertFalse(Path(self.form.folder).exists())

    def test_java_failure_does_not_create_folder(self):
        with patch('backend.installer.java_check', side_effect=ValueError('needs Java 25')):
            with self.assertRaisesRegex(ValueError, 'Java 25'):
                self.installer.create(self.form, self.manager)
        self.assertFalse(Path(self.form.folder).exists())

    def test_requirements_report_passes_and_failures(self):
        with patch('backend.installer.psutil.virtual_memory') as memory:
            memory.return_value.total = 8 * 1024**3
            result = self.installer.requirements(self.form)
            self.assertTrue(result['ready'])
            self.assertEqual(len(result['checks']), 4)
            Path(self.form.folder).mkdir()
            result = self.installer.requirements(self.form)
            self.assertFalse(result['ready'])
            self.assertFalse(next(c for c in result['checks'] if c['key'] == 'folder')['ok'])

    def test_requirements_offline_keeps_java_unchecked(self):
        with patch.object(self.installer, 'metadata', side_effect=requests.ConnectionError('offline')):
            result = self.installer.requirements(self.form)
        self.assertFalse(result['ready'])
        self.assertIsNone(next(c for c in result['checks'] if c['key'] == 'java')['ok'])

    def test_eula_blocks_launch_until_explicit_acceptance(self):
        self.installer.create(self.form, self.manager)
        with patch('backend.manager.subprocess.Popen') as launch:
            with self.assertRaisesRegex(ValueError, 'EULA'):
                self.manager.start()
            launch.assert_not_called()
        # Test fixture files only: no Minecraft is downloaded, run, or licensed.
        self.manager.accept_eula()
        self.assertTrue(self.manager.eula_accepted())

    def test_running_server_blocks_creation(self):
        self.manager.process = object()
        with self.assertRaisesRegex(ValueError, 'Stop'):
            self.installer.create(self.form, self.manager)
        self.assertFalse(Path(self.form.folder).exists())

    def test_metadata_hash_and_release_selection(self):
        self.metadata_patch.stop()
        raw = json.dumps(self.metadata).encode()
        catalog = {'latest': {'release': '1.21.1'}, 'versions': [
            {'id': '1.21.1', 'type': 'release', 'url': 'https://piston-meta.mojang.com/version.json', 'sha1': hashlib.sha1(raw).hexdigest()},
            {'id': 'snapshot', 'type': 'snapshot'}]}
        with patch.object(self.installer, 'catalog', return_value=catalog), patch('backend.installer.official_get', return_value=Response(raw)):
            self.assertEqual(self.installer.versions()['versions'], ['1.21.1'])
            self.assertEqual(self.installer.metadata('1.21.1'), self.metadata)
            with self.assertRaises(ValueError):
                self.installer.metadata('snapshot')
            catalog['versions'][0]['sha1'] = 'bad'
            with self.assertRaisesRegex(ValueError, 'verification'):
                self.installer.metadata('1.21.1')


class JavaTests(unittest.TestCase):
    def test_java_versions_and_mismatch(self):
        for output, required, expected in [('java version "1.8.0_301"', 8, 8), ('openjdk version "21.0.1"', 21, 21), ('java version "24.0.2"', 21, 24)]:
            with self.subTest(output=output), patch('backend.installer.shutil.which', return_value='java'), patch('backend.installer.subprocess.run', return_value=subprocess.CompletedProcess([], 0, '', output)):
                self.assertEqual(java_check('java', required)['installed'], expected)
                with self.assertRaisesRegex(ValueError, 'needs Java'):
                    java_check('java', 25)

    def test_non_official_download_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            official_get('https://example.org/server.jar')


if __name__ == '__main__':
    unittest.main()
