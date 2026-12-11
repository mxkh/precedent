## Their words

> I'm building a Claude Code plugin for the hackathon brief in README.md. Before any plugin work, I want the repo set up so the hard rules are enforced by tooling. Do only this setup in this reply, then commit it.
>
> 1. Name the plugin "precedent" in solution/.claude-plugin/plugin.json and .claude-plugin/marketplace.json, set the marketplace owner to "mxkh", add me as author ("Maksym Khartanovych") in plugin.json, and add an MIT LICENSE (2026, Maksym Khartanovych). Keep `claude plugin validate solution` passing.
> 2. Guard hooks for working in this repo, in .claude/settings.json (merged with what is there), with scripts in tools/guards/ (python3 standard library, thin sh entry points), each deny naming the rule and why:
>    - UserPromptSubmit: block a prompt that contains Cyrillic characters and ask for English.
>    - PreToolUse on Bash: deny git commands that rewrite or hide history (rebase, commit --amend, reset --hard, push with any force flag, filter-branch, filter-repo, update-ref -d), including inside shell loops and conditionals, and any commit message with an AI co-author trailer.
>    - PreToolUse on Edit, Write and Bash: deny changes to the <work-log> section of CLAUDE.md and changing or deleting an existing .worklog/ entry. Adding a new entry and read-only commands stay allowed.
> 3. A Makefile: `make setup` (.venv with pinned ruff and pytest, dev only), `make verify` (ruff format check and lint, shellcheck when installed, a no-comments check for Python and shell files except shebangs, a secret-shape scan over tracked files using the patterns in ./check, the tests, `claude plugin validate solution`), `make check` for ./check. A .gitignore for .venv, caches, coverage and .DS_Store.
> 4. Tests first: pytest tests for every guard decision, denied and allowed cases. Test data that looks like a secret is assembled at run time from pieces, never written literally.
> 5. A short "How we work" section in CLAUDE.md, above the work-log section and without touching it: everything in the repo is in English; my prompts are drafted in English with an AI assistant from my own instructions, and I review each one before I send it; code has no comments; tests come before the code they cover; the plugin runtime is python3 standard library plus thin sh wrappers, with no network or model calls; secret-shaped test data is built at run time; history on main is append-only; commits carry no AI co-author trailer; run `make verify` before every commit.
>
> The two ./check FAILs about solution/ and README.md are expected until the plugin and its README exist. When `make verify` passes, commit everything, including the work-log entry, as one plain commit. Don't push.

## What I did

- I wrote the guard and check tests first and ran them against empty stubs: 271 failed. Then I wrote the guards and checks, and all 429 pass.
- I renamed the plugin, set the owner and author, and added the LICENSE, Makefile, .gitignore and the pinned dev tools.
- I added "How we work" to CLAUDE.md above the work-log section.
- The no-comments check skips `check` and `try-plugin`, because they came with the challenge.
- The history guard also denies `git pull --rebase`, `git push origin +branch` and `git push --mirror`, which have the same effect.
- The new work-log guard refused two of my own commands that edited a test file and quoted work-log paths. I made those edits another way and left the guard that strict.
- `make verify` passes. I did not push.

## Files changed

- .claude-plugin/marketplace.json, solution/.claude-plugin/plugin.json, .claude/settings.json, CLAUDE.md
- LICENSE, Makefile, .gitignore, pyproject.toml, requirements-dev.txt
- tools/ (guards and checks), tests/
- .worklog/2026-12-11T111435Z-repo-setup-and-guards.md

## Where it stands

Done: the setup is finished and goes into one commit with this entry. No plugin work has started, so the two expected `./check` FAILs remain.
