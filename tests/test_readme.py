import pathlib
import re

ROOT = pathlib.Path(__file__).parent.parent
PLACE = re.compile(r"^\| (`[^|]+?|plugin data folder[^|]*?) \|", re.MULTILINE)


def text(name):
    return (ROOT / name).read_text()


def section(document, title):
    return re.split(r"^## ", document.split(title, 1)[1], maxsplit=1, flags=re.MULTILINE)[0]


def places(part):
    return {place.replace("`", "") for place in PLACE.findall(part)}


def test_the_brief_is_replaced():
    assert not text("README.md").startswith("# Never say it twice")


def test_readme_and_spec_name_the_same_places():
    readme = places(section(text("README.md"), "## What it writes, and where"))
    spec = places(section(text("docs/spec.md"), "## 9. What is written where"))
    assert len(readme) == 6
    assert readme == spec


def test_it_says_how_to_install_and_what_it_cannot_do():
    readme = text("README.md")
    assert "/plugin install precedent --marketplace" in readme
    assert "## What it cannot do" in readme
    assert "no network" in readme.lower()


def test_every_link_to_a_file_works():
    links = re.findall(r"\]\((?!https?:|#)([^)#]+)", text("README.md"))
    assert links
    assert all((ROOT / link).exists() for link in links)
