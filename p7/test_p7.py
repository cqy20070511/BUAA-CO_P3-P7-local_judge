"""Regression tests for P7. From the repository root run python -m unittest p7.test_p7."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from p7 import judge

sys.path.insert(0, str(judge.ROOT / "tools"))
try:
    import generate
finally:
    sys.path.pop(0)


class P7Regression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = judge.manifest()["BASE"]
        cls.cases = {case["id"]: case for case in base["cases"]}
        cls.expected = {}
        # Generate only the fixtures, without writing into a user's tests/ tree.
        with tempfile.TemporaryDirectory() as tmp, patch.object(generate, "ROOT", Path(tmp)):
            for n in [190, *range(225, 231)]:
                program, case = generate.base_case(n) if n == 190 else generate.eret_irq_case(n)
                generate.save(program, case)
                key = case["id"]
                folder = Path(tmp) / base["path"] / key
                cls.expected[key] = json.loads((folder / "expected.json").read_text(encoding="utf-8"))
                for field in ("interrupts", "labels", "finish_pc", "title"):
                    if case[field] != cls.cases[key][field]:
                        raise AssertionError(f"{key}: stale cases.json field {field}")

    def test_eret_schedule(self):
        for n, delay in enumerate(range(4), 225):
            case = self.cases[f"B{n}"]
            self.assertEqual([e["target_pc"] for e in case["interrupts"]], ["00003020", "00004188"])
            self.assertEqual(case["interrupts"][1].get("delay_cycles", 0), delay)
        self.assertEqual([e["bd"] for e in self.expected["B230"]["exceptions"]], [1, 0])

    def test_eret_rejects_stale_epc_and_skipped_write(self):
        for n, wrong in enumerate(["0000418c", "0000418c", "00004190", "00004194", None, "00004190"], 225):
            key = f"B{n}"
            with self.subTest(case=key):
                case, exp = self.cases[key], self.expected[key]
                arms = [(i, x["target_pc"]) for i, x in enumerate(case["interrupts"])]
                ints = [(i, x["pc"], x["address"], x["byteen"]) for i, x in enumerate(exp["int"])]
                dm = [(i, x["pc"], x["address"], x["byteen"], int(x["write_bits"], 16),
                       int(x["merged_word"], 16)) for i, x in enumerate(exp["dm"])]

                def verdict(grf):
                    return judge.compare_exact_events(case, exp, grf, dm, ints, arms)["status"]

                sequences = [exp["grf"], *exp.get("grf_alternatives", [])]
                self.assertEqual(len(sequences), {227: 2, 228: 3}.get(n, 1))
                for retired, seq in enumerate(sequences):
                    writes = [(i, x["pc"], x["reg"], x["value"]) for i, x in enumerate(seq)]
                    self.assertEqual(verdict(writes), "AC")
                    if n == 229:
                        self.assertEqual(verdict([e for e in writes if e[2] != 7]), "WA")
                        continue
                    index = max(i for i, pc, _, _ in writes if pc == case["labels"]["read_epc"])
                    self.assertEqual(writes[index][3], f"{0x3020 + 4*retired:08x}")
                    writes[index] = (*writes[index][:3], wrong)
                    self.assertEqual(verdict(writes), "WA")
                    if len(sequences) > 1:
                        # A valid EPC but from the wrong commit boundary must fail.
                        writes[index] = (*writes[index][:3], "00003020" if retired else "00003024")
                        self.assertEqual(verdict(writes), "WA")

    def test_timer_checks_every_entry(self):
        case, exp = self.cases["B190"], self.expected["B190"]
        lines = [f"P7_GRF {i} {x['pc']} {x['reg']} {x['minimum']:08x}"
                 for i, x in enumerate(exp["read_checks"], 1)]
        for i in range(1, 4):
            lines.extend([f"P7_GRF {i*200} 00004180 26 80000400",
                          f"P7_GRF {i*200+1} 00004184 27 000031e0",
                          f"P7_GRF {i*200+2} 00004190 20 {i:08x}"])
        lines.extend(["P7_DM 650 00003228 00002e00 f 00000003 00000003",
                      f"P7_GRF 680 {case['finish_pc']} 30 0000cafe", "P7_DONE 692"])
        log = "\n".join(lines)

        def verdict(text):
            return judge.evaluate(case, exp, text)["status"]

        self.assertEqual(verdict(log), "AC")
        for i in range(1, 4):
            cause = f"P7_GRF {i*200} 00004180 26 80000400"
            epc = f"P7_GRF {i*200+1} 00004184 27 000031e0"
            for field, bad in [(cause, "80000420"), (cause, "80000800"), (cause, "80000401"),
                               (epc, "0000418c"), (epc, "000031e2"), (epc, "000031ec")]:
                with self.subTest(entry=i, value=bad):
                    self.assertEqual(verdict(log.replace(field, field[:-8] + bad)), "WA")
            self.assertEqual(verdict(log.replace(epc, "")), "WA")
            self.assertEqual(verdict(log.replace(epc, epc + "\n" + epc)), "WA")
            self.assertEqual(verdict(log.replace(cause + "\n" + epc, epc + "\n" + cause)), "WA")
        # A non-branch in the loop is legal with BD clear.
        self.assertEqual(verdict(log.replace("80000400", "00000400").replace("000031e0", "000031ec")), "AC")

    def test_gbk_zip_does_not_modify_submission(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "cpu.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("cpu.v", "// 中文注释\nmodule mips; endmodule\n".encode("gbk"))
                archive.writestr("defs.vh", "// 头文件\n`define WIDTH 32\n".encode("gbk"))
            original = path.read_bytes()
            dest = Path(tmp) / "copy"
            units = judge.prepare_sources(path, dest)
            self.assertEqual(len(units), 1)
            self.assertEqual(units[0].read_text(encoding="ascii").splitlines()[1], "module mips; endmodule")
            self.assertEqual((dest / "defs.vh").read_text(encoding="ascii").splitlines()[1], "`define WIDTH 32")
            self.assertEqual(path.read_bytes(), original)
