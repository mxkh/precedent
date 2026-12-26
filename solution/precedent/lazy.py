import re


class Pattern:
    def __init__(self, pattern, flags=0):
        self.pattern = pattern
        self.given = flags

    def __getattr__(self, name):
        compiled = re.compile(self.pattern, self.given)
        for method in ("search", "match", "fullmatch", "finditer", "findall", "sub", "split"):
            setattr(self, method, getattr(compiled, method))
        return getattr(compiled, name)


def compile(pattern, flags=0):
    return Pattern(pattern, flags)
