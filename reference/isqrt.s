solve:
    lui t0, 0x10000
.read:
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
    or t1, t2, t6
    li t2, 0
    li t3, 65536
.search:
    addi t4, t2, 1
    beq t4, t3, .found
    add t4, t2, t3
    srli t4, t4, 1
    mul t5, t4, t4
    beq t5, t1, .setlo
    bltu t5, t1, .setlo
    addi t3, t4, 0
    j .search
.setlo:
    addi t2, t4, 0
    j .search
.found:
    sb t2, 0(t0)
    srli t2, t2, 8
    sb t2, 0(t0)
    j .read
.done:
    li a0, 0
    ret