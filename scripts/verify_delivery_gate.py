"""Hard delivery gate preventing unpushed competition commits or unbacked benchmark claims."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
from typing import Any, Mapping

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "competitions.json"

DEFAULT_REPO_MAP: dict[str, pathlib.Path] = {
    "kaggle-ple": pathlib.Path("/Users/jason/.gemini/antigravity/scratch/competitions-upgrade/m6-ple-verified-harness"),
    "open-agentic-web": pathlib.Path("/Users/jason/.gemini/antigravity/scratch/competitions-upgrade/open-agentic-web-hub"),
    "dark-factory-hackathon": pathlib.Path("/Users/jason/.gemini/antigravity/scratch/competitions-upgrade/band-dark-factory-exposure"),
    "kaggle-petfinder-ai-fur-good": pathlib.Path("/Users/jason/.gemini/antigravity/scratch/competitions-upgrade/petfinder-furgood"),
    "modelscope-2027": pathlib.Path("/Users/jason/.gemini/antigravity/scratch/competitions-upgrade/long-horizon-rsi-bench"),
    "cloud9-jetbrains-2026": pathlib.Path("/Users/jason/.gemini/antigravity/scratch/competitions/cloud9-baseline"),
}


def _git(repo: pathlib.Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def check_delivery_gate(
    data: Mapping[str, Any],
    *,
    repo_map: Mapping[str, pathlib.Path] | None = None,
) -> list[str]:
    """Return a list of delivery gate violations (empty means all checks passed)."""
    repos = dict(DEFAULT_REPO_MAP if repo_map is None else repo_map)
    violations: list[str] = []

    for item in data.get("items", []):
        iid = str(item.get("id", ""))
        status = str(item.get("status", ""))
        repo_url = str(item.get("repo_url", "") or "")
        notes = str(item.get("notes", "") or "")
        scope = item.get("factory_delivery_scope")
        commit_sha = str(item.get("factory_delivery_commit", "") or "")
        local_repo = repos.get(iid)

        # 1. No Unbacked Benchmark Claim Gate
        if "[Factory v2.1:" in notes and repo_url:
            if scope != "sandbox_only" and not commit_sha:
                violations.append(
                    f"UNBACKED_BENCHMARK_CLAIM: {iid} claims '[Factory v2.1:' without "
                    f"factory_delivery_commit or factory_delivery_scope='sandbox_only'"
                )
            elif commit_sha and local_repo and (local_repo / ".git").exists():
                chk = _git(local_repo, "cat-file", "-e", f"{commit_sha}^{{commit}}")
                if chk.returncode != 0:
                    violations.append(
                        f"MISSING_DELIVERY_COMMIT: {iid} references {commit_sha} not found in {local_repo}"
                    )

        # 2. No Unpushed Commits Gate for active non-frozen competition repos
        if status != "SUBMITTED_IN_REVIEW" and local_repo and (local_repo / ".git").exists():
            upstream = _git(local_repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
            if upstream.returncode == 0:
                ahead = _git(local_repo, "rev-list", "--count", "@{u}..HEAD")
                if ahead.returncode == 0:
                    try:
                        n_ahead = int(ahead.stdout.strip())
                    except ValueError:
                        n_ahead = 0
                    if n_ahead > 0:
                        violations.append(
                            f"UNPUSHED_COMMITS: {iid} ({local_repo.name}) is ahead of {upstream.stdout.strip()} by {n_ahead} commit(s)"
                        )

    return violations


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    violations = check_delivery_gate(data)
    if violations:
        print(f"DELIVERY GATE FAILED ({len(violations)} violation(s)):", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1
    print("DELIVERY GATE PASSED: 0 violations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
