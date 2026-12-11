# Precedent: plan

The design is in [spec.md](spec.md). Each task is one commit: write the tests named first, watch them fail, write the code, run `make verify`, commit. Runtime code goes in `solution/`, tests in `tests/`, dev tools in `tools/`.

The order puts privacy before anything that can write, then reaches a real Haiku session as early as possible, because that is where the design is most likely to be wrong.

## Stage A. Nothing can leak

### 1. Plugin skeleton

- **Tests first:** every event in `hooks.json` starts its script and exits 0 with no output on a minimal input; unreadable input exits 0 silently, except the gate hooks, which refuse; session scratch is created, read and removed; stale scratch is swept; a traceback never prints input text.
- **Build:** `hooks/hooks.json`, one `sh` entry point, the event dispatcher, session scratch.
- **Done when:** `claude plugin validate solution` passes and an idle session creates nothing in the project.

### 2. Privacy gate: known values and shapes (P1, P2, P4)

- **Tests first:** ACP2 and ACP4; values found in nested `.env*` files and not in templates; parts of values; the skip list; reason codes never contain the text.
- **Build:** `.env` reader, normaliser, shape patterns, `gate(text)`.

### 3. Privacy gate: spans (P3, P5)

- **Tests first:** the generated cases of ACP3, seeded; the ordinary-rules list of ACP6; ACP5.
- **Build:** credential words, linking frames, pointer and description forms, the stored credential form.
- **Done when:** nothing leaks and no ordinary rule is refused. If both cannot hold, nothing leaks.

### 4. Rule store

- **Tests first:** a rule round-trips through its file; quotes, colons and newlines cannot break the frontmatter; a failed gate leaves no file and no temporary file; ending archives with all four fields; a hand-edited file is read as it is; links out of the project are refused.
- **Build:** read, write, end, archive, `state.json`.

### 5. Privacy scan

- **Tests first:** ACP7; a hit in a rule, an archive, scratch and a gated `CLAUDE.md` line is removed; other `CLAUDE.md` lines are untouched byte for byte; only a code and a date remain.
- **Build:** the scan at `Stop`, `SessionEnd` and `SessionStart`.

## Stage B. It remembers, on Haiku

### 6. The `remember` skill

- **Tests first:** the argument line parses in any order and with parts missing; a refused call says why without the value; an accepted call writes one file; a call with no arguments writes nothing; the skill file sets only `name` and `description`.
- **Build:** `skills/remember/SKILL.md`, the `Skill` gate and writer.

### 7. Deriving scope, end and reason

- **Tests first:** a table of sentences and expected fields: paths, folder words that exist or not, "until X is merged", "rest of today", "until Friday" across a week's end, "because" clauses, none of them; a task scope becomes a moment rule; the reason is never invented.
- **Build:** the three derivations.

### 8. Capture note, detection and the question

- **Tests first:** strong, weak and non-matches, including "Use ruff for formatting." and "Don't use X here, ever."; pasted, quoted, code and question text is skipped; the question comes once, not after a `remember` that covers it, and not while `stop_hook_active`; a statement that fails the gate is not quoted; size budgets.
- **Build:** `UserPromptSubmit` note, detector, `Stop` question.

### 9. Eval runner and the first scenarios

- **Tests first:** the runner's own logic with a fake `claude`: wordings × tries × models, plugin and control arms, file and command checks, the leak check over project and data folder, pass counts.
- **Build:** `tools/evals/`, `make evals`, scenarios for job 1, privacy and quiet sessions.
- **Checkpoint:** run on Haiku. Below 8 of 9 on job 1, fix tasks 6 to 8 before going on. Nothing later matters if capture fails.

## Stage C. It acts at the right moment

### 10. Ban matchers

- **Tests first:** a table of ban sentences against actions that must and must not match: every row in spec job 6, trailing slash folders, flag variants and clusters, compound commands, loops, `bash -c`, "edit Y instead", "Y, not X"; a ban with no matcher is reported.
- **Build:** ban compiler, shell parsing, matchers.

### 11. Enforcement

- **Tests first:** a file ban denies at once; a command ban reminds, then denies, and runs neither time; reading is allowed; an override must be in the current prompt; `CLAUDE.md` bans count only when explicit; budgets; an internal error allows the action.
- **Build:** the `PreToolUse` hook, break counts, scenarios for job 6.

### 12. Delivery

- **Tests first:** a prompt naming the scope gets the rule and others do not; an unseen scoped rule stops the first write once; a read marks it seen; compaction resets; ranking and budget; project-wide rules are not repeated.
- **Build:** prompt and deny delivery, moment rules, scenarios for job 3.

### 13. Ending rules

- **Tests first:** a passed date ends and announces; today's does not; a reported event reaches Claude, an unrelated prompt does not; `end` archives; a merged branch is offered and never acted on alone.
- **Build:** the `end` skill, date and event checks, scenarios for job 2.

**Checkpoint:** run all scenarios so far on Haiku, then Sonnet. Ask the owner for held-out counts.

## Stage D. It stays clean and learns

### 14. One instruction per topic

- **Tests first:** same topic as a rule, as a `CLAUDE.md` line, same meaning, different topic; the refusal shows the old text and comes once; the second call replaces and archives; an Edit adding a second line on a topic is refused once.
- **Build:** topic table, comparison, the instruction-file gate, scenarios for job 5.

### 15. Lessons

- **Tests first:** pairs of command runs and whether they make a lesson: env prefix, lone `.`, changed folder, missing step, runner family, other tool, edit in between, search with exit code 1, interrupt, secret in a command.
- **Build:** outcome tracking, pairing, the question, scenarios for job 4.

### 16. Stale lines

- **Tests first:** file deleted, file renamed, script removed from `package.json`, file that never existed, file to be created, no git; one proposal per line per session.
- **Build:** the check at session start and after moves, scenarios for AC2b.

## Stage E. Hand-in

### 17. Full run and tuning

- **Tests first:** each failure found becomes a unit test or a new wording before its fix.
- **Run:** every scenario, both models, 3 wordings × 3 tries, with controls; then held-out counts; then `./try-plugin` by hand on an unfamiliar public repo.

### 18. README

- **Tests first:** `./check` has no FAIL; every path the README says is written matches spec section 9.
- **Write:** what it does, how to install it, what it writes where, what it cannot do.

## If time runs short

Cut in this order, from the top:

1. Stale lines: rename proposals (16). Keep flagging files that are gone.
2. Bans read from `CLAUDE.md` (11). Keep bans the person states.
3. Merged-branch evidence (13). Keep dates and reported events.
4. Moment rules (12). Keep path scopes, and store the rest project-wide.
5. Missing-step lessons (15). Keep changed commands.
6. Sonnet runs (17), since Haiku is the harder case. Keep one pass to confirm.
7. All of task 16.

Never cut: tasks 1 to 6, 8 and 9, the file ban deny, the quiet sessions, the README. Task 18 starts with a day to spare, whatever is unfinished: a missing README fails the hand-in.
