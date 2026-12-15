"""Local preparation of document drafts for human review."""
from .core import VERSION as __version__, export, mask, restore

__all__ = ["mask", "export", "restore", "__version__"]
