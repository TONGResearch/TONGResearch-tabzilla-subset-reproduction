"""Check that the Stage 3 environment can run every selected model on the local GPU.

Run inside WSL with the environment built by env/setup_wsl.sh:
    ~/.venvs/tabzilla-repro/bin/python scripts/env/check_env.py --upstream ~/src/tabzilla

Each library check runs in a fresh Python process to isolate native dependencies.
The report records "ok" or the error text for each check.
Writes results/raw/env/env-check.json. The data are random numbers; no benchmark data is read.
"""

import argparse
import inspect
import json
import platform
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXPECTED_REV = "dd2f32cee8c404b30f61efa55577572c6680ab99"


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=300).stdout.strip()
    except Exception as exc:  # recorded, not raised
        return f"error: {exc}"


def check(results, name, fn):
    start = time.time()
    try:
        detail = fn()
        results[name] = {"status": "ok", "detail": detail}
    except Exception:
        results[name] = {"status": "error", "detail": traceback.format_exc(limit=3)}
    results[name]["seconds"] = round(time.time() - start, 2)
    print(f"{results[name]['status']:5}  {name}")


def toy_data(n=600, d=8, classes=3):
    import numpy as np
    rng = np.random.default_rng(0)
    X = rng.normal(size=(n, d)).astype("float32")
    y = (X[:, 0] + X[:, 1] > 0).astype(int) + (X[:, 2] > 1).astype(int)
    return X, y % classes


def torch_gpu():
    import torch
    assert torch.cuda.is_available(), "torch.cuda.is_available() is False"
    x = torch.randn(512, 512, device="cuda", requires_grad=True)
    (x @ x).sum().backward()
    torch.cuda.synchronize()
    return {"torch": torch.__version__, "cuda": torch.version.cuda, "device": torch.cuda.get_device_name(0),
            "capability": list(torch.cuda.get_device_capability(0)), "arch_list": torch.cuda.get_arch_list(),
            "grad_finite": bool(torch.isfinite(x.grad).all())}


def xgboost_gpu():
    import xgboost as xgb
    X, y = toy_data()
    model = xgb.XGBClassifier(tree_method="gpu_hist", n_estimators=20)
    model.fit(X, y)
    return {"xgboost": xgb.__version__, "train_accuracy": float((model.predict(X) == y).mean())}


def catboost_gpu():
    import catboost
    X, y = toy_data()
    model = catboost.CatBoostClassifier(task_type="GPU", iterations=20, verbose=False)
    model.fit(X, y)
    return {"catboost": catboost.__version__, "train_accuracy": float((model.predict(X).ravel() == y).mean())}


def lightgbm_cpu():
    import lightgbm
    X, y = toy_data()
    model = lightgbm.LGBMClassifier(n_estimators=20, verbose=-1)
    model.fit(X, y)
    return {"lightgbm": lightgbm.__version__, "train_accuracy": float((model.predict(X) == y).mean())}


def rtdl_import():
    import rtdl
    return {"rtdl": getattr(rtdl, "__version__", "unknown")}


def tabpfn_api():
    from importlib.metadata import version
    from tabpfn import TabPFNClassifier
    init_args = inspect.signature(TabPFNClassifier.__init__).parameters
    fit_args = inspect.signature(TabPFNClassifier.fit).parameters
    # the upstream wrapper passes these (TabZilla/models/tabpfn.py L11-L17)
    assert "N_ensemble_configurations" in init_args, "no N_ensemble_configurations"
    assert "overwrite_warning" in fit_args, "no overwrite_warning in fit()"
    return {"tabpfn": version("tabpfn")}


def tabpfn_gpu():
    from tabpfn import TabPFNClassifier
    X, y = toy_data(n=300)
    model = TabPFNClassifier(device="cuda", N_ensemble_configurations=32)  # same arguments as upstream
    model.fit(X, y, overwrite_warning=True)
    return {"train_accuracy": float((model.predict(X) == y).mean())}


def upstream(path):
    rev = run(["git", "-C", str(path), "rev-parse", "HEAD"])
    dirty = run(["git", "-C", str(path), "status", "--porcelain"])
    assert rev == EXPECTED_REV, f"upstream at {rev}, expected {EXPECTED_REV}"
    assert not dirty, "upstream clone has local changes"
    return {"path": str(path), "rev": rev}


LIBRARY_CHECKS = {
    "torch_gpu": torch_gpu,
    "xgboost_gpu_hist": xgboost_gpu,
    "catboost_gpu": catboost_gpu,
    "lightgbm_cpu": lightgbm_cpu,
    "rtdl_import": rtdl_import,
    "tabpfn_api": tabpfn_api,
    "tabpfn_gpu_fit": tabpfn_gpu,
}


def isolated_check(name):
    with tempfile.TemporaryDirectory(prefix="tabzilla-env-") as directory:
        output = Path(directory) / "check.json"
        child = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--run-check", name, "--output", str(output)],
            cwd=directory, capture_output=True, text=True, errors="replace",
        )
        if child.returncode:
            diagnostics = "\n".join(part.strip() for part in (child.stdout, child.stderr) if part.strip())
            raise RuntimeError(f"{name} process exited {child.returncode}\n{diagnostics}")
        return json.loads(output.read_text(encoding="utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--upstream", type=Path, help="clone of naszilla/tabzilla made by setup_wsl.sh")
    ap.add_argument("--output", type=Path, default=REPO / "results/raw/env/env-check.json")
    ap.add_argument("--run-check", choices=LIBRARY_CHECKS, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.run_check:
        args.output.write_text(json.dumps(LIBRARY_CHECKS[args.run_check]()) + "\n", encoding="utf-8")
        return 0
    if args.upstream is None:
        ap.error("--upstream is required")

    results = {}
    check(results, "upstream_revision", lambda: upstream(args.upstream))
    for name in LIBRARY_CHECKS:
        check(results, name, lambda: isolated_check(name))

    report = {
        "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "nvidia_smi": run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"]),
        "checks": results,
        "all_ok": all(r["status"] == "ok" for r in results.values()),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"all_ok={report['all_ok']}  ->  {args.output}")
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
