# Shared lifecycle procedure

## Detect the current host first

Run this read-only probe in the invoking terminal, before checking services.
Report the result. An installed binary or running server does not identify the
caller.

```sh
if [ -n "${TMUX:-}" ] && [ -n "${TMUX_PANE:-}" ] && tmux display-message -p -t "$TMUX_PANE" '#{pane_id}' 2>/dev/null | grep -Fxq -- "$TMUX_PANE"; then
  printf '%s\n' tmux
elif [ -n "${HC_TERMINAL_ID:-}" ] && herdr-app ls | jq -e --arg id "$HC_TERMINAL_ID" 'any(.spaces[]?.tabs[]?.terminals[]?; .terminal == $id)' >/dev/null; then
  printf '%s\n' herdr-desktop
elif [ "${HERDR_ENV:-}" = 1 ]; then
  printf '%s\n' herdr-cli
elif [ -n "${HC_TERMINAL_ID:-}" ]; then
  printf '%s\n' herdr-core-unverified
else
  printf '%s\n' other
fi
```

A validated tmux pane takes precedence when tmux runs inside Herdr. For
conflicting inherited markers or an unverified host, ask which frontend to
target before changing views. Never start tmux to detect it.

## Select commands for this invocation

Select one checkout backend for this invocation. Never invoke or probe workmux
from Herdr, including sync-only runs and PR cleanup.

- **tmux:** Use `workmux list --json` for handles. Create with
  `workmux add -b --base <base> <branch>` or `workmux add -b --pr <url>`. Merge
  with `workmux merge --cleanup --into <base> <handle>`. Remove without merging
  with `workmux remove --keep-branch <handle>`. Keep hooks enabled.
- **Herdr CLI or Desktop:** Use native Git. Reuse the canonical checkout for the
  exact branch from `git worktree list --porcelain`. Otherwise select an unused
  sibling path outside the repository. For an existing local branch use
  `git worktree add -- <path> <branch>`; for a new branch use
  `git worktree add -b <branch> -- <path> <base>`. For an existing PR, verify
  its head repository, ref and OID with `gh pr view`; fetch that head from the
  verified remote and confirm its OID. Use that commit as the base for a new
  local topic branch. Do not overwrite a divergent local branch.
- **Native retirement:** From a surviving checkout use
  `git worktree remove -- <absolute-path>` after the safety checks below. Keep
  the branch. For local merge, verify the destination checkout is clean and on
  the requested base, then run `git -C <destination> merge <verified-topic-oid>`
  using the agreed merge policy. Verify ancestry before removing the topic
  checkout. On conflict or failure leave the checkout and views intact.
- **Other shells:** Do not assume tmux. Offer headless Git operations or ask
  which frontend to use. For all hosts, reconcile only verified reachable
  targets. Defer inactive frontend actions in the ledger for a later invocation
  in that frontend. Never treat an absent server as proof that its targets were
  removed.

## Inventory and ownership

- Run from the target repository. Resolve its primary checkout and absolute
  common Git directory with Git. Read `git worktree list --porcelain` on every
  host. Match canonical paths and full branch refs, not directory names. Never
  retire the primary checkout, a locked checkout, or a detached worktree
  implicitly.
- Keep a local JSON ledger at
  `<absolute git common directory>/herdr-workmux.json`. Store the checkout path,
  branch, optional tmux-side workmux handle, last verified head, optional exact
  PR URL and PR head repository/ref/OID, Herdr session name and workspace ID,
  Desktop instance and space ID, and pending actions. Serialize updates with a
  repository-local lock. Replace the file atomically. Save intent before each
  mutation and observed IDs immediately afterward. Never store credentials. If
  the ledger is corrupt or another run holds the lock, stop rather than
  guessing.
- Scope Herdr workspace IDs to the invoking CLI session. Scope Desktop space IDs
  to the verified Desktop instance. Do not select a last-focused or default
  session as a substitute.

## Reconcile on every invocation (including sync only)

1. Compare the ledger with the Git inventory. Enroll newly found local topic
   checkouts in this repo; ignore bare branches until creation is explicitly
   requested. Never adopt someone else's workspace by label alone. For untracked
   prior PRs, check the exact head repository and branch and match the checkout
   HEAD; require confirmation for ambiguous history. Store the exact PR link
   once resolved. If GitHub is unavailable, skip PR-based retirement.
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
3. Reuse verified views. Ask before adopting an unrelated view with the same
   path. Repair only the selected host:
   - tmux: open a missing target with `workmux open <handle>`.
   - Herdr CLI: use `herdr workspace list` and
     `herdr worktree open --cwd <primary-path> --path <checkout-path> --label <repo:branch> --no-focus`
     on the inherited socket.
   - Desktop: use `herdr-app ls` and
     `herdr-app do space.new --name <repo:branch> --folder <checkout-path> --focus false`.

   Pass each placeholder as one argument. Re-list after each creation and verify
   exactly one matching new ID. If identity is unclear, leave it pending rather
   than creating another.

4. For an enrolled checkout removed externally, verify its absence in Git and on
   disk. Retire only its recorded views. In tmux only, if a workmux target
   remains, use `workmux close <handle>` only if the handle still resolves to
   the recorded target. If it no longer resolves, report the orphan; never kill
   tmux by guessed name.

## Retirement and recovery

- Run cleanup from a surviving checkout and terminal. Inspect staged, unstaged,
  untracked, ignored valuable files, submodules, active panes, and running jobs
  before removing anything. If work or processes could be lost, leave cleanup
  pending and ask. Never force, use bulk flags, delete remote branches, or close
  a whole Herdr session or workspace group.
- For external or PR retirement, use the selected backend’s remove command only
  for the verified clean checkout. Preserve commits even after squash merges and
  PR closure. Verify checkout removal in Git. In tmux also verify target
  removal. If removal failed, keep its Herdr views. If a later retry finds the
  checkout already gone, do not repeat Git removal.
- Re-read live inventories. Verify recorded server/instance, object IDs, and
  ownership before each close. A matching name alone is insufficient; if IDs may
  have been recycled, ask. In Herdr CLI close only its owned workspace with
  `herdr workspace close <id>`. In Desktop close only its owned space with
  `herdr-app do space.close --id <id> --confirmed true`. Desktop close ends its
  terminals. If already absent, mark that side complete. Forget the record only
  after all owned targets are absent. Report Git/PR result, each frontend's
  state, and pending actions. Re-run any skill in sync-only mode to retry
  without repeating the original operation.
