import os
import re

from precedent import lazy


def normal(path):
    return os.path.normpath(path).replace(os.sep, "/")


def to_regex(pattern):
    out = ""
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            out += "(?:.*/)?"
            index += 3
        elif pattern.startswith("**", index):
            out += ".*"
            index += 2
        elif pattern[index] == "*":
            out += "[^/]*"
            index += 1
        elif pattern[index] == "{" and "}" in pattern[index:]:
            end = pattern.index("}", index)
            out += "(?:" + "|".join(map(re.escape, pattern[index + 1 : end].split(","))) + ")"
            index = end + 1
        else:
            out += re.escape(pattern[index])
            index += 1
    return out


def matches(pattern, path):
    path = normal(path)
    found = re.fullmatch(to_regex(pattern), path)
    if not found and pattern.endswith("/**"):
        found = re.fullmatch(to_regex(pattern[:-3]), path)
    return bool(found)


def inside(path, root):
    absolute = os.path.realpath(path)
    if absolute != root and not absolute.startswith(root + os.sep):
        return ""
    return os.path.relpath(absolute, root).replace(os.sep, "/")


SECRET_FILE = lazy.compile(
    r"(?:^|/)(?:\.env(?:\.[\w.-]+)?|\.envrc|\.npmrc|\.pypirc|\.netrc|id_(?:rsa|dsa|ecdsa|ed25519)\w*"
    r"|[\w.-]*\.(?:pem|key|p12|pfx|jks|keystore)|[\w.-]*(?:credentials|secrets?)[\w.-]*"
    r"|\.aws/[\w.-]+|\.ssh/[\w.-]+)$",
    re.IGNORECASE,
)


def is_secret_file(pattern):
    return bool(SECRET_FILE.search(pattern.rstrip("*").rstrip("/") or pattern))
