from __future__ import annotations

import sys
from typing import Dict, Tuple

from utils.system_info import get_system_info
from detectors.cpu import detect_cpu_backend
from detectors.cuda import detect_cuda_backend
from detectors.directml import detect_directml_backend
from report.writer import write_report


def _pick_active_backend(cpu: Dict[str, str], cuda: Dict[str, str], dml: Dict[str, str]) -> Tuple[str, str]:
    """
    Decide Active Backend and the one-line summary reason.
    Rules:
      - If CUDA active == Yes -> Active Backend: CUDA
      - Else if DirectML active == Yes -> Active Backend: DirectML
      - Else -> Active Backend: CPU
    Never raises.
    """
    try:
        if (cuda.get("active") or "").lower() == "yes":
            return "CUDA", cuda.get("reason", "Unknown")
        if (dml.get("active") or "").lower() == "yes":
            return "DirectML", dml.get("reason", "Unknown")
        return "CPU", "The current runtime is using CPU because no GPU backend is active."
    except Exception:
        return "CPU", "The current runtime is using CPU because no GPU backend is active."


def _format_block(
    sysinfo: Dict[str, str],
    active_backend: str,
    detected_hw: Dict[str, str],
    cuda: Dict[str, str],
    dml: Dict[str, str],
    summary_line: str,
) -> str:
    """
    Produce the exact human-readable output block.
    Never raises.
    """
    os_name = sysinfo.get("os", "Unknown")
    os_ver = sysinfo.get("os_version", "Unknown")
    arch = sysinfo.get("architecture", "Unknown")
    cpu = sysinfo.get("cpu", "Unknown")
    pyver = sysinfo.get("python_version", "Unknown")
    pyexe = sysinfo.get("python_executable", "Unknown")

    gpu_line = sysinfo.get("gpu", "Unknown")

    # CUDA lines
    cuda_avail = cuda.get("available", "Unknown")
    cuda_reason = cuda.get("reason", "Unknown")
    cuda_evidence = cuda.get("evidence", "")

    # DirectML lines
    dml_avail = dml.get("available", "Unknown")
    dml_reason = dml.get("reason", "Unknown")
    dml_evidence = dml.get("evidence", "")

    lines = []
    lines.append("Compute Backend Status")
    lines.append("----------------------")
    lines.append(f"Active Backend: {active_backend}")
    lines.append("")
    lines.append("Detected Hardware:")
    lines.append(f"- OS: {os_name} ({os_ver})")
    lines.append(f"- Arch: {arch}")
    lines.append(f"- CPU: {cpu}")
    lines.append(f"- GPU: {gpu_line}")
    lines.append("")
    lines.append("Python Runtime:")
    lines.append(f"- Python: {pyver}")
    lines.append(f"- Executable: {pyexe}")
    lines.append("")
    lines.append("Backend Availability:")
    lines.append(f"- CUDA: {cuda_avail}")
    lines.append(f"  Reason: {cuda_reason}")
    if cuda_evidence:
        lines.append(f"  Evidence: {cuda_evidence}")
    lines.append("")
    lines.append(f"- DirectML: {dml_avail}")
    lines.append(f"  Reason: {dml_reason}")
    if dml_evidence:
        lines.append(f"  Evidence: {dml_evidence}")
    lines.append("")
    lines.append("Summary:")
    lines.append(summary_line)

    return "\n".join(lines) + "\n"


def _detect_hw_summary(cuda: Dict[str, str]) -> Dict[str, str]:
    """
    Very small hardware summary for the 'Detected Hardware' section.
    Since V1 is Windows-only and CUDA detector already checks nvidia-smi,
    we reuse its evidence when available.
    Never raises.
    """
    try:
        ev = cuda.get("evidence", "")
        # If nvidia-smi succeeded, evidence contains "NVIDIA GPU(s): ..."
        # We'll extract a readable GPU line.
        gpu_line = "Unknown"
        if "NVIDIA GPU(s):" in ev:
            # naive parse: take chunk after "NVIDIA GPU(s): " up to next separator
            part = ev.split("NVIDIA GPU(s):", 1)[1].strip()
            gpu_line = part.split("|", 1)[0].strip()
        return {"gpu_line": gpu_line}
    except Exception:
        return {"gpu_line": "Unknown"}


def main() -> int:
    # Gather system info
    sysinfo = get_system_info()

    # Detect backends
    cpu = detect_cpu_backend()
    cuda = detect_cuda_backend()
    dml = detect_directml_backend()

    # Decide active backend
    active_backend, _ = _pick_active_backend(cpu, cuda, dml)

    # Hardware line (GPU)
    detected_hw = _detect_hw_summary(cuda)

    # Summary rules:
    # If CUDA available == No and DirectML available == No -> CPU because no GPU backend available
    # If CUDA available == No but DirectML available == Yes -> CPU because DirectML not selected/active
    # If CUDA available == Yes but active == No -> CPU because CUDA not active (blocked or not selected)
    summary_line = "The current runtime is using CPU because no GPU backend is active."
    try:
        cuda_av = (cuda.get("available") or "").lower()
        dml_av = (dml.get("available") or "").lower()
        if cuda_av != "yes" and dml_av != "yes":
            summary_line = "The current runtime is using CPU because no GPU backend is fully available."
        elif cuda_av != "yes" and dml_av == "yes":
            summary_line = "The current runtime is using CPU because DirectML is available but not active in the current library."
        elif cuda_av == "yes" and (cuda.get("active") or "").lower() != "yes":
            summary_line = "The current runtime is using CPU because CUDA is not active in the current library."
        elif active_backend == "CUDA":
            summary_line = "The current runtime is using CUDA."
        elif active_backend == "DirectML":
            summary_line = "The current runtime is using DirectML."
    except Exception:
        pass

    # Format output
    report_text = _format_block(
        sysinfo=sysinfo,
        active_backend=active_backend,
        detected_hw=detected_hw,
        cuda=cuda,
        dml=dml,
        summary_line=summary_line,
    )

    # Print to console
    print(report_text)

    # Save report locally
    path = write_report(report_text)
    if path:
        print(f"Saved report: {path}")
    else:
        print("Saved report: (failed to write report)")

    # Keep the window open for double-click users (only if we have a real console).
    try:
        if sys.stdin and sys.stdin.isatty():
            input("Press Enter to close...")
    except Exception:
        pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
