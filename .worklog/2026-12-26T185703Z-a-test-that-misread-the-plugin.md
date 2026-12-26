## Their words

No new message. This continues "Merge the first one".

## What I did

- The run on GitHub failed on a test that draws random words. It drew "itself" as the secret, and the plugin's own answer says "the value itself is not stored". Nothing had leaked.
- I looked for more such words and found 71 of the 6,207 that the test can draw. When one of them is the whole value, the test no longer judges it.

## Files changed

`tests/test_privacy_access.py`

## Where it stands

Pull request 2 is open and waits for a live run and for their word.
