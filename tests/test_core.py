import tempfile
import unittest
from pathlib import Path
from rewind_everything.core import Workspace


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        base = Path(self.temp.name)
        self.root = base / "workspace"
        self.root.mkdir()
        self.store = base / "store"
        self.w = Workspace(self.root, self.store)

    def test_preview_restore_and_undo(self):
        a = self.root / "a.txt"
        a.write_text("before")
        old = self.w.checkpoint("first")
        a.write_text("after")
        extra = self.root / "extra"
        extra.write_text("new")
        plan = self.w.restore(old["id"], prune=True)
        self.assertEqual(plan["overwrite"], ["a.txt"])
        self.assertEqual(plan["delete"], ["extra"])
        self.assertEqual(a.read_text(), "after")
        result = self.w.restore(old["id"], prune=True, apply=True)
        self.assertEqual(a.read_text(), "before")
        self.assertFalse(extra.exists())
        self.w.restore(result["safety_checkpoint"], prune=True, apply=True)
        self.assertEqual(a.read_text(), "after")
        self.assertEqual(extra.read_text(), "new")

    def test_deleted_binary_file(self):
        file = self.root / "image.bin"
        file.write_bytes(bytes(range(256)))
        old = self.w.checkpoint()
        file.unlink()
        self.w.restore(old["id"], apply=True)
        self.assertEqual(file.read_bytes(), bytes(range(256)))

    def test_keep_extras_by_default(self):
        old = self.w.checkpoint()
        file = self.root / "new"
        file.write_text("preserve")
        result = self.w.restore(old["id"], apply=True)
        self.assertEqual(result["keep_extra"], ["new"])
        self.assertTrue(file.exists())

    def test_deduplication(self):
        (self.root / "a").write_bytes(b"same")
        (self.root / "b").write_bytes(b"same")
        self.w.checkpoint()
        self.w.checkpoint()
        self.assertEqual(len(list(self.w.blobs.iterdir())), 1)
        self.assertEqual(len(self.w.timeline()), 2)

    def test_corruption_blocks_restore(self):
        file = self.root / "a"
        file.write_text("original")
        old = self.w.checkpoint()
        file.write_text("updated")
        (self.w.blobs / old["files"]["a"]).write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            self.w.restore(old["id"], apply=True)
        self.assertEqual(file.read_text(), "updated")

    def test_store_overlap_rejected(self):
        with self.assertRaises(ValueError):
            Workspace(self.root, self.root / "snapshots")

    def test_git_metadata_excluded(self):
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("private")
        self.assertEqual(self.w.checkpoint()["files"], {})

    def test_symlink_rejected(self):
        link = self.root / "linked"
        try:
            link.symlink_to(self.store, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks not available")
        with self.assertRaises(ValueError):
            self.w.checkpoint()

    def test_parent_conflict_blocks_restore(self):
        folder = self.root / "folder"
        folder.mkdir()
        (folder / "a").write_text("before")
        old = self.w.checkpoint()
        (folder / "a").unlink()
        folder.rmdir()
        folder.write_text("conflict")
        with self.assertRaises(ValueError):
            self.w.restore(old["id"], prune=True, apply=True)
        self.assertEqual(folder.read_text(), "conflict")


if __name__ == "__main__":
    unittest.main()
