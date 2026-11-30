---
name: merge-pr
description:
  Merge a GitHub PR and retire its matching workmux and Herdr worktree after
  merge confirmation.
---

# merge-pr

Detect the current host first. Apply the host-specific command rules below
before any inventory or lifecycle command. Use native Git worktrees in Herdr CLI
and Desktop. Use workmux only in tmux.

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Resolve the exact PR URL and head OID. Match it to the enrolled checkout.
Inspect checks and merge policy. Run
`gh pr merge <url> --match-head-commit <oid>` with the agreed merge method.
Never bypass rules or request branch deletion. If already merged, skip the
mutation. Query PR state again. Pending auto-merge or merge queue is not MERGED:
leave all targets open. On MERGED run the retirement procedure, not a second
local merge.
