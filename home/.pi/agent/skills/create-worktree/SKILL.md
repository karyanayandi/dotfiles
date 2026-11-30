---
name: create-worktree
description:
  Create or reopen a branch worktree in workmux, Herdr CLI, and Herdr Desktop.
  Also use to sync existing worktrees on demand.
---

# create-worktree

Detect the current host first. Apply the host-specific command rules below
before any inventory or lifecycle command. Use native Git worktrees in Herdr CLI
and Desktop. Use workmux only in tmux.

Read [shared lifecycle procedure](references/sync.md) first. Inventory and
reconcile before the action. Reconcile again after it. Execute the steps; do not
only print commands.

For sync only, run the reconciliation procedure without creating a branch.
Otherwise resolve the requested branch and base. Reuse its existing checkout. If
none exists, use the creation command for the detected host in the shared
procedure. Enroll the resulting checkout and reconcile.
