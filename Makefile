# HistoParser reproducible-analysis entry points.
# All targets are safe and reversible; none touch original data or push to git.

CONFIG ?= configs/hardened_primary.yaml
PY ?= python3

.PHONY: help setup test lint smoke legacy benchmark figures report audit clean

help:
	@echo "HistoParser make targets:"
	@echo "  make setup      - install the package (editable) + dev/stats/parquet extras"
	@echo "  make test       - run unit + integration tests (no large data needed)"
	@echo "  make lint       - ruff static checks on src/"
	@echo "  make smoke      - run the full pipeline on the tiny smoke config"
	@echo "  make legacy     - run the legacy-reproduction config"
	@echo "  make benchmark  - run all stages on CONFIG (default: hardened_primary)"
	@echo "  make figures    - regenerate figures from tidy metrics"
	@echo "  make report     - regenerate manuscript reports from metrics"
	@echo "  make audit      - regenerate data-derived audit inventories"

setup:
	$(PY) -m pip install -e ".[dev,stats,parquet]"

test:
	$(PY) -m pytest -q tests/unit tests/integration

lint:
	$(PY) -m ruff check src || true

audit:
	$(PY) scripts/generate_audit_inventories.py

smoke:
	histoparser benchmark --config configs/smoke.yaml
	histoparser report --config configs/smoke.yaml
	$(PY) -c "from histoparser.plotting.figures import build_all_figures; print(build_all_figures())"

legacy:
	histoparser benchmark --config configs/legacy_reproduction.yaml

benchmark:
	histoparser benchmark --config $(CONFIG)

figures:
	$(PY) -c "from histoparser.plotting.figures import build_all_figures; print(build_all_figures())"

report:
	histoparser report --config $(CONFIG)

clean:
	@echo "Refusing to delete reports/ or data automatically. Remove build artifacts manually if needed."
	rm -rf build dist src/histoparser.egg-info .pytest_cache
