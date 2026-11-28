solve:
    lui t0, 0x10000
.readlen:
    lw t1, 4(t0)
    addi t3, t1, 1
    beqz t3, .done
    lw t4, 4(t0)
    lw t5, 4(t0)
    lw t6, 4(t0)
    slli t4, t4, 8
    or t1, t1, t4
    slli t5, t5, 16
    or t1, t1, t5
    slli t6, t6, 24
    or t1, t1, t6
    li t2, 0
.copy:
    beq t2, t1, .readlen
    lw t3, 4(t0)
    sb t3, 0(t0)
    addi t2, t2, 1
    j .copy
.done:
    li a0, 0
    ret
