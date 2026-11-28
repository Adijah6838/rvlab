import sys
import re
import struct

REGISTERS = {
    "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4, "t0": 5, "t1": 6, "t2": 7,
    "s0": 8, "fp": 8, "s1": 9, "a0": 10, "a1": 11, "a2": 12, "a3": 13, "a4": 14, "a5": 15, "a6": 16, "a7": 17,
    "s2": 18, "s3": 19, "s4": 20, "s5": 21, "s6": 22, "s7": 23, "s8": 24, "s9": 25, "s10": 26, "s11": 27,
    "t3": 28, "t4": 29, "t5": 30, "t6": 31
}
for i in range(32):
    REGISTERS[f"x{i}"] = i

def reg(r):
    r = r.strip()
    if r not in REGISTERS:
        raise ValueError(f"Unknown register: {r}")
    return REGISTERS[r]

def imm(i, labels=None, current_pc=0):
    i = i.strip()
    if labels and i in labels:
        return labels[i] - current_pc
    if i.startswith("0x") or i.startswith("-0x"):
        return int(i, 16)
    return int(i)

def encode_r(opcode, funct3, funct7, rd, rs1, rs2):
    return (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

def encode_i(opcode, funct3, rd, rs1, imm_val):
    imm_val &= 0xFFF
    return (imm_val << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | opcode

def encode_s(opcode, funct3, rs1, rs2, imm_val):
    imm_val &= 0xFFF
    imm_11_5 = (imm_val >> 5) & 0x7F
    imm_4_0 = imm_val & 0x1F
    return (imm_11_5 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (imm_4_0 << 7) | opcode

def encode_b(opcode, funct3, rs1, rs2, imm_val):
    imm_val &= 0x1FFF
    imm_12 = (imm_val >> 12) & 1
    imm_10_5 = (imm_val >> 5) & 0x3F
    imm_4_1 = (imm_val >> 1) & 0xF
    imm_11 = (imm_val >> 11) & 1
    return (imm_12 << 31) | (imm_10_5 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (imm_4_1 << 8) | (imm_11 << 7) | opcode

def encode_u(opcode, rd, imm_val):
    return ((imm_val << 12) & 0xFFFFF000) | (rd << 7) | opcode

def encode_j(opcode, rd, imm_val):
    imm_val &= 0x1FFFFF
    imm_20 = (imm_val >> 20) & 1
    imm_10_1 = (imm_val >> 1) & 0x3FF
    imm_11 = (imm_val >> 11) & 1
    imm_19_12 = (imm_val >> 12) & 0xFF
    return (imm_20 << 31) | (imm_19_12 << 12) | (imm_11 << 20) | (imm_10_1 << 21) | (rd << 7) | opcode

def assemble(src_path, out_path):
    lines = []
    with open(src_path, "r", encoding="utf-8-sig") as f:
        for line in f:
            line = line.split("#")[0].split("//")[0].strip()
            if line:
                lines.append(line)

    labels = {}
    pc = 0
    for line in lines:
        if line.endswith(":"):
            labels[line[:-1]] = pc
        else:
            parts = line.replace(",", " ").split()
            if parts[0] == ".org":
                pc = imm(parts[1])
            elif parts[0] == ".word":
                pc += 4
            elif parts[0] == ".byte":
                pc += len(parts) - 1
            else:
                pc += 4

    binary = bytearray()
    pc = 0
    for line in lines:
        if line.endswith(":"):
            continue

        parts = line.replace(",", " ").split()
        mnemonic = parts[0]
        args = parts[1:]

        if mnemonic == ".org":
            target = imm(args[0])
            while pc < target:
                binary.append(0)
                pc += 1
            continue
        elif mnemonic == ".word":
            val = imm(args[0], labels, pc)
            binary.extend(struct.pack("<I", val))
            pc += 4
            continue

        if mnemonic == "nop":
            parts = ["addi", "zero", "zero", "0"]
        elif mnemonic == "mv":
            parts = ["addi", args[0], args[1], "0"]
        elif mnemonic == "li":
            val = imm(args[1], labels, pc)
            if -2048 <= val <= 2047:
                parts = ["addi", args[0], "zero", str(val)]
            elif (val & 0xFFF) == 0:
                upper = (val >> 12) & 0xFFFFF
                parts = ["lui", args[0], hex(upper)]
            else:
                raise ValueError(f"li value {val} requires two instructions. Use lui + addi.")
        elif mnemonic == "j":
            parts = ["jal", "zero", args[0]]
        elif mnemonic == "ret":
            parts = ["jalr", "zero", "ra", "0"]

        mnemonic = parts[0]
        args = parts[1:]

        if mnemonic in ["add", "sub", "sll", "slt", "sltu", "xor", "srl", "sra", "or", "and"]:
            f7 = 0x20 if mnemonic in ["sub", "sra"] else 0x00
            f3 = {"add":0,"sub":0,"sll":1,"slt":2,"sltu":3,"xor":4,"srl":5,"sra":5,"or":6,"and":7}[mnemonic]
            inst = encode_r(0x33, f3, f7, reg(args[0]), reg(args[1]), reg(args[2]))
        elif mnemonic in ["addi", "slti", "sltiu", "xori", "ori", "andi"]:
            f3 = {"addi":0,"slti":2,"sltiu":3,"xori":4,"ori":6,"andi":7}[mnemonic]
            inst = encode_i(0x13, f3, reg(args[0]), reg(args[1]), imm(args[2], labels, pc))
        elif mnemonic in ["slli", "srli", "srai"]:
            f3 = 1 if mnemonic == "slli" else 5
            f7 = 0x20 if mnemonic == "srai" else 0
            inst = encode_i(0x13, f3, reg(args[0]), reg(args[1]), (f7 << 5) | (imm(args[2]) & 0x1F))
        elif mnemonic in ["lb", "lh", "lw", "lbu", "lhu"]:
            f3 = {"lb":0,"lh":1,"lw":2,"lbu":4,"lhu":5}[mnemonic]
            m = re.match(r"(-?\w+)\((.*)\)", "".join(args[1:]))
            if not m: raise ValueError(f"Invalid load syntax: {line}")
            inst = encode_i(0x03, f3, reg(args[0]), reg(m.group(2)), imm(m.group(1), labels, pc))
        elif mnemonic in ["sb", "sh", "sw"]:
            f3 = {"sb":0,"sh":1,"sw":2}[mnemonic]
            m = re.match(r"(-?\w+)\((.*)\)", "".join(args[1:]))
            if not m: raise ValueError(f"Invalid store syntax: {line}")
            inst = encode_s(0x23, f3, reg(m.group(2)), reg(args[0]), imm(m.group(1), labels, pc))
        elif mnemonic in ["beq", "bne", "blt", "bge", "bltu", "bgeu"]:
            f3 = {"beq":0,"bne":1,"blt":4,"bge":5,"bltu":6,"bgeu":7}[mnemonic]
            inst = encode_b(0x63, f3, reg(args[0]), reg(args[1]), imm(args[2], labels, pc))
        elif mnemonic == "jal":
            inst = encode_j(0x6F, reg(args[0]), imm(args[1], labels, pc))
        elif mnemonic == "jalr":
            if len(args) == 2:
                args.append("0")
            inst = encode_i(0x67, 0, reg(args[0]), reg(args[1]), imm(args[2], labels, pc))
        elif mnemonic == "lui":
            inst = encode_u(0x37, reg(args[0]), imm(args[1]))
        elif mnemonic == "auipc":
            inst = encode_u(0x17, reg(args[0]), imm(args[1]))
        else:
            raise ValueError(f"Unknown instruction: {mnemonic}")

        binary.extend(struct.pack("<I", inst))
        pc += 4

    with open(out_path, "wb") as f:
        f.write(binary)
    print(f"Assembled {src_path} -> {out_path} ({len(binary)} bytes)")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python rvlab/asm.py <input.s> <output.bin>")
        sys.exit(1)
    assemble(sys.argv[1], sys.argv[2])
