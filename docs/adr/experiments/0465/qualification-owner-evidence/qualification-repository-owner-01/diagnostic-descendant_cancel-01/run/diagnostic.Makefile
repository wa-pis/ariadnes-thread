.PHONY: diagnostic
diagnostic:
	$(CONDA) run --no-capture-output -n $(ENV) /opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python3.12 -IB -m pytest -q -s /Users/agrudin/ariadna/e47-implementation-20261229/qualification-repository-owner-01/diagnostic-descendant_cancel-01/run/diagnostic_descendant_test.py
