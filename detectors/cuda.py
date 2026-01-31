from __future__ import annotations

import subprocess
from typing import Dict, Optional


def _cc_to_sm(major: int, minor: int) -> str:
    # e.g. (8, 6) -> "sm_86", (12, 0) -> "sm_120"
    return f"sm_{major}{minor}"


def _run_cmd(cmd: list[str]) -> tuple[int, str, str]:
    """
    Run a command and return (returncode, stdout, stderr).
    Never raises.
    """
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()
    except Exception as e:
        return 1, "", str(e)


def _nvidia_smi_summary() -> Dict[str, str]:
    """
    Best-effort NVIDIA driver/GPU presence check via nvidia-smi.
    Never raises.
    """
    # Query a single line per GPU: name + driver_version
    rc, out, err = _run_cmd(
        ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"]
    )
    if rc != 0 or not out:
        # If nvidia-smi isn't present, or driver isn't installed/working, we treat as no NVIDIA path.
        reason = "nvidia-smi not found or failed."
        if err:
            reason += f" Details: {err}"
        return {
            "present": "No",
            "gpus": "",
            "driver_version": "",
            "reason": reason,
        }

    # Example output lines:
    # "NVIDIA GeForce RTX 4090, 551.86"
    lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
    gpu_names: list[str] = []
    driver_versions: set[str] = set()

    for ln in lines:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) >= 2:
            gpu_names.append(parts[0])
            driver_versions.add(parts[1])
        else:
            gpu_names.append(ln)

    return {
        "present": "Yes",
        "gpus": "; ".join(gpu_names) if gpu_names else "Unknown",
        "driver_version": "; ".join(sorted(driver_versions)) if driver_versions else "Unknown",
        "reason": "nvidia-smi succeeded.",
    }


def detect_cuda_backend() -> Dict[str, str]:
    """
    Detect CUDA usability in THIS Python environment.

    Rules:
    - We only claim CUDA is ACTIVE if a target library (PyTorch) confirms CUDA is usable.
    - We still report NVIDIA hardware/driver evidence if present.
    - Never raises.
    """
    result: Dict[str, str] = {
        "available": "No",
        "active": "No",
        "reason": "Unknown",
        "evidence": "",
    }

    smi = _nvidia_smi_summary()

    if smi["present"] != "Yes":
        result["available"] = "No"
        result["active"] = "No"
        result["reason"] = "No working NVIDIA driver/GPU detected (nvidia-smi not available)."
        result["evidence"] = smi.get("reason", "")
        return result

    # We have NVIDIA evidence at the system level.
    evidence_parts = [
        f"NVIDIA GPU(s): {smi.get('gpus', 'Unknown')}",
        f"Driver: {smi.get('driver_version', 'Unknown')}",
    ]

    # Now confirm CUDA from inside the Python environment using PyTorch if present.
    try:
        import torch  # type: ignore
    except Exception:
        result["available"] = "No"
        result["active"] = "No"
        result["reason"] = (
            "NVIDIA driver detected, but no CUDA-capable library was found in this Python environment "
            "(PyTorch not importable)."
        )
        result["evidence"] = " | ".join(evidence_parts)
        return result

    # Torch imported; inspect whether this build supports CUDA.
    torch_version = getattr(torch, "__version__", "Unknown")
    cuda_build = getattr(getattr(torch, "version", None), "cuda", None)

    evidence_parts.append(f"PyTorch: {torch_version}")
    evidence_parts.append(f"PyTorch CUDA build: {cuda_build if cuda_build else 'None'}")

    try:
        is_avail = bool(torch.cuda.is_available())
    except Exception as e:
        result["available"] = "No"
        result["active"] = "No"
        result["reason"] = f"PyTorch loaded but CUDA could not be evaluated: {e}"
        result["evidence"] = " | ".join(evidence_parts)
        return result

    # If PyTorch says CUDA is available, we still verify the GPU's SM is supported by this build.
    # This avoids false "Active: Yes" when the GPU arch isn't compiled into the installed PyTorch.
    try:
        major, minor = torch.cuda.get_device_capability()
        gpu_sm = _cc_to_sm(int(major), int(minor))
        supported_sms = []
        try:
            supported_sms = list(torch.cuda.get_arch_list() or [])
        except Exception:
            supported_sms = []
        evidence_parts.append(f"GPU compute capability: {gpu_sm}")
        if supported_sms:
            evidence_parts.append(f"PyTorch supported arch list: {' '.join(supported_sms)}")

        if supported_sms and gpu_sm not in supported_sms:
            result["available"] = "No"
            result["active"] = "No"
            result["reason"] = (
                "CUDA is blocked: GPU architecture is not supported by the installed PyTorch build."
            )
            result["evidence"] = " | ".join(evidence_parts)
            return result
    except Exception:
        # If we can't evaluate arch support, we don't crash; we continue with the existing logic.
        pass

    if not cuda_build:
        # Common case: CPU-only PyTorch
        result["available"] = "No"
        result["active"] = "No"
        result["reason"] = "PyTorch is installed, but it was built without CUDA support (CPU-only build)."
        result["evidence"] = " | ".join(evidence_parts)
        return result

    if not is_avail:
        # CUDA build exists but not usable (driver mismatch, missing DLLs, etc.)
        # Try to pull a more direct error if possible
        extra: Optional[str] = None
        try:
            # This can throw more specific runtime errors on some systems.
            _ = torch.cuda.device_count()
        except Exception as e:
            extra = str(e)

        result["available"] = "No"
        result["active"] = "No"
        reason = "PyTorch has CUDA support, but CUDA is not usable in this environment."
        if extra:
            reason += f" Details: {extra}"
        result["reason"] = reason
        result["evidence"] = " | ".join(evidence_parts)
        return result

    # If we got here, PyTorch confirms CUDA is usable.
    try:
        idx = int(torch.cuda.current_device())
        name = torch.cuda.get_device_name(idx)
    except Exception:
        name = "Unknown CUDA device"

    result["available"] = "Yes"
    result["active"] = "Yes"
    result["reason"] = "PyTorch confirms CUDA is available and usable."
    evidence_parts.append(f"CUDA device: {name}")
    result["evidence"] = " | ".join(evidence_parts)
    return result


if __name__ == "__main__":
    print(detect_cuda_backend())
