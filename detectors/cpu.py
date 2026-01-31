from __future__ import annotations

from typing import Dict


def detect_cpu_backend() -> Dict[str, str]:
    """
    CPU backend is always available.
    This function exists for symmetry and reporting clarity.
    Never raises.
    """
    return {
        "available": "Yes",
        "reason": "CPU execution is always available as the default fallback."
    }
