from __future__ import annotations

REGS = ["zero","ra","sp","gp","tp","t0","t1","t2","s0","s1","a0","a1","a2","a3","a4","a5","a6","a7","s2","s3","s4","s5","s6","s7","s8","s9","s10","s11","t3","t4","t5","t6"]

def _s(v, bits):
    if v & (1 << (bits-1)):
        v -= (1 << bits)
    return v

def dis_one(w: int, pc: int = 0) -> str:
    op = w & 0x7F
    rd = (w >> 7) & 31
    f3 = (w >> 12) & 7
    rs1 = (w >> 15) & 31
    rs2 = (w >> 20) & 31
    f7 = (w >> 25) & 0x7F
    imm_i = _s(w >> 20, 12)
    imm_s = _s(((w >> 25) << 5) | ((w >> 7) & 31), 12)
    imm_b = _s((((w >> 31) << 12) | (((w >> 7) & 1) << 11) | (((w >> 25) & 0x3F) << 5) | (((w >> 8) & 0xF) << 1)), 13)
    imm_u = w & 0xFFFFF000
    imm_j = _s((((w >> 31) << 20) | ((w & 0xFF000)) | (((w >> 20) & 1) << 11) | (((w >> 21) & 0x3FF) << 1)), 21)
    R = REGS[rd]
    A = REGS[rs1]
    B = REGS[rs2]
    if w == 0x00000073:
        return "ecall"
    if w == 0x00008067:
        return "ret"
    if op == 0x33:
        if f7 == 1:
            m = {0: "mul", 5: "div", 7: "rem"}.get(f3)
            if m:
                return f"{m} {R}, {A}, {B}"
            return f".word 0x{w:08x}"
        m = {(0,0): "add", (0,0x20): "sub", (1,0): "sll", (2,0): "slt", (3,0): "sltu", (4,0): "xor", (5,0): "srl", (5,0x20): "sra", (6,0): "or", (7,0): "and"}.get((f3, f7))
        if m:
            return f"{m} {R}, {A}, {B}"
    elif op == 0x13:
        if w == 0x00000013:
            return "nop"
        if f3 == 0:
            if rs1 == 0:
                return f"li {R}, {imm_i}"
            return f"addi {R}, {A}, {imm_i}"
        if f3 in (1, 5):
            sh = (w >> 20) & 31
            m = {1: "slli", 5: "srli" if f7 == 0 else "srai"}.get(f3)
            if m and (f7 == 0 or (f3 == 5 and f7 == 0x20)):
                return f"{m} {R}, {A}, {sh}"
        else:
            m = {2: "slti", 3: "sltiu", 4: "xori", 6: "ori", 7: "andi"}.get(f3)
            if m:
                return f"{m} {R}, {A}, {imm_i}"
    elif op == 0x03:
        m = {2: "lw", 4: "lbu"}.get(f3)
        if m:
            return f"{m} {R}, {imm_i}({A})"
    elif op == 0x23:
        m = {2: "sw", 0: "sb"}.get(f3)
        if m:
            return f"{m} {B}, {imm_s}({A})"
    elif op == 0x63:
        m = {0: "beq", 1: "bne", 4: "blt", 5: "bge", 6: "bltu", 7: "bgeu"}.get(f3)
        if m:
            return f"{m} {A}, {B}, {pc + imm_b}"
    elif op == 0x6F:
        return f"jal {R}, {pc + imm_j}"
    elif op == 0x67:
        return f"jalr {R}, {imm_i}({A})"
    elif op == 0x37:
        return f"lui {R}, {imm_u >> 12}"
    elif op == 0x17:
        return f"auipc {R}, {imm_u >> 12}"
    return f".word 0x{w:08x}"

def disassemble(words) -> list[str]:
    return [dis_one(w, i*4) for i, w in enumerate(words)]

def disassemble_bytes(data: bytes) -> list[str]:
    words = [int.from_bytes(data[i:i+4], "little") for i in range(0, len(data)-len(data)%4, 4)]
    return disassemble(words)
