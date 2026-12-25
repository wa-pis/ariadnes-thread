.PHONY: check
check:
	/opt/homebrew/Caskroom/miniforge/base/envs/space-nav/bin/python -IB -m pytest -q -ra -p no:cacheprovider --offline tests/test_ci_observability.py
