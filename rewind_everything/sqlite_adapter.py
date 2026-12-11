"""Native SQLite backups. Stop applications using the database before restoring."""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import tempfile
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from .core import IDENTIFIER, digest, atomic_write


class SQLiteArchive:
    def __init__(self, database, store=None):
        self.database = Path(database).resolve(strict=True)
        if not self.database.is_file():
            raise ValueError("Database must be an existing file")
        key = digest(os.fsencode(str(self.database)))[:24]
        base = Path(store) if store else Path.home() / ".rewind-everything" / "sqlite"
        self.store = (base / key).resolve()
        self.store.mkdir(parents=True, mode=0o700, exist_ok=True)

    @staticmethod
    def _readonly(path):
        return sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)

    @staticmethod
    def _check(connection):
        if connection.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")

    def checkpoint(self, label=""):
        identifier = uuid.uuid4().hex
        target = self.store / (identifier + ".sqlite")
        fd, name = tempfile.mkstemp(dir=self.store)
        os.close(fd)
        temp = Path(name)
        try:
            with closing(self._readonly(self.database)) as source, closing(sqlite3.connect(temp)) as dest:
                source.backup(dest)
                self._check(dest)
            os.replace(temp, target)
            entry = {"id": identifier, "label": label,
                     "time": datetime.now(timezone.utc).isoformat(),
                     "database": str(self.database)}
            atomic_write(self.store / (identifier + ".json"), json.dumps(entry).encode())
            return entry
        finally:
            temp.unlink(missing_ok=True)

    def timeline(self):
        entries = [json.loads(p.read_text(encoding="utf-8"))
                   for p in self.store.glob("*.json")]
        return sorted(entries, key=lambda x: (x["time"], x["id"]))

    def preview(self, identifier, prune=False):
        if identifier == "latest":
            entries = self.timeline()
            if not entries:
                raise ValueError("No SQLite checkpoints")
            identifier = entries[-1]["id"]
        if not IDENTIFIER.fullmatch(identifier):
            raise ValueError("Invalid SQLite checkpoint")
        metadata = self.store / (identifier + ".json")
        entry = json.loads(metadata.read_text(encoding="utf-8"))
        if entry["id"] != identifier or entry["database"] != str(self.database):
            raise ValueError("Checkpoint belongs to another database")
        source = self.store / (identifier + ".sqlite")
        if source.is_symlink() or not source.is_file():
            raise ValueError("Invalid SQLite snapshot")
        with closing(self._readonly(source)) as conn:
            self._check(conn)
        return {"checkpoint": identifier, "database": str(self.database),
                "operation": "replace database contents", "requires_idle_database": True}

    def restore(self, identifier, *, prune=False, apply=False):
        plan = self.preview(identifier)
        if not apply:
            return plan
        safety = self.checkpoint("before SQLite restore")
        source = self.store / (plan["checkpoint"] + ".sqlite")
        with closing(self._readonly(source)) as saved, closing(sqlite3.connect(
                self.database.as_uri() + "?mode=rw", uri=True, timeout=5)) as dest:
            saved.backup(dest)
            self._check(dest)
        plan["safety_checkpoint"] = safety["id"]
        return plan


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rewind-sqlite")
    parser.add_argument("--database", required=True)
    parser.add_argument("--store")
    sub = parser.add_subparsers(dest="action", required=True)
    c = sub.add_parser("checkpoint")
    c.add_argument("--label", default="")
    sub.add_parser("timeline")
    r = sub.add_parser("restore")
    r.add_argument("checkpoint")
    r.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    try:
        archive = SQLiteArchive(args.database, args.store)
        if args.action == "checkpoint":
            result = archive.checkpoint(args.label)
        elif args.action == "timeline":
            result = archive.timeline()
        else:
            result = archive.restore(args.checkpoint, apply=args.apply)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, sqlite3.Error, ValueError, KeyError) as error:
        print(f"rewind-sqlite: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
