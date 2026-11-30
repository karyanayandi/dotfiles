---
name: merge-worktree
description:
  Merge a local topic worktree and clean up its workmux target and both Herdr
  views.
---

# merge-worktree

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Identify the topic handle and the destination branch. Check for an open linked
PR; use merge-pr instead if the requested operation is a GitHub merge. Apply
retirement safety checks before running
`workmux merge --cleanup --into <base> <handle>` from the primary checkout. Keep
hooks enabled. On conflict or failure report the state and leave the Herdr views
intact. After success verify the checkout is gone and retire its views.
