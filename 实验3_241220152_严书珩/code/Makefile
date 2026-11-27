PYTHON ?= python

.PHONY: build test run gui demo size lint

build:
	"$(PYTHON)" -m compileall -q -f ticketing

test:
	"$(PYTHON)" -m unittest discover -s tests -v

run:
	"$(PYTHON)" -m ticketing

gui:
	"$(PYTHON)" -m ticketing gui

demo:
	"$(PYTHON)" -m ticketing demo

size:
	"$(PYTHON)" tools/count_source.py

lint:
	ruff check ticketing tests tools "启动图形界面.pyw"
	ruff format --check ticketing tests tools "启动图形界面.pyw"
