"""Optional Flask REST API for Brew Buddy (Part B Stage 10).

Core assistant logic lives outside this package and does not depend on Flask.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flask import Flask

__all__ = ["create_app"]


def __getattr__(name: str) -> Any:
    # Lazy import avoids RuntimeWarning when running `python -m brewbuddy.api`.
    if name == "create_app":
        from brewbuddy.api.app import create_app as _create_app

        return _create_app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
