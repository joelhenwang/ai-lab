from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from virtual_lab_validation_common import (
    ROOT,
    base_env,
    check_deerflow_backend_env,
    check_innovator_env,
    check_researcher_env,
    check_uv_available,
    python_command,
    resolve_command_path,
)


@dataclass(frozen=True, slots=True)
class ValidationSuite:
    name: str
    repo: str
    layer: int
    categories: tuple[str, ...]
    cwd: Path
    command: tuple[str, ...]
    env: dict[str, str] = field(default_factory=dict)
    optional: bool = False
    precheck: str | None = None


@dataclass(slots=True)
class ValidationResult:
    suite: str
    repo: str
    layer: int
    categories: list[str]
    status: str
    summary: str
    command: list[str]
    cwd: str
    optional: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _run_precheck(name: str | None, suite: ValidationSuite) -> tuple[bool, str]:
    if name is None:
        return True, ""
    if name == "uv":
        return check_uv_available()
    if name == "deerflow_backend_env":
        return check_deerflow_backend_env()
    if name == "researcher_env":
        return check_researcher_env()
    if name == "innovator_env":
        return check_innovator_env()
    return False, f"Unknown precheck `{name}`."


def _suite_definitions() -> list[ValidationSuite]:
    python = python_command()
    return [
        ValidationSuite(
            name="researcher-focused",
            repo="auto-llm-researcher",
            layer=1,
            categories=("contract validation", "recurring operation tests"),
            cwd=ROOT / "auto-llm-researcher",
            command=(
                python,
                "-m",
                "pytest",
                "tests/test_storage.py",
                "tests/test_cli.py",
                "tests/test_daemon.py",
                "-q",
            ),
            env={"PYTHONPATH": "src"},
            precheck="researcher_env",
        ),
        ValidationSuite(
            name="innovator-focused",
            repo="auto-llm-innovator",
            layer=1,
            categories=("contract validation",),
            cwd=ROOT / "auto-llm-innovator",
            command=(
                python,
                "-m",
                "pytest",
                "tests/test_handoff.py",
                "tests/test_cli.py",
                "-q",
            ),
            env={"PYTHONPATH": "src"},
            precheck="innovator_env",
        ),
        ValidationSuite(
            name="deerflow-lab-fast",
            repo="deer-flow",
            layer=1,
            categories=(
                "contract validation",
                "wrapper tests",
                "guardrail tests",
                "artifact presentation tests",
                "recurring operation tests",
            ),
            cwd=ROOT / "deer-flow" / "backend",
            command=(
                "uv",
                "run",
                "pytest",
                "tests/test_lab_models.py",
                "tests/test_lab_runner.py",
                "tests/test_lab_runtime.py",
                "tests/test_lab_reporting.py",
                "tests/test_lab_tools.py",
                "tests/test_virtual_lab_validation_runner.py",
                "tests/test_virtual_lab_bootstrap.py",
                "tests/test_virtual_lab_skill.py",
                "-q",
            ),
            env={"PYTHONPATH": "."},
            precheck="deerflow_backend_env",
        ),
        ValidationSuite(
            name="virtual-lab-cross-repo-acceptance",
            repo="deer-flow",
            layer=2,
            categories=(
                "contract validation",
                "vertical slice acceptance",
                "artifact presentation tests",
                "recurring operation tests",
            ),
            cwd=ROOT / "deer-flow" / "backend",
            command=("uv", "run", "pytest", "tests/test_virtual_lab_validation.py", "-q"),
            env={"PYTHONPATH": "."},
            precheck="deerflow_backend_env",
        ),
        ValidationSuite(
            name="deerflow-lab-extended",
            repo="deer-flow",
            layer=3,
            categories=("artifact presentation tests", "vertical slice acceptance"),
            cwd=ROOT / "deer-flow" / "backend",
            command=(
                "uv",
                "run",
                "pytest",
                "tests/test_present_file_tool_core_logic.py",
                "tests/test_virtual_lab_skill.py",
                "-q",
            ),
            env={"PYTHONPATH": "."},
            optional=True,
            precheck="deerflow_backend_env",
        ),
    ]


def run_suite(suite: ValidationSuite) -> ValidationResult:
    ok, detail = _run_precheck(suite.precheck, suite)
    if not ok:
        return ValidationResult(
            suite=suite.name,
            repo=suite.repo,
            layer=suite.layer,
            categories=list(suite.categories),
            status="blocked by environment",
            summary=detail,
            command=list(suite.command),
            cwd=str(suite.cwd),
            optional=suite.optional,
        )

    env = base_env()
    env.update(suite.env)
    command = list(suite.command)
    resolved_uv = resolve_command_path("uv")
    if command and command[0] == "uv" and resolved_uv is not None:
        command[0] = resolved_uv
    completed = subprocess.run(
        command,
        cwd=suite.cwd,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    if completed.returncode == 0:
        summary = completed.stdout.strip().splitlines()[-1] if completed.stdout.strip() else "Suite passed."
        return ValidationResult(
            suite=suite.name,
            repo=suite.repo,
            layer=suite.layer,
            categories=list(suite.categories),
            status="passed",
            summary=summary,
            command=list(suite.command),
            cwd=str(suite.cwd),
            optional=suite.optional,
        )

    detail = completed.stderr.strip() or completed.stdout.strip() or f"Suite failed with exit code {completed.returncode}."
    return ValidationResult(
        suite=suite.name,
        repo=suite.repo,
        layer=suite.layer,
        categories=list(suite.categories),
        status="failed",
        summary=detail,
        command=list(suite.command),
        cwd=str(suite.cwd),
        optional=suite.optional,
    )


def _category_summary(results: list[ValidationResult]) -> dict[str, dict[str, int]]:
    summary: dict[str, dict[str, int]] = {}
    for result in results:
        for category in result.categories:
            bucket = summary.setdefault(category, {"passed": 0, "failed": 0, "blocked by environment": 0})
            bucket[result.status] = bucket.get(result.status, 0) + 1
    return summary


def run_validation(max_layer: int = 3) -> list[ValidationResult]:
    return [run_suite(suite) for suite in _suite_definitions() if suite.layer <= max_layer]


def _print_human_summary(results: list[ValidationResult]) -> None:
    print("Virtual Lab Validation Summary")
    print("")
    for category, counts in sorted(_category_summary(results).items()):
        print(f"- {category}: passed={counts.get('passed', 0)} failed={counts.get('failed', 0)} blocked={counts.get('blocked by environment', 0)}")
    print("")
    for result in results:
        print(f"[{result.status}] {result.suite} ({result.repo}, layer {result.layer})")
        print(f"  command: {' '.join(result.command)}")
        print(f"  summary: {result.summary}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Virtual LLM Lab validation program.")
    parser.add_argument("--layer", choices=["fast", "acceptance", "all"], default="all")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    max_layer = {"fast": 1, "acceptance": 2, "all": 3}[args.layer]
    results = run_validation(max_layer=max_layer)

    if args.format == "json":
        print(json.dumps({"results": [item.to_dict() for item in results], "category_summary": _category_summary(results)}, indent=2))
    else:
        _print_human_summary(results)

    if any(result.status == "failed" for result in results):
        return 1
    if any(result.status == "blocked by environment" for result in results):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
