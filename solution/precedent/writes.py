import os

from precedent import lazy
from precedent.paths import inside

WRITING_CODE = lazy.compile(
    r"open\([^)]*['\"][wax]b?\+?['\"]|write_text|write_bytes|writeFile|appendFile|unlink|rmtree"
    r"|os\.remove|os\.rename|\.rename\(|shutil\.|File\.write"
)
LITERAL = lazy.compile(r"['\"]([\w./-]+)['\"]")
IN_PLACE = lazy.compile(r"-[a-zA-Z]*i.*|--in-place.*")


def in_folders(commands, cwd):
    folder = cwd
    for command in commands:
        if command.name in ("cd", "pushd") and len(command.words) > 1:
            folder = os.path.join(folder, os.path.expanduser(command.words[1]))
        yield command, folder


def plain(words):
    return [word for word in words if word and not word.startswith("-")]


def git_paths(words):
    while words and words[0].startswith("-"):
        words = words[2 if words[0] in ("-C", "-c") else 1 :]
    if not words:
        return []
    verb, rest = words[0], words[1:]
    if verb in ("rm", "mv"):
        return [(path, True) for path in plain(rest)]
    if verb in ("checkout", "restore"):
        chosen = rest[rest.index("--") + 1 :] if "--" in rest else plain(rest)
        return [(path, False) for path in chosen if verb == "restore" or "--" in rest]
    return []


def code_paths(command):
    sources = [*command.heredocs]
    for flag in ("-c", "-e"):
        if flag in command.words[:-1]:
            sources.append(command.words[command.words.index(flag) + 1])
    return [
        (path, False)
        for source in sources
        if WRITING_CODE.search(source)
        for path in LITERAL.findall(source)
    ]


def is_file(operator, target):
    return ">" in operator and not (operator == ">&" and (target.isdigit() or target == "-"))


def after(words, flags):
    return [words[at + 1] for at, word in enumerate(words[:-1]) if word in flags]


def unpacked(name, words):
    if name in ("npx", "bunx", "pnpx") or (name in ("pnpm", "yarn") and words[:1] == ["dlx"]):
        words = plain(words[1:] if words[:1] == ["dlx"] else words)
        return (os.path.basename(words[0]), words[1:]) if words else (name, words)
    return name, words


def raw_paths(command):
    name, words = unpacked(command.name, command.words[1:])
    found = [(target, False) for operator, target in command.redirects if is_file(operator, target)]
    given = plain(words)
    if name in ("rm", "rmdir", "unlink", "shred", "trash", "rimraf", "del-cli", "del"):
        found += [(path, True) for path in given]
    elif name in ("tee", "touch", "mkdir", "truncate", "patch"):
        found += [(path, False) for path in given]
    elif name in ("cp", "install", "ln", "rsync"):
        into = after(words, ("-t", "--target-directory"))
        mirrors = any(word.startswith("--delete") for word in words)
        found += [(path, mirrors) for path in into or given[-1:]]
    elif name in ("curl", "wget"):
        found += [(path, False) for path in after(words, ("-o", "--output", "-O"))]
    elif name in ("tar", "unzip"):
        found += [(path, False) for path in after(words, ("-C", "-d")) if path.strip("./")]
    elif name in ("awk", "gawk") and "inplace" in words:
        found += [(path, False) for path in given[1:]]
    elif name == "mv":
        found += [(path, True) for path in given[:-1]] + [(path, False) for path in given[-1:]]
    elif name in ("sed", "gsed", "perl", "ruby") and any(map(IN_PLACE.fullmatch, words)):
        found += [(path, False) for path in given]
    elif name == "dd":
        found += [(word[3:], False) for word in words if word.startswith("of=")]
    elif name == "git":
        found += git_paths(words)
    elif name in ("python", "python3", "node", "ruby"):
        found += code_paths(command)
    return found


def written_paths(command, folder, root):
    for path, deleting in raw_paths(command):
        target = inside(os.path.join(folder, os.path.expanduser(path)), root)
        if target and not path.startswith("/dev/"):
            yield target, deleting
