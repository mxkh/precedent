## Their words

> Next round: harden privacy and capture. Same way of working: failing tests first, `make verify`, one commit per item, keep going without waiting for me, don't push.
>
> 1. Privacy covers every byte the plugin writes, not only rules. Session scratch in the plugin data folder must never hold raw prompt text or any value-like span, only derived fields that pass the same gate as rules. A value split across two messages must leave no part on disk, even after a crash before SessionEnd.
> 2. Detect values by their shape, not by nearby words. Check every token for entropy and character mix, so a random 20-character string or a three-word passphrase is caught with no credential word around it. Remove shortcuts that treat a word as safe because of its ending. Add generated tests that mix value types without hint words, and run them many times with random seeds.
> 3. Lessons: catch failures hidden in pipelines such as `cmd | tail` (pipefail or error markers in the output). A retry that skips or ignores tests, or only prints help, is not a lesson. Never suggest a history-rewriting step as a lesson. Keep env-prefixed commands such as `PYTHONPATH=vendor python -m pytest` intact.
> 4. Topics: "Pages in src/web are plain JS" and "Don't touch src/web/calendar.js" are different rules. Ending a rule must also clear a copy of it that was moved into CLAUDE.md.
> 5. A plain statement such as "Formatting is ruff, line length 100." updates the existing formatter rule and merges the details instead of being missed.
> 6. Keep who said a rule in every rule, and make sure a rule that ended yesterday is not applied today, including on Haiku. No false secret warnings on background task notifications, no bans on harmless names like package:slow, and never suggest remembering any part of a secret.
>
> After each item, rerun its scenario evals on Haiku and Sonnet with wordings you have not used before, keep spend under $10, and report the table, every failure with its reason, and the commits.

> Continue from where you stopped: finish items 3 to 6 and the report.

## What I did

- I did all six items test first, each with `make verify` passing before its commit: scratch holds no prompt words, values are found by their shape (with seeded generated tests), lessons from hidden pipe failures and none that do less, rules on a file and its folder kept apart with ending clearing exact copies in instruction files, plain statements updating the rule they are about, and rules that say who agreed them, dated rules that stop on time, no warnings from background notices and no bans on ordinary words.
- I made two more commits after evals showed Sonnet replacing a rule and dropping its line length or a folder it named: such a replacement is now refused once with the old text.
- I added new eval scenarios with unused wordings (pipes, a copy in the instructions, two rules on a file and its folder, plain statements, a third dated freeze, three new secret-split wordings) and ran them on Haiku and Sonnet for $7.91. The table and every failure with its reason are in `docs/evals.md`.
- For item 4 I kept the agreed rule that the plugin does not rewrite the person's lines: it removes only a line that says nothing but what the ended rule says, and tells Claude to propose an Edit for a line that only resembles it.
- I did not push.

## Files changed

- `solution/precedent/`: bans.py, call.py, capture.py, deliver.py, detect.py, ending.py, enforce.py, events.py, instructions.py, lessons.py, ordinary_words.txt, privacy.py, remember.py, said.py, scan.py, shapes.py, shell.py, spans.py, store.py, subjects.py, topics.py
- `tests/`: conftest.py, test_capture.py, test_deliver.py, test_ending.py, test_enforce.py, test_lessons.py, test_privacy_shapes.py, test_privacy_values.py, test_remember.py, test_scratch.py, test_store.py, test_topics.py, values.py
- `tools/evals/`: run.py, scenario.py, scenarios/privacy.py, scenarios/job2_ending.py, scenarios/job4_lessons.py, scenarios/job5_plain.py, scenarios/job5_two_rules.py
- `docs/spec.md`, `docs/evals.md`, `README.md`

## Where it stands

Done and committed on main, not pushed. Known open failures, each with its reason in `docs/evals.md`: Sonnet sometimes keeps a one-task instruction ("don't change the tests yet"), and Haiku sometimes does an ambiguous statement as a task instead of keeping it.
