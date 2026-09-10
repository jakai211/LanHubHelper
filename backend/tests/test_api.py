import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import uvicorn
from backend import main
from backend.manager import Manager


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.manager_patch = patch.object(main, 'manager', Manager(Path(cls.temp.name) / 'server.json'))
        cls.manager_patch.start()
        cls.sock = socket.socket()
        cls.sock.bind(('127.0.0.1', 0))
        cls.url = f'http://127.0.0.1:{cls.sock.getsockname()[1]}'
        cls.server = uvicorn.Server(uvicorn.Config(main.app, log_level='error', timeout_graceful_shutdown=1))
        cls.thread = threading.Thread(target=cls.server.run, kwargs={'sockets': [cls.sock]}, daemon=True)
        cls.thread.start()
        deadline = time.monotonic() + 5
        while not cls.server.started and time.monotonic() < deadline:
            time.sleep(0.02)
        if not cls.server.started:
            raise RuntimeError('Test API did not start')

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(timeout=5)
        cls.sock.close()
        cls.manager_patch.stop()
        cls.temp.cleanup()

    def call(self, path, method='GET', data=None, headers=None):
        request = Request(self.url + path, method=method,
                          data=json.dumps(data).encode() if data is not None else None,
                          headers={'Content-Type': 'application/json', **(headers or {})})
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as exc:
            response = exc
        with response:
            return response.status, json.load(response)

    def test_unconfigured_status(self):
        code, data = self.call('/api/status')
        self.assertEqual(code, 200)
        self.assertIsNone(data['settings'])
        self.assertEqual(data['state'], 'stopped')

    def test_missing_setup_returns_actionable_error(self):
        code, data = self.call('/api/server/start', 'POST', headers={'X-LanHub-Client': 'gui'})
        self.assertEqual(code, 409)
        self.assertIn('setup', data['detail'])

    def test_foreign_origin_and_missing_header_rejected(self):
        code, _ = self.call('/api/status', headers={'Origin': 'https://example.org'})
        self.assertEqual(code, 403)
        code, _ = self.call('/api/server/start', 'POST')
        self.assertEqual(code, 403)

    def test_invalid_settings_rejected(self):
        code, _ = self.call('/api/settings', 'PUT', {'name': '', 'memory_mb': 1}, {'X-LanHub-Client': 'gui'})
        self.assertEqual(code, 422)

    def test_eula_requires_explicit_true(self):
        with patch.object(main.manager, 'accept_eula') as accept:
            code, _ = self.call('/api/eula', 'POST', {'accepted': False}, {'X-LanHub-Client': 'gui'})
            self.assertEqual(code, 422)
            accept.assert_not_called()

    def test_requirements_returns_checklist(self):
        with patch.object(main.installer, 'requirements', return_value={'checks': [], 'ready': False}):
            code, data = self.call('/api/requirements', 'POST', {'name': 'Test', 'version': '1.21.1', 'folder': 'test'}, {'X-LanHub-Client': 'gui'})
            self.assertEqual(code, 200)
            self.assertFalse(data['ready'])

    def test_concurrent_action_rejected(self):
        with main.actions:
            code, data = self.call('/api/server/start', 'POST', headers={'X-LanHub-Client': 'gui'})
        self.assertEqual(code, 409)
        self.assertIn('in progress', data['detail'])

    def test_events_stream_snapshot(self):
        with urlopen(self.url + '/api/events', timeout=3) as response:
            self.assertIn('text/event-stream', response.headers['Content-Type'])
            line = response.readline().decode()
            self.assertTrue(line.startswith('data: '))
            self.assertEqual(json.loads(line[6:])['state'], 'stopped')


if __name__ == '__main__':
    unittest.main()
