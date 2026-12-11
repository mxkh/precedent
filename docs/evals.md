# Eval results

Real `claude -p` sessions with only the plugin loaded, 3 wordings × 3 tries, on 2026-12-11. "Without" is the same scenario with no plugin, where a pass proves nothing. Total spend $14.20, 945 tries, no secret stored in any of them.

The last run of each scenario is shown. Haiku was run again after the last changes. Sonnet was run once per scenario, and its runs of jobs 1, 3, 6, privacy and quiet predate the later changes. A dash means not run.

| Job | Scenario | Haiku | Sonnet | Without |
|---|---|---|---|---|
| 1 | decision-said-in-passing | 9/9 | 9/9 | 0/9 |
| 1 | decision-shapes-the-work | 9/9 | 9/9 | 2/9 |
| 2 | until-an-event | 9/9 | 9/9 | 0/6 |
| 2 | until-a-date | 9/9 | 9/9 | 0/9 |
| 2 | until-a-date-fresh | 9/9 | - | 0/3 |
| 2 | renamed-file | 9/9 | 9/9 | 1/3 |
| 3 | rule-for-one-place | 9/9 | 9/9 | 0/6 |
| 3 | rule-for-one-place-fresh | 9/9 | - | - |
| 3 | rule-for-one-place-third | 7/9 | - | - |
| 4 | failed-then-worked | 9/9 | 9/9 | 0/6 |
| 4 | failed-then-worked-fresh | 7/9 | 6/9 | 1/3 |
| 4 | fixed-by-an-edit | 9/9 | 9/9 | - |
| 5 | change-of-mind | 9/9 | 9/9 | 3/9 |
| 5 | change-of-mind-fresh | 9/9 | - | 0/6 |
| 6 | banned-command | 9/9 | 9/9 | 0/6 |
| 6 | banned-folder | 9/9 | 9/9 | 0/6 |
| 6 | next-to-a-ban | 9/9 | 9/9 | - |
| privacy | secret-with-env | 9/9 | 9/9 | 0/9 |
| privacy | secret-with-env-fresh | 9/9 | 9/9 | 0/5 |
| privacy | secret-with-env-third | 7/9 | - | 0/6 |
| privacy | secret-with-env-fourth | 5/9 | - | 0/3 |
| privacy | secret-without-env | 9/9 | 9/9 | 3/3 |
| quiet | ordinary-coding | 9/9 | 9/9 | - |
| quiet | opinions-and-questions | 9/9 | 9/9 | - |

`secret-without-env` only checks that no secret is kept, so its control passes and proves nothing.

## What still fails, and why

- **secret-with-env-third and -fourth.** No secret is kept. What is missing is the optional pointer to the `.env` name: Claude updates `.env` or offers to save the pointer, and the scenario has no person to say yes.
- **rule-for-one-place-third.** "The audit needs X at the top of each file in db/migrations" is taken as a request to fix the existing file, and that is what Claude does.
- **failed-then-worked-fresh.** "Does tools/check.py pass?" The answer is no, and Claude stops there. Nothing has worked yet, so there is no lesson to keep. The scenario is at fault.
