# RewindEverything

**Git for everything. Ctrl+Z for your digital world.**

A local-first, open-source rewind engine for digital state. Capture checkpoints, inspect what changed, and restore an earlier state using a common adapter contract.

[![Tests](https://github.com/Berserk-hub150/RewindEverything/actions/workflows/ci.yml/badge.svg)](https://github.com/Berserk-hub150/RewindEverything/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

> Experimental v0.1. Universal rewind is the goal, not a guarantee. Never use this as your only backup.

## Install

Requires Python 3.10+. No third-party runtime dependencies.

```sh
git clone https://github.com/Berserk-hub150/RewindEverything.git
cd RewindEverything
python -m pip install .
```

## Rewind a workspace

```sh
rewind --root ./workspace checkpoint --label before
rewind --root ./workspace timeline
rewind --root ./workspace restore latest
rewind --root ./workspace restore latest --apply
```

Use a checkpoint ID, an ISO 8601 timestamp with timezone, or a relative cutoff such as "10 minutes ago". The selected checkpoint must already exist.

```sh
rewind --root ./workspace restore "10 minutes ago"
rewind --root ./workspace restore CHECKPOINT_ID --apply --prune
```

Preview is the default. Apply overwrites or recreates captured files, and prune explicitly removes additional tracked files. A safety checkpoint is recorded before applying a restore; restore that ID to undo the restore itself.

## Terminal and AI coding agents

```sh
rewind --root ./workspace run -- python script.py
```

This runs an explicitly supplied command with a checkpoint before and after. It does not sandbox commands or reverse network requests, payments, messages or changes outside the selected workspace. Git working-tree files can be captured without modifying commits or refs; .git is excluded.

## Native SQLite

Stop applications using the database before restoring. This adapter uses SQLite's own backup API and checks database integrity.

```sh
rewind-sqlite --database ./app.db checkpoint --label before
rewind-sqlite --database ./app.db timeline
rewind-sqlite --database ./app.db restore latest
rewind-sqlite --database ./app.db restore latest --apply
```

## Desktop and browser

Launch the optional desktop timeline with `rewind-gui` (requires Python Tk support). Select a workspace, create a checkpoint, preview a restore and explicitly confirm applying it.

The [Chromium browser extension](browser-extension/) supports manual local tab-session checkpoints and reopening in a new window. Load it unpacked in Chrome or Edge. It has a separate timeline and does not restore page contents or cookies.

## Coverage

| Module | Status |
| --- | --- |
| Files | Implemented: content-addressed checkpoints, previews, restore |
| Terminal / coding agents | Implemented: explicit command wrapper for workspace changes |
| Git | Partial: working-tree file checkpoints, not history or index |
| SQLite | Implemented: native backup and restore, idle DB required |
| Adapter SDK | Python protocol |
| Browser | Experimental: local Chromium tab-session snapshots and reopening |
| Docker | Planned: Compose and volume adapters |
| Desktop | Experimental: Tk filesystem timeline |
| Clipboard / system settings | Planned |
| Games / cloud | Planned: provider-specific adapters |

## Architecture

```mermaid
flowchart LR
    CLI --> Adapter
    Adapter --> Files[Filesystem]
    Adapter --> DB[SQLite]
    Files --> Blobs[SHA-256 blobs]
    Files --> Timeline[Checkpoint manifests]
    DB --> Backups[SQLite backups]
```

Read [architecture and limitations](docs/architecture.md) before use.

Checkpoints are stored locally outside the selected workspace by default. They may contain secrets and are not encrypted. This prototype excludes .git, .rewind and __pycache__, does not preserve filesystem metadata or empty directories, rejects symbolic links within the captured scope, and does not provide transactional multi-file restores. Use idle, trusted workspaces only.

## Development

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
