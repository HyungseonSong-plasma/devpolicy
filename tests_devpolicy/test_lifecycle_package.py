import subprocess, tempfile, unittest
from pathlib import Path
from devpolicy.lifecycle import attach, detach, update, status, LOCK, WORKFLOW
from devpolicy.profiles.trends.adapter import prepare

class AttachmentTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        subprocess.run(['git','init',str(self.root)],check=True,capture_output=True)
        (self.root/'product.py').write_text('x=1')
        (self.root/'evidence.json').write_text('preserve')
    def init(self,pin='a'*40):
        return attach(self.root,'trends',pin,193)
    def test_roundtrip(self):
        lock=self.init()
        self.assertEqual(lock,self.init())
        self.assertTrue(status(self.root)['matches'])
        self.assertTrue(detach(self.root))
        self.assertFalse(detach(self.root))
        self.assertEqual((self.root/'product.py').read_text(),'x=1')
        self.assertEqual((self.root/'evidence.json').read_text(),'preserve')
        self.assertEqual(self.init(),lock)
    def test_conflict(self):
        p=self.root/WORKFLOW;p.parent.mkdir(parents=True);p.write_text('custom')
        with self.assertRaises(ValueError): self.init()
        self.assertEqual(p.read_text(),'custom')
        self.assertFalse((self.root/LOCK).exists())
    def test_modified_workflow(self):
        self.init()
        p=self.root/WORKFLOW;p.write_text('custom')
        with self.assertRaises(ValueError): detach(self.root)
        self.assertTrue((self.root/LOCK).exists())
    def test_modified_lock(self):
        self.init()
        p=self.root/LOCK;p.write_text('{}')
        with self.assertRaises(ValueError): detach(self.root)
        self.assertTrue((self.root/WORKFLOW).exists())
    def test_update_rollback(self):
        a=self.init()
        b=update(self.root,'b'*40)
        self.assertNotEqual(a['commit'],b['commit'])
        self.assertEqual(update(self.root,'a'*40),a)
    def test_symlink(self):
        dest=self.root/'product.py'
        (self.root/LOCK).symlink_to(dest)
        with self.assertRaises(ValueError): self.init()
        self.assertEqual(dest.read_text(),'x=1')
    def test_package_data(self):
        self.assertEqual(len(prepare('R','test')['policy']['criteria']),22)
