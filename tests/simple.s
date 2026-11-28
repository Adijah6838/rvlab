addi a0, zero, 5
addi a1, zero, 10
add a2, a0, a1
addi a1, zero, 1
lui a0, 0x10000
addi a0, a0, 8
sw a1, 0(a0)
