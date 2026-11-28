from rvlab.asm import assemble

VEC = [("addi x1, x0, 1", 0x00100093), ("add x3, x1, x2", 0x002081B3), ("sub x3, x1, x2", 0x402081B3),
       ("mul x3, x1, x2", 0x022081B3), ("lw x5, 4(x6)", 0x00432283), ("sw x2, 8(x1)", 0x0020A423),
       ("bne x1, x2, 8", 0x00209463), ("lui x1, 0x12345", 0x123450B7), ("srai x1, x2, 3", 0x40315093),
       ("jal x0, 0", 0x0000006F), ("ecall", 0x00000073)]

def test_vectors():
    for text, want in VEC:
        assert int.from_bytes(assemble(text), "little") == want, text

def test_li_split():
    assert len(assemble("li t0, 0xFFFF")) == 8 and len(assemble("li t0, -5")) == 4