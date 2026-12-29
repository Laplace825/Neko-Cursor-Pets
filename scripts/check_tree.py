"""Keep package payloads, symlinks and large binaries out of the catalog."""
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z'], cwd=root)
for entry in entries.split(b'\0'):
    if not entry:
        continue
    info, name = entry.split(b'\t', 1)
    path = root / name.decode()
    if (info.split()[0] not in (b'100644', b'100755') or path.is_symlink()
            or path.suffix.lower() in {'.neko', '.dmg', '.zip', '.mov', '.mp4'}
            or (path.name != 'index.json' and path.stat().st_size > 256*1024)):
        raise SystemExit('Unexpected payload in Git · ' + repr(name))
