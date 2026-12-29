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
EXTRA = {'sha256', 'bytes', 'frames', 'previewSha256'}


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
    check(isinstance(item, dict), 'Expected a JSON object')
    origin = 'studio' if 'studio' in item else 'url'
    check(set(item) == neko.META | EXTRA | {origin}, 'Unexpected formula fields')
    check(all(isinstance(item[k], str) for k in set(item) - {'tags','formatVersion','frames','bytes','studio'}),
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
    if 'studio' in item:
        # The official example uses existing sample art and data-only overrides.
        spec = item['studio']
        check(item['id'].split('/')[0] == CATALOG.split('/')[0] and isinstance(spec, dict)
              and set(spec) == {'sample','version','options'}
              and spec['sample'] in ('orange','black','calico','maine','ragdoll')
              and isinstance(spec['options'], dict)
              and set(spec['options']) <= {'personality','drag','prop','furColor','ballColor'},
              'Invalid Studio example')
        check(neko.version(spec['version']) >= neko.version(item['minStudioVersion']), 'Incompatible Studio')
        options = dict(facing='left', anchor=.82, height=128, drag='yarn')
        options.update(spec['options'])
        neko.check_options(options, neko.MOTIONS)
    else:
        source(item)


def paths(key):
    return ROOT / 'Formula' / (key + '.json'), ROOT / 'Previews' / (key + '.png')


def cover(data):
    check(0 < len(data) <= COVER_LIMIT, 'Provide a preview.png up to 256 KiB')
    w, h = neko.png(data, 'preview.png', 1024**2, preview=True)
    check(max(w, h) <= 1024, 'Cover must be at most 1024 × 1024')


def describe(pack, origin, expected=None):
    meta, files, sha = neko.read_package(pack, expected)
    meta.pop('files')
    preview = files.get('preview.png', b'')
    cover(preview)
    frames = sum(p.endswith('.png') and p != 'preview.png' for p in files)
    item = dict(meta, bytes=pack.stat().st_size, sha256=sha, frames=frames,
                previewSha256=neko.digest(preview))
    if isinstance(origin, dict):
        item['studio'] = origin
    else:
        item['url'] = origin
    validate(item)
    return item, preview


def verify(item, pack):
    actual, _ = describe(pack, item.get('studio',item.get('url')), item['sha256'])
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
        _, image = paths(key)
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
        # A first hosted release can use the same pin as its reproducible local example.
        if ('studio' in old and 'url' in item and
                {k:v for k,v in old.items() if k != 'studio'} == {k:v for k,v in item.items() if k != 'url'}):
            return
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
    def api(resource, *flags):
        endpoint = f'repos/{repo}/releases/{resource}'
        return subprocess.check_output(['gh','api','--hostname','github.com',endpoint,*flags],timeout=60)
    release = json.loads(api('tags/'+match['tag']))
    asset = next((a for a in release['assets'] if a['name'] == match['file']), None)
    check(asset and asset['size'] == size and type(asset['id']) is int, 'Missing asset or size mismatch')
    data = api('assets/'+str(asset['id']), '-H', 'Accept: application/octet-stream')
    check(len(data) == size, 'Download size mismatch')
    target.write_bytes(data)


def download(item, target):
    match = source(item)
    if match['repo'].lower() == CATALOG and os.getenv('GH_TOKEN'):
        return github_asset(match, target, item['bytes'])
    try:
        with build_opener(AssetRedirect()).open(item['url'], timeout=30) as response:
            data = response.read(item['bytes']+1)
    except HTTPError as exc:
        if exc.code == 404 and match['repo'].lower() == CATALOG and not os.getenv('GITHUB_ACTIONS'):
            return github_asset(match, target, item['bytes'])
        raise
    check(len(data) == item['bytes'], 'Download size mismatch')
    target.write_bytes(data)


def build_sample(item, target, studio):
    root = studio.expanduser()
    spec = item['studio']
    # The recipe records the original authoring version. A different checkout
    # may reproduce the exact same bytes. fetch() verifies the pin before saving.
    version_file = root/'VERSION'
    check(version_file.is_file(), 'Supply a Studio checkout with --studio PATH')
    check(neko.version(version_file.read_text().strip()) >= neko.version(item['minStudioVersion']),
          'Requires Studio ' + item['minStudioVersion'] + ' or later')
    folder = target.parent / 'art'
    shutil.copytree(root/'assets/samples'/spec['sample'], folder, symlinks=True,
                    ignore=shutil.ignore_patterns('.*'))
    check(not any(p.is_symlink() for p in folder.rglob('*')), 'Linked sample artwork')
    shutil.copyfile(root/'LICENSE', folder/'LICENSE')
    shutil.copyfile(root/'assets/template/THIRD_PARTY_NOTICES.md', folder/'CREDITS.md')
    shutil.copyfile(paths(item['id'])[1], folder/'preview.png')
    settings = folder/'settings.json'
    opts = json.loads(settings.read_bytes())
    # Match the order of settings emitted by Studio, independent of JSON key order.
    for key in ('drag', 'personality', 'prop', 'furColor', 'ballColor'):
        if key in spec['options']:
            opts[key] = spec['options'][key]
    settings.write_bytes((json.dumps(opts, indent=2)+'\n').encode())
    args = argparse.Namespace(**{k:item[k] for k in neko.META}, output=target)
    neko.pack(folder, item['name'], args)


def fetch(item, destination=None, studio=None):
    # Untrusted bytes never reach the requested path before the complete verification.
    if destination:
        check(destination.suffix == '.neko' and not destination.exists() and not destination.is_symlink(),
              'Choose a new .neko file')
        destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent if destination else None) as tmp:
        path = Path(tmp)/'download.neko'
        if 'studio' in item:
            try:
                build_sample(item, path, studio or ROOT.parent/'neko-cursor-studio')
                verify(item, path)
            except (OSError, ValueError) as exc:
                raise ValueError(f"{exc}. To reproduce this recipe, try Studio "
                                 f"{item['studio']['version']} with --studio PATH") from exc
        else:
            download(item, path)
            verify(item, path)
        if destination:
            os.link(path, destination)
    print(f"Verified · {item['id']} {item['version']} · {item['sha256']}")
    if destination:
        print(destination)


def audit(rows, base, studio=None):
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
    verified = 0
    for item in changed:
        if 'studio' in item:
            if not studio:
                print(item['id'], '· local recipe only. Use --studio PATH to rebuild and verify.')
                continue
            fetch(item, studio=studio)
        else:
            fetch(item)
        verified += 1
    print(f'{verified} pack files verified')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='cmd', required=True)
    commands.add_parser('list')
    commands.add_parser('index')
    new = commands.add_parser('submit')
    new.add_argument('pack', type=Path)
    new.add_argument('url')
    test = commands.add_parser('check')
    test.add_argument('--studio', type=Path, help='Rebuild official examples from a Studio directory')
    group = test.add_mutually_exclusive_group()
    group.add_argument('--base', help='Check changed releases since this Git commit')
    group.add_argument('--all', action='store_true', help='Check all release assets')
    for command in ('info','fetch','verify'):
        p = commands.add_parser(command)
        p.add_argument('id')
        if command == 'fetch':
            p.add_argument('-o','--output',type=Path)
            p.add_argument('--studio',type=Path)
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
            audit(rows, args.base, args.studio)
    else:
        check(args.id in rows, 'Unknown pet ID')
        item = rows[args.id]
        if args.cmd == 'info':
            print(neko.encode(item).decode(),end='')
        elif args.cmd == 'fetch':
            filename = (item['id'].split('/')[1]+'-'+item['version']+'.neko'
                        if 'studio' in item else source(item)['file'])
            fetch(item, args.output or Path(filename), args.studio)
        else:
            verify(item,args.pack)
            print(f'Verified · {args.id}')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError, URLError, zlib.error) as exc:
        sys.exit(f'Pets · {exc}')
