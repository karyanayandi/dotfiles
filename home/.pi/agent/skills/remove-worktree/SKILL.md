---
name: remove-worktree
description:
  Remove a topic checkout and its workmux and Herdr views without merging.
---

# remove-worktree

Read [shared lifecycle procedure](../create-worktree/references/sync.md) first.
Inventory and reconcile before the action. Reconcile again after it. Execute the
steps; do not only print commands.

Identify the exact checkout. Apply retirement safety checks. From the primary
checkout run `workmux remove --keep-branch <handle>`. Keep the branch unless
deletion was explicitly requested and its commits are safe. Do not close a
remote PR implicitly. Verify the checkout is gone and retire its views.
