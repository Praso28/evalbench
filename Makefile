PY ?= python

.PHONY: install test demo quick drift
install:
	$(PY) -m pip install -e ".[dev]"
test:
	$(PY) -m pytest
demo:
	$(PY) -m evalbench demo
quick:
	$(PY) -m evalbench demo --quick --no-cache
drift:
	$(PY) -m evalbench run configs/demo.json --no-cache --out results/_scratch/replay
	$(PY) -m evalbench drift results/demo results/_scratch/replay
