# Shared lifecycle procedure

Workmux owns Git checkouts and their tmux targets. Use its configured window or
session mode. Herdr CLI workspaces and Desktop spaces are separate objects. Open
the same directory in each. Do not use `herdr worktree create` or
`herdr worktree remove`: these compete with workmux for checkout ownership. Do
not copy tmux pane layouts or start a second coding agent by default.

## Inventory and ownership

- Run from the target repository. Resolve its primary checkout and absolute
  common Git directory with Git. Read `git worktree list --porcelain` and
  `workmux list --json`. Match canonical paths and full branch refs, not
  directory names. Never retire the primary checkout, a locked checkout, or a
  detached worktree implicitly.
- Keep a local JSON ledger at
  `<absolute git common directory>/herdr-workmux.json`. Store the checkout path,
  branch, workmux handle, last verified head, optional exact PR URL and PR head
  repository/ref/OID, Herdr session name and workspace ID, Desktop instance and
  space ID, and pending actions. Serialize updates with a repository-local lock.
  Replace the file atomically. Save intent before each mutation and observed IDs
  immediately afterward. Never store credentials. If the ledger is corrupt or
  another run holds the lock, stop rather than guessing.
- Use the current Herdr CLI session when its identity is known. From tmux, ask
  for the intended existing Herdr session on first use; persist its name. Target
  it explicitly with `herdr --session <name> ...`; never control the
  last-focused session by default. Use `herdr-app ls` for Desktop inventory. If
  either service is unavailable, record that side as pending and report how to
  resume. A connection error does not prove an action failed. Re-list before
  retrying.

## Reconcile on every invocation (including sync only)

1. Compare the ledger with the two Git/workmux inventories. Enroll newly found
   local topic checkouts in this repo; ignore bare branches until creation is
   explicitly requested. Never adopt someone else's workspace by label alone.
   For untracked prior PRs, check the exact head repository and branch and match
   the checkout HEAD; require confirmation for ambiguous history. Store the
   exact PR link once resolved. If GitHub is unavailable, skip PR-based
   retirement.
2. Check recorded PRs by URL with
   `gh pr view <url> --json state,headRefName,headRefOid,headRepositoryOwner,headRepository,baseRefName`.
   Before retirement check for newer commits, a different head repository/ref,
   reopened or replacement PRs, or a branch reused at the same path. On
   mismatch, stop retirement and report it. For a verified MERGED or CLOSED PR,
   use retirement below. For a local merge outside the skills, use
   `git merge-base --is-ancestor <topic-tip> <intended-base>` only with a known
   base and evidence the branch advanced since creation. Equal tips alone do not
   prove a merge. Ask if squash, rebase, or missing history makes the result
   ambiguous.
3. For each remaining live checkout, reuse an open workmux target; otherwise run
   `workmux open <handle>` once. Inspect `herdr --session <name> workspace list`
   and `herdr-app ls`. Reuse owned views with verified identity. If an unrelated
   view already matches the path, ask before adopting it. For missing views run
   `herdr --session <name> worktree open --cwd <primary-path> --path <checkout-path> --label <repo:branch> --no-focus`
   and
   `herdr-app do space.new --name <repo:branch> --folder <checkout-path> --focus false`.
   Pass each placeholder as one argument. Re-list after each creation and verify
   exactly one matching new ID. If identity is unclear, leave it pending rather
   than creating another.
4. For an enrolled checkout removed externally, verify its absence in Git and on
   disk. Retire only its recorded views. If a workmux target remains, use
   `workmux close <handle>` only if the handle still resolves to the recorded
   target. If it no longer resolves, report the orphan; never kill tmux by
   guessed name.

## Retirement and recovery

- Run cleanup from a surviving checkout and terminal. Inspect staged, unstaged,
  untracked, ignored valuable files, submodules, active panes, and running jobs
  before removing anything. If work or processes could be lost, leave cleanup
  pending and ask. Never force, use bulk flags, delete remote branches, or close
  a whole Herdr session or workspace group.
- For external or PR retirement, run `workmux remove --keep-branch <handle>`
  only for the verified clean checkout. Preserve commits even after squash
  merges and PR closure. Verify both worktree and tmux target removal. If
  removal failed, keep its Herdr views. If a later retry finds the checkout
  already gone, do not repeat Git removal.
- Re-read live inventories. Verify recorded server/instance, object IDs, and
  ownership before each close. A matching name alone is insufficient; if IDs may
  have been recycled, ask. Close only the owned CLI workspace with
  `herdr --session <name> workspace close <id>` and Desktop space with
  `herdr-app do space.close --id <id> --confirmed true`. Desktop close ends its
  terminals. If already absent, mark that side complete. Forget the record only
  after all owned targets are absent. Report Git/PR result, each frontend's
  state, and pending actions. Re-run any skill in sync-only mode to retry
  without repeating the original operation.
