"""运行 python -B check_extra.py。只在测试时读取参考答案。"""
import contextlib
import io
import json
from pathlib import Path
import unittest

from cpu import Y86Simulator, RAX, RBX, RSP, ADR, INS, HLT, AOK
from demo import DemoCPU, step


def run_code(code, **registers):
    cpu = Y86Simulator(64)
    cpu.load_program(["0: " + code])
    for reg, name in cpu.REG_NAMES.items():
        if name in registers:
            cpu.REG[reg] = cpu.uint64(registers[name])
    with contextlib.redirect_stdout(io.StringIO()):
        cpu.run()
    return cpu


class Checks(unittest.TestCase):
    def test_overflow(self):
        for op, a, b, expected, sf in [
            ("60", 1, 2**63 - 1, -(2**63), 1),
            ("61", 1, -(2**63), 2**63 - 1, 0),
        ]:
            with self.subTest(op=op):
                c = run_code(op + "03 00", rax=a, rbx=b)
                self.assertEqual(c.to_signed64(c.REG[RBX]), expected)
                self.assertEqual(c.CC, {"ZF": 0, "SF": sf, "OF": 1})

    def test_xor_clears_overflow(self):
        c = run_code("6003 6333 00", rax=1, rbx=2**63-1)
        self.assertEqual(c.CC, {"ZF": 1, "SF": 0, "OF": 0})

    def test_negative_displacement(self):
        c = run_code("4003 f8ffffffffffffff 5033 f8ffffffffffffff 00", rax=123, rbx=48)
        self.assertEqual((c.read_mem(40, 8), c.REG[RBX]), (123, 123))

    def test_cmov_and_jump(self):
        # subq %rax,%rbx 后，条件传送与跳转都使用同一份条件码。
        for a, b in [(1, 1), (2, 1), (1, 2), (1, -2**63), (-1, 2**63-1)]:
            for f, taken in enumerate([True, b<=a, b<a, b==a, b!=a, b>=a, b>a]):
                with self.subTest(a=a, b=b, f=f):
                    c = run_code(f"6103 2{f}01 7{f}0e00000000000000 10 00", rax=a, rbx=b)
                    self.assertEqual(c.trace[2]["PC"], 14 if taken else 13)
                    self.assertEqual(c.trace[1]["REG"]["rcx"], a if taken else 0)

    def test_stack_alias(self):
        c = run_code("a04f b00f 00", rsp=56)
        self.assertEqual(c.REG[RAX], 56)
        c = run_code("a00f b04f 00", rsp=56, rax=123)
        self.assertEqual(c.REG[RSP], 123)

    def test_bad_push_writes_rsp_only(self):
        c = run_code("a00f", rax=7)
        self.assertEqual((c.STAT, c.PC, c.trace[-1]["REG"]["rsp"]), (ADR, 0, -8))
        self.assertEqual(c.memory, bytes.fromhex("a00f") + bytes(62))

    def test_bad_read(self):
        c = run_code("5003 0000000000000000", rax=7, rbx=57)
        self.assertEqual((c.STAT, c.PC, c.REG[RAX]), (ADR, 0, 0))

    def test_bad_fetch(self):
        for code in ("ff", "6700", "27ab", "30ff"):
            self.assertEqual(run_code(code).STAT, INS)
        c = run_code("70 4000000000000000")
        self.assertEqual((c.STAT, c.PC), (ADR, 64))
        c = run_code("10"*62 + "30f0")
        self.assertEqual((c.STAT, c.PC), (ADR, 62))
        self.assertEqual(run_code("00").STAT, HLT)

    def test_demo_matches_all_reference_snapshots(self):
        base = Path(__file__).parent
        for path in sorted((base / "test").glob("*.yo")):
            with self.subTest(program=path.name):
                c = DemoCPU()
                c.load_program(path.read_text(encoding="utf-8").splitlines())
                ref = json.loads((base / "answer" / (path.stem + ".json")).read_text())
                for i, expected in enumerate(ref, 1):
                    self.assertEqual(c.STAT, AOK)
                    step(c)
                    c.dump_state()
                    self.assertEqual(c.trace[-1], expected, f"{path.name} step {i}")
                self.assertNotEqual(c.STAT, AOK)


if __name__ == "__main__":
    unittest.main(verbosity=2)
