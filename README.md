# GPU Check — “Is This Actually Running on My GPU?”

## Download (Windows)

Get the standalone executable here:
👉 https://mandatoryfun.lemonsqueezy.com/checkout/buy/PASTE_YOUR_LINK

After downloading, unzip and run `gpu-check.exe`.

A local diagnostic utility that reports what compute backend is actually usable in this environment:
- CPU
- CUDA (NVIDIA)
- DirectML (Windows)

No cloud. No accounts. No onboarding. No benchmarking. No fixing.

## What it does
In one run, it prints:
1) Active backend (truthful)
2) Why that backend is active
3) What is blocking GPU usage (if applicable)

It also saves a timestamped report file under `reports/`.

## What it does NOT do
- Not a benchmark
- Not an installer
- Not an optimizer
- Not an automatic fixer

## How to run (Windows)

### Option A: Double-click
1. Download or clone this folder
2. Double-click `run.bat`

### Option B: Terminal
From the repo folder:
```bash
python main.py
```

## Output

The tool prints a block like:

Compute Backend Status

Active Backend: CPU

Detected Hardware:

OS: Windows (...)

CPU: ...

GPU: ...

Backend Availability:

CUDA: Not Available
Reason: ...

DirectML: Not Available
Reason: ...

Summary:
The current runtime is using CPU because no GPU backend is fully available.

## Report file

After running, a report is saved:
reports/gpu_check_YYYY-MM-DD_HH-MM-SS.txt

Share that file in forums or bug reports.

## Notes on CUDA and DirectML

CUDA reporting depends on a CUDA-capable library inside this Python environment (currently checks PyTorch).

DirectML reporting checks for:

onnxruntime-directml (DmlExecutionProvider), or

torch-directml (torch_directml)
