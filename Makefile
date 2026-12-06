NORM = flake8 --exclude .venv .
TYPE_CHECK = mypy
TC_FLAGS = --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
SCRIPT = a_maze_ing.py
DEFAULT_CONFIG = config.txt

VENV = .venv
PYTHON = python3
# Interpréteur : celui du venv actif, sinon celui du venv local
PY = $(if $(VIRTUAL_ENV),$(PYTHON),$(VENV)/bin/python)

install:
	@if [ -n "$$VIRTUAL_ENV" ]; then \
		echo "venv actif ($$VIRTUAL_ENV)"; \
		pip install -r requirements.txt; \
	else \
		if [ ! -d $(VENV) ]; then \
			echo "Création du venv dans $(VENV)"; \
			$(PYTHON) -m venv $(VENV); \
		fi; \
		$(VENV)/bin/pip install -r requirements.txt; \
		echo "Installé dans $(VENV). Active-le : source $(VENV)/bin/activate"; \
	fi

uninstall:
	@if [ -n "$$VIRTUAL_ENV" ]; then \
		pip uninstall --yes -r requirements.txt; \
	else \
		rm -rf $(VENV); \
	fi

run:
	@$(PY) $(SCRIPT) $(DEFAULT_CONFIG)

debug:
	@$(PY) -m pdb $(SCRIPT) $(DEFAULT_CONFIG)

clean:
	@find . -type d \( -name "__pycache__" -o -name ".mypy_cache" -o -name ".pytest_cache" \) -prune -exec rm -rf {} +
	@find . -type f -name "*.pyc" -delete

fclean: clean
	@rm -rf $(VENV)

f8:
	@$(PY) -m $(NORM) .

lint: f8
	@$(PY) -m $(TYPE_CHECK) . $(TC_FLAGS)

lint-strict: f8
	@$(PY) -m $(TYPE_CHECK) . --strict

.PHONY: install uninstall run debug clean fclean f8 lint lint-strict
