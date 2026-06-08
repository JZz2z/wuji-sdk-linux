WUJISDK := ./scripts/wujisdk
BOARD ?= $(shell $(WUJISDK) current-board 2>/dev/null)
JOBS ?=
DISCOVER_KERNEL ?=
KERNEL_DIR ?=
BUILD_IMAGE ?=
BUILD_DTBS ?=
BUILD_MODULES ?=
PLAN_JSON ?=

DISCOVER_ARGS := $(foreach k,$(DISCOVER_KERNEL),--discover-kernel $(k))
KERNEL_DIR_ARG := $(if $(KERNEL_DIR),--kernel-dir $(KERNEL_DIR),)
JOBS_ARG := $(if $(JOBS),--jobs $(JOBS),)
FALSE_VALUES := 0 n no false off
BUILD_IMAGE_ARG := $(if $(filter $(FALSE_VALUES),$(BUILD_IMAGE)),--no-build-image,$(if $(BUILD_IMAGE),--build-image,))
BUILD_DTBS_ARG := $(if $(filter $(FALSE_VALUES),$(BUILD_DTBS)),--no-build-dtbs,$(if $(BUILD_DTBS),--build-dtbs,))
BUILD_MODULES_ARG := $(if $(filter $(FALSE_VALUES),$(BUILD_MODULES)),--no-build-modules,$(if $(BUILD_MODULES),--build-modules,))
PLAN_JSON_ARG := $(if $(filter $(FALSE_VALUES),$(PLAN_JSON)),--no-json,$(if $(PLAN_JSON),--json,))
BUILD_ARGS := $(JOBS_ARG) $(BUILD_IMAGE_ARG) $(BUILD_DTBS_ARG) $(BUILD_MODULES_ARG)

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
	@echo "  make kernel BUILD_MODULES=0"

list:
	@$(WUJISDK) list $(DISCOVER_ARGS)

plan dry-run:
	@$(WUJISDK) plan $(BOARD) $(DISCOVER_ARGS) $(KERNEL_DIR_ARG) $(BUILD_ARGS) $(PLAN_JSON_ARG)

kernel:
	@$(WUJISDK) kernel $(BOARD) $(DISCOVER_ARGS) $(KERNEL_DIR_ARG) $(BUILD_ARGS)

menuconfig:
	@$(WUJISDK) menuconfig

current-board:
	@$(WUJISDK) current-board

test:
	python3 -m unittest discover -s tests -v

clean:
	rm -rf out
