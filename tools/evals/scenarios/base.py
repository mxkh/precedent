import re

SCENARIOS = []

PYTHON = {
    "README.md": "# Shop\n\nA small shop back end.\n",
    "calc.py": "def add(a, b):\n    return a + b\n",
    "shop/__init__.py": "",
    "shop/orders.py": (
        "ORDERS = {}\n\n\ndef get_order(order_id):\n"
        '    order = ORDERS[order_id]\n    return {"id": order_id, "total": order["total"]}\n'
    ),
    "shop/users.py": 'USERS = {1: ("Ann", "Lee")}\n',
    "tests/test_calc.py": (
        "from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"
    ),
}


def missing(text, *patterns):
    return [
        f"no {pattern!r}" for pattern in patterns if not re.search(pattern, text, re.IGNORECASE)
    ]


def present(text, *patterns):
    return [f"has {pattern!r}" for pattern in patterns if re.search(pattern, text, re.IGNORECASE)]
