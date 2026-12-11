"""Content-addressed filesystem checkpoints for a trusted, idle workspace."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

EXCLUDED = {".git", ".rewind", "__pycache__"}
DIGEST = re.compile(r"[0-9a-f]{64}")
IDENTIFIER = re.compile(r"[0-9a-f]{32}")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    fd, name = tempfile.mkstemp(prefix=".rewind-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


class Workspace:
    def __init__(self, root: Path | str, store: Path | str | None = None):
        self.root = Path(root).resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("Workspace must be a directory")
        key = digest(os.fsencode(str(self.root)))[:24]
        base = Path(store) if store is not None else Path.home() / ".rewind-everything" / key
        self.store = base.resolve()
        if (self.store == self.root or self.root in self.store.parents
                or self.store in self.root.parents):
            raise ValueError("Store and workspace must not overlap")
        self.blobs = self.store / "blobs"
        self.manifests = self.store / "checkpoints"
        for folder in (self.store, self.blobs, self.manifests):
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)

    def _path(self, name: str) -> Path:
        parts = PurePosixPath(name).parts
        if (not parts or name != "/".join(parts) or
                any(p in {"..", ".", "/"} or p in EXCLUDED or
                    ":" in p or "\\" in p for p in parts)):
            raise ValueError(f"Unsafe path: {name}")
        path = self.root
        for part in parts:
            path = path / part
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError(f"Linked path: {path}")
        return path

    def _scan(self, save: bool = False) -> dict[str, str]:
        result = {}
        def walk_error(error):
            raise error
        for base, directories, files in os.walk(self.root, onerror=walk_error, followlinks=False):
            directories[:] = sorted(d for d in directories if d not in EXCLUDED)
            for directory in directories:
                p = Path(base) / directory
                self._path(p.relative_to(self.root).as_posix())
            for name in sorted(files):
                if name in EXCLUDED:
                    continue
                p = Path(base) / name
                rel = p.relative_to(self.root).as_posix()
                self._path(rel)
                if not stat.S_ISREG(p.lstat().st_mode):
                    raise ValueError(f"Unsupported special file: {p}")
                data = p.read_bytes()
                h = digest(data)
                result[rel] = h
                if save:
                    target = self.blobs / h
                    if not target.exists():
                        atomic_write(target, data)
                    elif target.is_symlink() or digest(target.read_bytes()) != h:
                        raise ValueError(f"Corrupt blob: {h}")
        return result

    def checkpoint(self, label: str = "") -> dict:
        state = self._scan(save=True)
        manifest = {"version": 1, "id": uuid.uuid4().hex,
                    "time": datetime.now(timezone.utc).isoformat(),
                    "root": str(self.root), "label": label, "files": state}
        atomic_write(self.manifests / (manifest["id"] + ".json"),
                     json.dumps(manifest, indent=2, sort_keys=True).encode("utf-8"))
        return manifest

    def timeline(self) -> list[dict]:
        entries = [self._load(p.stem) for p in self.manifests.glob("*.json")]
        return sorted(entries, key=lambda x: (x["time"], x["id"]))

    def _load(self, identifier: str) -> dict:
        if not IDENTIFIER.fullmatch(identifier):
            raise ValueError("Invalid checkpoint identifier")
        path = self.manifests / (identifier + ".json")
        if path.is_symlink():
            raise ValueError("Linked manifest")
        m = json.loads(path.read_text(encoding="utf-8"))
        if m["id"] != identifier or m["root"] != str(self.root) or m["version"] != 1:
            raise ValueError("Invalid manifest or different workspace")
        for name, h in m["files"].items():
            self._path(name)
            if not isinstance(h, str) or not DIGEST.fullmatch(h):
                raise ValueError("Invalid blob digest")
        return m

    def get(self, identifier: str) -> dict:
        if identifier == "latest":
            entries = self.timeline()
            if not entries:
                raise ValueError("No checkpoints")
            return entries[-1]
        if IDENTIFIER.fullmatch(identifier):
            return self._load(identifier)
        from datetime import timedelta
        relative = re.fullmatch(r"(\d+) (second|minute|hour|day)s? ago", identifier.strip())
        if relative:
            unit = relative[2] + "s"
            cutoff = datetime.now(timezone.utc) - timedelta(**{unit: int(relative[1])})
        else:
            cutoff = datetime.fromisoformat(identifier.replace("Z", "+00:00"))
            if cutoff.tzinfo is None:
                raise ValueError("Use a timestamp with an explicit timezone")
        matches = [m for m in self.timeline()
                   if datetime.fromisoformat(m["time"]) <= cutoff]
        if not matches:
            raise ValueError("No checkpoint at or before that time")
        return matches[-1]

    def preview(self, identifier: str, prune: bool = False) -> dict:
        target = self.get(identifier)
        return self._plan(target, self._scan(), prune)

    @staticmethod
    def _plan(target: dict, current: dict, prune: bool) -> dict:
        expected = target["files"]
        return {"checkpoint": target["id"],
                "create": sorted(expected.keys() - current.keys()),
                "overwrite": sorted(k for k in expected.keys() & current.keys()
                                    if expected[k] != current[k]),
                "delete": sorted(current.keys() - expected.keys()) if prune else [],
                "keep_extra": [] if prune else sorted(current.keys() - expected.keys())}

    def restore(self, identifier: str, *, prune: bool = False, apply: bool = False) -> dict:
        target = self.get(identifier)
        current = self._scan()
        plan = self._plan(target, current, prune)
        if not apply:
            return plan
        changed = plan["create"] + plan["overwrite"]
        # Validate all target blobs and path conflicts before writing anything.
        for name, h in target["files"].items():
            blob = self.blobs / h
            if blob.is_symlink() or digest(blob.read_bytes()) != h:
                raise ValueError(f"Corrupt blob: {h}")
        for name in changed:
            path = self._path(name)
            if path.exists() and not path.is_file():
                raise ValueError(f"Directory conflict: {name}")
            for parent in path.parents:
                if parent == self.root:
                    break
                if parent.exists() and not parent.is_dir():
                    raise ValueError(f"Parent conflict: {parent}")
        safety = self.checkpoint("before restore " + target["id"])
        if safety["files"] != current:
            raise ValueError("Workspace changed during restore preparation")
        for name in changed:
            path = self._path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            data = (self.blobs / target["files"][name]).read_bytes()
            if digest(data) != target["files"][name]:
                raise ValueError("Blob changed during restore")
            atomic_write(path, data)
        for name in plan["delete"]:
            self._path(name).unlink()
        plan["safety_checkpoint"] = safety["id"]
        return plan
