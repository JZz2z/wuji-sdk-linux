#!/usr/bin/env python3
import json
import pathlib
import subprocess
import tempfile
import unittest
from contextlib import contextmanager


SDK_ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD = SDK_ROOT / "scripts" / "wujisdk-build"
CLI = SDK_ROOT / "scripts" / "wujisdk"
SDK_CONFIG = SDK_ROOT / ".config"


@contextmanager
def temporary_sdk_config(contents):
    old_contents = SDK_CONFIG.read_text(encoding="utf-8") if SDK_CONFIG.exists() else None
    SDK_CONFIG.write_text(contents, encoding="utf-8")
    try:
        yield
    finally:
        if old_contents is None:
            SDK_CONFIG.unlink(missing_ok=True)
        else:
            SDK_CONFIG.write_text(old_contents, encoding="utf-8")


class BoardConfigTests(unittest.TestCase):
    def test_list_boards(self):
        out = subprocess.check_output([str(BUILD), "--list"], text=True)
        boards = set(out.splitlines())
        self.assertEqual(
            boards,
            {
                "rv1103-wuji-pico-plus",
                "rv1106-wuji-pico-pro-max",
                "rk3576-wuji-lubancat-3io",
                "rk3588-wuji-lubancat-5v2",
            },
        )

    def test_cli_list(self):
        out = subprocess.check_output([str(CLI), "list"], text=True)
        self.assertIn("rv1103-wuji-pico-plus", out.splitlines())

    def test_cli_plan_json(self):
        out_dir = SDK_ROOT / "out"
        if out_dir.exists():
            import shutil

            shutil.rmtree(out_dir)
        out = subprocess.check_output(
            [str(CLI), "plan", "rk3576-wuji-lubancat-3io", "--json"],
            text=True,
        )
        plan = json.loads(out)
        self.assertEqual(plan["board"], "rk3576-wuji-lubancat-3io")
        self.assertFalse(out_dir.exists())

    def test_dry_run_all_boards(self):
        boards = subprocess.check_output([str(BUILD), "--list"], text=True).splitlines()
        for board in boards:
            with self.subTest(board=board):
                out = subprocess.check_output(
                    [str(BUILD), board, "kernel", "--dry-run", "--json"],
                    text=True,
                )
                plan = json.loads(out)
                self.assertEqual(plan["board"], board)
                self.assertTrue(plan["kernel_dir"])
                self.assertTrue(plan["defconfig"].startswith("wuji_"))
                self.assertTrue(plan["dtb"].endswith(".dtb"))
                self.assertIn(plan["arch"], ("arm", "arm64"))
                self.assertTrue(plan["cross_compile"].endswith("-"))

    def test_discover_kernel_board_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            kernel = pathlib.Path(td)
            board_dir = kernel / "wuji" / "boards"
            board_dir.mkdir(parents=True)
            (board_dir / "rv1103-wuji-test.yaml").write_text(
                "\n".join(
                    [
                        "board: rv1103-wuji-test",
                        "display_name: RV1103 Wuji Test",
                        "soc: rv1103",
                        "kernel_family: rv11xx-5.10.160",
                        "compiler: rv11xx-gcc830",
                        "arch: arm",
                        "defconfig: wuji_rv1103_test_defconfig",
                        "dts_dir: arch/arm/boot/dts/wuji",
                        "dts: rv1103g-wuji-test.dts",
                        "dtb: rv1103g-wuji-test.dtb",
                        "image_target: zImage",
                        "pack_mode: luckfox_boot_img",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            out = subprocess.check_output(
                [str(BUILD), "--discover-kernel", str(kernel), "--list"],
                text=True,
            )
            self.assertIn("rv1103-wuji-test", out.splitlines())

            plan_out = subprocess.check_output(
                [
                    str(BUILD),
                    "--discover-kernel",
                    str(kernel),
                    "rv1103-wuji-test",
                    "kernel",
                    "--dry-run",
                    "--json",
                ],
                text=True,
            )
            plan = json.loads(plan_out)
            self.assertEqual(plan["board_source"], "kernel")
            self.assertEqual(plan["kernel_dir"], str(kernel.resolve()))

    def test_kernel_dir_override(self):
        with tempfile.TemporaryDirectory() as td:
            plan_out = subprocess.check_output(
                [
                    str(BUILD),
                    "rk3576-wuji-lubancat-3io",
                    "kernel",
                    "--kernel-dir",
                    td,
                    "--dry-run",
                    "--json",
                ],
                text=True,
            )
            plan = json.loads(plan_out)
            self.assertEqual(plan["kernel_dir"], str(pathlib.Path(td).resolve()))

    def test_dry_run_allows_missing_kernel_dir(self):
        missing = SDK_ROOT / "missing-kernel-for-dry-run"
        self.assertFalse(missing.exists())
        plan_out = subprocess.check_output(
            [
                str(BUILD),
                "rk3576-wuji-lubancat-3io",
                "kernel",
                "--kernel-dir",
                str(missing),
                "--dry-run",
                "--json",
            ],
            text=True,
        )
        plan = json.loads(plan_out)
        self.assertEqual(plan["kernel_dir"], str(missing.resolve()))
        self.assertEqual(plan["kernel_version"], "missing")

    def test_cli_reads_kconfig_defaults(self):
        with tempfile.TemporaryDirectory() as td:
            config = "\n".join(
                [
                    "CONFIG_TARGET_RK3576_WUJI_LUBANCAT_3IO=y",
                    f'CONFIG_KERNEL_DIR="{td}"',
                    'CONFIG_DISCOVER_KERNEL=""',
                    "CONFIG_JOBS=7",
                    "# CONFIG_BUILD_IMAGE is not set",
                    "CONFIG_BUILD_DTBS=y",
                    "# CONFIG_BUILD_MODULES is not set",
                    "CONFIG_PLAN_JSON=y",
                    "",
                ]
            )
            with temporary_sdk_config(config):
                out = subprocess.check_output([str(CLI), "plan"], text=True)

            plan = json.loads(out)
            self.assertEqual(plan["board"], "rk3576-wuji-lubancat-3io")
            self.assertEqual(plan["kernel_dir"], td)
            self.assertEqual(plan["jobs"], 7)
            self.assertFalse(plan["build_image"])
            self.assertTrue(plan["build_dtbs"])
            self.assertFalse(plan["build_modules"])
            self.assertEqual(plan["make_targets"], ["dtbs"])

    def test_cli_overrides_kconfig_defaults(self):
        with tempfile.TemporaryDirectory() as configured_kernel:
            with tempfile.TemporaryDirectory() as cli_kernel:
                config = "\n".join(
                    [
                        "CONFIG_TARGET_RV1103_WUJI_PICO_PLUS=y",
                        f'CONFIG_KERNEL_DIR="{configured_kernel}"',
                        "CONFIG_JOBS=2",
                        "# CONFIG_BUILD_IMAGE is not set",
                        "CONFIG_BUILD_DTBS=y",
                        "# CONFIG_BUILD_MODULES is not set",
                        "",
                    ]
                )
                with temporary_sdk_config(config):
                    out = subprocess.check_output(
                        [
                            str(CLI),
                            "plan",
                            "rk3588-wuji-lubancat-5v2",
                            "--kernel-dir",
                            cli_kernel,
                            "--jobs",
                            "3",
                            "--build-image",
                            "--no-build-dtbs",
                            "--build-modules",
                            "--json",
                        ],
                        text=True,
                    )

                plan = json.loads(out)
                self.assertEqual(plan["board"], "rk3588-wuji-lubancat-5v2")
                self.assertEqual(plan["kernel_dir"], cli_kernel)
                self.assertEqual(plan["jobs"], 3)
                self.assertTrue(plan["build_image"])
                self.assertFalse(plan["build_dtbs"])
                self.assertTrue(plan["build_modules"])
                self.assertEqual(plan["make_targets"], [plan["image_target"], "modules"])

    def test_kconfig_discover_kernel(self):
        with tempfile.TemporaryDirectory() as td:
            kernel = pathlib.Path(td)
            board_dir = kernel / "wuji" / "boards"
            board_dir.mkdir(parents=True)
            (board_dir / "rv1106-wuji-menu.yaml").write_text(
                "\n".join(
                    [
                        "board: rv1106-wuji-menu",
                        "display_name: RV1106 Wuji Menu",
                        "soc: rv1106",
                        "kernel_family: rv11xx-5.10.160",
                        "compiler: rv11xx-gcc830",
                        "arch: arm",
                        "defconfig: wuji_rv1106_menu_defconfig",
                        "dts_dir: arch/arm/boot/dts/wuji",
                        "dts: rv1106g-wuji-menu.dts",
                        "dtb: rv1106g-wuji-menu.dtb",
                        "image_target: zImage",
                        "pack_mode: luckfox_boot_img",
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            config = "\n".join(
                [
                    "CONFIG_TARGET_RV1106_WUJI_PICO_PRO_MAX=y",
                    f'CONFIG_DISCOVER_KERNEL="{kernel}"',
                    "",
                ]
            )
            with temporary_sdk_config(config):
                out = subprocess.check_output([str(CLI), "list"], text=True)

            self.assertIn("rv1106-wuji-menu", out.splitlines())


if __name__ == "__main__":
    unittest.main()
