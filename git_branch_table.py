"""List local Git branches with their tip dates and upstream status."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import subprocess


REF_FORMAT = "%00".join((
    "%(refname:lstrip=2)", "%(objectname)", "%(committerdate:iso-strict)",
    "%(HEAD)", "%(upstream:short)", "%(upstream:track)",
))


@dataclass(frozen=True)
class Branch:
    name: str
    sha: str
    committed_at: str
    current: bool
    upstream: str | None
    tracking: str | None


def run_git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "--no-pager", *args], cwd=repo, capture_output=True,
        encoding="utf-8", errors="replace",
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Git exited with an error")
    return result.stdout


def list_branches(repo: Path) -> list[Branch]:
    output = run_git(
        repo, "for-each-ref", "--sort=refname", "--sort=-committerdate",
        f"--format={REF_FORMAT}", "refs/heads/",
    )
    branches = []
    for line in output.split("\n"):
        if not line:
            continue
        name, sha, date, head, upstream, tracking = line.split("\0")
        branches.append(Branch(name, sha, date, head == "*", upstream or None, tracking or None))
    return branches


def render_table(branches: list[Branch]) -> str:
    rows = ["HEAD\tBranch\tCommit\tCommitted at\tUpstream\tTracking"]
    for branch in branches:
        cells = (
            "*" if branch.current else "", branch.name, branch.sha[:12],
            branch.committed_at, branch.upstream or "", branch.tracking or "",
        )
        rows.append("\t".join(cells))
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="git-branch-table", description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."), help="directory containing a Git repository")
    parser.add_argument("--format", choices=("table", "json"), default="table")
    args = parser.parse_args(argv)

    try:
        branches = list_branches(args.repo)
    except (OSError, RuntimeError) as error:
        parser.exit(2, f"git-branch-table: {error}\n")
    print(json.dumps([asdict(branch) for branch in branches], indent=2)
          if args.format == "json" else render_table(branches))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
