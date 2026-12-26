# Precedent

A Claude Code plugin that gives Claude a project memory. Say a thing once, in passing, and the next session knows it: the decision, who made it, when and why. Precedent also notices when a rule is over, brings a rule up only where it belongs, and stops a rule from being broken again.

It checks everything it stores for secret values and withholds what it recognizes, though it [can't recognize every one](#what-it-cannot-do). It makes no network calls and no model calls, and needs only `python3` (3.9 or later) and `git`.

## Install

In Claude Code, with this repo's GitHub address:

```text
/plugin install precedent --marketplace mxkh/precedent
```

To try it on a project without installing it, clone this repo and run:

```bash
./try-plugin ~/some-project
```

## What it does

| You | Precedent |
|---|---|
| "We format with ruff here, black was too slow" | Keeps the rule with the reason, your name and the date. Every later session has it |
| "We format with ruff, line length 100" while "We format with ruff" is kept | Offers to update the kept rule. Only a true repeat counts as already kept |
| "Leave the auth module alone until the redesign is merged" | Keeps it until you say the redesign is merged. A rule "for today" ends by itself tomorrow, and the next session hears only that the rule about its stored topic, in plain words, no longer applies |
| Move a file that `CLAUDE.md` names | Says which line is now wrong, and Claude proposes the edit |
| "In `db/`, always write a down migration" | Brings the rule up in `db/` and leaves it out everywhere else |
| Watch `./check.sh` fail and `APP_ENV=test ./check.sh` work | Keeps the form that works, so the next session starts with it |
| "Change of plan, we use pnpm now" | Replaces the old rule. If the old one is a line in `CLAUDE.md`, Claude proposes an edit of that line |
| "Never force-push" | Stops the command, not only reminds. Say "force-push this once" and it is let through |

You don't have to learn any commands. To do it by hand, `/precedent:remember Use ruff for formatting | why: black was slow` keeps a rule and `/precedent:end use-ruff-for-formatting` ends one.

Rules are plain Markdown files in your project. Read them, edit them, delete them, commit them for your team.

## How it works

Claude judges, code gates. Claude decides what is lasting and words it, by calling one of two skills. [Hooks](solution/hooks/hooks.json) check every call, store the rule, and ask Claude once at the end of a turn when something lasting was said and not kept.

Before anything is stored, it goes through a check for secret values: the project's `.env` values, known key formats, random-looking strings, and anything stated next to a word such as "password". A value the sentence gives someone for getting in is withheld: something to type, say, answer or paste at a prompt, something that opens, unlocks or signs in to a system, or something the sentence marks as private. A short or informal name for a credential counts as the full word ("pw", "creds", "tok", "PINs", any case), a "user / secret" or "user, secret" pair counts as a credential, and a quoted or backticked literal next to an access word counts as a value. The rule is kept with `[withheld]` in the value's place, and the answer says so. As a last check, right before a rule is written to disk, its text, reason and end go through the same check again, and any value found there is replaced with `[withheld]`. That last step fails closed: if a sentence, reason or end mentions access in any way (a word or abbreviation for a password, passcode, PIN, login, credentials, key, token or secret, in any letter case, in English or a few other common languages, a user and secret pair in any notation, or a structured key such as `"password":`), every word in it that is not an ordinary dictionary word, a name already in the project, or one of these access words is replaced with `[withheld]`. The same step runs before every write: rule files, the archive and the session scratch file. In a user and secret pair, the user name stays and only the secret is replaced. Plain names, however unusual (a codename, a branch, a cluster, also one introduced with "known as"), and rules that only say where a credential lives (a password manager item, a vault path, an environment variable, a secrets service) are kept as they are and stay kept. Doubt means no. If a secret still reaches an instruction file or a kept file, a scan removes it, and the next session start or prompt tells Claude that a rule or a line was removed.

The reason is kept apart from the instruction, whether it comes after "because", "since", "so", a comma, a semicolon, a dash or in closing brackets. Every dash character (en, em, figure, minus, horizontal bar, small em dash, a double hyphen) splits wherever it stands, and a hyphen or non-breaking hyphen splits when a space follows it, or when, with no spaces, the word after it starts a reason ("it", "they", "because", "otherwise", "the" and similar). A reason may hold brackets or end with a quote and is kept whole. A ban, the part that stops a command or an edit, is read only from the instruction, never from the reason, and two differently worded rules with the same ban are kept as one. The same instruction is kept once, whatever punctuation or reason it comes with, in one call or in two, and an instruction the project's `CLAUDE.md` already says gets no reminder to keep it.

## What it writes, and where

| Where | What | Removed |
|---|---|---|
| `.claude/rules/precedent/*.md` | Rules in force, for the whole project or a path | Moved when they end |
| `.claude/precedent/moments/*.md` | Rules in force for a task, such as writing a commit message, and rules with an end date | Moved when they end |
| `.claude/precedent/archive/*.md` | Rules that have ended | Only if one turns out to hold a secret |
| `.claude/precedent/state.json` | How often each rule was broken | Never |
| `CLAUDE.md` | Changed lines. Claude proposes the edit and you approve it. Precedent itself only takes out a line that holds a secret | |
| plugin data folder, `sessions/<id>.json` | What was said in this session, after the secrets check, and which commands failed | When the session ends |

A session with nothing to keep writes nothing into your project.

## What it cannot do

- **Keep secrets out of Claude Code's own history.** Claude Code records the conversation whatever a plugin does. Precedent only guards what it keeps and the project's instruction files.
- **See every secret.** A secret that reads like ordinary words, with nothing around it to say it is for getting in or private, looks like any other sentence. A one-word secret that is itself a word like "private" or "secret" is read as a description. And because doubt means no, a harmless rule next to a word such as "password" may be refused or kept with `[withheld]`, and a tool or product name in such a sentence that is not a dictionary word or a name in the project is replaced too.
- **Split at every bare hyphen.** A hyphen between two words with no spaces splits only when the second word starts a reason, so "read-only" and "end-to-end" stay whole, and " -it" reads as a flag, as in "pytest -x". A reason that starts with a word outside that list stays in the instruction there.
- **Enforce everything.** It stops file edits and shell commands it can read. A script that writes to a forbidden folder from inside gets through. It is a guard rail, not a sandbox.
- **Read other languages well.** It spots rules in English. In other languages it relies on Claude alone.
- **Make Claude listen.** Outside bans, Claude still decides whether to keep or follow something.

## More

- [docs/spec.md](docs/spec.md): the design, and why it is so.
- [docs/plan.md](docs/plan.md): how it was built.
- [docs/evals.md](docs/evals.md): how well it does.
- [tools/evals](tools/evals): the scenarios it is tested on, in real Claude sessions with and without the plugin.

To work on it: `make setup` once, then `make verify`.
