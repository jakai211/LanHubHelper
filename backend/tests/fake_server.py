"""Controlled child process for lifecycle tests; does not emulate gameplay."""
import sys
import time
from pathlib import Path

if Path('fail-start').exists():
    print('You need to agree to the EULA in order to run the server.', flush=True)
    sys.exit(0)
print('[Server thread/INFO]: Done (0.123s)! For help, type "help"', flush=True)
for line in sys.stdin:
    if line.strip() == 'stop':
        print('Saving world', flush=True)
        time.sleep(0.15)
        Path('saved.txt').write_text('saved', encoding='utf-8')
        print('Saved world', flush=True)
        break
