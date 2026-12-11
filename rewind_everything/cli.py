"""Command-line entry point."""
import argparse
import json
import subprocess
import sys

from .core import Workspace


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rewind")
    parser.add_argument("--root", required=True, help="Explicit workspace directory")
    parser.add_argument("--store", help="Private checkpoint store outside workspace")
    commands = parser.add_subparsers(dest="action", required=True)
    checkpoint = commands.add_parser("checkpoint")
    checkpoint.add_argument("--label", default="")
    commands.add_parser("timeline")
    restore = commands.add_parser("restore")
    restore.add_argument("checkpoint")
    restore.add_argument("--apply", action="store_true")
    restore.add_argument("--prune", action="store_true")
    run = commands.add_parser("run", help="Checkpoint before and after a command")
    run.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    try:
        workspace = Workspace(args.root, args.store)
        if args.action == "checkpoint":
            result = workspace.checkpoint(args.label)
        elif args.action == "timeline":
            result = workspace.timeline()
        elif args.action == "restore":
            result = workspace.restore(args.checkpoint, apply=args.apply, prune=args.prune)
        else:
            command = args.command
            if command and command[0] == "--":
                command = command[1:]
            if not command:
                parser.error("run requires a command after --")
            before = workspace.checkpoint("before command")
            print("Before: " + before["id"], file=sys.stderr, flush=True)
            try:
                completed = subprocess.run(command, cwd=workspace.root, check=False)
            finally:
                after = workspace.checkpoint("after command")
                print("After: " + after["id"], file=sys.stderr)
            return completed.returncode if completed.returncode >= 0 else 128 - completed.returncode
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"rewind: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
