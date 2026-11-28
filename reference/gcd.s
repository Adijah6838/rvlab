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
    lw t2, 4(t0)
    lw t4, 4(t0)
    lw t5, 4(t0)
    lw t6, 4(t0)
    slli t4, t4, 8
    or t2, t2, t4
    slli t5, t5, 16
    or t2, t2, t5
    slli t6, t6, 24
    or t2, t2, t6
.gcd:
    beqz t2, .out
    rem t3, t1, t2
    addi t1, t2, 0
    addi t2, t3, 0
    j .gcd
.out:
    sb t1, 0(t0)
    srli t1, t1, 8
    sb t1, 0(t0)
    srli t1, t1, 8
    sb t1, 0(t0)
    srli t1, t1, 8
    sb t1, 0(t0)
    j .read
.done:
    li a0, 0
    ret