# RVLAB ISA Specification (RV32-Subset)

## 1. Registers
- 32 general-purpose registers (`x0` through `x31`).
- `x0` is hardwired to 0. Writes to `x0` are discarded.
- ABI Names: `zero`(x0), `ra`(x1), `sp`(x2), `gp`(x3), `tp`(x4), `t0-t2`(x5-x7), `s0/fp`(x8), `s1`(x9), `a0-a7`(x10-x17), `s2-s11`(x18-x27), `t3-t6`(x28-x31).
- `pc` (Program Counter) is not directly accessible as a general register, but is modified by branch/jump instructions.

## 2. Memory Map
- **RAM:** `0x00000000` to `0x0000FFFF` (64 KiB). Little-endian.
- **Stack:** Grows downward. At reset, `sp` (`x2`) is initialized to `0x00010000`.
- **MMIO (Memory-Mapped I/O):**
  - `0x10000000` (UART TX): Writing a byte here prints it to the host console.
  - `0x10000004` (UART RX): Reading here returns the next byte from the host input buffer. Returns `-1` if empty.
  - `0x10000008` (Halt): Writing any value here successfully terminates the emulator (graceful exit).

## 3. Reset State
- `pc = 0x00000000`
- `sp = 0x00010000`
- All other registers = `0x00000000`
- Memory is zero-initialized, then the program is loaded at `0x00000000`.

## 4. Instruction Set (RV32I Subset)
The emulator must support the following base integer instructions (encodings follow the official RISC-V unprivileged spec):
- **Integer Register-Immediate:** `addi`, `slli`, `srli`, `srai`, `andi`, `ori`, `xori`, `slti`, `sltiu`
- **Integer Register-Register:** `add`, `sub`, `sll`, `srl`, `sra`, `and`, `or`, `xor`, `slt`, `sltu`
- **Loads:** `lw`, `lh`, `lhu`, `lb`, `lbu` (Address must be naturally aligned. Misaligned access = fault).
- **Stores:** `sw`, `sh`, `sb`
- **Branches:** `beq`, `bne`, `blt`, `bge`, `bltu`, `bgeu`
- **Jumps:** `jal`, `jalr`
- **Upper Immediate:** `lui`, `auipc`

*Note: `fence` and `ecall`/`ebreak` are not required. Termination is handled via the MMIO Halt register.*

## 5. Cycle Model
- Every successfully executed instruction costs exactly **1 cycle**.
- A fault (e.g., misaligned memory access, out-of-bounds PC) immediately halts the emulator and flags an error.