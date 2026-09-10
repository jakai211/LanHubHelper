import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.manager import Manager, Settings


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        (self.folder / 'server.jar').touch()
        self.manager = Manager(self.folder / 'data/server.json')
        self.settings = Settings(name='Test', folder=str(self.folder), java=sys.executable)
        self.manager.save(self.settings)
        self.real_popen = subprocess.Popen
        self.commands = []

        def launch(command, **kwargs):
            self.commands.append(command)
            return self.real_popen([sys.executable, '-u', str(Path(__file__).with_name('fake_server.py'))], **kwargs)

        self.patch = patch('backend.manager.subprocess.Popen', side_effect=launch)
        self.patch.start()

    def tearDown(self):
        self.manager.shutdown()
        self.patch.stop()
        self.temp.cleanup()

    def wait_state(self, state):
        until = time.monotonic() + 5
        while self.manager.snapshot()['state'] != state and time.monotonic() < until:
            time.sleep(0.02)
        self.assertEqual(self.manager.snapshot()['state'], state)

    def test_start_live_console_and_graceful_stop(self):
        self.manager.start()
        self.wait_state('running')
        self.assertTrue(any('Done (' in line for line in self.manager.snapshot()['lines']))
        self.assertIn('-Xmx2048M', self.commands[0])
        self.assertIsNotNone(self.manager.snapshot()['memory_mb'])
        self.manager.stop()
        self.wait_state('stopped')
        self.assertEqual((self.folder / 'saved.txt').read_text(), 'saved')
        self.assertTrue(any('Saved world' in line for line in self.manager.snapshot()['lines']))

    def test_duplicate_start_and_live_settings_rejected(self):
        self.manager.start()
        with self.assertRaises(ValueError):
            self.manager.start()
        with self.assertRaises(ValueError):
            self.manager.save(self.settings)
        self.assertEqual(len(self.commands), 1)

    def test_restart_waits_for_save(self):
        self.manager.start()
        self.wait_state('running')
        old_pid = self.manager.process.pid
        self.manager.restart()
        self.wait_state('running')
        self.assertTrue((self.folder / 'saved.txt').exists())
        self.assertNotEqual(old_pid, self.manager.process.pid)
        self.assertEqual(len(self.commands), 2)

    def test_early_exit_even_code_zero_is_failure(self):
        (self.folder / 'fail-start').touch()
        self.manager.start()
        self.wait_state('failed')
        self.assertIn('eula.txt', self.manager.snapshot()['error'])

    def test_launch_failure_is_reported(self):
        with patch('backend.manager.subprocess.Popen', side_effect=OSError('bad executable')):
            with self.assertRaisesRegex(ValueError, 'Could not launch Java'):
                self.manager.start()
        self.assertEqual(self.manager.snapshot()['state'], 'failed')

    def test_settings_survive_new_manager(self):
        restored = Manager(self.manager.config_path)
        self.assertEqual(restored.settings, self.manager.settings)
        self.assertEqual(restored.snapshot()['state'], 'stopped')

    def test_invalid_jar_and_java_rejected(self):
        for changes in [{'jar': '../server.jar'}, {'jar': 'missing.jar'}, {'java': 'no-such-java-executable-123'}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.manager.save(self.settings.model_copy(update=changes))

    def test_shutdown_saves_active_world(self):
        self.manager.start()
        self.manager.shutdown()
        self.assertTrue((self.folder / 'saved.txt').exists())
        self.assertEqual(self.manager.snapshot()['state'], 'stopped')


if __name__ == '__main__':
    unittest.main()
