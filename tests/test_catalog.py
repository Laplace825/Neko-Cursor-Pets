from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import pets

URL = 'https://github.com/MintLab/Pets/releases/download/v1.0.0/Bean.neko'


def png():
    def chunk(name, data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data))
    header = struct.pack('>IIBBBBB',2,1,8,6,0,0,0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT',zlib.compress(b'\0\0\0\0\0\xff\xff\xff\xff')) + chunk(b'IEND', b''))


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        mock = patch.object(pets,'ROOT',self.root)
        mock.start()
        self.addCleanup(mock.stop)
        self.pack = self.root/'Bean.neko'
        self.meta = dict(id='mintlab/bean', name='Bean', version='1.0.0',
                         formatVersion=1, minStudioVersion='0.5.0',
                         author='Mint Lab', species='cat', license='MIT', tags=['test'])
        self.make()
        self.item, self.preview = pets.describe(self.pack, URL)

    def make(self, extra=None):
        files = {'settings.json': pets.neko.encode(dict(facing='left',height=96,anchor=.86,drag='follow')),
                 'idle.png':png(), 'preview.png':png(), **(extra or {})}
        self.meta['files'] = {n:pets.neko.digest(data) for n,data in files.items()}
        with zipfile.ZipFile(self.pack, 'w') as archive:
            for k, data in files.items():
                archive.writestr(k,data)
            archive.writestr('manifest.json',pets.neko.encode(self.meta))

    def test_generated_files_roundtrip(self):
        pets.submit(self.pack, URL)
        rows = pets.catalog()
        self.assertEqual(list(rows), ['mintlab/bean'])
        self.assertEqual(pets.index(rows), (self.root/'index.json').read_bytes())
        self.assertEqual(pets.index(dict(reversed(list(rows.items())))), pets.index(rows))
        pets.verify(rows['mintlab/bean'],self.pack)

    def test_invalid_release_and_namespace(self):
        for bad in [URL.replace('https:', 'http:'), URL.replace('github.com', 'example.com'),
                    URL.replace('MintLab','other'), URL.replace('v1.0.0','latest'), URL+'?secret',
                    URL.replace('v1.0.0','v1.0.1'), URL.replace('Bean.neko','../Bean.neko')]:
            with self.subTest(url=bad), self.assertRaises(ValueError):
                pets.validate(dict(self.item,url=bad))

    def test_strict_formula(self):
        for field, bad in [('id','MintLab/../bean'),('bytes',True),('license','NOASSERTION'),
                           ('minStudioVersion','399.0.0'),('sha256','f'*61),('frames',0),
                           ('install','run'),('bytes',31*1024*1024)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                pets.validate(dict(self.item,**{field:bad}))

    def test_changed_pin_or_downgrade_needs_new_version(self):
        for change in [dict(sha256='a'*64),dict(version='0.9.9')]:
            with self.assertRaises(ValueError):
                pets.advance(self.item,dict(self.item,**change))

    def test_damaged_file_or_false_metadata(self):
        for change in [dict(sha256='0'*64), dict(frames=98), dict(name='New'), dict(previewSha256='c'*64)]:
            with self.assertRaises(ValueError):
                pets.verify(dict(self.item, **change),self.pack)

    def test_unsafe_pack_rejected(self):
        self.make({'../../other.txt':b'data'})
        with self.assertRaises(ValueError):
            pets.describe(self.pack,URL)

    def test_catalog_changes(self):
        pets.submit(self.pack, URL)
        formula, cover = pets.paths('mintlab/bean')
        cover.write_bytes(b'not a PNG')
        with self.assertRaises(ValueError):
            pets.catalog()
        cover.write_bytes(self.preview)
        formula.rename(formula.with_name('wrong.json'))
        with self.assertRaises(ValueError):
            pets.catalog()

    def test_fetch_rejects_before_writing_and_keeps_existing(self):
        out = self.root/'download.neko'
        def download(row, path):
            path.write_bytes(self.pack.read_bytes())
        with patch.object(pets, 'download', download):
            with self.assertRaises(ValueError):
                pets.fetch(dict(self.item,name='Mismatch'),out)
            self.assertFalse(out.exists())
            pets.fetch(self.item,out)
            with self.assertRaises(ValueError):
                pets.fetch(self.item,out)
            self.assertEqual(out.read_bytes(),self.pack.read_bytes())

    def test_only_changed_formula_is_downloaded(self):
        old = pets.index({self.item['id']:self.item})
        with patch.object(pets.subprocess,'check_output',return_value=old), patch.object(pets,'fetch') as fetch:
            pets.audit({self.item['id']:self.item},'a'*40)
            fetch.assert_not_called()
            updated = dict(self.item,version='1.0.1',url=URL.replace('1.0.0','1.0.1'))
            pets.audit({updated['id']:updated},'a'*40)
            fetch.assert_called_once_with(updated)

    def test_symlinks(self):
        (self.root/'Formula').symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(ValueError):
            pets.catalog()
