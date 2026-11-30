---
name: create-pr
description:
  Publish a branch and create or reuse its GitHub PR with a synced workmux and
  Herdr worktree.
---

# create-pr

Detect the current host first. Apply the host-specific command rules below
before any inventory or lifecycle command. Use native Git worktrees in Herdr CLI
and Desktop. Use workmux only in tmux.

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Resolve the requested head repository, branch, and base. Use the create-worktree
procedure for that head if it has no checkout. Never publish the primary
checkout implicitly. Enroll the topic checkout and reconcile. Review the commit
range and diff; do not stage or commit unrelated edits. Push the agreed head to
its remote without force. Look for an open PR with the exact head repository,
head branch, and base. Reuse it or run `gh pr create` with explicit repository,
head, base, title, and body. Record and report the verified PR URL.
