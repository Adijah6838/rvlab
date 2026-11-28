import pathlib, sys, tempfile
from rvlab.cli import grade
REF = pathlib.Path("reference/crc16.s")
MUTANTS = [
    ("poly_typo", "li t6, 0x1021", "li t6, 0x1020"),
    ("init_zero", "li t1, 0xFFFF", "li t1, 0"),
    ("wrong_mask", "and t1, t1, a1", "and t1, t1, t6"),
    ("wrong_bit_test", "and t3, t1, a2", "and t3, t1, a1"),
    ("seven_bits", "li t4, 8", "li t4, 7"),
    ("hi_byte_shift", "srli t2, t1, 8", "srli t2, t1, 7"),
    ("no_poly_xor", "xor t1, t1, t6", "nop"),
    ("eof_never", "addi t3, t2, 1", "addi t3, t2, 2"),
    ("bad_rx_addr", "lw t2, 4(t0)", "lw t2, 0(t0)"),
    ("clobber_s0", "lui t0, 0x10000", "li s0, 1\n    lui t0, 0x10000"),
    ("nonzero_return", "li a0, 0", "li a0, 1"),
]
src = REF.read_text()
survivors = []
for name, old, new in MUTANTS:
    assert src.count(old) == 1, f"{name}: pattern must occur exactly once"
    p = pathlib.Path(tempfile.mkdtemp()) / f"{name}.s"
    p.write_text(src.replace(old, new, 1))
    r = grade("crc16", p)
    if r["score"] == 1.0: survivors.append(name)
print(f"killed {len(MUTANTS) - len(survivors)}/{len(MUTANTS)}")
if survivors: sys.exit(f"SURVIVORS (tests too weak): {survivors}")
