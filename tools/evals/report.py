MODELS = ("haiku", "sonnet")


def count(rows, **wanted):
    found = [row for row in rows if all(row[key] == value for key, value in wanted.items())]
    passed = sum(not row["failures"] for row in found)
    return f"{passed}/{len(found)}" if found else "-"


def table(rows):
    lines = ["| Job | Scenario | Haiku | Sonnet | Without the plugin |", "|---|---|---|---|---|"]
    for job, name in sorted({(row["job"], row["scenario"]) for row in rows}):
        cells = [count(rows, scenario=name, model=model, arm="plugin") for model in MODELS]
        cells.append(count(rows, scenario=name, arm="control"))
        lines.append(f"| {job} | {name} | {' | '.join(cells)} |")
    return "\n".join(lines)
