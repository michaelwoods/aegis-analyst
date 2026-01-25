.PHONY: all check test lint type-check install clean

# Default to system python
PYTHON ?= python3
PIP ?= pip

# If .venv exists locally AND PYTHON was not overridden, try to use venv
# We check if 'python3' matches the default to avoid overriding an explicit env var
ifeq ($(PYTHON),python3)
    ifneq (,$(wildcard ./.venv/bin/python3))
        PYTHON := ./.venv/bin/python3
        PIP := ./.venv/bin/pip
    endif
endif

all: check

install:
	python3 -m venv .venv
	$(PIP) install -r requirements.txt

check: lint type-check test

test:
	@echo "Running Tests with $(PYTHON)..."
	$(PYTHON) -m pytest tests/

lint:
	@echo "Running Linter (Ruff)..."
	$(PYTHON) -m ruff check .

type-check:
	@echo "Running Type Checker (MyPy)..."
	$(PYTHON) -m mypy nvr_agent/ agent.py --ignore-missing-imports

clean:
	rm -rf .venv
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
