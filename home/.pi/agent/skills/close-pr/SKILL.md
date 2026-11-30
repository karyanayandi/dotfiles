---
name: close-pr
description:
  Close a GitHub PR without merging and retire the linked workmux and Herdr
  checkout safely.
---

# close-pr

Detect the current host first. Apply the host-specific command rules below
before any inventory or lifecycle command. Use native Git worktrees in Herdr CLI
and Desktop. Use workmux only in tmux.

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Resolve the exact PR URL and verify its head. Match it to the enrolled checkout.
If OPEN, run `gh pr close <url>` without branch deletion. Verify CLOSED before
retirement. If already closed, resume retirement. Preserve the branch and its
commits. Do not close a newer PR for the same branch.
