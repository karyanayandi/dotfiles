---
name: create-worktree
description:
  Create or reopen a branch worktree in workmux, Herdr CLI, and Herdr Desktop.
  Also use to sync existing worktrees on demand.
---

# create-worktree

Read [shared lifecycle procedure](references/sync.md) first. Inventory and
reconcile before the action. Reconcile again after it. Execute the steps; do not
only print commands.

For sync only, run the reconciliation procedure without creating a branch.
Otherwise resolve the requested branch and base. Reuse its existing checkout. If
none exists, run `workmux add -b <branch>` from the requested base checkout (or
pass `--base <ref>`). For an existing PR use `workmux add -b --pr <url>`. Read
the resulting handle and absolute path from `workmux list --json`. Enroll the
checkout and reconcile.
