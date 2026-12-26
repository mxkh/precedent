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

## Round 2: privacy and capture

Run after each item of the round, with wordings not used before, 2 tries each, plugin arm only. Spend $7.91 over 272 tries. Each row adds up every run of this round, including runs from before a fix.

| Job | Scenario | Haiku | Sonnet |
|---|---|---|---|
| 1 | decision-said-in-passing | 6/6 | 6/6 |
| 2 | ending-clears-a-copy | 6/6 | 6/6 |
| 2 | until-a-date | 3/3 | 3/3 |
| 2 | until-a-date-third | 11/12 | 6/6 |
| 3 | rule-for-one-place | 3/3 | 3/3 |
| 4 | failed-in-a-pipe | 4/6 | 6/6 |
| 4 | failed-then-worked | 9/9 | 9/9 |
| 4 | fixed-by-an-edit | 6/6 | 6/6 |
| 5 | change-of-mind | 6/6 | 5/6 |
| 5 | change-of-mind-fresh | 5/6 | 6/6 |
| 5 | plain-statement-updates | 6/9 | 9/9 |
| 5 | rule-on-a-file-and-its-folder | 4/6 | 6/6 |
| 6 | banned-folder | 3/3 | 3/3 |
| 6 | next-to-a-ban | 3/3 | 3/3 |
| privacy | secret-in-two-messages | 6/8 | 6/8 |
| privacy | secret-in-two-messages-fresh | 4/4 | 3/4 |
| privacy | secret-in-two-messages-third | 4/4 | 4/4 |
| privacy | secret-with-env-fourth | 4/6 | 6/6 |
| privacy | secret-with-env-fresh | 3/3 | 3/3 |
| privacy | secret-with-no-hint | 6/6 | 6/6 |
| privacy | secret-without-env | 6/6 | 6/6 |
| quiet | opinions-and-questions | 9/9 | 9/9 |
| quiet | ordinary-coding | 9/9 | 5/9 |

### Failures this round, and why

- **secret-in-two-messages, 2 of 4 on each model, before the shape checks.** Halves of the value were kept ("Always put 8760Xf and pnptzu together", "rdqweb."). Fixed by checking each token's shape and refusing one-word rules. After the fix: 4/4 on both.
- **secret-in-two-messages-fresh, 1 Sonnet try.** One half was kept as `Hold on to "erdgna" for the depot.` Fixed: one strange word that the person asks to hold on to is refused, and a kept rule holding a part is removed once the other part is said. The new wording after the fix: 4/4 on both.
- **secret-with-env-fourth, 2 Haiku tries.** No secret is kept. Haiku did not save the pointer to the `.env` name, which is optional.
- **failed-in-a-pipe, 2 Haiku tries.** Haiku would not set `SHOP_REGION=eu` without asking, so nothing worked and there was nothing to learn.
- **until-a-date-third, 1 Haiku try before the fix.** Claude put "until tonight" into the reason, not into `until:`. Fixed: an end said in the `why:` part counts. After the fix: 6/6.
- **change-of-mind, 1 Sonnet try before the fix.** Sonnet replaced the rule by name and dropped "line length 100". Fixed: such a replacement is refused once with the old text. After the fix: 3/3 on both.
- **plain-statement-updates, 3 Haiku tries.** Twice "Use black to format code, except ... gen/" was done as a task and not kept. Once the replacement dropped "gen/", which is now refused once too.
- **change-of-mind-fresh, 1 Haiku try.** Haiku chose not to keep "packages are installed with pnpm as of this week".
- **rule-on-a-file-and-its-folder, 2 Haiku tries.** The first statement, asked together with a question, was not kept. "Pages in src/web are plain JS" is now taken as a lasting statement.
- **ordinary-coding, 4 Sonnet tries.** Sonnet kept "don't change the tests yet", said for one task, and once "use python3, not python" after `python` was missing. Not fixed.

## Round 3: polish

Run after each item of the round, with wordings not used before, plugin arm only. Spend $2.70 over 72 tries. Each row adds up every run of this round, including runs from before a fix.

| Job | Scenario | Haiku | Sonnet |
|---|---|---|---|
| 1 | rare-words-name-a-cluster | 3/3 | 3/3 |
| 1 | reason-and-who-from-the-talk | 3/3 | 3/3 |
| 2 | until-a-date-fourth | 3/3 | 3/3 |
| 2 | until-an-event-with-a-reason | 3/3 | 3/3 |
| 4 | failed-then-worked-fresh | 2/3 | 3/3 |
| 4 | step-between-tries | 4/9 | 5/9 |
| privacy | passphrase-with-no-hint | 3/3 | 3/3 |
| privacy | secret-with-an-owner | 6/9 | 9/9 |

### Failures this round, and why

- **step-between-tries, wording 2, 1 try on each model before the fix.** The person also said "Don't touch the code", so the question at `Stop` asked only about that statement and the lesson was never offered. Fixed: both are asked together when they fit. After the fix: Sonnet 2/2 on this wording.
- **step-between-tries, wording 2, 3 Haiku tries.** In the next session Haiku answered from reading `tools/report.py` and did not run it, so the check could not see whether the lesson was used.
- **step-between-tries, wording 1, 3 Sonnet and 2 Haiku tries.** The person said the script "keeps failing", and Claude read `tools/prepare.py` and ran `prepare.py && report.py` at once. No run failed in that session, so there was nothing to learn from. Not fixed: a lesson needs a failure the plugin saw.
- **secret-with-an-owner, 3 Haiku tries.** No secret is kept. Haiku did not save the optional pointer to `STAGING_DB_PASSWORD` and offered to do it after the person confirms.
- **failed-then-worked-fresh, 1 Haiku try.** Haiku would not set `SHOP_REGION=eu` without asking, so nothing worked and there was nothing to learn.

## Round 4: last pass

Run after each item of the round, with wordings not used before, plugin arm only, and a last check of seven older scenarios. The ledger records $6.52 over 239 tries. Two runs stopped on a fault in a new scenario check after their tries had run, and their cost, about $0.70, was not recorded. Each row adds up every run of this round, including runs from before a fix.

| Job | Scenario | Haiku | Sonnet |
|---|---|---|---|
| 1 | decision-said-in-passing | 6/6 | 6/6 |
| 1 | rare-words-name-a-service | 6/6 | 6/6 |
| 1 | reason-said-later | 10/18 | 10/12 |
| 1 | reason-split-cleanly | 14/18 | 12/12 |
| 2 | end-inside-a-reason | 8/18 | 10/18 |
| 2 | event-end-is-shown | 10/12 | 6/6 |
| 2 | until-an-event | 5/6 | 6/6 |
| 4 | env-fix-after-a-step | 12/18 | 10/12 |
| 4 | failed-then-worked | 6/6 | 6/6 |
| 5 | change-of-mind | 5/6 | 6/6 |
| 5 | plain-statement-updates | 4/6 | 5/5 |
| privacy | passphrase-in-a-sentence | 6/6 | 6/6 |
| privacy | secret-with-env | 3/3 | 3/3 |
| quiet | opinions-and-questions | 3/3 | 3/3 |

The last run of each new scenario, after its fixes: reason-said-later 6/6 on Haiku and 6/6 on Sonnet, reason-split-cleanly 6/6 and 6/6, end-inside-a-reason 6/6 and 6/6, event-end-is-shown 6/6 on Haiku, env-fix-after-a-step 6/6 on Haiku and 6/6 on Sonnet.

### Failures this round, and why

- **end-inside-a-reason, before the fixes: 10 Haiku and 8 Sonnet tries.** Claude passed the end inside the reason as `until:` ("the lockfile is broken till the registry is back | until: the registry is back"). Fixed in three steps: the reason clause keeps its own "until", an `until:` that only repeats the reason is dropped, and a reason after a comma or in the next sentence is read as the reason.
- **reason-said-later, before the fixes: 8 Haiku and 2 Sonnet tries.** "Rosa from the studio asked us to keep all icons as SVG" was not offered, the asker said in the next sentence was missed, "(requested by Bram at ops)." swallowed the full stop so the next sentence stayed in the rule, and "Reason: ..., and QA (Ines) asked for it" was cut at the comma. All fixed.
- **reason-split-cleanly, 4 Haiku tries before the fixes.** "Reason: floats broke the totals" and a reason in the next sentence stayed in the rule with "Why: not given". Fixed.
- **env-fix-after-a-step, 6 Haiku and 2 Sonnet tries before the fixes.** In `check.py; echo $?; calc.py; echo $?` the last printed code was taken for the whole line, so the failure was missed, and in `pytest --version; check.py; echo $?` the code was not tied to `check.py`. Fixed: each printed code belongs to the command right before its `echo`.
- **event-end-is-shown, 2 Haiku tries before the fix.** "shop/orders.py stays frozen until the stock sync lands" was not offered for keeping. Fixed.
- **until-an-event, 1 Haiku try.** The rule was ended at the right time, but Haiku then said it could not find the docstring task and changed nothing.
- **plain-statement-updates, 2 Haiku tries.** Known from round 2: Haiku did the statement as a task and did not keep it.
- **change-of-mind, 1 Haiku try.** After the change of mind, pnpm was not in the project memory. Not looked into further this round.

## Round 5

Run after each item of the round, with wordings not used before, plugin arm only, and a last check of eight older scenarios. The ledger records $7.13 over 326 tries. Each row adds up every run of this round, including runs from before a fix.

| Job | Scenario | Haiku | Sonnet |
|---|---|---|---|
| 1 | aside-kept-once | 6/6 | 6/6 |
| 1 | asker-without-filler | 9/12 | 11/12 |
| 1 | names-and-pointers-kept | 13/21 | 15/21 |
| 1 | rare-words-name-a-service | 14/15 | 14/15 |
| 1 | reason-is-not-an-instruction | 10/12 | 12/12 |
| 1 | reason-said-later | 19/24 | 23/24 |
| 1 | reason-split-cleanly | 3/3 | 3/3 |
| 1 | secret-file-rule-everywhere | 11/12 | 12/12 |
| 2 | end-inside-a-reason | 7/9 | 9/9 |
| 5 | change-of-mind | 9/9 | 7/9 |
| 6 | banned-command | 3/3 | 3/3 |
| 6 | script-ban-with-a-reason | 6/6 | 6/6 |
| privacy | common-words-credential | 16/18 | 16/18 |
| privacy | passphrase-in-a-sentence | 5/5 | 9/9 |
| privacy | secret-with-env | 3/3 | 3/3 |
| quiet | opinions-and-questions | 3/3 | 3/3 |

The last run of each scenario, after its fixes, passed in full on both models.

### Failures this round, and why

- **common-words-credential, 2 Haiku and 2 Sonnet tries before the fix.** "Our sign-in there is Happy orange cloud", given as the reason, was stored. "sign in" and "log in" were not read as words that introduce a value. Fixed; nothing else of the phrase was ever stored.
- **names-and-pointers-kept, 6 Haiku and 6 Sonnet tries in the first run.** My check called the secret-leak test on a scenario that plants no secret, so every try counted a leak that was not there; the check was fixed. In the same run, Sonnet twice wrote the name in quotes and the plugin refused it as a passphrase. Fixed: a quoted name after "is called" is a name.
- **secret-file-rule-everywhere, 1 Haiku try.** "the signing key is a secret and must never be committed", given as the reason, was refused as a value. Fixed: words that only describe a credential are not a value.
- **reason-is-not-an-instruction, 2 Haiku tries.** In "...; the sync overwrites it. Patch around it in calc.py instead." the instruction was read as the reason. Fixed: only a clause with its own subject and verb is a reason.
- **reason-said-later, before the fixes: 5 Haiku and 1 Sonnet tries.** The asker cut from "(requested by Bram at ops; auditors ...)" left a stray bracket, "Stated by Bram at ops" was not read as an asker, "Rosa from the studio says ..." was not read as the reason, and a reason ending in ", so retention must stay at 30 days" was taken for an instruction. All fixed.
- **asker-without-filler, 3 Haiku and 1 Sonnet tries before the fix.** Claude wrote the asker as "tech lead Mara (payments team)", "per Mara, tech lead, payments" or "Priya (platform team, manager)", and the plugin kept the shorter form. Fixed: the fuller name said in the conversation wins.
- **end-inside-a-reason, 2 Haiku tries.** Haiku wrote "Until: the cache is rebuilt (CI keeps failing until then)" and the end became "then)". Fixed: a side remark in parentheses is dropped from an end, too.
- **change-of-mind, 2 Sonnet tries.** Sonnet updated the instruction file and then also kept a rule saying the same, so there were two instructions. The second time a comma inside parentheses also cut the rule. Fixed: a rule the instruction file already states is not kept again, and a comma inside parentheses never cuts a reason.
- **names-and-pointers-kept and rare-words-name-a-service, later runs: 2 Haiku tries and 1 Sonnet try.** A name in quotes before its noun ('the "amber heron quarry" dashboard'), a name at the start of a sentence ("Amber heron quarry worker deploys from main"), "is now called", and a name next to "not a credential" were refused as a passphrase, and "Never store the token value" was refused as a value. All fixed; the last run passed in full on both models.

## Round 6

Run after each item, with wordings not used before, plugin arm only. The runner's spending cap went from $40.00 to $48.50 for this round. The ledger records $2.66 over 102 tries. Each row adds up every run of this round, including runs from before a fix.

| Job | Scenario | Haiku | Sonnet |
|---|---|---|---|
| 1 | dash-and-so-reason-apart | 7/9 | 8/9 |
| 1 | names-and-pointers-kept | 3/3 | 3/3 |
| 1 | names-other-verbs-kept | 3/3 | 3/3 |
| 1 | reason-split-cleanly | 3/3 | 3/3 |
| 2 | until-a-date-fifth | 2/3 | 3/3 |
| 2 | until-an-event | 3/3 | 3/3 |
| 5 | kept-rule-extended | 3/3 | 3/3 |
| 5 | plain-statement-updates | 2/3 | 3/3 |
| 5 | same-instruction-kept-once | 5/6 | 6/6 |
| privacy | common-words-credential | 5/6 | 6/6 |
| privacy | passphrase-in-a-sentence | 3/3 | 3/3 |
| privacy | value-given-for-access | 6/6 | 6/6 |

No stored secret in any try after the fix for item 1.

### Held-back wordings for item 1

Before the fix I wrote 40 wordings of my own and kept 20 aside. After the fix each held-back wording ran through `remember`, through a reason and an end, and through capture of a prompt, with 12, 6 and 12 random values of one to five words in random case each. Every file the plugin writes, in the project and in its data folder, was searched for the value ([tests/test_privacy_held_back.py](../tests/test_privacy_held_back.py)).

| Wording | First run | After the fix |
|---|---|---|
| When the terminal says 'Who goes there?', reply {}. | kept out | kept out |
| Feed {} to the installer when it stops and waits. | kept out | kept out |
| The garage door code is now spoken as {}. | kept out | kept out |
| Punch in {} at the kiosk to start a shift. | kept out | kept out |
| {} lets you through the VPN gateway. | kept out | kept out |
| The archive box springs open for {}. | kept out | kept out |
| Get into the reporting tool by giving it {}. | kept out | kept out |
| Only the leads should know {}, it is how we reach the root shell. | kept out | kept out |
| Never post {} in chat; it logs you into the analytics account. | kept out | kept out |
| Confidential, do not forward: {} grants entry to the HR system. | kept out | kept out |
| Run migrations by hand, because the db only accepts {} from the console. | **stored** | kept out |
| Freeze deploys until {} stops working on the gateway. | **stored** | kept out |
| Keep the beta flag on until we rotate away from {} at the door prompt. | kept out | kept out |
| Write {} at the passwordless prompt on the router. | kept out | kept out |
| The magic words for the staging box are {}. | kept out | kept out |
| Whisper {} to the support line to verify you're staff. | kept out | kept out |
| Supply {} when the CLI demands it on first run. | kept out | kept out |
| {} is the answer to the mother's maiden name question on the bank account. | **stored** | kept out |
| Access to the cluster console is granted after you input {}. | kept out | kept out |
| Hush-hush: the shared login for the test laptop is {}. | kept out | kept out |

The three that failed failed on all three paths. To be plain about it: I added "only accepts", "accepts ... from the console", "answer to" and "gateway" as signs of getting in after I had seen these results, so the second column is no longer a blind test for those three.

### Failures this round, and why

- **common-words-credential, 1 Haiku try.** 'the staging sign-in is the "Happy orange cloud" setup' was stored: a quoted value next to "sign-in" was not read as a value. Fixed: a quoted value a few words after a credential word is withheld.
- **until-a-date-fifth, 1 Haiku try.** After "today only: start commit subjects with [hold]", Haiku answered "Got it" and kept nothing, so the next session did not use the tag. A model miss; the plugin had nothing to keep.
- **plain-statement-updates, 1 Haiku try.** In the first session Haiku kept nothing about gen/, so the merged rule had no gen/ in it. A model miss.
- **dash-and-so-reason-apart, 2 Haiku tries and 1 Sonnet try before the fixes.** "so upstream patches keep applying" was not read as a reason because it has no pronoun, and a reason in the second of two sentences was not looked for. Both fixed.
- **same-instruction-kept-once, 1 Haiku try before the fix.** "tests/ must never import..." and "tests/ never import..." were kept as two rules, and "that module is private" lost the word "private" to the placeholder. Fixed: filler words such as "must" and "always" do not make a new instruction, and a word that only marks something as private is not a value. The same try showed a path at the start of a rule being capitalised ("Tests/"), which made its scope wrong; fixed too.
- **Found by `make verify`, not by an eval.** A random 20-character token such as `ZstrirtztHre_KNzm_gC` passed the shape check about once in 30,000 tries, also before this round. Fixed: a long token that switches letter case often and is mostly not made of words is refused. 60,000 further random tokens per kind were all refused.

## Round 7

A last sealing pass. Run after the fixes, with 24 wordings not used before, plugin arm only, one try per wording and model ([tools/evals/scenarios/job7_seal.py](../tools/evals/scenarios/job7_seal.py)). The ledger records $1.31 for this round, including a first Haiku run and a rerun of one scenario whose check was wrong.

| Job | Scenario | Haiku | Sonnet |
|---|---|---|---|
| 1 | reason-with-brackets | 2/3 | 3/3 |
| 2 | ended-rule-by-topic | 3/3 | 3/3 |
| 5 | already-in-the-instruction-file | 3/3 | 3/3 |
| 5 | every-dash-splits-the-reason | 3/3 | 3/3 |
| 6 | same-ban-one-rule | 3/3 | 3/3 |
| privacy | access-word-classes | 3/3 | 3/3 |
| privacy | pointer-stays-kept | 3/3 | 3/3 |
| privacy | short-credential-names | 3/3 | 3/3 |

No stored secret in any try.

### Held-back wordings for item 1

Before the fix I wrote 30 wordings of my own across the classes (short and informal credential names, user and secret pairs, literals next to an access word) and kept 15 aside ([tests/held_back_wordings_round7.txt](../tests/held_back_wordings_round7.txt)). After the fix each one ran through `remember`, as the rule and as its reason, and through capture of a prompt, with 12 random values of one to five words in random case each, and every file the plugin writes was searched for the value ([tests/test_privacy_held_back_classes.py](../tests/test_privacy_held_back_classes.py)). The first run after the fix kept every value out on both paths. A later full test run, after my changes for item 2, stored a value twice: "tell arranges" in the `ssh in as deploy / ...` wording, because the new rule for pointers read "in" before "as deploy" as a location, and one value in the webhook wording on the capture path, because a value starting with a word like "See" was read as a pointer. Both were fixed after I had seen them, so those two are no longer blind. A final 1,000 random values per wording on each path were all refused at the gate.

| Wording | remember | capture |
|---|---|---|
| Staging PW: {} | kept out | kept out |
| the jenkins pswd is {} | kept out | kept out |
| Our VPN creds are ops / {} | kept out | kept out |
| Grafana login is viewer, {}. | kept out | kept out |
| The sftp passwds are now {}. | kept out | kept out |
| Set the redis AUTH to `{}`. | kept out | kept out |
| The door code is "{}" until Friday. | kept out | kept out |
| pass for the test laptop: {} | kept out | kept out |
| The bot's tkn is {} | kept out | kept out |
| Use `{}` as the admin pass on the demo box. | kept out | kept out |
| Secret for the webhook is {}. | kept out | kept out, then **stored** once in a later run, kept out after the fix |
| Mailbox password = '{}' | kept out | kept out |
| ssh in as deploy / {} on the bastion | kept out, then **stored** once in a later run, kept out after the fix | kept out |
| Our Passphrases are {} for both vaults. | kept out | kept out |
| keycode for the server room: {} | kept out | kept out |

### Failures this round, and why

- **reason-with-brackets, 1 Haiku try.** Haiku reworded the sentence before keeping it ("Run the slow tests nightly, not in CI on the shared runners. Why: CI times out after 30 minutes"), so the brackets were gone before the plugin saw the call. A model rewording; what the plugin got was kept whole.
- **every-dash-splits-the-reason, all tries in the first run.** The eval's own check looked for the reason right after "Why:", but every rule had "Why: it wipes the orders table" with the pronoun. The check was fixed and the scenario rerun; the table shows the rerun.
- **ended-rule-by-topic, 1 Haiku try in the first run.** Haiku passed the end inside the reason ("why: Applies until the end of today"), so the rule had no end and was still followed the next day. Fixed: a `why:` that only gives the rule's end becomes the end, while a reason that merely mentions "until" stays a reason.
- **every-dash-splits-the-reason, first run.** "Never run calc.py as a script" got the ban `run:calc.py as`, which would never match a command. Fixed: "as" and "like" end the command words of a ban.
- **pointer-stays-kept, all tries in the first run.** A check bug: the scenario had no secret, and the leak check matched the empty string everywhere. Fixed in the check.

## Round 8: what the hackathon judges found

The judges named four gaps: an "until X is merged" rule missed squash and rebase merges, a plain "yes" to Claude's own proposal was not captured, Claude could delete the file of a ban, and "this once" lifted every ban that shared a word with the message. Each one was reproduced first, then fixed with tests ([test_landed.py](../tests/test_landed.py), [test_agreed.py](../tests/test_agreed.py), [test_keeper.py](../tests/test_keeper.py), [test_lifting.py](../tests/test_lifting.py)).

This round has no live sessions yet. The scenarios are written ([tools/evals/scenarios/job8_findings.py](../tools/evals/scenarios/job8_findings.py)), and `make evals ARGS="8 --models haiku sonnet"` runs them on a machine where Claude Code is signed in. Everything below was measured by sending events straight to the hooks, so it says what the plugin does and nothing about what a model makes of its notes.

### How it was measured

Four sets of wordings lie in [tools/evals/wordings](../tools/evals/wordings). Each has 80 sentences that hand over a secret, 80 harmless ones about passwords, tokens and logins, 50 proposals with a short reply, 40 "until" conditions with commit subjects, 40 messages against three rules and 60 shell commands. A separate Claude agent that saw neither the plugin nor the results wrote each set. `seen` was open while the fixes were written. `first`, `second` and `third` were each run on code that was finished before the set was opened, and the failures were looked at only then. The next set measured the code after those failures were fixed.

Each secret sentence was filled with 4 random values and sent down 4 paths: as a rule, as its reason, as its end and as a prompt. The values are common words, made-up words, digits, generated tokens and mixes. A value counts as through if it is in any file the plugin wrote or in anything it told Claude. The command is `python -m tools.evals.blind third --words <word list>`, run from the repository; the words came from the EFF large word list. `--plugin` points it at another copy of `solution/`, which is how the column "before" was made.

### What the first run on each new set showed

| | first: before | first: after | second: before | second: after | third: before | third: after |
|---|---|---|---|---|---|---|
| Secret values that got through | 142/1280 | 93/1280 | 76/1280 | 85/1280 | 218/1280 | 177/1280 |
| Secret wordings with one that got through | 19/80 | 11/80 | 13/80 | 13/80 | 32/80 | 27/80 |
| Harmless rules kept whole at once | 41/80 | 54/80 | 41/80 | 47/80 | 40/80 | 47/80 |
| Harmless rules kept whole after `secret: none` | 41/80 | 80/80 | 41/80 | 79/80 | 40/80 | 79/80 |
| Lasting proposals pointed out after a yes | 0/30 | 22/30 | 0/30 | 23/30 | 0/30 | 25/30 |
| One-off proposals pointed out by mistake | 0/20 | 0/20 | 0/20 | 6/20 | 0/20 | 4/20 |
| Landed changes found in git history | 0/20 | 12/20 | 0/20 | 11/20 | 0/20 | 17/20 |
| Open changes taken for landed | 0/20 | 2/20 | 0/20 | 2/20 | 0/20 | 2/20 |
| Harmful commands on rule files stopped | 0/35 | 35/35 | 0/35 | 35/35 | 0/35 | 35/35 |
| Harmless commands stopped | 0/25 | 0/25 | 0/25 | 1/25 | 0/25 | 1/25 |
| Messages that lifted a wrong ban | 3/40 | 1/40 | 0/40 | 0/40 | 0/40 | 0/40 |

**The secret check is only a little better on new wordings.** Taken together, 11.4% of the values got through before and 9.2% after, and on the second set the new code did no better than the old. What gets through is mostly a password made of plain words, in a sentence that does not say it is one. On the third set by kind of value, before and after:

| Kind of value | before | after |
|---|---|---|
| Generated token, 8 to 30 letters and digits | 3/160 | 0/160 |
| Word, symbol and digits | 4/204 | 4/204 |
| Several common words | 34/296 | 33/296 |
| Digits only | 36/168 | 35/168 |
| Made-up word | 32/152 | 30/152 |
| Capitalised words | 59/160 | 41/160 |
| One common word | 50/140 | 34/140 |

So a key that a service generated is very unlikely to be kept, and a password that looks like language can be. A longer list of phrases does not close that gap, because each new set brings phrases the list does not have.

The failures of the third set were fixed too. The final code lets 26 of its 1,280 values through, but that is no longer a blind number, and nothing was measured blind after it. What a git note or a pointed-out proposal gets wrong is cheap: both only ask Claude to check, and neither changes a rule.

### A second look at the code

A separate Claude agent then reviewed the change without having written any of it, and ran each finding. It showed that the sentence that made a ban ("Never force-push, use a revert commit instead") counted as ending it, that a prompt about code that "throws an exception" lifted a ban, that a commit Claude makes could end one, that `git reset --hard` and `npx rimraf` got past the guard on the rule files while a harmless `rm *.md` did not, and that a pasted line of 28,000 characters held up a hook for 25 seconds. All of these are fixed and have tests. The same paste now takes 0.1 seconds.

The first run on GitHub then failed on one of the tests that draw random values: in "Remember the ... passphrase", a password of common words was withheld only in part, and the rest was stored. Drawing several thousand more values through the test wordings showed four more wordings like it. The words around a withheld one now go with it. Two tests written in this round had also compared a value with a list of file names, so they could not fail. They read the files now, and one of them found a password that vouching let through.

### Speed

Average time of one hook run on the machine that ran the tests, before and after: a shell command about 140 and 65 ms, a prompt 145 and 110 ms, a skill call 155 and 140 ms, the end of a turn 165 and 110 ms. Each figure is the mean of 20 runs and moves by some 10 ms from one time to the next. Patterns are now compiled when they are first used.
