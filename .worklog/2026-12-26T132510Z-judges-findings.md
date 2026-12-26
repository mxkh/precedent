## Their words

"My plugin precedent: let's bring it to perfection, and also fix the judges' feedback from the hackathon?" (Translated from Ukrainian, because this repo is in English.)

## What I did

- This was a Claude session in the cloud, not on their computer. I could not open the judges' results page, so I worked from a report of 22 December that sums up what they wrote.
- I reproduced the four gaps the judges named and fixed them: an "until X is merged" rule now sees squash and rebase merges, a "yes" to Claude's own proposal is pointed out so it can be kept, Claude can no longer end a ban or delete its file by itself, and "this once" lifts only the ban that is named.
- I rewrote the check for secret values and measured it. I had helper agents write sentences that neither I nor the code had seen. My first version did well on the sentences I had worked with and hardly better than the old one on new ones, so I changed it, had another set written, and did that twice more. The honest result is in `docs/evals.md`: a small improvement on new wordings, and no generated token kept in the last set.
- I had another helper agent review the change. It found 12 problems, among them that the sentence that made a ban could end it. I fixed them and wrote tests for them.
- I changed six older tests that ended a ban without a word from the person, because that is no longer allowed. I also replaced a test's fixed date, which had passed and made it fail.
- Many of the new tests were written after the fix, against cases a separate measuring script had shown to fail before it.
- I replaced the bundled word list, whose sources had unclear licences, with a short one written for this plugin.
- I did not run any live Claude session with the plugin, because Claude Code is not signed in there. The scenarios for it are written.

## Files changed

`solution/precedent/` (most modules; new: `agreed.py`, `keeper.py`, `lazy.py`, `lifting.py`, `overview.py`, `vocabulary.py`, `rule_words.txt`; removed: `dictionary.txt`), `solution/skills/rules/`, `solution/.claude-plugin/plugin.json`, `tests/`, `tools/evals/blind.py`, `tools/evals/wordings/`, `tools/evals/scenarios/job8_findings.py`, `.github/workflows/verify.yml`, `Makefile`, `requirements-dev.txt`, `README.md`, `docs/spec.md`, `docs/evals.md`

## Where it stands

On two branches, not pushed and not merged: `readme-secret-wording` with one README line, and `judge-findings` with the rest. Whether to push them and what goes into main is their decision. Still open: live runs with `make evals ARGS="8 --models haiku sonnet"`.
