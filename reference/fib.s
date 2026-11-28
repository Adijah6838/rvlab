solve:
    lui t0, 0x10000
.read:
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
    li t3, 1
    li t4, 0
.loop:
    beq t4, t1, .out
    add t5, t2, t3
    addi t2, t3, 0
    addi t3, t5, 0
    addi t4, t4, 1
    j .loop
.out:
    sb t2, 0(t0)
    srli t2, t2, 8
    sb t2, 0(t0)
    srli t2, t2, 8
    sb t2, 0(t0)
    srli t2, t2, 8
    sb t2, 0(t0)
    j .read
.done:
    li a0, 0
    ret