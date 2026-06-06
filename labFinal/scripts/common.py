import json
import os
import subprocess
import sys
import time
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / ("main.exe" if os.name == "nt" else "main")


def compile_project(extra_flags=None):
    cmd = [
        "g++",
        "-Wall",
        "-Wextra",
        "-O3",
        "-std=c++17",
        "-Iinclude",
        "-fopenmp",
        "src/main.cpp",
        "src/Graph.cpp",
        "src/solution.cpp",
        "src/solution_topo.cpp",
        "-o",
        "main",
    ]
    if extra_flags:
        cmd[1:1] = extra_flags
    result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    if result.returncode != 0:
        raise RuntimeError("compile failed")


def generated_cases(limit=None):
    cases = []
    for idx in range(1, 9):
        path = ROOT / "benchmark_final" / "generated" / f"case{idx}"
        if path.exists():
            cases.append((f"case{idx}", path))
    if limit:
        cases = cases[:limit]
    return cases


def titan_cases(limit=None):
    order = [
        "sparcT1_core",
        "neuron",
        "stereo_vision",
        "des90",
        "SLAM_spheric",
        "cholesky_mc",
        "segmentation",
        "bitonic_mesh",
        "dart",
        "openCV",
        "stap_qrd",
        "minres",
        "cholesky_bdti",
        "denoise",
        "sparcT2_core",
        "gsm_switch",
        "mes_noc",
        "LU_Network",
        "LU230",
        "sparcT1_chip2",
        "director",
        "bitcoin_miner",
    ]
    aliases = {"director": "directrf"}
    cases = []
    for name in order:
        file_name = aliases.get(name, name)
        path = ROOT / "benchmark_final" / "titan23" / file_name
        if path.exists():
            cases.append((name, path))
    if limit:
        cases = cases[:limit]
    return cases


def load_optimal_mfs2():
    with open(ROOT / "references" / "optimal_mfs2.json", "r", encoding="utf-8") as f:
        return json.load(f)


def load_optimal_mfs1():
    with open(ROOT / "references" / "optimal_mfs1.json", "r", encoding="utf-8") as f:
        return json.load(f)


def run_main(case_path, k=43, topo_path=None, threads=None, timeout=1800, save_to=None):
    cmd = [str(EXE), str(case_path), str(k)]
    if topo_path:
        cmd.append(str(topo_path))

    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = str(threads if threads else 1)

    start = time.perf_counter()
    try:
        run_kwargs = {
            "cwd": ROOT,
            "text": True,
            "capture_output": True,
            "env": env,
        }
        if timeout is not None:
            run_kwargs["timeout"] = timeout
        result = subprocess.run(cmd, **run_kwargs)
    except subprocess.TimeoutExpired as exc:
        elapsed = time.perf_counter() - start
        return {
            "initial_cut": None,
            "cut": None,
            "topo_violations": None,
            "fixed_violations": None,
            "time": elapsed,
            "wall_time": elapsed,
            "returncode": "timeout",
            "stderr": f"timeout after {timeout} seconds",
            "stdout": (exc.stdout or "").strip() if isinstance(exc.stdout, str) else "",
        }
    elapsed = time.perf_counter() - start
    metrics = parse_metrics(result.stdout)
    metrics["wall_time"] = elapsed
    metrics["returncode"] = result.returncode
    metrics["stderr"] = result.stderr.strip()
    metrics["stdout"] = result.stdout.strip()
    if result.returncode == 0 and save_to:
        out_file = ROOT / "results" / "partition_out.txt"
        if out_file.exists():
            save_to = Path(save_to)
            save_to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(out_file, save_to)
    return metrics


def parse_metrics(stdout):
    metrics = {
        "initial_cut": None,
        "cut": None,
        "topo_violations": None,
        "fixed_violations": None,
        "time": None,
    }
    for line in stdout.splitlines():
        text = line.strip()
        if text.startswith("Initial Cut size:"):
            metrics["initial_cut"] = to_int(text.split(":", 1)[1])
        elif text.startswith("Cut size:"):
            metrics["cut"] = to_int(text.split(":", 1)[1])
        elif text.startswith("Topo Violations:"):
            metrics["topo_violations"] = to_int_or_text(text.split(":", 1)[1])
        elif text.startswith("Fixed Violations:"):
            metrics["fixed_violations"] = to_int_or_text(text.split(":", 1)[1])
        elif text.startswith("Time:"):
            value = text.split(":", 1)[1].replace("s", "").strip()
            metrics["time"] = to_float(value)
    return metrics


def to_int(text):
    try:
        return int(text.strip())
    except ValueError:
        return None


def to_float(text):
    try:
        return float(text.strip())
    except ValueError:
        return None


def to_int_or_text(text):
    value = text.strip()
    try:
        return int(value)
    except ValueError:
        return value


def fmt(value):
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def pct_improve(old, new):
    if old in (None, 0) or new is None:
        return "-"
    return f"{(old - new) * 100.0 / old:.2f}%"


def pct_gap_to_opt(new, opt):
    if opt in (None, 0) or new is None:
        return "-"
    return f"{(new - opt) * 100.0 / opt:.2f}%"


def pct_change(old, new):
    if old in (None, 0) or new is None:
        return "-"
    return f"{(new - old) * 100.0 / old:.2f}%"


def opt_completion(unoptimized, current, opt):
    if unoptimized is None or current is None or opt is None:
        return "-"
    denom = unoptimized - opt
    if denom <= 0:
        return "-"
    return f"{(unoptimized - current) * 100.0 / denom:.2f}%"


def write_report(path, lines):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(lines) + "\n")


def parse_limit_arg():
    if "--limit" in sys.argv:
        pos = sys.argv.index("--limit")
        if pos + 1 < len(sys.argv):
            return int(sys.argv[pos + 1])
    return None
