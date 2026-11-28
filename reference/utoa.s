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
    li t3, 0
    beqz t1, .zero
.digits:
    beqz t1, .output
    li t4, 10
    rem t5, t1, t4
    div t1, t1, t4
    addi t5, t5, 48
    addi sp, sp, -1
    sb t5, 0(sp)
    addi t3, t3, 1
    j .digits
.zero:
    li t5, 48
    addi sp, sp, -1
    sb t5, 0(sp)
    li t3, 1
.output:
    beqz t3, .newline
    lbu t5, 0(sp)
    addi sp, sp, 1
    sb t5, 0(t0)
    addi t3, t3, -1
    j .output
.newline:
    li t5, 10
    sb t5, 0(t0)
    j .read
.done:
    li a0, 0
    ret