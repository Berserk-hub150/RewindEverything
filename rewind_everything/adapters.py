"""Adapter contract. External plugins implement their own consistency guarantees."""
from typing import Protocol, Any
from .core import Workspace


class RewindAdapter(Protocol):
    def checkpoint(self, label: str = "") -> dict[str, Any]: ...
    def preview(self, identifier: str, prune: bool = False) -> dict[str, Any]: ...
    def restore(self, identifier: str, *, prune: bool = False,
                apply: bool = False) -> dict[str, Any]: ...


def filesystem_adapter(root, store=None) -> RewindAdapter:
    return Workspace(root, store)
