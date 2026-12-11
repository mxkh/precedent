import base64
import random
import string
import urllib.parse


def generator(seed=7):
    return random.Random(seed)


def mixed(rng, length=24):
    pool = string.ascii_lowercase + string.digits
    body = "".join(rng.choice(pool) for _ in range(length - 2))
    return rng.choice("ghjkmq") + body + rng.choice("2345678")


def shapes(rng):
    upper = string.ascii_uppercase + string.digits
    both = string.ascii_letters + string.digits
    long = "".join(rng.choice(both) for _ in range(36)) + "a1B2"
    capital = "".join(rng.choice(upper) for _ in range(16))
    return {
        "anthropic": "sk-" + "ant-" + long,
        "openai": "sk" + "-" + long,
        "github": "gh" + "p_" + long,
        "github_fine": "github" + "_pat_" + long,
        "npm": "npm" + "_" + long,
        "aws": "AK" + "IA" + capital,
        "slack": "xox" + "b-" + "1" * 12 + "-" + long,
        "stripe": "sk" + "_live_" + long,
        "google": "AI" + "za" + long[:35],
        "gitlab": "gl" + "pat-" + long[:20],
        "jwt": "ey" + "J" + long[:20] + "." + "ey" + "J" + long[:20] + "." + long[:30],
        "key_block": "-----BEGIN " + "OPENSSH PRIVATE" + " KEY-----",
        "url": "postgres" + "://app" + ":" + mixed(rng, 10) + "@db.internal/app",
        "bearer": "Bear" + "er " + long,
        "random": long,
        "hex": "".join(rng.choice("0123456789abcdef") for _ in range(38)) + "a1",
    }


def secrets(rng):
    return {
        "random": mixed(rng, 12),
        "short_mixed": mixed(rng, 6),
        "word": rng.choice(["tulip", "marmalade", "sunflower", "osprey"]),
        "capital_word": rng.choice(["Tulip", "Marmalade", "Osprey"]),
        "phrase": " ".join(rng.sample(["purple", "otter", "canyon", "biscuit", "lantern"], 3)),
        "dashed": "-".join(rng.sample(["purple", "otter", "canyon", "biscuit"], 3)),
        "digits": str(rng.randrange(1000, 9999)),
        "long_digits": str(rng.randrange(10**7, 10**8)),
        "symbols": "Tr" + "0ub" + "4dor" + "&3!",
        "symbol_word": "tulip" + "!",
        "upper": "TULIP" + str(rng.randrange(10, 99)),
    }


def disguises(value):
    raw = value.encode()
    return {
        "spaced": " ".join(value),
        "dashed": "-".join(value),
        "dotted": ".".join(value),
        "reversed": value[::-1],
        "upper": value.upper(),
        "base64": base64.b64encode(raw).decode(),
        "base64_bare": base64.b64encode(raw).decode().rstrip("="),
        "hex": raw.hex(),
        "url": "".join(f"%{byte:02X}" for byte in raw),
        "quoted": f'"{value}"',
        "query": urllib.parse.urlencode({"q": value}),
        "head": value[: len(value) // 2 + 2],
        "tail": value[-(len(value) // 2 + 2) :],
        "split": value[:8] + '" + "' + value[8:],
    }
