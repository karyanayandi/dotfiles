---
name: remove-worktree
description:
  Remove a topic checkout and its workmux and Herdr views without merging.
---

# remove-worktree

Detect the current host first. Apply the host-specific command rules below
before any inventory or lifecycle command. Use native Git worktrees in Herdr CLI
and Desktop. Use workmux only in tmux.

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Identify the exact checkout. Apply retirement safety checks. Use the selected
backend’s remove command from a surviving checkout. Preserve the branch. Do not
close a remote PR implicitly. Verify checkout removal before retiring its views.
