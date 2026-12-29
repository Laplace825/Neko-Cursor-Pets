#!/usr/bin/env python3
"""Small, data-only catalog for Studio .neko releases. Python 3.9+."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'vendor/studio/scripts'))
import neko

CATALOG = 'laplace825/neko-cursor-pets'
OWNER = r'[a-z0-9](?:[a-z0-9-]{0,37}[a-z0-9])?'
ID = OWNER + '/' + neko.SLUG
HASH = r'[0-9a-f]{64}'
COVER_LIMIT = 256 * 1024
RELEASE = re.compile(
    r'https://github\.com/(?P<repo>[A-Za-z0-9-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99})'
    r'/releases/download/(?P<tag>[a-zA-Z0-9][a-zA-Z0-9_.-]{0,119})/'
    r'(?P<file>[A-Za-z0-9][A-Za-z0-9_.-]{0,159}\.neko)')
EXTRA = {'url', 'sha256', 'bytes', 'frames', 'previewSha256'}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def source(item):
    match = RELEASE.fullmatch(item['url'])
    owner, slug = item['id'].split('/')
    check(match and match['repo'].split('/')[0].lower() == owner,
          'Use a GitHub release owned by the ID namespace')
    check(match['tag'] in (f"v{item['version']}", f"{slug}-v{item['version']}"),
          'Expected a release tag vX.Y.Z or slug-vX.Y.Z')
    return match


def validate(item):
    check(isinstance(item, dict) and set(item) == neko.META | EXTRA, 'Unexpected formula fields')
    check(all(isinstance(item[k], str) for k in set(item) - {'tags','formatVersion','frames','bytes'}),
          'Expected text fields')
    check(re.fullmatch(ID, item['id']) and '--' not in item['id'].split('/')[0], 'Invalid owner/slug')
    check(type(item['formatVersion']) is int and item['formatVersion'] == neko.RULES['formatVersion'],
          'Unsupported pack format')
    neko.version(item['version'])
    check(neko.version(item['minStudioVersion']) <= neko.version(neko.VERSION), 'Update Studio validator')
    check(all(neko.text(item[k]) for k in ('name', 'author', 'license', 'species')), 'Invalid metadata')
    check(item['license'].upper() not in ('NOASSERTION', 'NONE', 'UNKNOWN'), 'Declare redistribution rights')
    check(isinstance(item['tags'], list) and len(item['tags']) <= 16
          and all(neko.text(t,32) for t in item['tags']), 'Invalid tags')
    check(type(item['bytes']) is int and 22 <= item['bytes'] <= neko.RULES['maxArchive'], 'Invalid size')
    check(type(item['frames']) is int and 1 <= item['frames'] < neko.RULES['maxEntries'], 'Invalid frames')
    check(all(re.fullmatch(HASH, item[k]) for k in ('sha256','previewSha256')), 'Invalid SHA-256')
    source(item)


def paths(key):
    return ROOT / 'Formula' / (key + '.json'), ROOT / 'Previews' / (key + '.png')


def cover(data):
    check(0 < len(data) <= COVER_LIMIT, 'Provide a preview.png up to 256 KiB')
    w, h = neko.png(data, 'preview.png', 1024**2, preview=True)
    check(max(w, h) <= 1024, 'Cover must be at most 1024 × 1024')


def describe(pack, url, expected=None):
    meta, files, sha = neko.read_package(pack, expected)
    meta.pop('files')
    preview = files.get('preview.png', b'')
    cover(preview)
    frames = sum(p.endswith('.png') and p != 'preview.png' for p in files)
    item = dict(meta, url=url, bytes=pack.stat().st_size, sha256=sha, frames=frames,
                previewSha256=neko.digest(preview))
    validate(item)
    return item, preview


def verify(item, pack):
    actual, _ = describe(pack, item['url'], item['sha256'])
    check(item == actual, 'Formula does not match the pack, metadata or cover')


def files_in(folder):
    root = ROOT / folder
    check(not root.is_symlink(), 'Unexpected directory link')
    for p in sorted(root.rglob('*')):
        check(not p.is_symlink(), f'Link in {folder}')
        if not p.is_dir():
            check(p.is_file(), f'Unexpected file in {folder}')
            yield p


def catalog():
    rows = {}
    previews = set()
    for path in files_in('Formula'):
        check(path.stat().st_size <= 8192, 'Formula exceeds 8 KiB')
        data = path.read_bytes()
        row = json.loads(data)
        validate(row)
        key = row['id']
        formula, image = paths(key)
        check(path.relative_to(ROOT).as_posix() == 'Formula/' + key + '.json'
              and key not in rows and data == neko.encode(row), 'Use the canonical formula path and JSON')
        check(image.is_file() and not image.is_symlink() and not image.parent.is_symlink()
              and image.stat().st_size <= COVER_LIMIT, 'Missing or oversized cover')
        png = image.read_bytes()
        cover(png)
        check(neko.digest(png) == row['previewSha256'], f'Wrong cover for {key}')
        previews.add(image)
        rows[key] = row
    check(previews == set(files_in('Previews')), 'Unexpected preview file')
    return rows


def index(rows):
    return neko.encode({'schemaVersion': 1, 'pets': [
        dict(rows[key], preview='Previews/' + key + '.png') for key in sorted(rows)
    ]})


def advance(old, item):
    if old and item != old:
        check(neko.version(item['version']) > neko.version(old['version']),
              f"{item['id']} needs a higher version and a new release")


def submit(pack, url):
    item, png = describe(pack, url)
    rows = catalog()
    key = item['id']
    advance(rows.get(key), item)
    formula, image = paths(key)
    for path in (formula, image, ROOT/'index.json'):
        check(not path.parent.is_symlink() and not path.is_symlink(), 'Refusing to write through a link')
        path.parent.mkdir(exist_ok=True, parents=True)
    rows[key] = item
    formula.write_bytes(neko.encode(item))
    image.write_bytes(png)
    (ROOT/'index.json').write_bytes(index(rows))
    print(f"Ready · {key} {item['version']} · {item['sha256']}")


class AssetRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        check(u.scheme == 'https' and u.netloc in
              ('release-assets.githubusercontent.com', 'objects.githubusercontent.com', 'github.com'),
              'Expected a GitHub release redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def github_asset(match, target, size):
    # Only the catalog's own private releases use the signed-in GitHub CLI.
    repo = match['repo']
    check(repo.lower() == CATALOG and shutil.which('gh'), 'Sign in with gh for the private sample')
    args = ['gh', 'api', '--hostname', 'github.com', f'repos/{repo}/releases/']
    def api(resource, *flags):
        return subprocess.check_output([*args[:-1], args[-1]+resource, *flags], timeout=60)
    release = json.loads(api('tags/'+match['tag']))
    asset = next((a for a in release['assets'] if a['name'] == match['file']), None)
    check(asset and asset['size'] == size and type(asset['id']) is int, 'Missing asset or size mismatch')
    data = api('assets/'+str(asset['id']), '-H', 'Accept: application/octet-stream')
    check(len(data) == size, 'Download size mismatch')
    target.write_bytes(data)


def download(item, target):
    match = source(item)
    if match['repo'].lower() == CATALOG and (os.getenv('GH_TOKEN') or os.getenv('GITHUB_ACTIONS')):
        return github_asset(match, target, item['bytes'])
    try:
        with build_opener(AssetRedirect()).open(item['url'], timeout=30) as response:
            data = response.read(item['bytes']+1)
    except HTTPError as exc:
        if exc.code == 404 and match['repo'].lower() == CATALOG:
            return github_asset(match, target, item['bytes'])
        raise
    check(len(data) == item['bytes'], 'Download size mismatch')
    target.write_bytes(data)


def fetch(item, destination=None):
    # Untrusted bytes never reach the requested path before the complete verification.
    if destination:
        check(destination.suffix == '.neko' and not destination.exists() and not destination.is_symlink(),
              'Choose a new .neko file')
        destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent if destination else None) as tmp:
        path = Path(tmp)/'download.neko'
        download(item, path)
        verify(item, path)
        if destination:
            os.link(path, destination)
    print(f"Verified · {item['id']} {item['version']} · {item['sha256']}")
    if destination:
        print(destination)


def audit(rows, base):
    previous = {}
    if base and base != '0'*40:
        check(re.fullmatch('[0-9a-f]{40}', base), 'Invalid base revision')
        raw = subprocess.check_output(['git', 'show', base+':index.json'], cwd=ROOT)
        previous = {r['id']:r for r in json.loads(raw)['pets']}
    changed = []
    for key, row in rows.items():
        old = previous.get(key)
        if old:
            old.pop('preview')
            advance(old, row)
        if row != old:
            changed.append(row)
    if base:
        check(len(changed) <= 5, 'At most five changed packs per automated check')
    for item in changed:
        fetch(item)
    print(f'{len(changed)} release assets verified')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    commands.add_parser('list')
    commands.add_parser('index')
    new = commands.add_parser('submit')
    new.add_argument('pack', type=Path)
    new.add_argument('url')
    test = commands.add_parser('check')
    group = test.add_mutually_exclusive_group()
    group.add_argument('--base', help='Check changed releases since this Git commit')
    group.add_argument('--all', action='store_true', help='Check all release assets')
    for command in ('info','fetch','verify'):
        p = commands.add_parser(command)
        p.add_argument('id')
        if command == 'fetch':
            p.add_argument('-o','--output',type=Path)
        if command == 'verify':
            p.add_argument('pack', type=Path)
    args = parser.parse_args()
    if args.cmd == 'submit':
        return submit(args.pack, args.url)
    rows = catalog()
    if args.cmd == 'index':
        check(not (ROOT/'index.json').is_symlink(), 'Invalid index path')
        (ROOT/'index.json').write_bytes(index(rows))
    elif args.cmd == 'list':
        for item in rows.values():
            print(item['id'], item['version'], item['name'], '·', ', '.join(item['tags']))
    elif args.cmd == 'check':
        path = ROOT/'index.json'
        check(not path.is_symlink() and path.read_bytes() == index(rows), 'Run scripts/pets.py index')
        print(f'{len(rows)} formulas checked')
        if args.all or args.base:
            audit(rows, args.base)
    else:
        check(args.id in rows, 'Unknown pet ID')
        item = rows[args.id]
        if args.cmd == 'info':
            print(neko.encode(item).decode(),end='')
        elif args.cmd == 'fetch':
            fetch(item, args.output or Path(source(item)['file']))
        else:
            verify(item,args.pack)
            print(f'Verified · {args.id}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError, URLError, zlib.error) as exc:
        sys.exit(f'Pets · {exc}')
