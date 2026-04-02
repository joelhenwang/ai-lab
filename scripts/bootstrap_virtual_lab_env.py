from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from virtual_lab_validation_common import (
    check_deerflow_backend_env,
    check_deerflow_sync_ready,
    check_innovator_env,
    check_researcher_env,
    check_uv_available,
    install_uv,
    sync_deerflow_backend,
)


@dataclass(slots=True)
class BootstrapStepResult:
    section: str
    name: str
    status: str
    summary: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


SECTION_TITLES = {
    "command-availability": "Command Availability",
    "dependency-sync-readiness": "Dependency Sync Readiness",
    "repo-import-readiness": "Repo Import Readiness",
    "backend-environment-readiness": "Backend Environment Readiness",
}


def _result(section: str, name: str, status: str, summary: str) -> BootstrapStepResult:
    return BootstrapStepResult(section=section, name=name, status=status, summary=summary)


def _command_availability_step(*, verify_only: bool) -> BootstrapStepResult:
    ok, detail = check_uv_available()
    if ok:
        return _result(
            "command-availability",
            "uv",
            "ready",
            f"`uv` is available at {detail}.",
        )

    if verify_only:
        return _result("command-availability", "uv", "blocked", detail)

    succeeded, output = install_uv()
    return _result(
        "command-availability",
        "uv",
        "succeeded" if succeeded else "failed",
        output,
    )


def _dependency_sync_step(*, verify_only: bool, command_status: str) -> BootstrapStepResult:
    if verify_only:
        ok, detail = check_deerflow_sync_ready()
        return _result(
            "dependency-sync-readiness",
            "deerflow-backend-sync",
            "ready" if ok else "blocked",
            detail,
        )

    if command_status == "failed":
        return _result(
            "dependency-sync-readiness",
            "deerflow-backend-sync",
            "blocked",
            "Cannot sync Deer Flow backend because `uv` installation failed.",
        )

    if command_status == "blocked":
        return _result(
            "dependency-sync-readiness",
            "deerflow-backend-sync",
            "blocked",
            "Cannot sync Deer Flow backend because `uv` is not installed yet.",
        )

    succeeded, output = sync_deerflow_backend()
    return _result(
        "dependency-sync-readiness",
        "deerflow-backend-sync",
        "succeeded" if succeeded else "failed",
        output,
    )


def _repo_import_steps() -> list[BootstrapStepResult]:
    checks = [
        ("researcher-import", check_researcher_env),
        ("innovator-import", check_innovator_env),
    ]
    results: list[BootstrapStepResult] = []
    for name, probe in checks:
        ok, detail = probe()
        results.append(
            BootstrapStepResult(
                section="repo-import-readiness",
                name=name,
                status="ready" if ok else "blocked",
                summary=detail,
            )
        )
    return results


def _backend_environment_step(*, sync_status: str) -> BootstrapStepResult:
    ok, detail = check_deerflow_backend_env()
    if sync_status != "failed":
        return _result(
            "backend-environment-readiness",
            "deerflow-backend-env",
            "ready" if ok else "blocked",
            detail,
        )

    status = "failed" if ok else "blocked"
    if ok:
        detail = (
            "Deer Flow backend probe succeeded in the existing environment, but the latest "
            f"`uv sync` attempt failed. {detail}"
        )
    return _result(
        "backend-environment-readiness",
        "deerflow-backend-env",
        status,
        detail,
    )


def _run_bootstrap(*, verify_only: bool) -> list[BootstrapStepResult]:
    results: list[BootstrapStepResult] = []

    command_step = _command_availability_step(verify_only=verify_only)
    results.append(command_step)

    sync_step = _dependency_sync_step(
        verify_only=verify_only,
        command_status=command_step.status,
    )
    results.append(sync_step)
    results.extend(_repo_import_steps())
    results.append(_backend_environment_step(sync_status=sync_step.status))
    return results


def _grouped_results(results: list[BootstrapStepResult]) -> list[dict[str, object]]:
    grouped: list[dict[str, object]] = []
    for section, title in SECTION_TITLES.items():
        grouped.append(
            {
                "name": section,
                "title": title,
                "results": [result.to_dict() for result in results if result.section == section],
            }
        )
    return grouped


def _print_text(results: list[BootstrapStepResult]) -> None:
    print("Virtual Lab Environment Bootstrap")
    print("")
    for section, title in SECTION_TITLES.items():
        section_results = [result for result in results if result.section == section]
        if not section_results:
            continue
        print(title)
        for result in section_results:
            print(f"[{result.status}] {result.name}")
            print(f"  {result.summary}")
        print("")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install or verify the Virtual LLM Lab validation environment.")
    parser.add_argument(
        "--verify-only",
        action="store_true",
        help="Report current readiness without installing `uv` or syncing Deer Flow backend dependencies.",
    )
    parser.add_argument(
        "--install-uv",
        action="store_true",
        help="Deprecated compatibility alias. The default bootstrap flow already installs `uv` when needed.",
    )
    parser.add_argument(
        "--sync-deerflow",
        action="store_true",
        help="Deprecated compatibility alias. The default bootstrap flow already syncs Deer Flow backend dependencies.",
    )
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    results = _run_bootstrap(verify_only=args.verify_only)

    if args.format == "json":
        print(
            json.dumps(
                {
                    "sections": _grouped_results(results),
                    "results": [result.to_dict() for result in results],
                },
                indent=2,
            )
        )
    else:
        _print_text(results)

    if any(result.status in {"failed", "blocked"} for result in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
