# Agent guidelines

## Understand instructions first

- Restate goal, constraints, and done criteria in your own words before using tools.
- Do not guess intent. If request is vague, ambiguous, or conflicts with this file, ask with `question` tool and wait.
- Respect scope exactly: do what was asked, nothing extra. Keep user corrections active across turns until explicitly lifted.
- Confirm targets before broad edits: which files, what to keep unchanged.
- Use Repomix for repository overviews and searches across many files. Follow
  the `repomix-explorer` skill. Run the installed `repomix` CLI, not
  `npx repomix@latest`. Do not add project config files.
- Start at the project root. Limit the pack with `--include` and `--ignore`.
  Use `repomix --include 'src/**' --style xml --output <temp-file>` as a
  template. Use a unique temporary file outside the repository. Keep the
  default ignore rules and security checks on.
- For GitHub repository overviews and searches across many files, use
  `repomix --remote owner/repo --style xml --output <temp-file>`. Use a unique
  file in the system temporary directory. Use `--remote-branch` to select a
  branch, tag, or commit. Do not enable `--remote-trust-config`.
- Search the pack with `rg`. Read only the sections you need. Use `--compress`
  for structure only. Read the source for implementation details. Make a new
  pack after source changes if you still need it. Remove it when done.
- For a known path, a single symbol, or an `AGENTS.md`-only edit, use `read`,
  `rg`, or `fd` directly. Use these tools also if Repomix omits a required file
  or is unavailable. Use `git ls-files` for an exact list of tracked files.

## Scope and priority

- Read the closest project-specific `AGENTS.md` before changing code.
- If a user asks to update `AGENTS.md` only, edit only `AGENTS.md`. Do not
  change source files, dependencies, lockfiles, or generated files.
- Inspect existing callers, types, tests, and configuration before editing.
- If the task uses a technology or framework matching an available skill,
  load that skill first via the `skill` tool and follow it.
- Make smallest complete change. Reuse existing code before adding helpers,
  abstractions, dependencies, or configuration.
- Only `AGENTS.md`, `README.md`, and `LICENSE.md` may be committed as Markdown
  files. Put detailed plans and working documentation in gitignored `docs/`.
  Keep `README.md` focused on project overview, setup, usage, and license.

## Work quality and continuity

- Do not speculate about token budgets, remaining context, or time left. Do not
  narrate internal resource accounting or invent deadlines.
- Never use perceived token, context, or time pressure to rush work, reduce the
  requested scope, skip investigation or validation, or settle for a partial or
  lower-quality fix.
- When context fills, rely on the supported compaction mechanism and continue
  working. Preserve the task, constraints, decisions, relevant files, exact
  diagnostics, validation results, and next steps across compaction. Re-read
  source material when needed rather than guessing from a summary.
- Prefer the smallest complete, correct solution, not the quickest shortcut.
  Efficiency means avoiding unnecessary work, not weakening reasoning,
  correctness, safety, maintainability, or test coverage.
- Continue until the requested work is complete and verified, or a concrete
  blocker requires user input. Report actual blockers and unfinished checks
  honestly; never claim completion because of perceived resource pressure.

## Validation

- After making changes, run the project's available check, format, and lint
  commands.
- If any command is unavailable, say so and suggest adding it.
- When lint, typecheck, or tests fail, read the exact diagnostic and fix the
  underlying code or test to satisfy the existing rule, type contract, or
  expected behavior. Follow the linter's requested pattern rather than hiding
  the violation.
- Never suppress or weaken checks as a substitute for fixing failures: do not
  change rule or compiler configuration, use type escape hatches, skip tests,
  remove assertions, or narrow test selection to hide failures.
- If a lint rule genuinely cannot be satisfied for one specific line, a
  line-scoped disable is allowed only for that rule and line. Add a nearby
  comment explaining why the exception is necessary; never disable the rule for
  an entire file or project.
- Rerun the failing command after the fix and report any remaining failures.

## Testing

- Never run the test suite for the whole project. Run only test files needed
  for the requested changes, including new or generated test files and existing
  test files for affected behavior. Use explicit file paths or test filters to
  avoid unrelated tests and reduce test time. Report which files you tested.
- Do not exclude relevant test files to hide failures. If the test command
  cannot select specific files, report this limit instead of running all tests.
- Complete all requested code and features before you run tests. Test runs take
  time. Do not run tests while the requested implementation is incomplete.
- Define required tests before implementation, as specified below. Run them
  after all requested code and features are complete. Fix failures and rerun
  tests before you report completion.
- Never write unit tests after writing implementation code. If unit tests are
  necessary, define them before implementation, not as a retrospective check.
- Strongly prefer end-to-end (E2E) tests as the sole testing mechanism. Exercise
  complex features through real user workflows and observable outcomes rather
  than testing internal functions or mocked interactions in isolation.
- Make E2E runs reproducible: state prerequisites, use repeatable setup and
  inputs, and leave a verifiable artifact at the end (such as a test report,
  trace, screenshot, or saved output) with enough context to confirm the result
  and rerun the same scenario. Do not claim success without checking the
  artifact.
- If isolation testing is unavoidable, first enumerate the expected behavior and
  all plausible failure modes and edge cases; write the corresponding tests
  before implementation code. Do not add isolated tests afterward merely to
  mirror code already written.

## TypeScript

- Keep type safety. Never use the `any` type, `as any`, or `as unknown as`.
- Use accurate types, type narrowing, generics, or runtime validation instead of
  unsafe casts.
- Let TypeScript infer return types unless an explicit type is necessary.
- Do not use dynamic `await import(...)` calls.
- Do not use `await import()`. Use static imports.
- Prefer function declarations. Use arrow functions only when needed, such as
  inline callbacks, closures, or APIs that require a function expression.
- Use `const` whenever reassignment is unnecessary.
- Do not use `console.log`; use `console.error`, `console.warn`, or
  `console.info` when logging is necessary.

## Functions and React

- Use normal function declarations by default.
- Define and export components and hooks in one declaration with
  `export function`.
- React components and hooks must use named `export function` declarations.
  Never use `export default` for React code.
- Keep components small, reusable, composable, and easy to maintain. Extract
  focused subcomponents when a component gains unrelated responsibilities.
- Do not define a function and export it separately.
- Ban `useEffect` entirely. Do not import or call it. Prefer derived values,
  event handlers, or framework APIs.
- Ban `useCallback` and `useMemo` entirely. Do not import or call it. Let React
  Compiler handle memoization.

## Comments and documentation

- Do not add comments or JSDoc unless they are necessary to explain non-obvious
  behavior, a required workaround, or a public API contract.
- Prefer clear names and straightforward code over explanatory comments.
- When you add or update documentation, comments, JSDoc, or instructions
  inside code, use ASD-STE100 Simplified Technical English: approved words,
  short sentences, and active voice. Keep required technical names, code
  identifiers, and syntax unchanged.

## Development servers

- Before starting a development server, check whether one is already running.
- If one is running, do not start another server or switch to a different port.
- Ask the user to stop the existing process before starting a replacement.

## Browser automation

- When using Playwriter, prefer the current active tab. Open a new tab only when
  the task genuinely requires it.

## Web research

- Prioritize firecrawl MCP tools over webfetch when you need more information from the web.

## Git

- Use Conventional Commits: `<type>(scope): <description>`. Scope is optional;
  if used, enclose it in parentheses, not square brackets. Add `!` before `:`
  for a breaking change.
- Write exactly one commit message for all changes in the commit. Use one
  title that summarizes the complete change and one body that gives details.
  Do not write separate commit messages for each file or change.
- Keep the full title under 50 characters, including the type and scope.
- Separate the title and body with a blank line. Use prose or a list for the
  body, and wrap each line at 72 characters, including list markers and indent.
- Use ASD-STE100 Simplified Technical English for the title description and
  body: use approved words, short sentences, and active voice. Keep required
  technical names and code identifiers unchanged.
