import os
from functools import lru_cache

WORDS_FILE = os.path.join(os.path.dirname(__file__), "rule_words.txt")


@lru_cache(1)
def rule_words():
    with open(WORDS_FILE, encoding="utf-8") as file:
        return frozenset(file.read().split())
