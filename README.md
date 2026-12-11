# RewindEverything

**Git for everything. Ctrl+Z for your digital world.**

An experimental, local-first toolkit for reversible digital state. Version 0.1 focuses on explicit filesystem checkpoints and reversible command execution. Universal rewind is a goal, not a guarantee.

## Quick start

Requires Python 3.10+.

```sh
python -m pip install .
rewind --root ./workspace checkpoint --label before
rewind --root ./workspace timeline
rewind --root ./workspace restore latest
rewind --root ./workspace restore latest --apply
```

Preview is the default. Restoring overwrites tracked files only after explicit `--apply`; `--prune` additionally removes newly created tracked files. A safety checkpoint is taken before applying a restore. The tool does not silently run in the background, capture your screen, or upload data.

## Scope

- Files: content-addressed checkpoints, timeline, diff preview, restore.
- Terminal and AI coding agents: checkpoint around a command in an explicitly selected workspace.
- Adapter SDK: reusable checkpoint/preview/restore contract.
- Browser, Git history, live databases, Docker, cloud, games and system settings: planned integrations, not implemented universal rewind. Closed applications' ordinary files can be checkpointed, but live databases and application-managed state need native adapters.

Do not use this prototype as your only backup. Checkpoints may contain secrets; use a private local store, never commit it, and select only directories you intend to capture. Filesystem metadata, symlinks and empty directories are not preserved. Commands can have irreversible effects outside the workspace.
