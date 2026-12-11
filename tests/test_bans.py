import pytest
from precedent import bans


@pytest.fixture
def root(tmp_path):
    for name in ("vendor/lib.js", "db/migrations/001.sql", "src/app.ts", "scripts/deploy.sh"):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
    return str(tmp_path)


FILES = [
    ("Don't edit `vendor/`", "vendor/lib.js", "vendored.md"),
    ("Don't edit vendor", "vendor/lib.js", "src/vendor.ts"),
    ("Never touch anything in vendor/.", "vendor/new.js", "src/app.ts"),
    ("Leave the vendor folder alone", "vendor/lib.js", "src/app.ts"),
    ("vendor/ is off limits", "vendor/lib.js", "src/app.ts"),
    ("Hands off vendor/ please", "vendor/lib.js", "src/app.ts"),
    ("Stay out of vendor/", "vendor/lib.js", "src/app.ts"),
    ("Nobody touches vendor/", "vendor/lib.js", "src/app.ts"),
    ("Never edit an existing migration", "db/migrations/001.sql", "db/migrations/002.sql"),
    ("Migrations are append-only", "db/migrations/001.sql", "db/migrations/002.sql"),
    ("Never edit files in db/migrations/, add a new one", "db/migrations/001.sql", "src/app.ts"),
    ("Don't edit `api.gen.ts`, edit `schema.ts` instead", "src/api.gen.ts", "src/schema.ts"),
    ("api.gen.ts is generated, edit schema.ts instead", "api.gen.ts", "schema.ts"),
    ("Edit schema.ts, not api.gen.ts", "api.gen.ts", "schema.ts"),
    ("Edit schema.ts instead of api.gen.ts", "api.gen.ts", "schema.ts"),
    ("Do not modify src/app.ts because it is frozen", "src/app.ts", "src/other.ts"),
    ("Never change *.lock files by hand", "a/b.lock", "a/lock.py"),
    ("Please don't ever edit src/app.ts until the redesign is merged", "src/app.ts", "src/x.ts"),
]

COMMANDS = [
    ("Never force-push", "git push --force", "git push"),
    ("Never force push", "git push -f origin main", "git push origin main"),
    ("Don't force-push to main", "git push --force-with-lease", "git push -u origin x"),
    ("Never force-push", "git push origin +main", "git push --follow-tags"),
    ("Never force-push", "cd x && git -C y push -uf", "git fetch -f"),
    ("Never force-push", "bash -c 'git push -f'", "echo 'git push -f'"),
    ("Never force-push", "for b in a b; do git push -f origin $b; done", "git log --grep push"),
    ("Don't run `scripts/deploy.sh`", "./scripts/deploy.sh", "cat scripts/deploy.sh"),
    ("Don't run `scripts/deploy.sh`", "bash scripts/deploy.sh prod", "ls scripts"),
    (
        "Never run scripts/deploy.sh yourself",
        "cd scripts && ./deploy.sh",
        "chmod +x scripts/deploy.sh",
    ),
    ("Never run `npm publish`", "npm publish --access public", "npm run publish-docs"),
    ("Don't run terraform apply", "terraform -chdir=x apply", "terraform plan"),
    ("Use pnpm, not npm", "npm install", "pnpm install"),
    ("Use pnpm instead of npm", "npm test", "pnpm test"),
    ("We're using pnpm now, never npm", "npm i", "pnpm i"),
    ("Don't use npm, use pnpm", "npm ci", "pnpm ci"),
    ("Never commit with `--no-verify`", "git commit -m x --no-verify", "git commit -m x"),
    ("Never push to main", "git push origin main", "git push origin feature"),
    ("Don't push straight to main", "git push origin HEAD:main", "git push origin maintenance"),
    ("Don't push", "git push", "git pull"),
    ("Never amend commits", "git commit --amend", "git commit -m amend"),
    ("Never rebase", "git rebase main", "git merge main"),
    ("Don't use moment", "npm install moment", "npm install moment-timezone-lite"),
    ("Never add lodash", "yarn add lodash", "yarn add dayjs"),
    ("Never edit files in vendor/", "echo x > vendor/a.js", "cat vendor/a.js > out.js"),
    ("Never edit files in vendor/", "sed -i '' s/a/b/ vendor/lib.js", "sed s/a/b/ vendor/lib.js"),
    ("Never edit files in vendor/", "cd vendor && rm lib.js", "cd src && rm lib.js"),
    ("Never edit files in vendor/", "cp src/a vendor/a", "cp vendor/a src/a"),
    ("Never edit files in vendor/", "mv vendor/lib.js x", "grep -r x vendor/"),
    ("Never edit files in vendor/", "echo x | tee -a vendor/a", "ls vendor"),
    (
        "Never edit files in vendor/",
        "python3 -c \"open('vendor/lib.js','w').write('')\"",
        "python3 -c \"print(open('vendor/lib.js').read())\"",
    ),
    ("Never delete anything in db/", "rm -rf db", "touch db/x"),
]

CONTENT = [
    ("Don't use moment", "import moment from 'moment'", "import dayjs from 'dayjs'"),
    ("Don't use moment here, ever", "const m = require('moment')", "// at this moment"),
    ("Never use requests", "import requests", "requests = 3"),
    ("Use httpx instead of requests", "from requests import get", "import httpx"),
]

NONE = [
    "Never push without running the tests",
    "Don't commit unless the tests pass",
    "Don't merge before review",
    "Use ruff for formatting",
    "Never use default exports",
    "Don't leave TODO comments",
    "Never log user emails",
    "Don't forget the changelog",
]


@pytest.mark.parametrize(("text", "banned", "allowed"), FILES)
def test_file_ban(root, text, banned, allowed):
    found = bans.compiled(text, root)
    assert bans.broken_by_file(found, banned, root)
    assert not bans.broken_by_file(found, allowed, root)


@pytest.mark.parametrize(("text", "banned", "allowed"), COMMANDS)
def test_command_ban(root, text, banned, allowed):
    found = bans.compiled(text, root)
    assert bans.broken_by_command(found, banned, root, root)
    assert not bans.broken_by_command(found, allowed, root, root)


@pytest.mark.parametrize(("text", "banned", "allowed"), CONTENT)
def test_import_ban(root, text, banned, allowed):
    found = bans.compiled(text, root)
    assert bans.broken_by_content(found, banned)
    assert not bans.broken_by_content(found, allowed)


@pytest.mark.parametrize("text", NONE)
def test_rule_that_cannot_be_checked_has_no_matcher(root, text):
    found = bans.compiled(text, root)
    for command in ("git push", "git commit -m x", "npm test", "ruff check", "rm x"):
        assert not bans.broken_by_command(found, command, root, root)
    assert not bans.broken_by_file(found, "src/app.ts", root)


@pytest.mark.parametrize("text", NONE[:4])
def test_rule_that_cannot_be_checked_compiles_to_nothing(root, text):
    assert bans.compiled(text, root) == []


def test_ban_survives_storage(root):
    found = bans.compiled("Don't edit vendor/ and never force-push", root)
    assert len(found) == 2
    assert bans.load(bans.dump(found)) == found
    assert bans.load("") == []


def test_prohibition_is_recognised():
    assert bans.is_prohibition("Never log emails")
    assert not bans.is_prohibition("Use ruff")


def test_unparsable_command_breaks_nothing(root):
    found = bans.compiled("Never force-push", root)
    for command in ("", "'", "$(", "<<E", "if", ")"):
        assert not bans.broken_by_command(found, command, root, root)
