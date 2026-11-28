"""File-update regression tests; never stop or change the real desktop listener."""
import ctypes
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
import Customize


class AbsentListener:
    def OpenMutexW(self, *args):
        ctypes.set_last_error(2)
        return None


class ImageUpdateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.light = self.root / 'source-light.png'
        self.dark = self.root / 'source-dark.webp'
        Image.new('RGB', (32, 20), 'white').save(self.light)
        Image.new('RGB', (20, 32), 'black').save(self.dark, lossless=True)
        self.patches = [patch.object(Customize, 'ROOT', self.root),
                        patch.object(Customize, 'kernel', AbsentListener())]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)

    def test_first_use_and_invalid_image(self):
        result = Customize.apply_images(self.light, self.dark)
        self.assertEqual(result['light']['size'], (32, 20))
        before = (self.root / 'light.bmp').read_bytes()
        with self.assertRaises(FileNotFoundError):
            Customize.apply_images(self.root / 'missing.png', self.dark)
        self.assertEqual((self.root / 'light.bmp').read_bytes(), before)
        self.assertEqual(hashlib.sha256(before).hexdigest(), result['light']['sha256'])
        self.assertEqual(json.loads((self.root / 'images.json').read_text())['dark']['size'], [20, 32])

    def test_partial_write_rolls_back(self):
        Customize.apply_images(self.light, self.dark)
        names = ('light.bmp', 'dark.bmp', 'images.json')
        original = {name: (self.root / name).read_bytes() for name in names}
        Image.new('RGB', (10, 10), 'red').save(self.light)
        replace = Customize.os.replace
        def fail_dark(source, target):
            if Path(source).name == 'dark.bmp' and Path(source).parent != self.root:
                raise OSError('simulated write failure')
            return replace(source, target)
        with patch.object(Customize.os, 'replace', side_effect=fail_dark):
            with self.assertRaisesRegex(OSError, 'simulated'):
                Customize.apply_images(self.light, self.dark)
        self.assertEqual({name: (self.root / name).read_bytes() for name in names}, original)


if __name__ == '__main__':
    unittest.main()
