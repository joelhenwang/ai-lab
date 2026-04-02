from __future__ import annotations

import os
import site
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEERFLOW_BACKEND_ROOT = ROOT / "deer-flow" / "backend"


def base_env() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    script_dirs = [str(path) for path in _user_script_dirs()]
    existing_path = env.get("PATH", "")
    env["PATH"] = os.pathsep.join(
        [entry for entry in [*script_dirs, existing_path] if entry]
    )
    return env


def python_command() -> str:
    return sys.executable or "python3"


def _user_script_dirs() -> list[Path]:
    dirs: list[Path] = []
    candidates = [
        sysconfig.get_path("scripts"),
        str(Path(site.getuserbase()) / ("Scripts" if os.name == "nt" else "bin")),
        str(Path.home() / ".local" / "bin"),
    ]
    seen: set[str] = set()
    for candidate in candidates:
        if not candidate:
            continue
        resolved = str(Path(candidate).expanduser())
        if resolved in seen:
            continue
        seen.add(resolved)
        dirs.append(Path(resolved))
    return dirs


def resolve_command_path(name: str) -> str | None:
    resolved = shutil.which(name, path=base_env().get("PATH"))
    if resolved is not None:
        return resolved

    suffixes = [""]
    if os.name == "nt":
        suffixes.extend([".exe", ".bat", ".cmd"])

    for directory in _user_script_dirs():
        for suffix in suffixes:
            candidate = directory / f"{name}{suffix}"
            if candidate.exists() and os.access(candidate, os.X_OK):
                return str(candidate)
    return None


def has_command(name: str) -> bool:
    return resolve_command_path(name) is not None


def deerflow_backend_venv_python() -> Path | None:
    candidates = []
    if os.name == "nt":
        candidates.append(DEERFLOW_BACKEND_ROOT / ".venv" / "Scripts" / "python.exe")
    else:
        candidates.append(DEERFLOW_BACKEND_ROOT / ".venv" / "bin" / "python")
    for candidate in candidates:
        if candidate.exists() and os.access(candidate, os.X_OK):
            return candidate
    return None


def command_summary(completed: subprocess.CompletedProcess[str]) -> str:
    return (
        completed.stdout.strip()
        or completed.stderr.strip()
        or f"Command failed with exit code {completed.returncode}."
    )


def run_command(
    argv: list[str],
    *,
    cwd: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    env = base_env()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        argv,
        cwd=cwd,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def check_python_import(cwd: Path, extra_env: dict[str, str], snippet: str) -> tuple[bool, str]:
    completed = run_command([python_command(), "-c", snippet], cwd=cwd, extra_env=extra_env)
    if completed.returncode == 0:
        return True, completed.stdout.strip()
    detail = completed.stderr.strip() or completed.stdout.strip() or f"Python import probe failed with exit {completed.returncode}."
    return False, detail


def check_uv_available() -> tuple[bool, str]:
    resolved = resolve_command_path("uv")
    if resolved is not None:
        return True, resolved
    return False, "Required command `uv` is not installed. Run `python3 scripts/bootstrap_virtual_lab_env.py` or install it with `python3 -m pip install --user uv`."


def install_uv() -> tuple[bool, str]:
    completed = run_command([python_command(), "-m", "pip", "install", "--user", "uv"])
    if completed.returncode != 0:
        return False, command_summary(completed)

    resolved = resolve_command_path("uv")
    if resolved is None:
        return (
            False,
            "Installed `uv`, but the executable could not be resolved afterward. "
            "Run `python3 scripts/bootstrap_virtual_lab_env.py --verify-only` to inspect the environment.",
        )
    return True, f"{command_summary(completed)}\nResolved `uv` at {resolved}."


def check_deerflow_sync_ready() -> tuple[bool, str]:
    ok, _detail = check_uv_available()
    if not ok:
        return False, "Required command `uv` is not installed for Deer Flow backend validation. Run `python3 scripts/bootstrap_virtual_lab_env.py`."

    backend_python = deerflow_backend_venv_python()
    if backend_python is None:
        return False, "Deer Flow backend dependencies are not synced yet. Run `python3 scripts/bootstrap_virtual_lab_env.py`."

    completed = run_command(
        [str(backend_python), "-c", "import deerflow; print('ok')"],
        cwd=DEERFLOW_BACKEND_ROOT,
        extra_env={"PYTHONPATH": "."},
    )
    if completed.returncode == 0:
        return True, f"Deer Flow backend environment is synced at {backend_python}."

    detail = command_summary(completed)
    return (
        False,
        f"{detail} Deer Flow backend dependencies appear out of sync. Run `python3 scripts/bootstrap_virtual_lab_env.py`.",
    )


def sync_deerflow_backend() -> tuple[bool, str]:
    ok, detail = check_uv_available()
    if not ok:
        return False, "Cannot sync Deer Flow backend because `uv` is not available."

    completed = run_command([detail, "sync"], cwd=DEERFLOW_BACKEND_ROOT)
    if completed.returncode == 0:
        return True, command_summary(completed)
    return False, command_summary(completed)


def check_deerflow_backend_env() -> tuple[bool, str]:
    ok, detail = check_uv_available()
    if not ok:
        return False, "Required command `uv` is not installed for Deer Flow backend validation. Run `python3 scripts/bootstrap_virtual_lab_env.py`."

    sync_ready, sync_detail = check_deerflow_sync_ready()
    if not sync_ready:
        return False, sync_detail

    backend_python = deerflow_backend_venv_python()
    assert backend_python is not None
    completed = run_command(
        [
            str(backend_python),
            "-c",
            "import deerflow; import pydantic; assert hasattr(pydantic, 'field_validator'); assert hasattr(pydantic, 'model_validator'); print(pydantic.__version__)",
        ],
        cwd=DEERFLOW_BACKEND_ROOT,
        extra_env={"PYTHONPATH": "."},
    )
    if completed.returncode == 0:
        return True, completed.stdout.strip()

    detail = command_summary(completed)
    if "field_validator" in detail or "model_validator" in detail or "pydantic" in detail.lower():
        detail = (
            f"{detail} Ensure Deer Flow backend dependencies are synced through `python3 scripts/bootstrap_virtual_lab_env.py`."
        )
    return False, detail


def check_researcher_env() -> tuple[bool, str]:
    return check_python_import(
        ROOT / "auto-llm-researcher",
        {"PYTHONPATH": "src"},
        "import auto_llm_researcher; print('ok')",
    )


def check_innovator_env() -> tuple[bool, str]:
    return check_python_import(
        ROOT / "auto-llm-innovator",
        {"PYTHONPATH": "src"},
        "import auto_llm_innovator; print('ok')",
    )
