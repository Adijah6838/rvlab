import re

class AsmError(Exception): pass

REG = {"zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4, "t0": 5, "t1": 6, "t2": 7, "s0": 8, "fp": 8, "s1": 9}
REG.update({f"a{i}": 10 + i for i in range(8)})
REG.update({f"s{i}": 16 + i for i in range(2, 12)})
REG.update({f"t{i}": 25 + i for i in range(3, 7)})
REG.update({f"x{i}": i for i in range(32)})

R_OPS = {"add": (0, 0), "sub": (0, 0x20), "sll": (1, 0), "slt": (2, 0), "sltu": (3, 0), "xor": (4, 0),
         "srl": (5, 0), "sra": (5, 0x20), "or": (6, 0), "and": (7, 0),
         "mul": (0, 1), "div": (5, 1), "rem": (7, 1), "divu": (5, 1), "remu": (7, 1)}
I_OPS = {"addi": 0, "slti": 2, "sltiu": 3, "xori": 4, "ori": 6, "andi": 7}
SH_OPS = {"slli": (1, 0), "srli": (5, 0), "srai": (5, 0x20)}
LOADS, STORES = {"lw": 2, "lbu": 4}, {"sw": 2, "sb": 0}
BR = {"beq": 0, "bne": 1, "blt": 4, "bge": 5, "bltu": 6, "bgeu": 7}
MEM = re.compile(r"^(-?\w+)\((\w+)\)$")

def sext32(v):
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >> 31 else v

def split_li(v):
    v &= 0xFFFFFFFF
    lo = v & 0xFFF
    if lo >= 0x800: lo -= 0x1000
    return ((v - lo) >> 12) & 0xFFFFF, lo

def _chk(v, lo, hi, what, ln):
    if not lo <= v <= hi: raise AsmError(f"line {ln}: {what} {v} out of range")
    return v

def r_(op, f3, f7, rd, rs1, rs2): return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op
def i_(op, f3, rd, rs1, imm, ln=0):
    _chk(imm, -2048, 2047, "imm12", ln); return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op
def s_(op, f3, rs1, rs2, imm, ln=0):
    _chk(imm, -2048, 2047, "imm12", ln)
    return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | ((imm & 0x1F) << 7) | op
def b_(op, f3, rs1, rs2, imm, ln=0):
    _chk(imm, -4096, 4094, "branch offset", ln)
    if imm % 2: raise AsmError(f"line {ln}: odd branch offset")
    return ((((imm >> 12) & 1) << 31) | (((imm >> 5) & 0x3F) << 25) | (rs2 << 20) | (rs1 << 15)
            | (f3 << 12) | (((imm >> 1) & 0xF) << 8) | (((imm >> 11) & 1) << 7) | op)
def u_(op, rd, imm20): return ((imm20 & 0xFFFFF) << 12) | (rd << 7) | op
def j_(op, rd, imm, ln=0):
    _chk(imm, -(1 << 20), (1 << 20) - 2, "jump offset", ln)
    if imm % 2: raise AsmError(f"line {ln}: odd jump offset")
    return ((((imm >> 20) & 1) << 31) | (((imm >> 1) & 0x3FF) << 21) | (((imm >> 11) & 1) << 20)
            | (((imm >> 12) & 0xFF) << 12) | (rd << 7) | op)

def _size(mn, ops):
    if mn == "li":
        return 4 if -2048 <= sext32(int(ops[1], 0)) <= 2047 else 8
    return 4

def assemble(src: str) -> bytes:
    items, labels, addr = [], {}, 0
    for ln, raw in enumerate(src.splitlines(), 1):
        line = re.split(r"[#;]", raw, maxsplit=1)[0].strip()
        while True:
            m = re.match(r"^([A-Za-z_.][\w.]*):\s*(.*)$", line)
            if not m: break
            if m[1] in labels: raise AsmError(f"line {ln}: duplicate label {m[1]}")
            labels[m[1]] = addr; line = m[2]
        if not line: continue
        parts = line.split(None, 1)
        mn = parts[0].lower()
        ops = [o.strip() for o in parts[1].split(",")] if len(parts) > 1 else []
        items.append((addr, mn, ops, ln)); addr += _size(mn, ops)
    words = []
    for pc, mn, o, ln in items:
        words += _enc(mn, o, pc, labels, ln)
    return b"".join(w.to_bytes(4, "little") for w in words)

def _enc(mn, o, pc, labels, ln):
    def P(t):
        if t not in REG: raise AsmError(f"line {ln}: bad register {t!r}")
        return REG[t]
    def T(t):
        if t in labels: return labels[t] - pc
        try: return int(t, 0)
        except ValueError: raise AsmError(f"line {ln}: unknown label/offset {t!r}")
    try:
        if mn == ".word": return [int(o[0], 0) & 0xFFFFFFFF]
        if mn == "nop": return [i_(0x13, 0, 0, 0, 0)]
        if mn == "mv": return [i_(0x13, 0, P(o[0]), P(o[1]), 0)]
        if mn == "not": return [i_(0x13, 4, P(o[0]), P(o[1]), -1)]
        if mn == "neg": return [r_(0x33, 0, 0x20, P(o[0]), 0, P(o[1]))]
        if mn == "li":
            v = int(o[1], 0)
            if -2048 <= sext32(v) <= 2047: return [i_(0x13, 0, P(o[0]), 0, sext32(v), ln)]
            hi, lo = split_li(v)
            return [u_(0x37, P(o[0]), hi), i_(0x13, 0, P(o[0]), P(o[0]), lo, ln)]
        if mn == "j": return [j_(0x6F, 0, T(o[0]), ln)]
        if mn == "call": return [j_(0x6F, 1, T(o[0]), ln)]
        if mn == "ret": return [i_(0x67, 0, 0, 1, 0)]
        if mn == "beqz": return [b_(0x63, 0, P(o[0]), 0, T(o[1]), ln)]
        if mn == "bnez": return [b_(0x63, 1, P(o[0]), 0, T(o[1]), ln)]
        if mn in R_OPS: f3, f7 = R_OPS[mn]; return [r_(0x33, f3, f7, P(o[0]), P(o[1]), P(o[2]))]
        if mn in I_OPS: return [i_(0x13, I_OPS[mn], P(o[0]), P(o[1]), int(o[2], 0), ln)]
        if mn in SH_OPS:
            f3, f7 = SH_OPS[mn]; sh = _chk(int(o[2], 0), 0, 31, "shamt", ln)
            return [i_(0x13, f3, P(o[0]), P(o[1]), (f7 << 5) | sh, ln)]
        if mn in LOADS:
            m = MEM.match(o[1]); return [i_(0x03, LOADS[mn], P(o[0]), P(m[2]), int(m[1], 0), ln)]
        if mn in STORES:
            m = MEM.match(o[1]); return [s_(0x23, STORES[mn], P(m[2]), P(o[0]), int(m[1], 0), ln)]
        if mn in BR: return [b_(0x63, BR[mn], P(o[0]), P(o[1]), T(o[2]), ln)]
        if mn == "jal": return [j_(0x6F, P(o[0]), T(o[1]), ln)]
        if mn == "jalr": return [i_(0x67, 0, P(o[0]), P(o[1]), int(o[2], 0), ln)]
        if mn == "lui": return [u_(0x37, P(o[0]), int(o[1], 0))]
        if mn == "auipc": return [u_(0x17, P(o[0]), int(o[1], 0))]
        if mn == "ecall": return [0x73]
    except (IndexError, TypeError):
        raise AsmError(f"line {ln}: malformed operands for {mn}")
    raise AsmError(f"line {ln}: unknown mnemonic {mn!r}")

def harness() -> str:
    L = ["_start:", "    lui sp, 0x10"]
    L += [f"    li s{k}, {0xC0DE0000 + k}" for k in range(12)]
    L += ["    call solve"]
    for k in range(12):
        L += [f"    li t0, {0xC0DE0000 + k}", f"    bne s{k}, t0, _bad_s"]
    L += ["    lui t0, 0x10", "    bne sp, t0, _bad_sp", "    j _exit",
          "_bad_s:", "    li a0, 99", "    j _exit",
          "_bad_sp:", "    li a0, 98",
          "_exit:", "    li a7, 93", "    ecall"]
    return "\n".join(L)
