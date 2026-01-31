from __future__ import annotations

from typing import Dict, List


def detect_directml_backend() -> Dict[str, str]:
    """
    Detect DirectML usability in THIS Python environment.

    We consider DirectML 'Available' if:
      - onnxruntime-directml is installed and exposes DmlExecutionProvider, OR
      - torch-directml is installed and we can create a device.

    We do NOT claim 'Active: Yes' in V1 because we cannot prove the user's
    current workload is actually selecting DirectML.

    Never raises.
    """
    result: Dict[str, str] = {
        "available": "No",
        "active": "No",
        "reason": "Unknown",
        "evidence": "",
    }

    evidence: List[str] = []

    # Path A: ONNX Runtime DirectML provider
    ort_dml_ok = False
    try:
        import onnxruntime as ort  # type: ignore

        providers = []
        try:
            providers = list(ort.get_available_providers() or [])
        except Exception:
            providers = []

        evidence.append(f"onnxruntime: {getattr(ort, '__version__', 'Unknown')}")
        if providers:
            evidence.append(f"onnxruntime providers: {' '.join(providers)}")

        if "DmlExecutionProvider" in providers:
            ort_dml_ok = True
            evidence.append("DirectML provider detected: DmlExecutionProvider")
    except Exception as e:
        evidence.append(f"onnxruntime not usable: {e}")

    # Path B: torch-directml device creation
    torch_dml_ok = False
    try:
        import torch_directml  # type: ignore

        evidence.append(f"torch_directml: import OK")
        try:
            dml = torch_directml.device()
            # Represent the device without assuming fields exist
            evidence.append(f"torch_directml device: {dml}")
            torch_dml_ok = True
        except Exception as e:
            evidence.append(f"torch_directml device creation failed: {e}")
    except Exception as e:
        evidence.append(f"torch_directml not usable: {e}")

    if ort_dml_ok or torch_dml_ok:
        result["available"] = "Yes"
        result["active"] = "No"
        if ort_dml_ok and torch_dml_ok:
            result["reason"] = "DirectML runtime is available (onnxruntime-directml and torch-directml paths detected)."
        elif ort_dml_ok:
            result["reason"] = "DirectML runtime is available via onnxruntime-directml (DmlExecutionProvider detected)."
        else:
            result["reason"] = "DirectML runtime is available via torch-directml (device creation succeeded)."
        result["evidence"] = " | ".join(evidence)
        return result

    result["available"] = "No"
    result["active"] = "No"
    result["reason"] = "DirectML runtime not detected in this Python environment."
    result["evidence"] = " | ".join(evidence) if evidence else "No DirectML-related libraries found."
    return result


if __name__ == "__main__":
    print(detect_directml_backend())
