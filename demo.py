"""直接运行 cpu.py 的六个阶段。默认显示控制流，--all 看全部，--step 单步。"""
import argparse
from pathlib import Path
from cpu import Y86Simulator, AOK, HLT, ADR, INS, RAX, RSI, RSP, I_JMP, I_CALL, I_RET

STATUS = {AOK: "AOK", HLT: "HLT", ADR: "ADR", INS: "INS"}


def step(cpu):
    """与模板 run 的异常检查顺序一致，额外收集可读的中间值。"""
    cpu.fetch()
    if cpu.STAT != AOK:
        return [f"F  {STATUS[cpu.STAT]}  stop at PC={cpu.PC:#x}"]
    info = [f"F  icode={cpu.icode:x} ifun={cpu.ifun:x} rA={cpu.rA:x} "
            f"rB={cpu.rB:x} valC={cpu.valC:#x} valP={cpu.valP:#x}"]
    cpu.decode()
    info.append(f"D  valA={cpu.valA:#x} valB={cpu.valB:#x}")
    cpu.execute()
    info.append(f"E  valE={cpu.valE:#x} Cnd={int(cpu.Cnd)} CC={cpu.CC}")
    cpu.access = "-"
    cpu.memory_stage()
    info.append(f"M  {cpu.access}  valM={cpu.valM:#x}  {STATUS[cpu.STAT]}")
    before = cpu.REG.copy()
    cpu.write_back()
    changes = [f"%{name}: {before[k]:#x} -> {cpu.REG[k]:#x}"
               for k, name in cpu.REG_NAMES.items() if before[k] != cpu.REG[k]]
    info.append("W  " + (", ".join(changes) or "no register change"))
    if cpu.STAT == AOK:
        cpu.update_pc()
        info.append(f"P  PC={cpu.PC:#x}")
    else:
        info.append("P  skipped")
    return info


class DemoCPU(Y86Simulator):
    """记录访存操作，数据读写仍交给模板。"""
    def read_mem(self, addr, size):
        value = super().read_mem(addr, size)
        self.access = f"read [{addr:#x}] -> {value:#x}"
        return value

    def write_mem(self, addr, size, value):
        super().write_mem(addr, size, value)
        self.access = f"write [{addr:#x}] <- {value:#x}" if self.STAT == AOK else "write blocked"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("program", nargs="?", type=Path,
                        default=Path(__file__).parent / "test" / "asum.yo")
    parser.add_argument("--all", action="store_true", help="显示所有指令")
    parser.add_argument("--step", action="store_true", help="逐条按回车")
    parser.add_argument("--pc", type=lambda s: int(s, 0), help="仅详解指定地址，例如 0x77")
    args = parser.parse_args()
    lines = args.program.read_text(encoding="utf-8-sig").splitlines()
    cpu = DemoCPU()
    cpu.load_program(lines)
    labels = {}
    for line in lines:
        code, _, asm = line.partition("|")
        addr, _, data = code.partition(":")
        if data.strip():
            labels[int(addr, 16)] = " ".join(asm.split("#")[0].split(":")[-1].split())
    print(args.program.name, " |  registers shown AFTER each instruction")
    print(" #  PC     instruction              next     rsi  ZF    rsp             rax")
    for n in range(1, 10001):
        pc = cpu.PC
        asm = "bad PC"
        if 0 <= pc < cpu.mem_size:
            asm = labels.get(pc) or f"byte {cpu.memory[pc]:02x}"
        info = step(cpu)
        show = args.all or args.step or cpu.icode in (I_JMP, I_CALL, I_RET) or cpu.STAT != AOK
        if args.pc is not None:
            show = pc == args.pc
        if show:
            print(f"{n:2}  {pc:#05x}  {asm:23}  {cpu.PC:#05x}  {cpu.REG[RSI]:5}  "
                  f"{cpu.CC['ZF']:2}  {cpu.REG[RSP]:#05x}  {cpu.REG[RAX]:#014x}")
            if args.step or args.pc is not None:
                print("\n".join("    " + line for line in info))
            if args.step and cpu.STAT == AOK and input("Enter: next | q: quit > ").strip() == "q":
                return
        if cpu.STAT != AOK:
            print(f"{STATUS[cpu.STAT]} | {n} steps | PC={cpu.PC:#x} | %rax={cpu.REG[RAX]:#x}")
            return
    raise SystemExit("Stopped after 10000 steps")


if __name__ == "__main__":
    main()
