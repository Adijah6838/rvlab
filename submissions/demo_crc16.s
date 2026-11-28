solve:
    lui t0, 0x10000
    li t1, 0xFFFF
    li a1, 0xFFFF
    li a2, 0x8000
    li t6, 0x1021
.read:
    lw t2, 4(t0)
    addi t3, t2, 1
    beqz t3, .done
    slli t2, t2, 8
    xor t1, t1, t2
    li t4, 8
.bit:
    and t3, t1, a2
    slli t1, t1, 1
    beqz t3, .nox
    xor t1, t1, t6
.nox:
    addi t4, t4, -1
    bnez t4, .bit
    and t1, t1, a1
    j .read
.done:
    srli t2, t1, 8
    sb t2, 0(t0)
    sb t1, 0(t0)
    li a0, 0
    ret
