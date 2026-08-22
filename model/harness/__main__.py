"""Allow ``python -m evaluation.harness`` to run the CLI."""

from __future__ import annotations

from .runner import _cli_main

if __name__ == "__main__":
    _cli_main()
