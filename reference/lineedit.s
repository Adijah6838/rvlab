solve:
    lui t0, 0x10000
    li t1, 0x2000
    li t2, 0
.read:
    lw t3, 4(t0)
    addi t4, t3, 1
    beqz t4, .done
    li t4, 8
    beq t3, t4, .back
    li t4, 10
    beq t3, t4, .flush
    li t4, 16
    bge t2, t4, .read
    add t4, t1, t2
    sb t3, 0(t4)
    addi t2, t2, 1
    j .read
.back:
    beqz t2, .read
    addi t2, t2, -1
    j .read
.flush:
    li t5, 0
.out:
    beq t5, t2, .nl
    add t4, t1, t5
    lbu t4, 0(t4)
    sb t4, 0(t0)
    addi t5, t5, 1
    j .out
.nl:
    li t4, 10
    sb t4, 0(t0)
    li t2, 0
    j .read
.done:
    li a0, 0
    ret