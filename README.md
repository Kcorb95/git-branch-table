# Git Branch Table

Review local branch tips by last commit date. The output shows the current
branch, tip ID, upstream, and the tracking status already known to Git.
Use it to plan branch cleanup or export a branch inventory.

Requires Python 3.10 or newer and Git. Run from a checkout.

```sh
python3 git_branch_table.py --repo ../project
python3 git_branch_table.py --repo ../project --merged main
python3 git_branch_table.py --repo ../project --unmerged main --format json
```

`--merged REV` includes branch tips reachable from the supplied revision.
`--unmerged REV` shows the other local branches. A squash merge leaves
the original tip outside the target branch's ancestry.

Output is tab-separated by default. Use `--format json` for full commit
IDs and boolean current-branch status. The command reads refs and tracking
data from the local repository. Invalid revisions and Git errors exit
with status 2.

Run the tests with `python3 -m unittest discover -s tests -v`.
