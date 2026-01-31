from __future__ import annotations

import os
import platform
import sys
import subprocess
from typing import Dict


def _run_cmd(cmd: list[str]) -> str:
    """
    Run a command and return stdout (stripped). Never raises.
    """
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=3,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        out = (p.stdout or "").strip()
        return out
    except Exception:
        return ""


def _detect_cpu_windows() -> str:
    """
    Best-effort CPU model detection on Windows.
    Uses WMIC first (works on many systems), then a PowerShell fallback.
    Never raises.
    """
    # WMIC (legacy, but still commonly present)
    out = _run_cmd(["wmic", "cpu", "get", "Name"])
    if out:
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        # Usually: ["Name", "Intel(R)..."] or more lines for multiple CPUs
        for ln in lines:
            if ln.lower() != "name":
                return ln

    # PowerShell fallback
    ps = _run_cmd(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name)",
        ]
    )
    if ps:
        return ps.strip()

    return "Unknown"


def _detect_gpu_windows() -> str:
    """
    Best-effort GPU name detection on Windows.
    Never raises.
    """
    # WMIC display adapter
    out = _run_cmd(["wmic", "path", "win32_VideoController", "get", "Name"])
    if out:
        lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
        # Usually: ["Name", "NVIDIA ...", "Intel ..."]
        gpus = [ln for ln in lines if ln.lower() != "name"]
        if gpus:
            return "; ".join(gpus)

    # PowerShell fallback
    ps = _run_cmd(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join '; '",
        ]
    )
    if ps:
        return ps.strip()

    return "Unknown"


def get_system_info() -> Dict[str, str]:
    """
    Returns basic system + python information.
    Never raises. Unknown is allowed.
    """
    info: Dict[str, str] = {
        "os": "Unknown",
        "os_version": "Unknown",
        "architecture": "Unknown",
        "cpu": "Unknown",
        "gpu": "Unknown",
        "python_version": "Unknown",
        "python_executable": "Unknown",
    }

    try:
        info["os"] = platform.system() or "Unknown"
    except Exception:
        pass

    try:
        info["os_version"] = platform.version() or platform.release() or "Unknown"
    except Exception:
        pass

    try:
        info["architecture"] = platform.machine() or "Unknown"
    except Exception:
        pass

    # CPU
    try:
        if (platform.system() or "").lower() == "windows":
            info["cpu"] = _detect_cpu_windows()
        else:
            # If someone runs it elsewhere, don't crash—just best-effort
            info["cpu"] = platform.processor() or "Unknown"
    except Exception:
        pass

    # GPU (Windows best-effort)
    try:
        if (platform.system() or "").lower() == "windows":
            info["gpu"] = _detect_gpu_windows()
    except Exception:
        pass

    # Python
    try:
        info["python_version"] = sys.version.split()[0] if sys.version else "Unknown"
    except Exception:
        pass

    try:
        info["python_executable"] = sys.executable or "Unknown"
    except Exception:
        pass

    return info


if __name__ == "__main__":
    # Quick local test (this is NOT the final tool output format)
    d = get_system_info()
    for k in ["os", "os_version", "architecture", "cpu", "gpu", "python_version", "python_executable"]:
        print(f"{k}: {d.get(k, 'Unknown')}")
