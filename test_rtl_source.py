"""Run from the repository root with python -m unittest test_rtl_source."""
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

import judge as p6
from p4 import judge as p4
from p4.exam2025 import grade
from p5 import judge as p5
from p7 import judge as p7
from rtl_source import normalize_rtl_copy


class VerilogSourceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_encodings_and_line_numbers(self):
        path = self.root / "cpu.v"
        text = "// 顶层\r\nmodule/* 中文 */mips;\r\n/* 第一行\r\n第二行 */endmodule // 结束"
        for encoding in ("utf-8", "utf-8-sig", "gb2312", "gbk", "gb18030", "utf-16", "utf-32"):
            with self.subTest(encoding=encoding):
                path.write_bytes(text.encode(encoding))
                normalize_rtl_copy(path)
                lines = path.read_bytes().decode("ascii").splitlines()
                self.assertEqual([line.strip() for line in lines], ["", "module mips;", "", "endmodule"])

    def test_literals_and_escaped_names_survive_mixed_comments(self):
        path = self.root / "cpu.v"
        code = r'localparam S = "中文 \"http://host/*path*/\""; wire \a//b ; wire \c/*d*/ ;'
        path.write_bytes(code.encode() + b" // \xff" + "测试".encode("gbk") + b"\n")
        self.assertEqual(normalize_rtl_copy(path).strip(), code)
        self.assertEqual(path.read_text(encoding="utf-8").strip(), code)

    def test_invalid_rtl_still_reports_file_and_line(self):
        path = self.root / "broken.v"
        for problem in (b"\xff", b"/* unfinished", b"/*/"):
            with self.subTest(problem=problem):
                path.write_bytes(b"// \xff\nmodule mips;\n" + problem)
                with self.assertRaisesRegex(ValueError, r"broken\.v:3"):
                    normalize_rtl_copy(path)

    def test_all_stages_zip_with_header(self):
        source = self.root / "cpu.zip"
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr("rtl/cpu.v", ('`include "defs.vh"\nmodule/*说明*/mips;\n'
                                           'localparam S = "// module mips $finish";\n'
                                           'endmodule // 尾注').encode("utf-8-sig"))
            archive.writestr("rtl/defs.vh", "/* 位宽 */\n`define WIDTH 32\n".encode("gbk"))
            archive.writestr("rtl/helper.v", "// 示例 module mips 和 $finish\nmodule helper; endmodule")
        original = source.read_bytes()
        for stage in (p4, p5, p6, p7):
            with self.subTest(stage=stage.__name__):
                dest = self.root / stage.__name__
                units = stage.prepare_sources(source, dest)
                self.assertEqual({p.name for p in units}, {"cpu.v", "helper.v"})
                self.assertIn(b"module mips;", (dest / "rtl/cpu.v").read_bytes())
                self.assertEqual((dest / "rtl/defs.vh").read_bytes().strip(), b"`define WIDTH 32")
                self.assertEqual(source.read_bytes(), original)

    def test_p4_comments_do_not_select_testbench_or_state_probes(self):
        source = self.root / "cpu.v"
        raw = ('module mips;\n// 示例 $display("@%h <= %h", pc, WD);\n'
               '/* 已删除 wire [31:0] pc; regwrite RegAddr RegData Memwrite addr WD */\n'
               'endmodule\n').encode("gbk")
        source.write_bytes(raw)
        dest = self.root / "build"
        dest.mkdir()
        units = p4.prepare_sources(source, dest)
        self.assertFalse(p4.prints_write_log(units))
        self.assertFalse(p4.top_can_be_probed(units))
        self.assertEqual(grade.detect_probes(units), {})
        self.assertIn("SPE/basic", {row["case"] for row in grade.load_cases()})
        self.assertEqual(source.read_bytes(), raw)

    def test_real_tasks_are_checked_after_quoted_slashes(self):
        source = self.root / "cpu.v"
        for stage in (p4, p5, p6, p7):
            with self.subTest(stage=stage.__name__):
                task = "$finish" if stage in (p4, p5) else "$display"
                source.write_text(f'module mips; localparam S = "//"; initial {task}; endmodule', encoding="utf-8")
                dest = self.root / stage.__name__
                dest.mkdir()
                with self.assertRaisesRegex(ValueError, "\\" + task):
                    stage.prepare_sources(source, dest)

    @unittest.skipUnless(shutil.which("node"), "WASM integration requires Node.js")
    def test_wasm_compiles_long_comments_but_rejects_syntax_errors(self):
        case = p6.ROOT / p6.manifest()["Q11"]["path"] / "01"
        if not (case / "expected.log").is_file():
            self.skipTest("Run python prepare_data.py first")
        src = self.root / "mips.v"
        base = (p6.ROOT / "tools/reference_cpu.v").read_text(encoding="utf-8")
        for suffix, expected in [("", "AC"), ("\nwire = ;", "CE")]:
            with self.subTest(expected=expected):
                raw = ("//" + "流水线" * 5000 + "\n" + base + suffix).encode("utf-8-sig")
                src.write_bytes(raw)
                report = p6.judge("Q11", src, case_ids=["01"], save=False, backend="wasm")
                self.assertEqual(report["results"][0]["status"], expected, report["results"][0])
                self.assertEqual(src.read_bytes(), raw)
