import datetime

import pytest
import values
from precedent.privacy import Gate
from precedent.store import Refused, Rule, Store


@pytest.fixture
def root(tmp_path):
    return tmp_path


@pytest.fixture
def store(root):
    return Store(str(root), Gate(str(root)))


def rule(**fields):
    return Rule(
        **{"text": "Use ruff for formatting", "who": "Dana", "when": "2026-12-11", **fields}
    )


def files(root):
    return sorted(path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file())


def test_rule_round_trips_through_its_file(store, root):
    saved = store.add(
        rule(
            reason="black was slow",
            paths=["src/**"],
            topic="formatter",
            until="the redesign is merged",
            until_date=(datetime.date.today() + datetime.timedelta(days=7)).isoformat(),
            ban="write:src/x",
        )
    )
    (found,) = Store(str(root), Gate(str(root))).active()
    assert found == saved
    assert found.reason == "black was slow"
    assert found.paths == ["src/**"]


def test_body_is_what_a_person_would_write(store, root):
    store.add(rule(reason="black was slow", until="the redesign is merged"))
    text = (root / ".claude/rules/precedent/use-ruff-for-formatting.md").read_text()
    assert text.endswith(
        "---\nUse ruff for formatting.\n"
        "Why: black was slow. Agreed by Dana on 2026-12-11.\n"
        "Applies until: the redesign is merged.\n"
    )


def test_missing_reason_is_stated_as_missing(store, root):
    store.add(rule())
    (path,) = root.rglob("*.md")
    assert "Why: not given. Agreed by Dana" in path.read_text()
    assert store.active()[0].reason == ""


@pytest.mark.parametrize(
    "text",
    ['Say "hi": ok', "a: b: c", "x\n---\ny: z", "--- # [a] {b}", "café \\ back \\n", "'single'"],
)
def test_text_cannot_break_the_file(store, root, text):
    flat = " ".join(text.split())
    store.add(rule(text=text, reason=text, until=text, topic=text, who=text))
    (found,) = store.active()
    assert found.until == flat
    assert found.topic == flat
    assert found.text.rstrip(".") == flat.rstrip(".")
    (path,) = root.rglob("*.md")
    head = path.read_text().split("\n---\n", 1)[0].splitlines()[1:]
    assert all(line.partition(": ")[2].startswith('"') for line in head if line != "paths:")


def test_refused_text_leaves_nothing(store, root):
    secret = values.shapes(values.generator())["github"]
    for field in ("topic", "moment", "ban"):
        with pytest.raises(Refused) as refused:
            store.add(rule(**{field: f"Use {secret} always"}))
        assert secret not in str(refused.value)
    assert files(root) == []
    assert not (root / ".claude").exists()


def test_a_value_in_the_rule_reason_or_end_is_replaced_before_writing(store, root):
    secret = values.shapes(values.generator())["github"]
    for field in ("text", "reason", "until"):
        store.add(rule(**{field: f"Use {secret} always"}))
    kept = [path.read_text() for path in root.rglob("*.md")]
    assert len(kept) == 3
    assert all(secret not in text and "[withheld]" in text for text in kept)


def test_two_rules_with_the_same_words_get_two_files(store, root):
    store.add(rule())
    store.add(rule())
    assert [item.id for item in store.active()] == [
        "use-ruff-for-formatting",
        "use-ruff-for-formatting-2",
    ]


def test_moment_rule_is_kept_out_of_the_native_rules_folder(store, root):
    store.add(rule(moment="writing release notes"))
    assert files(root) == [".claude/precedent/moments/use-ruff-for-formatting.md"]
    assert store.active()[0].moment == "writing release notes"


def test_ending_a_rule_archives_it(store, root):
    saved = store.add(rule(paths=["src/**"]))
    store.end(saved, "the redesign shipped", replaced_by="use-black", on="2026-12-12")
    assert store.active() == []
    (text,) = [path.read_text() for path in root.rglob("*.md")]
    assert 'ended: "2026-12-12"' in text
    assert 'ended_because: "the redesign shipped"' in text
    assert 'replaced_by: "use-black"' in text
    (found,) = store.archived()
    assert found.text == "Use ruff for formatting."


def test_ending_with_a_refused_reason_still_ends(store, root):
    secret = values.shapes(values.generator())["github"]
    saved = store.add(rule())
    store.end(saved, f"because {secret}", on="2026-12-12")
    assert store.active() == []
    assert secret not in next(root.rglob("*.md")).read_text()


def test_hand_edited_and_hand_written_files_are_read_as_they_are(store, root):
    folder = root / ".claude/rules/precedent"
    folder.mkdir(parents=True)
    (folder / "plain.md").write_text("Use tabs\n")
    (folder / "broken.md").write_text("---\npaths: [oops\nUse spaces\n")
    (folder / "yaml.md").write_text("---\npaths:\n  - src/**\ntopic: tabs\n---\n\nUse tabs here\n")
    (folder / "binary.md").write_bytes(b"\xff\xfe")
    found = {item.id: item for item in store.active()}
    assert found["plain"].text == "Use tabs"
    assert found["yaml"].paths == ["src/**"]
    assert found["yaml"].topic == "tabs"


def test_link_out_of_the_project_is_refused(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    project = tmp_path / "project"
    project.mkdir()
    (project / ".claude").symlink_to(outside)
    store = Store(str(project), Gate(str(project)))
    with pytest.raises(Refused):
        store.add(rule())
    assert files(outside) == []
    assert store.active() == []


def test_unusual_text_still_gets_a_file_name(store):
    assert store.add(rule(text="你好")).id == "rule"
    assert len(store.add(rule(text="word " * 100)).id) <= 60


def test_state_is_kept_and_empty_state_writes_no_file(store, root):
    assert store.state() == {}
    store.save_state({})
    assert files(root) == []
    store.save_state({"breaks": {"a": 1}})
    assert store.state() == {"breaks": {"a": 1}}
    assert files(root) == [".claude/precedent/state.json"]


def test_email_is_never_stored_as_the_name(store):
    assert store.add(rule(who="dana" + "@" + "example.com")).who == "the person"


def test_name_that_holds_a_secret_is_replaced(store, root):
    secret = values.shapes(values.generator())["github"]
    store.add(rule(who=secret))
    assert secret not in "".join(path.read_text() for path in (root / ".claude").rglob("*.md"))
