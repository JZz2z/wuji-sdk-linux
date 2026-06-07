#!/usr/bin/env python3
import json
import pathlib
import subprocess
import tempfile
import unittest


SDK_ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD = SDK_ROOT / "scripts" / "wujisdk-build"
CLI = SDK_ROOT / "scripts" / "wujisdk"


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


if __name__ == "__main__":
    unittest.main()
