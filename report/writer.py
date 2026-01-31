from __future__ import annotations

import os
from datetime import datetime


def _safe_mkdir(path: str) -> None:
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        # If we can't create directories, we just won't write a report.
        pass


def write_report(report_text: str, out_dir: str = "reports") -> str:
    """
    Writes a timestamped report file and returns the filepath.
    Returns "" if writing fails.
    Never raises.
    """
    ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"gpu_check_{ts}.txt"
    _safe_mkdir(out_dir)
    path = os.path.join(out_dir, filename)

    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(report_text)
        return path
    except Exception:
        return ""
