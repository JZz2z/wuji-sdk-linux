# Wuji SDK

[![CI](https://github.com/JZz2z/wuji-sdk-linux/actions/workflows/ci.yml/badge.svg)](https://github.com/JZz2z/wuji-sdk-linux/actions/workflows/ci.yml)

Wuji SDK is the build orchestration layer for Wuji BSP kernels. It does not own
kernel source or compiler binaries. It selects the correct board profile,
compiler profile, kernel tree, defconfig, DTS, output paths, and packaging mode.

Current scope:

- Dry-run kernel build plan for RV1103, RV1106, RK3576, and RK3588 boards.
- Board profiles under `boards/`.
- Compiler profiles under `toolchains/toolchains.yaml`.
- Kernel trees are referenced by path, not vendored here.

Compiler scope:

- Kernel builds need a compatible compiler/binutils pair.
- Filesystem images, Buildroot, Yocto, Ubuntu image assembly, firmware
  packaging, and app packaging are intentionally out of scope for this
  repository for now.

Board selection is done in the SDK, but kernel repositories can also advertise
their own boards. The SDK scans this format when `--discover-kernel` is used:

```text
<kernel>/wuji/boards/<board>.yaml
<kernel>/Documentation/wuji/boards/<board>.yaml
```

Kernel-side board manifests use the same fields as `boards/*.yaml`. `kernel_dir`
may be omitted because the SDK fills it from the discovered kernel path.

Planned flow:

```sh
make list
make plan BOARD=rv1103-wuji-pico-plus
make kernel BOARD=rk3576-wuji-lubancat-3io
make menuconfig

wujisdk list
wujisdk plan rv1103-wuji-pico-plus
wujisdk kernel rk3576-wuji-lubancat-3io --jobs 16
wujisdk plan --kernel-dir /path/to/kernel --json
wujisdk kernel --no-build-modules

./scripts/wujisdk list
./scripts/wujisdk plan rv1103-wuji-pico-plus
./scripts/wujisdk kernel rk3576-wuji-lubancat-3io --jobs 16

./scripts/wujisdk-build --list
./scripts/wujisdk-build --discover-kernel /path/to/kernel --list
./scripts/wujisdk-build rv1103-wuji-pico-plus kernel --dry-run
./scripts/wujisdk-build rv1103-wuji-pico-plus kernel --kernel-dir /path/to/kernel --dry-run
./scripts/wujisdk-build rk3576-wuji-lubancat-3io kernel --dry-run
```

Daily use should prefer `make` or `wujisdk`. `scripts/wujisdk-build` is the
lower-level executor kept for debugging and tests. `plan`/`--dry-run` is
read-only, does not create `out/`, and can run before the kernel tree or
compiler exists locally; real `kernel` builds validate inputs, write build
outputs, and write `manifest.json`.

`make menuconfig` opens the SDK-level Kconfig menu when `kconfiglib` is
installed. It writes `.config`; after that `make plan` and `make kernel` use the
selected board if `BOARD=...` is not provided.

CLI arguments override `.config`. If a CLI argument is omitted, the matching
Kconfig value is used.

| CLI / Make | Kconfig symbol | Meaning |
| --- | --- | --- |
| board argument / `BOARD=` | `CONFIG_TARGET_*` | Target board |
| `--kernel-dir` / `KERNEL_DIR=` | `CONFIG_KERNEL_DIR` | Kernel tree override |
| `--discover-kernel` / `DISCOVER_KERNEL=` | `CONFIG_DISCOVER_KERNEL` | Extra kernel trees to scan for board manifests |
| `--jobs` / `JOBS=` | `CONFIG_JOBS` | Parallel make jobs; `0` means tool default |
| `--build-image` / `BUILD_IMAGE=` | `CONFIG_BUILD_IMAGE` | Build kernel image target |
| `--build-dtbs` / `BUILD_DTBS=` | `CONFIG_BUILD_DTBS` | Build DTBs |
| `--build-modules` / `BUILD_MODULES=` | `CONFIG_BUILD_MODULES` | Build and install modules |
| `--json` / `PLAN_JSON=` | `CONFIG_PLAN_JSON` | Print `plan` output as JSON |

The dry-run output is the first acceptance contract. It must show the selected:

- `ARCH`
- `CROSS_COMPILE`
- `KERNEL_DIR`
- `BOARD_SOURCE`
- `COMPILER_READY`
- `DEFCONFIG`
- `DTB`
- `BUILD_IMAGE`
- `BUILD_DTBS`
- `BUILD_MODULES`
- `JOBS`
- `MAKE_TARGETS`
- `IMAGE_TARGET`
- `MODULES_INSTALL_DIR`
- `PACK_MODE`

RV11xx currently points at a Wuji-owned compiler path under `/opt/wuji`. If it
is not installed yet, dry-run reports `COMPILER_READY=false`; real builds will
fail until the compiler is installed or the profile is updated.

When real builds are enabled, the SDK will run:

```sh
make -C "$KERNEL_DIR" O="$BUILD_DIR" ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" "$DEFCONFIG"
make -C "$KERNEL_DIR" O="$BUILD_DIR" ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" -j"$(nproc)" "$IMAGE_TARGET" dtbs modules
make -C "$KERNEL_DIR" O="$BUILD_DIR" ARCH="$ARCH" CROSS_COMPILE="$CROSS_COMPILE" INSTALL_MOD_PATH="$MODULES_INSTALL_DIR" modules_install
```
