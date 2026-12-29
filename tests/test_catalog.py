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

    def test_release_download_and_check(self):
        # Stub only the HTTPS response. The full fetch, pin check and parser still run.
        output = self.root/'public.neko'
        with patch.object(pets, 'build_opener') as opener:
            with self.pack.open('rb') as response:
                opener.return_value.open.return_value = response
                pets.fetch(self.item, output)
                opener.return_value.open.assert_called_once_with(URL,timeout=30)
            self.assertEqual(output.read_bytes(),self.pack.read_bytes())
        with patch.object(pets, 'build_opener') as opener:
            with self.pack.open('rb') as response:
                opener.return_value.open.return_value = response
                with self.assertRaises(ValueError):
                    pets.fetch(dict(self.item, bytes=200), self.root/'short.neko')
            self.assertFalse((self.root/'short.neko').exists())

    def test_private_release_cli_stays_on_catalog_repo(self):
        url = 'https://github.com/Laplace825/Neko-Cursor-Pets/releases/download/pip-v1.0.0/Pip.neko'
        match = pets.source(dict(self.item, id='laplace825/pip',url=url))
        pack = self.root/'cli.neko'
        with patch.object(pets.shutil, 'which',return_value='gh'), patch.object(pets.subprocess, 'check_output') as call:
            data = self.pack.read_bytes()
            result = {'assets':[{'name':'Pip.neko', 'id':22,'size':len(data)}]}
            call.side_effect=[pets.neko.encode(result), data]
            pets.github_asset(match, pack, len(data))
            self.assertEqual(pack.read_bytes(),data)
            self.assertIn('repos/Laplace825/Neko-Cursor-Pets/releases/assets/22',call.call_args.args[0])
            with self.assertRaises(ValueError):
                pets.github_asset(pets.source(self.item),pack,len(data))
            self.assertEqual(call.call_count,2)

    def local_example(self):
        # Tiny Studio source fixture. This test runs offline on Linux and needs no Studio executable.
        row = dict(self.item,id='laplace825/bean',studio={
            'version':'0.5.3','sample':'orange','options':{'drag':'follow','personality':'classic'}})
        del row['url']
        pets.validate(row)
        with self.assertRaises(ValueError):
            pets.validate(dict(row,studio=dict(row['studio'],sample='../other')))
        with self.assertRaises(ValueError):
            pets.validate(dict(row,id='other/bean'))
        image = pets.paths(row['id'])[1]
        image.parent.mkdir(parents=True)
        image.write_bytes(self.preview)
        studio = self.root/'studio'
        source = studio/'assets/samples/orange'
        source.mkdir(parents=True)
        (studio/'assets/template').mkdir()
        (studio/'assets/template/THIRD_PARTY_NOTICES.md').write_text('Credit')
        (studio/'LICENSE').write_text('MIT')
        (studio/'VERSION').write_text('0.5.3')
        (source/'idle.png').write_bytes(png())
        (source/'settings.json').write_text('{"height":96,"anchor":0.86,"facing":"left","drag":"follow"}')
        first = self.root/'first.neko'
        pets.build_sample(row,first,studio)
        row,_ = pets.describe(first,row['studio'])
        return studio, row, first

    def test_local_example_uses_data_only(self):
        studio, row, first = self.local_example()
        output = self.root/'second.neko'
        pets.fetch(row,output,studio)
        self.assertEqual(output.read_bytes(),first.read_bytes())
        hosted = dict(row,url='https://github.com/Laplace825/Pets/releases/download/v1.0.0/Bean.neko')
        del hosted['studio']
        pets.advance(row,hosted)
        with self.assertRaises(ValueError):
            pets.advance(row,dict(hosted,sha256='f'*64))

    def test_newer_studio_reproduces_the_original_pack(self):
        studio, row, first = self.local_example()
        (studio/'VERSION').write_text('0.6.0')
        output = self.root/'rebuilt.neko'
        pets.fetch(row,output,studio)
        self.assertEqual(first.read_bytes(),output.read_bytes())
        self.assertEqual(row['studio']['version'],'0.5.3')

    def test_unusable_studio_never_writes_output(self):
        studio, row, _ = self.local_example()
        version = studio/'VERSION'
        output = self.root/'unverified.neko'
        for value in [None, '0.4.99', 'latest']:
            if value is None:
                version.unlink()
            else:
                version.write_text(value)
            with self.subTest(version=value), self.assertRaises(ValueError):
                pets.fetch(row,output,studio)
            self.assertFalse(output.exists())

    def test_changed_sample_fails_the_original_pin(self):
        studio, row, _ = self.local_example()
        (studio/'VERSION').write_text('0.6.0')
        (studio/'LICENSE').write_text('Different credits')
        output = self.root/'unverified.neko'
        with self.assertRaisesRegex(ValueError, r'archive SHA-256.*Studio 0\.5\.3'):
            pets.fetch(row,output,studio)
        self.assertFalse(output.exists())
