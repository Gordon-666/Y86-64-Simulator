# Y86-64 顺序处理器模拟器

基于 [ICS 课程 Python 模板](https://github.com/ICS-26Fall-FDU/PJ-Y86-Simulator-py)。使用 Python 3 标准库，支持 12 种主操作码。CPU 从标准输入加载 .yo 机器码，逐条执行并输出包含 PC、REG、MEM、CC 和 STAT 的 JSON 快照。

## 运行和验证

```sh
python test.py --bin "python cpu.py"
python -B check_extra.py
python -B demo.py
```

在 PowerShell 中可以用 `Get-Content test/asum.yo | python cpu.py` 查看完整 JSON。在 Bash 中使用 `python cpu.py < test/asum.yo`。

## 观察指令执行

```sh
python demo.py --all
python demo.py --pc 0x77
python demo.py test/poptest.yo --pc 0x16
python demo.py test/prog1.yo --step
```

- demo.py 调用 cpu.py 的六个阶段，默认显示 asum.yo 中的调用、跳转、返回和停机。PC 是当前指令地址，next 是执行后的地址。
- 0x077 处的 mrmovq 依次从 0x18、0x20、0x28、0x30 取数。0x087 的 jne 共判断五次，前四次跳转，最后一次顺序执行。程序在第 34 步停机，%rax 为 0xabcdabcdabcd。
- poptest.yo 中的 popq %rsp 会写两次同一寄存器。先写栈顶加八的结果 0x100，再写弹出的 0xabcd。

## 实现

取指通过游标计算 valP，译码选择两个源寄存器。执行阶段在 Python 整数上计算有符号结果，再截断到 64 位。只有 OPq 改写条件码。访存和写回分别处理内存与寄存器。最后根据指令选择 valP、valC 或 valM 作为下一条指令的地址。

取指失败立即记录状态。按课程模板，访存越界仍执行写回，随后停机并保留当前 PC。check_extra.py 验证溢出、条件判断、栈指针别名、地址异常和演示轨迹。
