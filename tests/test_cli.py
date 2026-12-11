import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from rewind_everything.cli import main


class CLITests(unittest.TestCase):
    def test_command_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "workspace"
            root.mkdir()
            store = Path(folder) / "store"
            base = ["--root", str(root), "--store", str(store)]
            with contextlib.redirect_stderr(io.StringIO()):
                code = main(base + ["run", "--", sys.executable, "-c",
                    "from pathlib import Path; Path('result.txt').write_text('ok')"])
            self.assertEqual(code, 0)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(base + ["timeline"]), 0)
            entries = json.loads(out.getvalue())
            self.assertEqual(len(entries), 2)
            self.assertEqual(entries[0]["files"], {})
            self.assertIn("result.txt", entries[1]["files"])
