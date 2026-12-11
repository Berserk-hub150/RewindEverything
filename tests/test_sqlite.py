import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from rewind_everything.sqlite_adapter import SQLiteArchive


class SQLiteTests(unittest.TestCase):
    def test_backup_restore_and_safety(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            db = root / "example.db"
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("CREATE TABLE items (name TEXT)")
                conn.execute("INSERT INTO items VALUES ('before')")
                conn.commit()
            archive = SQLiteArchive(db, root / "store")
            original = archive.checkpoint()
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("UPDATE items SET name='after'")
                conn.commit()
            archive.restore(original["id"])
            def value():
                with closing(sqlite3.connect(db)) as conn:
                    return conn.execute("SELECT name FROM items").fetchone()[0]
            self.assertEqual(value(), "after")
            result = archive.restore(original["id"], apply=True)
            self.assertEqual(value(), "before")
            archive.restore(result["safety_checkpoint"], apply=True)
            self.assertEqual(value(), "after")
