PYTHON ?= python

.PHONY: build test run demo size lint

build:
	"$(PYTHON)" -m compileall -q -f ticketing

test:
	"$(PYTHON)" -m unittest discover -s tests -v

run:
	"$(PYTHON)" -m ticketing

demo:
	"$(PYTHON)" -m ticketing demo

size:
	"$(PYTHON)" tools/count_source.py

lint:
	ruff check ticketing tests tools
	ruff format --check ticketing tests tools
