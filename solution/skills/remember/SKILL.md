---
name: remember
description: Keeps a project convention, decision or limit for later sessions. Use it as soon as the person states one, even in passing - "use X", "don't touch Y", "from now on", "we decided", "until Z", "just for today" - and when they change their mind about one. Not for one-off requests, questions, opinions or secret values.
---

The line passed to this skill is one instruction, with optional parts after it:

```text
Use ruff for formatting | why: black was too slow | where: src/ | until: the redesign is merged
```

- The instruction is one plain sentence that makes sense in a later session with no memory of this one.
- `why:` is the person's reason. Leave the part out when they gave none.
- `where:` is the folder, file or task it is about. Leave it out when it is about the whole project.
- `until:` is when it stops applying. Leave it out when the person set no end.
- `replaces:` is the name of an older rule this one takes over from.

The plugin stores the line itself, and a note next to this says what was kept. There is no file to write. If nothing was passed, call the skill again with the line. Then carry on with the person's task.
