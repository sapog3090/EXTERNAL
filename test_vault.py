import tempfile,unittest,zipfile
from pathlib import Path
import vault
class Backup(unittest.TestCase):
 def test_dedup(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);src=root/'saves';src.mkdir();dst=root/'backup';f=src/'0'
   f.write_bytes(b'old')
   a=vault.snapshot(src,dst);self.assertEqual(a,vault.snapshot(src,dst))
   f.write_bytes(b'new')
   b=vault.snapshot(src,dst);self.assertNotEqual(a,b)
   with zipfile.ZipFile(a) as z:self.assertEqual(z.read('saves/0'),b'old')
   self.assertEqual(f.read_bytes(),b'new')
   (src/'link').symlink_to(f)
   with self.assertRaises(ValueError):vault.snapshot(src,dst)
