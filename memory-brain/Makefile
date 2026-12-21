.PHONY: install test mcp dashboard lint
install:
	pip install -e ".[dev]"
test:
	pytest -q
mcp:
	python -m memorybrain.main
dashboard:
	memorybrain-dashboard
lint:
	ruff check src tests
