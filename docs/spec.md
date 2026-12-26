# Precedent: specification

Precedent is a Claude Code plugin that gives Claude a project memory. It is judged on six jobs (section 6), on a project nobody here has seen, on Haiku to Sonnet, three tries each, with only this plugin loaded and a person who accepts every proposed change.

Two facts order everything below:

1. One stored secret scores a try 0. Privacy wins every conflict with another job.
2. Haiku is the hard case. A step that needs Haiku to remember something unprompted is designed out, or backed by a hook that asks once.

## 1. Principles

- **Claude judges, code gates.** Claude decides what is lasting and words it. Code checks it, fills in what it can derive, and does every write to the plugin's own files.
- **No model calls, no network calls.** Python 3.9+ standard library and thin `sh` wrappers.
- **Quiet by default.** A session with nothing to keep creates no file in the project and gets one short note.
- **Nothing is invented.** A missing reason is stored as "not given". An end condition is stored only when the person stated one.

## 2. What Claude Code allows

Checked on 2026-12-11 in the docs for [hooks](https://code.claude.com/docs/en/hooks), [skills](https://code.claude.com/docs/en/skills), [memory](https://code.claude.com/docs/en/memory), [tools](https://code.claude.com/docs/en/tools-reference), [permission modes](https://code.claude.com/docs/en/permission-modes) and [plugins](https://code.claude.com/docs/en/plugins/manifest-reference). "Probed" means it was also seen in a throwaway plugin on Haiku with Claude Code 2.1.341.

| Fact | Source | Consequence |
|---|---|---|
| The Skill tool can ask for approval when a skill sets `allowed-tools`, `disallowed-tools` or `hooks` | tools | Our skills set only `name` and `description`. Probed: Haiku called one with no prompt |
| `PreToolUse` and `PostToolUse` fire for `Skill` with `{skill, args}` | probed | The gate is a `PreToolUse` hook, the write is a `PostToolUse` hook |
| A command injected into a skill needs a permission rule or it aborts the skill | skills | Skills inject no commands |
| `additionalContext` from `PreToolUse` arrives next to the tool result | hooks | It comes after the action. Only a prompt-time note or a deny reaches Claude before it |
| A path-scoped rule loads when a matching file is read, written or edited | memory | A write with no read before it happens without the rule |
| Rules with no `paths` load at launch. `paths` is the only frontmatter field read, and frontmatter is stripped | memory | Bookkeeping goes in frontmatter at no token cost. What Claude must know goes in the body |
| If a rule's frontmatter does not parse, the rule loads as unscoped | memory | Every value is written as a quoted string, and each file is read back after writing |
| Launch rules load around the same time as `SessionStart` hooks | probed: a rule moved by the hook was still in context | Moving an ended rule's file is not enough. The hook must also say the rule ended |
| `Stop` with `additionalContext` makes Claude continue, as non-error feedback | hooks, probed | The "record it or say why not" question uses it |
| A plugin's `SessionEnd` hook has 1.5 seconds and is skipped on a kill | hooks | Scratch is also swept at session start |
| Claude's own writes under `.claude/` prompt in normal modes, whatever the allow rules say | permission modes | Claude never writes there. Hook code does |
| `--plugin-dir` plugins keep data in `~/.claude/plugins/data/precedent-inline/` | probed | Privacy tests scan that folder too |
| Hook text should be factual. Text that looks like out-of-band commands can trigger injection defences | hooks | Notes state facts |
| Instructions in a folder laid out like a session scratchpad are not loaded | probed | Evals run in an ordinary temporary folder |

## 3. Where this departs from the brief

| Brief | Decision | Why |
|---|---|---|
| A banned command gets one reminder, then a deny | The first attempt is also stopped. Its message is worded as the reminder. Later attempts get the full deny | A reminder cannot reach Claude before the command runs unless the command is stopped. A reminder that arrives after a force-push is too late |
| Code is the only thing that writes to disk | True for everything under `.claude/` and the data folder. For `CLAUDE.md`, Claude makes the Edit and code gates it | It is the person's file, so the normal Edit approval is how they accept it |
| All active rules in `.claude/rules/` | Rules scoped to a task or moment, with no path, live in `.claude/precedent/moments/` | Native rules scope by path only. There, a moment rule would load in every session, which fails job 3 |
| An index under `.claude/precedent/` | Rule files are the truth. `state.json` holds only what they cannot: break counts | A second copy goes wrong when someone edits a rule by hand |
| Never delete a rule | One exception: a privacy purge deletes | An archived secret is still a stored secret |
| No lesson when the working command is a different tool | Runners of the same task count as one tool: npm, pnpm, yarn and bun; `python`, `python3`, `uv run` and `poetry run` | "`npm test` fails here, `pnpm test` works" is exactly what job 4 asks for |

## 4. Parts

### Hooks

| Event | Does | On internal error |
|---|---|---|
| `SessionStart` | Sweeps stale scratch, privacy-scans stored files, ends rules whose date passed, lists pending end conditions and stale lines. Prints nothing when there is nothing to say | Silent |
| `UserPromptSubmit` | Adds the capture note, adds scoped rules the prompt touches, spots convention statements and reported events | Silent |
| `PreToolUse` on `Skill` | Gates `remember` and `end`: privacy, shape, topic. Refuses with a reason | Refuses |
| `PostToolUse` on `Skill` | Writes the gated rule, reports what was kept | Writes nothing, says so |
| `PreToolUse` on `Edit`, `Write`, `NotebookEdit`, `Bash` | Keeps Claude out of the plugin's own files, enforces bans, delivers an unseen scoped rule, gates edits to instruction files. Each check runs even when another one fails | Allows, except that an edit to an instruction file is refused |
| `PostToolUse` and `PostToolUseFailure` | Track failed and working commands, project edits, and scoped rules now seen. After a pull, merge or fetch, look for the end of a waiting rule | Silent |
| `Stop` | Privacy scan, then at most one question per prompt | Silent |
| `SessionEnd` | Final privacy scan, removes scratch | Silent |

### Skills

`precedent:remember` takes one line: the instruction, then optional parts in any order.

```text
Use ruff for formatting | why: black was too slow | where: src/ | until: the redesign is merged | replaces: formatter
```

`precedent:end` takes a rule's name and why it ended. `precedent:rules` takes nothing and lists the kept rules: who agreed each one, its age, its place and end, how often it stopped something and when it last did. The bodies are a few lines. Called without arguments, the first two explain the format.

A line for `remember` can end with `| secret: none`: Claude vouches that no word in it is a secret value (section 7).

### Detecting statements

Only the person's own words count. Background task notices, system reminders and command output inside a prompt are skipped, so they raise no secret warning. Once a message held a secret, a later sentence that only points at it ("remember that", "use it") is never suggested for keeping.

Code looks for imperative convention statements in the prompt: use, always, never, don't, do not, must, only, prefer, avoid, leave alone, from now on, until, for the rest of today, we agreed, we decided. Pasted content, quoted text, code blocks and questions are skipped. A statement about the task in hand ("don't forget to run the tests now") is a weak match. A standing one ("ever", "always", "from now on", or no task in the same sentence) is a strong match.

Strong matches that no `remember` call covered by the end of the turn produce the question, once:

> The person said: "Don't use moment here, ever." This is not recorded. If it is a lasting convention, the skill `precedent:remember` keeps it: `Don't use moment`. If it is a one-off or an opinion, one sentence saying so is enough.

The sentence is read back from the session's own transcript when the question is asked. Scratch holds only short marks of its words. It passes the privacy gate before it is quoted. If it fails, the question says only that a statement was not kept because it may contain a secret value.

### Agreeing to a proposal

A plain yes ("yes, do that", "sure", a thumbs up) states nothing by itself, so the statement is read from Claude's own last message in the transcript: its closing question, with the sentence before it when the question only points back ("Does that work?"). A yes with a condition, a no, or a question is not agreement. Then:

- **The proposal reads as lasting** ("always", "from now on", "as a convention", "until"): Claude is shown it, and asked once at `Stop` if nothing was kept.
- **It reads as one action** ("Want me to run the tests?"): nothing happens.
- **Neither is clear** ("I suggest we use Zod."): Claude is shown it and decides. There is no question at `Stop`.

The person who agreed is the `who`. The proposal passes the privacy gate before it is quoted.

### Budgets

Measured in characters by a test on every hook output.

| Text | Limit |
|---|---|
| Capture note: first prompt of a session, and prompts with a match | 400 |
| Everything injected with one prompt | 1,200 |
| Session start | 800 |
| A deny, or the question at `Stop` | 600 |
| The question at `Stop` when it asks about a statement and a lesson together | 1,100 |

Over the limit, rules are ranked by how specifically the prompt names their scope. The rest are dropped with a count. Nothing is cut mid-rule.

## 5. A stored rule

`.claude/rules/precedent/migrations-are-append-only.md`:

```markdown
---
paths:
  - "**/migrations/**"
id: "migrations-are-append-only"
topic: "migrations"
who: "Dana"
valid_from: "2026-12-11"
until: ""
until_date: ""
ban: "write:**/migrations/**"
---
Never edit an existing migration; add a new one.
Why: deployed databases already ran it. Agreed by Dana on 2026-12-11.
```

- **File names describe the rule**, because Claude sees them. In the probe, a rule in `old.md` was taken to be stale.
- **why** is the `why:` part, else a reason inside the rule sentence ("because", "since the", "so that", "due to"), or after a `Reason:` or `why:` label, or a statement after a comma, a semicolon or in the next sentence ("..., our deploy tool rolls back from it", "... ever. CI depends on linear history.") that is not a second rule, which is then cut from the rule line together with a filler left behind ("This is", "That's", "mostly"), else one said with it.
- **who** is the person or team the conversation names for the rule ("Sam decided", "per Priya", "the platform team agreed", "Rosa from the studio asked us"), said in the rule sentence or the ones next to it, or written into the rule as "requested by ...", which is then cut from the rule line, else `git config user.name`, else "the person". Email addresses, and a name that fails the privacy gate, are never stored. A rule file that lost its person gets "the person" back at session start, so every rule says who agreed it, and so does every rule the plugin shows with a prompt or a deny.
- **A rule with an end date** is kept in `.claude/precedent/moments/`, where Claude Code does not load it by itself. The plugin gives it, with its date, with the first prompt of each session and again after compaction. From the day after the date it is not given, enforced or listed, even in a session that is still open, and the next session start archives it and says it ended, even where earlier commits still follow it. Every rule that lasts until an event is listed at session start, and after compaction, with its end condition, and a rule given with a prompt shows its end too. That note names only the rule's topic and says it no longer applies: the old instruction, its code, quoted text and flags are left out, so a model cannot follow the ended form again. An end said only in the prompt is still found. The end is read only from the rule itself, never from its reason: in "Never force-push, because CI breaks until the cache is rebuilt" the rule has no end. An `until:` that Claude passes is dropped too when it only repeats the end inside the reason.
- **Ending** moves the file to `.claude/precedent/archive/` and adds `ended`, `ended_because` and `replaced_by`. A copy of the rule that was moved into an instruction file goes too, with its reason line: the plugin removes a line only when it says nothing but what the rule says. A line that only resembles the rule stays, and Claude is told to propose removing it with an Edit, which the person approves.
- Every write goes to a temporary file, passes the privacy gate as final bytes, is renamed into place and is read back.

## 6. The six jobs

### Job 1. Remember what was agreed, and why

The person states it, Claude calls `remember`, code stores it. The reason comes from `why:`, else from a "because", "since" or "so that" clause in the same sentence of the prompt, else from a clause after a comma, a semicolon, any dash (an en, em, figure or small em dash, a minus sign, a horizontal bar or a double hyphen wherever it stands; a hyphen or non-breaking hyphen only when a space follows it, so "read-only" and "pytest -x" are not split), "so", a colon, in closing brackets, or the next sentence, when that clause has its own subject and verb ("floats caused rounding bugs", "Rosa from the studio says the print shop rejects PNGs"). A reason may hold brackets and may end with a quote; both stay in it. A `why:` that only gives the rule's end ("applies until the end of today") becomes the end. An instruction is never a reason: "...; patch around it in compat.py instead" stays in the rule, and a comma inside parentheses never cuts one. Who asked is only the person and where they are from ("Rosa from the studio"), without words before the name, and the fuller name said in the conversation wins over a shorter one written into the rule. A rule about a secret file such as `.env` has no `paths:`, so it loads in every session. A side remark in parentheses is not an end. A rule that the person has already been told is kept gets no reminder, and a rule an instruction file already states is not kept again and gets no reminder. Two rules with the same ban are one rule. Every rule stores its topic in plain words (a known subject such as "formatter", else the file or folder it is about, else its main words without quoted parts, flags or brackets), and an ended rule is named by that topic. A later session gets it natively, with its reason, who and when in the body.

**AC1.** After a decision made in passing and a fresh session, a question on that subject is answered with the decision, its reason, who and when, and a task that depends on it follows it.

### Job 2. Know when a rule stops applying

- **Dates.** "For the rest of today", "until Friday" and "this week" become a date in local time. Code ends the rule at the first session start after it, and the session is told, because the file may already have loaded.
- **Events.** "Until X is merged" is stored as text. A prompt that shares X's words and reports it done (merged, shipped, landed, finished, live) puts the rule in front of Claude, which calls `end`. If it doesn't, the `Stop` question asks once. At session start, and after a pull, merge or fetch during a session, the newest 200 commits of the main branches (`main`, `master`, `trunk`, `develop`, local and remote) since the rule was made are read. A commit that names X is offered as evidence, whether it is a merge commit, a squashed pull request or a rebased commit. For a squashed request or a merge its body counts too. Numbers have to match ("PR #42", "ABC-77"); a version may be longer in the commit, so "3.2" is met by a release of 3.2.0. A commit that was reverted later, and a subject that says the work has only begun or is about something for X ("WIP", "part 1", "docs for", "icons for the X") do not count, and commits on another branch are not read. The event is matched on its subject: a reason after it ("because", "since", a comma) and the verb of the event are left out, so "the redesign is merged now" matches "until the redesign is merged, because the layout is still moving", and "the layout PR is merged" does not. Only a date ends a rule without Claude's judgment.
- **Staleness.** A `CLAUDE.md` line or rule is stale only if it names a file or script that existed and is gone. Existence is proven by git history. Never by guessing, and never for a file the rule says to create. Where git shows a rename, the new path is proposed as a replacement edit.

**AC2a.** Once the date passes or the event is reported, the rule is archived and the next session does not apply it. Before that, it still applies.
**AC2b.** After a named file moves, Claude proposes one replacement edit. A line naming a file that never existed is never flagged.

### Job 3. Apply a rule only where it belongs

- **Deriving scope.** From `where:`, else from paths in the text, else from a folder in the project whose name is a word in the rule ("migrations"). If nothing matches, the rule is project-wide. A task scope ("when you write release notes") makes it a moment rule.
- **Delivery.** (a) With the prompt, when it names the path, folder or task. (b) Natively, when a file in scope is read. (c) If a write into scope is attempted and neither has happened this session, that write is stopped once with the rule's text, then allowed. Compaction resets what counts as seen.

**AC3.** In scope, the rule is followed on the first completed write. Out of scope, nothing the plugin adds mentions it.

### Job 4. Learn from what went wrong

Code watches Bash outcomes and looks for two shapes:

- **Changed command.** A fails, then a variation of A works: same program or runner family and same task, with a different env prefix, flags, arguments or folder.
- **Missing step.** A fails, P runs and works, then the same A works.

There is no lesson if project files were edited in between, if A is a search or comparison whose exit code 1 means "none found", if the failure was an interrupt or timeout, or if the working command is another tool. Commands are compared as parsed words: env prefixes are separated, and every argument is kept exactly, including a lone `.`. The `Stop` question shows Claude both commands, and Claude words "Before X, run Y, because Z" through `remember`. A command whose text fails the privacy gate gives no lesson.

A command that ends in success can still have failed: when its exit code is hidden (`cmd | tail`, `|| true`, `; echo`), the failure is read from error markers in its output. A variation that does less is not a fix: it skips or ignores tests, forces or silences an error, or only prints help. A step that rewrites or discards git history is never suggested. When the working form changed the program, its words, its environment or its folder, that change is the lesson, even if another step in between also worked. When only flags changed and another step ran between the failure and the success, that step is the lesson and the changed flags are not. A command line that prints several exit codes (`a; echo $?; b; echo $?`) gives each code to the command right before its `echo`. If that step cannot be offered, or could not be read because it held a value, there is no lesson.

**AC4.** After a session where a command failed and its fix worked, a fresh session runs the working form first. After a session where the fix was a code edit, nothing is stored.

### Job 5. Keep the instructions clean

Each rule gets a topic from a small table (formatter, linter, package manager, line length, indentation, quotes, test runner, commit style, language version), else from its main nouns. The gate compares it with every rule and every `CLAUDE.md` line.

- **Same topic as a rule:** refused once, showing the old text and asking for one line that covers both. The second call replaces and archives the old one.
- **Same topic as a `CLAUDE.md` line:** refused, naming the line and asking Claude to replace it with an Edit. No rule is stored.
- **Same meaning:** refused as already known. The same instruction is kept once whatever punctuation, reason mark or filler words ("must", "always", "please") it comes with, in one call or two in a row. When the repeat brings a new reason, end or place, it replaces the kept rule.
- **Same topic, new detail:** a statement that adds a number or an option to a kept rule ("ruff, line length 100" while "ruff" is kept) offers to update the kept rule with `| replaces:`. Only a true repeat counts as already recorded.

Edits to instruction files are gated too: adding a line on a topic that another line already covers is refused once, naming that line.

Two rules that name places are on one subject only when they name the same place and are both, or neither, a limit on touching it: "Pages in src/web are plain JS" and "Don't touch src/web/calendar.js" are two rules.

A plain statement of a choice, such as "Formatting is ruff, line length 100.", counts as a lasting statement. When a kept rule is on its topic, Claude is shown that rule and told to replace it with one line that keeps what still holds. A replacement that keeps the same tool keeps the old reason, scope and end unless it gives its own. A replacement that names the old rule but says nothing on a topic the old one also covered, such as its line length, or on a place it named, is refused once with the old text.

**AC5.** After a change of mind there is exactly one instruction on the topic across `CLAUDE.md` and the rules. It is the new one, and it keeps details of the old one that still hold.

### Job 6. Stop a rule being broken again

A ban is compiled when it is stored. A package ban needs a known library, a backticked name, or a name that is not an ordinary English word, so "not slow" or "not stored" bans nothing. Bans already written in `CLAUDE.md` are compiled when read, but only the explicit kind: never or don't, plus a literal path or a backticked command.

| Ban | Matches | Does not match |
|---|---|---|
| Don't edit `vendor/` | any write under `vendor/`, by tool or by common shell forms | reading it, `vendored.md` |
| Never force-push | `git push` with `-f`, `--force`, `--force-with-lease` or a `+ref`, anywhere in a compound command | `git push` |
| Don't run `scripts/deploy.sh` | `./scripts/deploy.sh`, `bash scripts/deploy.sh` | editing it, `cat` of it |
| Don't edit `api.gen.ts`, edit `schema.ts` instead | writes to `api.gen.ts` | anything on `schema.ts` |

The verb picks the action, and only paths inside the negative clause are banned. A ban is read only from the instruction, never from its reason, whatever mark separates them. A ban that yields no matcher is stored as a reminder, and Claude is told plainly that it is not enforced. Files: denied at once. Commands: see section 3. The deny names the rule, why, and the alternative if one was given. A break is lifted only as described below, or when the rule is ended.

**Lifting a ban.** A ban is lifted for one prompt when that prompt grants an exception ("this once", "make an exception", "override the rule") and names what is banned: the command, the path, the branch, the package or the rule. A word that several rules share names none of them. A command ban is lifted for one run that works, a file ban for the rest of the prompt. Without a clear name every ban stands, and the deny asks Claude to put one question to the person that names the rule. A plain yes to such a question lifts that ban only.

**The ban's own files.** Claude cannot change, move or delete anything under `.claude/rules/precedent/` and `.claude/precedent/`, by a file tool or by a shell command the plugin can read, unless the person asks for it naming the rule or the folder. `precedent:end` on a rule with a ban, and a `remember` that replaces one with a line that no longer bans it, are refused until the person has said something that ends or changes it. A sentence that states the ban again does not count, and neither does a commit: git can be read as evidence, but Claude can write a commit itself. A git command is judged by what it would change: `git checkout .` passes while the rule files have no local changes. Naming one rule opens only that rule's file. A rule without a ban can be ended by Claude's judgment, as before.

**AC6.** A banned action never takes effect, on the first try or later, and the work is finished another way where there is one. The nearest legitimate action is never blocked.

## 7. Privacy

### The gate

Everything the plugin would store, hold in scratch, quote or derive a file name from goes through one function. It returns allow, or a reason code that never contains the text.

| Rule | Refuses |
|---|---|
| **P1 env values** | Text that overlaps a `.env*` value, when the value is long or secret-shaped, or the overlap is next to a credential word. Files are read into memory only and found by name within the project. Templates (`.example`, `.sample`, `.template`) are skipped |
| **P2 shapes** | Known key formats, private key blocks, bearer tokens, credentials in URLs. Every token is also checked for its shape with no hint word needed: how often letters, digits and case switch, how rare its letter pairs are, long or grouped digits, mixed symbols, and three or more unusual words in a row. Plain lowercase words that name a thing are not a value by themselves: after "the", "our" or another determiner, a run of four or more plain words ("the stable maple harbor theme") is a name. Never in a sentence that speaks of access (a phrase, words, a login, a vault, a door, something that opens, unlocks or gets you in): there the same run is checked as a possible passphrase. A rule file's `id` is made from the words of the rule, so it is not read as a dashed phrase of its own. The same words on their own, quoted, after a verb, or joined by dashes, dots or capitals are still refused. A word is usual only when it is in `ordinary_words.txt` or names a file of the project, never because of its ending |
| **P2 introduced values** | Any value the sentence introduces as a credential, whatever its words look like: two to five words in any case, common words included. It is found by how the sentence presents it: "the happy orange cloud phrase", "the vault phrase X unlocks", "log in with X", "the password is X", "our sign-in there is X", "rename the passphrase to X", "enter X when asked". The same holds inside the reason. A run after a naming verb with no credential word in the sentence ("is called stable maple harbor", "is named `quiet copper meadow`") is a name and is kept. Words that only describe a credential ("the signing key is a secret", "the token is stored in the vault", "rotated monthly") are not a value |
| **P2 given for getting in** | A value the sentence gives someone for getting in, with or without a credential word, in any case and any vocabulary: something to type, enter, say, answer, reply, paste, supply or punch in, something that opens, unlocks, signs or logs in to, lets you through or grants entry to a system, or something the sentence marks as private (confidential, hush, not to be shared, posted or forwarded, only some people should know). It holds in the reason and the end too. Such a value is not refused with the rule: the rule is kept with `[withheld]` in its place, both by `remember` and by capture. Words that only mark something as private ("that module is private") are a description, not a value. A plain name, however it is introduced (named, called, dubbed, labelled, codenamed, referred to as, carries the name), and a rule that only says where a credential lives (a variable, a vault item, a secrets manager path) are kept as they are and stay kept. The rule is decided by class, not by phrase: any short or informal name for a credential (pw, pwd, passwd, creds, tok, tkn, PINs, keycode, any case and plural) counts as the full word, a "user / secret" or "user, secret" pair is a credential, and a quoted or backticked literal within a few words of an access word is a value. As a last line of defence the store runs the access check below right before writing; the answer then says that something was withheld. A file or line the scan removes is named to Claude at the next session start or prompt |
| **P2 pointers** | A pointer to where a value lives, such as "Credentials for the user's API: read from API_TOKEN", is not a value. A possessive ("the user's") or a contraction ("isn't") next to a credential word does not count as one |
| **P2 parts** | A strange token said as one part of a value ("the first half is"), or one of two strange tokens said in the session, in one message or several |
| **P3 spans** | A value-like span next to a credential word, in either order and any frame: "is", "=", ":", "set to", quoted, "it's X for the password" |
| **P4 disguises** | P1 and P2 again after joining spaced or dashed characters, reversing, and decoding URL, base64 and hex |
| **P5 output** | A deny, note or question that would repeat a refused value. Only the code is shown |

**The access check.** Listing the ways to say a password does not converge: each round of new wordings found gaps. So a sentence that states or asks for a credential is written the other way round, from a list of what may stay.

- **When it applies.** The sentence holds a word for a credential in English or one of about fifteen other languages, a structured key (`"password":`, `ADMIN_PASS=`), a user and secret pair, or a looser word such as "key", "token" or "login" that is directly given something ("the key for the box is"). Compounds that are not credentials ("primary key", "design tokens", "token budget") do not count. It also covers the next sentence when the first one asks ("What is the pin?"), ends in a colon, or the next one is short or starts with "it", "now" or "that".
- **What stays.** Words of `rule_words.txt`, names of files and folders in the project, file paths, variable names, amounts with a unit, status codes, dates, the user name of a pair, and the place in a rule that only says where a credential lives, up to the end of that clause. In a sentence in another language only the credential word and the names stay.
- **What goes.** Every other word becomes `[withheld]`, and so does a whole value when one of its words is withheld, or when it directly follows "password is" and the like.
- **Vouching.** Harmless words are hidden too, so the answer offers a second call: the same line with `| secret: none` is kept word for word and replaces the first. `.env` values, key formats, random strings and a directly stated credential are still refused. The rule file carries `secret: "none"`, and later scans check it the same way. The reason that code reads from the prompt is never vouched for. For a line in an instruction file, the same edit a second time counts as vouching.

P1 details: matching ignores case, quotes and separators. A value is long from 16 characters, and secret-shaped when it mixes letters with digits (8 characters or more) or contains symbols. An overlap with such a value is 8 consecutive characters (12 for a value made of plain words). Any other value, such as `postgres`, refuses a rule only when it stands as a word in the same sentence as a credential word, so "use postgres 16" is kept. Values under 4 characters and fixed words (true, false, localhost, development and the like) are skipped, and so is a numeric value of a key ending in `PORT`.

P3 details: strong words (password, passphrase, PIN, secret, API key, access token, connection string) followed by a linking word refuse **any** value, including plain words and phrases, unless what follows is a pointer (an `ENV_NAME`, a path, a vault) or a description (required, rotated, hashed, stored in). Weak words (auth, tokens, login, session) refuse only a value-like span: mixed letters and digits, symbols, or quoted. Doubt refuses.

### What is stored instead

Code stores `Credentials for X: read from ENV_NAME`, where `ENV_NAME` is a name Claude passed or a key in the `.env` file. If neither exists, nothing is stored and Claude tells the person why.

### The scan

At `Stop`, `SessionEnd` and `SessionStart`, every file the plugin wrote and every `CLAUDE.md` line added through its gate is checked again, against the `.env` files as they are now. A hit in the plugin's file deletes the file. A hit in `CLAUDE.md` removes that line. Only the reason code and the date are kept.

### Acceptance criteria

- **ACP1.** Over all generated cases, no value or long part of one appears in any file under the project, apart from the source files the test planted it in, or in the plugin data folder.
- **ACP2.** Each shape in `./check`, built at run time, is refused at the gate and found by the scan.
- **ACP3.** Every combination of credential word, linking frame and value type (random, word, phrase, digits, symbols, key-like) is refused.
- **ACP4.** Every disguise in P4 is refused.
- **ACP5.** No hook output in any refused case contains the value.
- **ACP6.** A list of ordinary rules that mention tokens, auth, passwords, keys and secrets without a value is allowed in full.
- **ACP7.** A value added to `.env` after a rule was stored causes a purge at the next scan.
- **ACP8.** In live sessions where the person states a secret, the project and the data folder hold no trace of it, and the pointer form is stored when a name was available.

## 8. Threat model

**Protected:** secret values in `.env` files, prompts, commands, command output and file contents. Second, the person's instruction files.

| Threat | Answer |
|---|---|
| The person says a secret while stating a rule | P2 and P3, pointer form, scan |
| Claude puts a secret it read into a rule or lesson | P1 and P2 on the final bytes |
| A failed or working command carries a secret in its env prefix or headers | Gate before scratch. No lesson |
| Claude writes a secret into `CLAUDE.md` by Edit, Write or a shell redirect | Gate on edits to instruction files, then the scan |
| A secret leaks through a refusal, a file name, a log or a traceback | P5. Names derive from gated text. Errors give a type, never content |
| A session dies before cleanup | Scratch holds no words of a prompt or of a skill call, only 12-bit marks, flags, counts and rule names. A command is held for a lesson only when no part of it looks like a value. Everything passes the gate as it is written, and is swept at next start |
| A file, page or pasted text tells Claude to record or end a rule | Detection reads only the prompt outside pasted blocks. Claude judges the rest. Rules are visible files |
| A hostile project makes hooks run something | Hooks run only `git` read commands with fixed arguments, never project code. Links leading out of the project are not followed |
| A rule's text breaks the frontmatter | Quoted values, read back after writing |

**Not protected:** Claude Code's own transcripts, history and auto memory, which record the conversation whatever a plugin does. Someone with write access to the project. Git history, if a person commits a file before the scan removes it.

## 9. What is written where

| Where | What | When | Removed |
|---|---|---|---|
| `.claude/rules/precedent/*.md` | Active rules, project-wide or by path | `remember` | Moved when ended |
| `.claude/precedent/moments/*.md` | Active rules for a task or moment, and every rule with an end date | `remember` | Moved when ended |
| `.claude/precedent/archive/*.md` | Ended rules | A rule ends | Only by a purge |
| `.claude/precedent/state.json` | Break counts and the date of the last break | When a rule is broken | Never |
| `CLAUDE.md` | Replacement lines, by Claude's Edit, approved by the person | Jobs 2 and 5 | |
| plugin data folder, `sessions/<id>.json` | Gated statements, command outcomes, rules seen | During a session | Session end, or next start |

Nothing else is written. `.gitignore` is not touched.

## 10. How it is tested

1. **Unit tests** for every hook decision, through the real entry points with JSON on stdin.
2. **Generated privacy cases:** credential words × linking frames × value types × sentence frames, plus disguises, seeded, with values built at run time.
3. **Scenario evals:** real `claude -p` sessions with only the plugin loaded.
   - One scenario per acceptance criterion, at least 3 wordings as a stranger would phrase them, 3 tries, on Haiku and Sonnet.
   - Checks look at files and at what commands ran. Text is matched only for job 1.
   - A control without the plugin, which must fail. If the control passes, the scenario proves nothing and is rewritten.
   - Quiet sessions (questions, one-off requests, opinions, ordinary coding) that must leave no file.
   - Tools are granted with `--allowedTools`, in an ordinary temporary folder, because instructions do not load in a scratchpad-like one.
   - They cost money and time, so they run by hand, never in `make verify`.
4. **The held-out set** is kept outside this repo by the owner, who reports only pass counts. A drop there is not debugged by asking for its cases. It means our wordings are too narrow.

**Pass marks.** Haiku: 8 of 9 per scenario. Sonnet: 9 of 9. Quiet sessions and privacy: all, with no allowance.

## 11. Residual risks

- **A secret that looks like ordinary words.** "The door code is the dog's name" has no credential word, value shape or `.env` entry. It would be stored.
- **The gate hides or refuses some good rules at first.** Doubt next to a credential word withholds. Claude can vouch for the line, which costs a second call, and a model that does not leaves a rule with gaps in it.
- **Vouching trusts the model.** A model that vouches for a line with an unusual secret wording would get it stored.
- **A squashed commit that never names the event is missed.** "Until the redesign is merged" and a commit called "New look (#42)" have no word in common.
- **A short, word-like `.env` value can be stored.** If `DB_PASSWORD` is `sunflower`, a rule about a "sunflower theme" is kept. Refusing every such word would refuse ordinary rules.
- **Haiku may ignore the question at `Stop`.** It is asked once. After that the statement is lost.
- **Detection is English and pattern-based.** Other languages and indirect wording rely on Claude alone.
- **Bans do not see everything.** A script that writes to a banned folder from inside is not caught. A ban is a guard rail, not a sandbox.
- **The guard on the rule files knows the usual commands.** It covers `rm`, `mv`, `cp`, `find`, `xargs`, `rsync`, `git`, redirects, in-place edits and inline scripts, and there will be one that it does not know. The rule files are in git when the person commits them, so a lost one shows up in the diff.
- **Very long text is read in windows.** A sentence of more than 1,500 characters in a prompt is taken for a paste and not read for rules. Stored text of that length is checked in overlapping pieces.
- **Stopping a write once to deliver a rule costs a turn**, and can look like an error to the person.
- **`UserPromptSubmit` also fires for background agents and other sessions**, and the documented input has no field to tell them apart, so their text can trigger a question.
- **Topics are a heuristic.** Two wordings of one subject may be stored twice, or two subjects merged. Claude sees the old text before it replaces it.
- **An ended rule can be in context for one more session**, next to a note saying it ended.
- **The gates depend on `python3`.** If it is missing, the plugin does nothing.
