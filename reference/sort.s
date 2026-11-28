solve:
    lui t0, 0x10000
    li t1, 0x2000
.readlen:
    lw t2, 4(t0)
    addi t3, t2, 1
    beqz t3, .done
    lw t4, 4(t0)
    lw t5, 4(t0)
    lw t6, 4(t0)
    slli t4, t4, 8
    or t2, t2, t4
    slli t5, t5, 16
    or t2, t2, t5
    slli t6, t6, 24
    or t2, t2, t6
    li t3, 0
.readvals:
    beq t3, t2, .sort
    lw t4, 4(t0)
    lw t5, 4(t0)
    lw t6, 4(t0)
    lw a1, 4(t0)
    slli t5, t5, 8
    or t4, t4, t5
    slli t6, t6, 16
    or t4, t4, t6
    slli a1, a1, 24
    or t4, t4, a1
    slli t5, t3, 2
    add t5, t1, t5
    sw t4, 0(t5)
    addi t3, t3, 1
    j .readvals
.sort:
    li t3, 0
.outer:
    addi t4, t3, 1
    bge t4, t2, .out
    li t5, 0
.inner:
    add t6, t3, t5
    addi t6, t6, 1
    bge t6, t2, .nextouter
    slli t4, t5, 2
    add t4, t1, t4
    lw t6, 0(t4)
    addi t4, t4, 4
    lw a0, 0(t4)
    bltu t6, a0, .noswap
    beq t6, a0, .noswap
    sw a0, -4(t4)
    sw t6, 0(t4)
.noswap:
    addi t5, t5, 1
    j .inner
.nextouter:
    addi t3, t3, 1
    j .outer
.out:
    li t3, 0
.write:
    beq t3, t2, .readlen
    slli t4, t3, 2
    add t4, t1, t4
    lw t5, 0(t4)
    sb t5, 0(t0)
    srli t5, t5, 8
    sb t5, 0(t0)
    srli t5, t5, 8
    sb t5, 0(t0)
    srli t5, t5, 8
    sb t5, 0(t0)
    addi t3, t3, 1
    j .write
.done:
    li a0, 0
    ret
