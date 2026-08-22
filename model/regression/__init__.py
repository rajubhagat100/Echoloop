from __future__ import annotations

from .config import RegressionConfig
from .reporter import build_console_report, save_report_json


def __getattr__(name: str):
    if name in {"RegressionEngine", "load_run_json"}:
        from .engine import RegressionEngine, load_run_json

        return {"RegressionEngine": RegressionEngine, "load_run_json": load_run_json}[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "RegressionConfig",
    "RegressionEngine",
    "build_console_report",
    "load_run_json",
    "save_report_json",
]

