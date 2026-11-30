---
name: merge-worktree
description:
  Merge a local topic worktree and clean up its workmux target and both Herdr
  views.
---

# merge-worktree

Detect the current host first. Apply the host-specific command rules below
before any inventory or lifecycle command. Use native Git worktrees in Herdr CLI
and Desktop. Use workmux only in tmux.

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Identify the topic checkout and destination branch. For a GitHub merge use
merge-pr instead. Apply retirement safety checks. Use the selected backend’s
local merge procedure. On conflict or failure keep the checkout and views
intact. Verify checkout removal before retiring its views.
