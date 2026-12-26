BIN := .venv/bin
SHELL_FILES := check try-plugin $(wildcard tools/guards/*.sh) $(wildcard solution/scripts/*.sh)

.PHONY: setup verify check evals

setup:
	python3 -m venv .venv
	$(BIN)/python -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt

verify:
	@test -x $(BIN)/ruff -a -x $(BIN)/pytest || { echo "Run make setup first."; exit 1; }
	$(BIN)/ruff format --check .
	$(BIN)/ruff check .
	@if command -v shellcheck >/dev/null; then \
		echo "shellcheck $(SHELL_FILES)"; shellcheck $(SHELL_FILES); \
	else echo "shellcheck is not installed, skipped"; fi
	$(BIN)/python -B -m tools.checks.comments
	$(BIN)/python -B -m tools.checks.secrets
	$(BIN)/pytest -n auto
	claude plugin validate solution

check:
	./check

evals:
	$(BIN)/python -B -m tools.evals.run $(ARGS)
