# Architecture and guarantees

The engine stores immutable SHA-256 blobs and timestamped JSON manifests, scoped to one explicitly chosen directory. Identical byte contents share one blob. Checkpoints exclude .git, .rewind and __pycache__ at every depth. A restore compares current hashes against the selected manifest; preview never changes workspace files.

An applied restore verifies blobs, checks common path conflicts and records the current workspace before changing files. Each replacement uses a temporary file in the same directory and os.replace. The complete multi-file restore is **not** atomic: interrupted operations or filesystem errors can leave a partial restore. Use the pre-restore safety checkpoint to recover.

## Adapter contract

An adapter implements checkpoint(label), preview(identifier, prune=False), and restore(identifier, prune=False, apply=False). The Python protocol is in rewind_everything/adapters.py. A plugin must document its scope, consistency assumptions, reversible actions, and failure modes.

## Threat model

The prototype assumes a trusted local user, trusted checkpoint store and idle workspace. It does not defend against concurrent adversarial path modifications, malformed stores, ransomware, or privileged attackers. It is not a sandbox for commands. Checkpoints are unencrypted and may contain private files. A separate backup is essential. Avoid large trees: the prototype reads files into memory. File permissions, symlinks, ACLs, timestamps, hardlink relationships and empty directories are not preserved. Replacing a file can change its permissions.

## Roadmap

- Expand the native SQLite backup adapter with checksum verification, retention and recovery tooling.
- Git refs and commits with safety refs (no forced remote history edits).
- Browser session export/import.
- Docker Compose state and volume backups.
- AI agent integration via command wrappers and plugin API.
- Clipboard and application-specific settings adapters.
- Desktop timeline and checkpoint scheduling, retention and garbage collection.
- Transactional restoration, locking, streaming, encryption and signed manifests.
- Cloud and games via opt-in provider APIs where available.
