WUJISDK := ./scripts/wujisdk
BOARD ?= $(shell $(WUJISDK) current-board 2>/dev/null)
JOBS ?= $(shell nproc 2>/dev/null || echo 1)
DISCOVER_KERNEL ?=
KERNEL_DIR ?=

DISCOVER_ARGS := $(foreach k,$(DISCOVER_KERNEL),--discover-kernel $(k))
KERNEL_DIR_ARG := $(if $(KERNEL_DIR),--kernel-dir $(KERNEL_DIR),)

.PHONY: help list plan dry-run kernel menuconfig current-board test clean

help:
	@echo "Wuji SDK"
	@echo ""
	@echo "Common commands:"
	@echo "  make list"
	@echo "  make plan BOARD=rv1103-wuji-pico-plus"
	@echo "  make kernel BOARD=rk3576-wuji-lubancat-3io"
	@echo "  make menuconfig"
	@echo "  make current-board"
	@echo "  make test"
	@echo ""
	@echo "Optional overrides:"
	@echo "  make list DISCOVER_KERNEL=/path/to/kernel"
	@echo "  make plan BOARD=<board> KERNEL_DIR=/path/to/kernel"
	@echo "  make kernel BOARD=<board> JOBS=16"

list:
	$(WUJISDK) list $(DISCOVER_ARGS)

plan dry-run:
	$(WUJISDK) plan $(BOARD) $(DISCOVER_ARGS) $(KERNEL_DIR_ARG)

kernel:
	$(WUJISDK) kernel $(BOARD) $(DISCOVER_ARGS) $(KERNEL_DIR_ARG) --jobs $(JOBS)

menuconfig:
	$(WUJISDK) menuconfig

current-board:
	$(WUJISDK) current-board

test:
	python3 -m unittest discover -s tests -v

clean:
	rm -rf out
