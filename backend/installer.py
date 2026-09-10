"""Vanilla release downloads from Mojang, verified against launcher metadata."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
from urllib.parse import urlsplit

import requests
import psutil
from pydantic import BaseModel, Field

from backend.manager import Settings

MANIFEST = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
HOSTS = {'piston-meta.mojang.com', 'piston-data.mojang.com', 'launchermeta.mojang.com', 'launcher.mojang.com'}


def official_get(url, **kwargs):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.hostname not in HOSTS or parsed.port not in (None, 443):
        raise ValueError('Unexpected download address in Minecraft metadata.')
    response = requests.get(url, timeout=(10, 30), allow_redirects=False, **kwargs)
    if response.status_code != 200:
        response.close()
        raise ValueError(f'Minecraft download returned HTTP {response.status_code}. Please retry later.')
    return response


def java_check(executable, required):
    java = shutil.which(executable)
    if not java:
        raise ValueError(f'Java was not found. Install Java {required} and enter its java.exe path under Advanced.')
    try:
        result = subprocess.run([java, '-version'], capture_output=True, text=True, timeout=10,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError('Could not check Java. Choose a working java.exe under Advanced.') from exc
    match = re.search(r'version\s+"(?:1\.)?(\d+)', result.stderr + result.stdout)
    if result.returncode or not match:
        raise ValueError('Could not read the Java version. Choose a working java.exe under Advanced.')
    installed = int(match.group(1))
    if installed < required:
        raise ValueError(f'This Minecraft version needs Java {required}; your selected Java is {installed}. Install Java {required} and select its java.exe under Advanced.')
    return {'path': java, 'installed': installed, 'required': required,
            'warning': f'Java {required} is recommended for this release. Java {installed} may behave differently.' if installed != required else None}


class CreateServer(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    version: str = Field(min_length=1, max_length=40)
    folder: str = Field(min_length=1)
    java: str = Field(default='java', min_length=1)
    memory_mb: int = Field(default=2048, ge=512, le=65536)


class Installer:
    def __init__(self):
        self.cached = None
        self.cached_at = 0

    def catalog(self):
        if self.cached is None or time.monotonic() - self.cached_at > 600:
            with official_get(MANIFEST) as response:
                self.cached = response.json()
            self.cached_at = time.monotonic()
        return self.cached

    def versions(self):
        data = self.catalog()
        return {'latest': data['latest']['release'], 'versions': [v['id'] for v in data['versions'] if v['type'] == 'release']}

    def metadata(self, version):
        entry = next((v for v in self.catalog()['versions'] if v['id'] == version and v['type'] == 'release'), None)
        if not entry:
            raise ValueError('Choose a released Minecraft version from the list.')
        with official_get(entry['url']) as response:
            raw = response.content
            if hashlib.sha1(raw).hexdigest() != entry['sha1']:
                raise ValueError('Minecraft version metadata failed verification. Please retry.')
            data = response.json()
        if 'server' not in data.get('downloads', {}):
            raise ValueError('Mojang does not provide a server download for this old release. Choose another version.')
        return data

    def requirements(self, request):
        checks = []
        metadata = None
        try:
            metadata = self.metadata(request.version)
            checks.append({'key': 'version', 'label': 'Minecraft version', 'ok': True, 'detail': f'Official vanilla server available for {request.version}.'})
        except (ValueError, requests.RequestException) as exc:
            checks.append({'key': 'version', 'label': 'Minecraft version', 'ok': False, 'detail': str(exc) if isinstance(exc, ValueError) else 'Could not reach Mojang. Check your internet connection.'})
        if metadata:
            try:
                java = java_check(request.java, metadata.get('javaVersion', {}).get('majorVersion', 8))
                checks.append({'key': 'java', 'label': 'Java', 'ok': True, 'detail': java['warning'] or f"Java {java['installed']} meets this release's requirement."})
            except ValueError as exc:
                checks.append({'key': 'java', 'label': 'Java', 'ok': False, 'detail': str(exc)})
        else:
            checks.append({'key': 'java', 'label': 'Java', 'ok': None, 'detail': 'Check the Minecraft version first.'})
        try:
            self.destination(request.folder)
            checks.append({'key': 'folder', 'label': 'New server folder', 'ok': True, 'detail': 'New folder name and existing parent location checked. Write access is confirmed during creation.'})
        except (ValueError, OSError) as exc:
            checks.append({'key': 'folder', 'label': 'New server folder', 'ok': False, 'detail': str(exc)})
        total = psutil.virtual_memory().total // 1024**2
        checks.append({'key': 'memory', 'label': 'Memory allowance', 'ok': request.memory_mb <= total,
                       'detail': f'{request.memory_mb} MB selected; {total} MB installed. Leave memory for Windows and your Minecraft client.'})
        return {'checks': checks, 'ready': all(item['ok'] is True for item in checks)}

    @staticmethod
    def destination(value):
        folder = Path(value).expanduser()
        if not folder.is_absolute():
            raise ValueError('Enter a full path for the new server folder.')
        folder = folder.resolve()
        if folder.exists():
            raise ValueError('That folder already exists. Choose a new folder name; existing files will not be overwritten.')
        if not folder.parent.is_dir():
            raise ValueError('The parent folder does not exist. Choose a location inside an existing folder.')
        return folder

    def create(self, request, manager):
        if manager.process is not None:
            raise ValueError('Stop your current server before creating another one.')
        folder = self.destination(request.folder)
        if request.memory_mb > psutil.virtual_memory().total // 1024**2:
            raise ValueError('Choose a memory allowance smaller than the RAM installed on this PC.')
        manager.set_install('Checking Minecraft version and Java', 0)
        metadata = self.metadata(request.version)
        required = metadata.get('javaVersion', {}).get('majorVersion', 8)
        java = java_check(request.java, required)
        download = metadata['downloads']['server']
        folder.mkdir()  # Exclusive reservation: never reuse an existing folder.
        owned = []
        try:
            partial = folder / 'server.jar.part'
            owned.append(partial)
            digest = hashlib.sha1()
            received = 0
            manager.set_install('Downloading vanilla server', 0)
            with official_get(download['url'], stream=True) as response, partial.open('xb') as output:
                for chunk in response.iter_content(256 * 1024):
                    received += len(chunk)
                    if received > download['size']:
                        raise ValueError('Server download was larger than expected. Please retry.')
                    output.write(chunk)
                    digest.update(chunk)
                    manager.set_install('Downloading vanilla server', round(received / download['size'] * 100))
            if received != download['size'] or digest.hexdigest() != download['sha1']:
                raise ValueError('Server download was incomplete or failed verification. Please retry.')
            jar = folder / 'server.jar'
            partial.rename(jar)
            owned.append(jar)
            eula = folder / 'eula.txt'
            with eula.open('x', encoding='utf-8') as output:
                output.write('# Review https://aka.ms/MinecraftEULA before accepting in the app.\neula=false\n')
            owned.append(eula)
            manager.save(Settings(name=request.name, folder=str(folder), java=java['path'],
                                  memory_mb=request.memory_mb, minecraft_version=request.version, java_major=required))
            manager.set_install('Server created. Review the EULA before starting.', 100, java['warning'])
        except Exception:
            # Only remove files created by this attempt; never recursively delete a user path.
            for path in reversed(owned):
                path.unlink(missing_ok=True)
            try:
                folder.rmdir()
            except OSError:
                pass
            raise
