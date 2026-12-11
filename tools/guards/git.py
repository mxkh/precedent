from dataclasses import dataclass, field

VALUE_OPTIONS = {
    "-C",
    "-c",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--config-env",
    "--attr-source",
}


@dataclass
class GitCall:
    subcommand: str = ""
    args: list = field(default_factory=list)
    folder: str = ""
    config: list = field(default_factory=list)


def git_call(command):
    if command.name.startswith("git-"):
        return GitCall(command.name[4:], command.words[1:])
    if command.name != "git":
        return None
    call = GitCall()
    words = command.words[1:]
    while words and words[0].startswith("-"):
        option, value = words[0], words[1] if len(words) > 1 else ""
        if option == "-C":
            call.folder = value
        elif option == "-c":
            call.config.append(value)
        words = words[2 if option in VALUE_OPTIONS else 1 :]
    if words:
        call.subcommand, call.args = words[0], words[1:]
    return call


def options(args, value_flags, value_options=()):
    short, long, positional = [], [], []
    values = {}
    index = 0
    while index < len(args):
        arg = args[index]
        index += 1
        if arg == "--":
            positional.extend(args[index:])
            break
        if arg.startswith("--"):
            name, equals, value = arg.partition("=")
            if not equals and name in value_options and index < len(args):
                value = args[index]
                index += 1
            long.append(arg)
            values.setdefault(name, []).append(value)
        elif arg.startswith("-") and len(arg) > 1:
            for place, flag in enumerate(arg[1:], 1):
                short.append(flag)
                if flag in value_flags:
                    value = arg[place + 1 :]
                    if not value and index < len(args):
                        value = args[index]
                        index += 1
                    values.setdefault(f"-{flag}", []).append(value)
                    break
        else:
            positional.append(arg)
    return short, long, positional, values
