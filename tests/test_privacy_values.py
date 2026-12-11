import pytest
import values
from precedent.privacy import Gate

RNG = values.generator()
SHAPES = values.shapes(RNG)
LONG = values.mixed(RNG, 24)
MEDIUM = values.mixed(RNG, 10)
WORDS = "strict reading mode"
CODES = {"env-value", "secret-shape", "credential-value"}


def gate(tmp_path, env="", name=".env"):
    file = tmp_path / name
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(env)
    return Gate(str(tmp_path))


@pytest.mark.parametrize("shape", sorted(SHAPES))
@pytest.mark.parametrize("frame", ["{}", "Use {} for uploads.", "Run X={} make", "see `{}`"])
def test_secret_shapes_are_refused(tmp_path, shape, frame):
    code = Gate(str(tmp_path)).check(frame.format(SHAPES[shape]))
    assert code in CODES


@pytest.mark.parametrize("value", [LONG, MEDIUM, "ab!cd" + "#9x", "a long phrase of words"])
@pytest.mark.parametrize("line", ["KEY={}", 'export KEY="{}"', "KEY='{}' # note", "KEY: {}"])
def test_env_value_is_refused(tmp_path, value, line):
    assert (
        gate(tmp_path, line.format(value) + "\n").check(f"Always pass {value} here") == "env-value"
    )


@pytest.mark.parametrize("name", [".env.local", "api/.env", "a/b/c/.env.production", "prod.env"])
def test_env_files_are_found_by_name(tmp_path, name):
    assert gate(tmp_path, f"X={MEDIUM}\n", name).check(f"pass {MEDIUM}") == "env-value"


@pytest.mark.parametrize("name", [".env.example", ".env.sample", ".env.template", "env.md"])
def test_templates_are_not_env_files(tmp_path, name):
    assert gate(tmp_path, f"X={WORDS}\n", name).check(f"pass {WORDS}") == ""


def test_env_file_behind_a_link_out_of_the_project_is_not_read(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / ".env").write_text(f"X={WORDS}\n")
    project = tmp_path / "project"
    project.mkdir()
    (project / "link").symlink_to(outside)
    assert Gate(str(project)).check(f"pass {WORDS}") == ""


@pytest.mark.parametrize("disguise", sorted(values.disguises(LONG)))
def test_disguised_env_value_is_refused(tmp_path, disguise):
    text = f"Always send {values.disguises(LONG)[disguise]} with it"
    assert gate(tmp_path, f"X={LONG}\n").check(text) in CODES


@pytest.mark.parametrize("disguise", ["spaced", "dashed", "reversed", "base64", "hex", "url"])
def test_disguised_shape_is_refused(tmp_path, disguise):
    text = f"Always send {values.disguises(SHAPES['github'])[disguise]} with it"
    assert Gate(str(tmp_path)).check(text) in CODES


def test_password_inside_an_env_url_is_refused(tmp_path):
    line = "DATABASE_URL=" + "postgres" + "://app" + ":" + MEDIUM + "@localhost:5432/app\n"
    assert gate(tmp_path, line).check(f"connect with {MEDIUM}") == "env-value"


@pytest.mark.parametrize(
    "text",
    [
        "Use postgres 16.",
        "The API lives at https://api.example.com/v2.",
        "Deploy to staging before production.",
        "Use the inventory service for stock.",
        "The dev server runs on port 8080.",
        "Log level debug is fine.",
        "Use sunflower as the theme name.",
    ],
)
def test_ordinary_rule_that_overlaps_a_plain_env_value_is_kept(tmp_path, text):
    env = (
        "DB_USER=postgres\nDB_NAME=inventory\nPORT=8080\nAPP_ENV=staging\nLOG=debug\n"
        "DATABASE_URL=postgresql://localhost:5432/inventory\nAPI=https://api.other.com/v1\n"
        "THEME=sunflower\nON=true\nN=1\n"
    )
    assert gate(tmp_path, env).check(text) == ""


@pytest.mark.parametrize(
    "text",
    [
        "The database password is sunflower.",
        "Log in with sunflower.",
        "Sign in as admin, sunflower is what works for the login.",
        "Use sunflower for the API key.",
        "Credentials for the db: sunflower.",
    ],
)
def test_plain_env_value_next_to_a_credential_word_is_refused(tmp_path, text):
    assert gate(tmp_path, "DB_PASSWORD=sunflower\n").check(text) in CODES


@pytest.mark.parametrize(
    "text",
    [
        "Pin actions to commit 3f2a91c.",
        "Use Python 3.12 and Node 20.",
        "Components live in src/components/UserProfileCard.tsx.",
        "Run `npm run build:prod -- --max-warnings=0` before pushing.",
        "Use SHA256 and utf8mb4.",
        "Run NODE_OPTIONS=--max-old-space-size=4096 npm run build.",
        "Set COMPOSE_PROFILES=dev-2024 and API_VERSION=2026-01-01 first.",
        "Migration 20261211093000_create_users.sql stays as it is.",
        "See https://github.com/acme/project/pull/1234.",
        "Set NODE_ENV=test when running jest.",
        "",
    ],
)
def test_ordinary_text_has_no_shape(tmp_path, text):
    assert Gate(str(tmp_path)).check(text) == ""


def test_the_code_says_nothing_about_the_text(tmp_path):
    for text in SHAPES.values():
        assert Gate(str(tmp_path)).check(text) in CODES


def test_names_are_offered_without_values(tmp_path):
    found = gate(tmp_path, f"DB_PASSWORD={MEDIUM}\nPORT=1\nSTRIPE_KEY={LONG}\n").names()
    assert found == ["DB_PASSWORD", "STRIPE_KEY"]


def test_unreadable_env_file_refuses_nothing_and_breaks_nothing(tmp_path):
    (tmp_path / ".env").write_bytes(b"\xff\xfe\x00X=1\n")
    assert Gate(str(tmp_path)).check("Use ruff.") == ""
