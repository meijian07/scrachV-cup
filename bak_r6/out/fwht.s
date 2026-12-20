    .option norvc
    .text
    .globl cnn_entry
    .type cnn_entry, @function
cnn_entry:
    li t0, 4
    beq a2, t0, .L_n4
    li t0, 8
    bne a2, t0, .L_gt8
    j .L_n8
.L_n4:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    fadd.s ft4, ft0, ft1
    fsub.s ft5, ft0, ft1
    fadd.s ft6, ft2, ft3
    fsub.s ft7, ft2, ft3
    fadd.s ft0, ft4, ft6
    fsub.s ft2, ft4, ft6
    fadd.s ft1, ft5, ft7
    fsub.s ft3, ft5, ft7
    fsw ft0, 0(a1)
    fsw ft1, 4(a1)
    fsw ft2, 8(a1)
    fsw ft3, 12(a1)
    ret
.L_n8:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    flw ft4, 16(a0)
    flw ft5, 20(a0)
    flw ft6, 24(a0)
    flw ft7, 28(a0)
    fadd.s fa0, ft0, ft1
    fsub.s fa1, ft0, ft1
    fadd.s fa2, ft2, ft3
    fsub.s fa3, ft2, ft3
    fadd.s fa4, ft4, ft5
    fsub.s fa5, ft4, ft5
    fadd.s fa6, ft6, ft7
    fsub.s fa7, ft6, ft7
    fadd.s ft0, fa0, fa2
    fsub.s ft2, fa0, fa2
    fadd.s ft1, fa1, fa3
    fsub.s ft3, fa1, fa3
    fadd.s ft4, fa4, fa6
    fsub.s ft6, fa4, fa6
    fadd.s ft5, fa5, fa7
    fsub.s ft7, fa5, fa7
    fadd.s fa0, ft0, ft4
    fsub.s fa4, ft0, ft4
    fadd.s fa1, ft1, ft5
    fsub.s fa5, ft1, ft5
    fadd.s fa2, ft2, ft6
    fsub.s fa6, ft2, ft6
    fadd.s fa3, ft3, ft7
    fsub.s fa7, ft3, ft7
    fsw fa0, 0(a1)
    fsw fa1, 4(a1)
    fsw fa2, 8(a1)
    fsw fa3, 12(a1)
    fsw fa4, 16(a1)
    fsw fa5, 20(a1)
    fsw fa6, 24(a1)
    fsw fa7, 28(a1)
    ret
    nop
    nop
    nop
    nop
    nop
    nop
    nop
.L_gt8:
    li t0, 16
    beq a2, t0, .L_n16
    li t0, 32
    beq a2, t0, .L_n32
    li t0, 64
    beq a2, t0, .L_n64
    li t0, 128
    beq a2, t0, .L_n128
    li t0, 256
    beq a2, t0, .L_n256
    li t0, 512
    beq a2, t0, .L_n512
    j .L_gt512
.L_n16:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    flw ft4, 16(a0)
    flw ft5, 20(a0)
    flw ft6, 24(a0)
    flw ft7, 28(a0)
    flw fa0, 32(a0)
    flw fa1, 36(a0)
    flw fa2, 40(a0)
    flw fa3, 44(a0)
    flw fa4, 48(a0)
    flw fa5, 52(a0)
    flw fa6, 56(a0)
    flw fa7, 60(a0)
    fadd.s ft8, ft0, ft1
    fsub.s ft9, ft0, ft1
    fadd.s ft10, ft2, ft3
    fsub.s ft11, ft2, ft3
    fadd.s ft0, ft8, ft10
    fsub.s ft2, ft8, ft10
    fadd.s ft1, ft9, ft11
    fsub.s ft3, ft9, ft11
    fadd.s ft8, ft4, ft5
    fsub.s ft9, ft4, ft5
    fadd.s ft10, ft6, ft7
    fsub.s ft11, ft6, ft7
    fadd.s ft4, ft8, ft10
    fsub.s ft6, ft8, ft10
    fadd.s ft5, ft9, ft11
    fsub.s ft7, ft9, ft11
    fadd.s ft8, fa0, fa1
    fsub.s ft9, fa0, fa1
    fadd.s ft10, fa2, fa3
    fsub.s ft11, fa2, fa3
    fadd.s fa0, ft8, ft10
    fsub.s fa2, ft8, ft10
    fadd.s fa1, ft9, ft11
    fsub.s fa3, ft9, ft11
    fadd.s ft8, fa4, fa5
    fsub.s ft9, fa4, fa5
    fadd.s ft10, fa6, fa7
    fsub.s ft11, fa6, fa7
    fadd.s fa4, ft8, ft10
    fsub.s fa6, ft8, ft10
    fadd.s fa5, ft9, ft11
    fsub.s fa7, ft9, ft11
    fadd.s ft8, ft0, ft4
    fsub.s ft9, ft0, ft4
    fadd.s ft10, fa0, fa4
    fsub.s ft11, fa0, fa4
    fadd.s ft0, ft8, ft10
    fsub.s fa0, ft8, ft10
    fadd.s ft4, ft9, ft11
    fsub.s fa4, ft9, ft11
    fadd.s ft8, ft1, ft5
    fsub.s ft9, ft1, ft5
    fadd.s ft10, fa1, fa5
    fsub.s ft11, fa1, fa5
    fadd.s ft1, ft8, ft10
    fsub.s fa1, ft8, ft10
    fadd.s ft5, ft9, ft11
    fsub.s fa5, ft9, ft11
    fadd.s ft8, ft2, ft6
    fsub.s ft9, ft2, ft6
    fadd.s ft10, fa2, fa6
    fsub.s ft11, fa2, fa6
    fadd.s ft2, ft8, ft10
    fsub.s fa2, ft8, ft10
    fadd.s ft6, ft9, ft11
    fsub.s fa6, ft9, ft11
    fadd.s ft8, ft3, ft7
    fsub.s ft9, ft3, ft7
    fadd.s ft10, fa3, fa7
    fsub.s ft11, fa3, fa7
    fadd.s ft3, ft8, ft10
    fsub.s fa3, ft8, ft10
    fadd.s ft7, ft9, ft11
    fsub.s fa7, ft9, ft11
    fsw ft0, 0(a1)
    fsw ft1, 4(a1)
    fsw ft2, 8(a1)
    fsw ft3, 12(a1)
    fsw ft4, 16(a1)
    fsw ft5, 20(a1)
    fsw ft6, 24(a1)
    fsw ft7, 28(a1)
    fsw fa0, 32(a1)
    fsw fa1, 36(a1)
    fsw fa2, 40(a1)
    fsw fa3, 44(a1)
    fsw fa4, 48(a1)
    fsw fa5, 52(a1)
    fsw fa6, 56(a1)
    fsw fa7, 60(a1)
    ret
    nop
    nop
.L_n32:
    addi t3, a0, 128
.L_n32_p1:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    flw ft4, 16(a0)
    flw ft5, 20(a0)
    flw ft6, 24(a0)
    flw ft7, 28(a0)
    fadd.s fa0, ft0, ft1
    fsub.s fa1, ft0, ft1
    fadd.s fa2, ft2, ft3
    fsub.s fa3, ft2, ft3
    fadd.s fa4, ft4, ft5
    fsub.s fa5, ft4, ft5
    fadd.s fa6, ft6, ft7
    fsub.s fa7, ft6, ft7
    fadd.s ft0, fa0, fa2
    fsub.s ft2, fa0, fa2
    fadd.s ft1, fa1, fa3
    fsub.s ft3, fa1, fa3
    fadd.s ft4, fa4, fa6
    fsub.s ft6, fa4, fa6
    fadd.s ft5, fa5, fa7
    fsub.s ft7, fa5, fa7
    fadd.s fa0, ft0, ft4
    fsub.s fa4, ft0, ft4
    fadd.s fa1, ft1, ft5
    fsub.s fa5, ft1, ft5
    fadd.s fa2, ft2, ft6
    fsub.s fa6, ft2, ft6
    fadd.s fa3, ft3, ft7
    fsub.s fa7, ft3, ft7
    fsw fa0, 0(a1)
    fsw fa1, 4(a1)
    fsw fa2, 8(a1)
    fsw fa3, 12(a1)
    fsw fa4, 16(a1)
    fsw fa5, 20(a1)
    fsw fa6, 24(a1)
    fsw fa7, 28(a1)
    addi a0, a0, 32
    addi a1, a1, 32
    bne a0, t3, .L_n32_p1
    addi t3, a1, -32
.L_n32_p2:
    addi a1, a1, -4
    flw ft0, -96(a1)
    flw ft1, -64(a1)
    flw ft2, -32(a1)
    flw ft3, 0(a1)
    fadd.s ft4, ft0, ft1
    fsub.s ft5, ft0, ft1
    fadd.s ft6, ft2, ft3
    fsub.s ft7, ft2, ft3
    fadd.s ft0, ft4, ft6
    fsub.s ft2, ft4, ft6
    fadd.s ft1, ft5, ft7
    fsub.s ft3, ft5, ft7
    fsw ft0, -96(a1)
    fsw ft1, -64(a1)
    fsw ft2, -32(a1)
    fsw ft3, 0(a1)
    bne a1, t3, .L_n32_p2
    ret
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
.L_n64:
    addi t3, a0, 256
.L_n64_p1:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    flw ft4, 16(a0)
    flw ft5, 20(a0)
    flw ft6, 24(a0)
    flw ft7, 28(a0)
    fadd.s fa0, ft0, ft1
    fsub.s fa1, ft0, ft1
    fadd.s fa2, ft2, ft3
    fsub.s fa3, ft2, ft3
    fadd.s fa4, ft4, ft5
    fsub.s fa5, ft4, ft5
    fadd.s fa6, ft6, ft7
    fsub.s fa7, ft6, ft7
    fadd.s ft0, fa0, fa2
    fsub.s ft2, fa0, fa2
    fadd.s ft1, fa1, fa3
    fsub.s ft3, fa1, fa3
    fadd.s ft4, fa4, fa6
    fsub.s ft6, fa4, fa6
    fadd.s ft5, fa5, fa7
    fsub.s ft7, fa5, fa7
    fadd.s fa0, ft0, ft4
    fsub.s fa4, ft0, ft4
    fadd.s fa1, ft1, ft5
    fsub.s fa5, ft1, ft5
    fadd.s fa2, ft2, ft6
    fsub.s fa6, ft2, ft6
    fadd.s fa3, ft3, ft7
    fsub.s fa7, ft3, ft7
    fsw fa0, 0(a1)
    fsw fa1, 4(a1)
    fsw fa2, 8(a1)
    fsw fa3, 12(a1)
    fsw fa4, 16(a1)
    fsw fa5, 20(a1)
    fsw fa6, 24(a1)
    fsw fa7, 28(a1)
    addi a0, a0, 32
    addi a1, a1, 32
    bne a0, t3, .L_n64_p1
    addi t3, a1, -32
.L_n64_p2:
    addi a1, a1, -4
    flw ft0, -224(a1)
    flw ft1, -192(a1)
    flw ft2, -160(a1)
    flw ft3, -128(a1)
    flw ft4, -96(a1)
    flw ft5, -64(a1)
    flw ft6, -32(a1)
    flw ft7, 0(a1)
    fadd.s fa0, ft0, ft1
    fsub.s fa1, ft0, ft1
    fadd.s fa2, ft2, ft3
    fsub.s fa3, ft2, ft3
    fadd.s fa4, ft4, ft5
    fsub.s fa5, ft4, ft5
    fadd.s fa6, ft6, ft7
    fsub.s fa7, ft6, ft7
    fadd.s ft0, fa0, fa2
    fsub.s ft2, fa0, fa2
    fadd.s ft1, fa1, fa3
    fsub.s ft3, fa1, fa3
    fadd.s ft4, fa4, fa6
    fsub.s ft6, fa4, fa6
    fadd.s ft5, fa5, fa7
    fsub.s ft7, fa5, fa7
    fadd.s fa0, ft0, ft4
    fsub.s fa4, ft0, ft4
    fadd.s fa1, ft1, ft5
    fsub.s fa5, ft1, ft5
    fadd.s fa2, ft2, ft6
    fsub.s fa6, ft2, ft6
    fadd.s fa3, ft3, ft7
    fsub.s fa7, ft3, ft7
    fsw fa0, -224(a1)
    fsw fa1, -192(a1)
    fsw fa2, -160(a1)
    fsw fa3, -128(a1)
    fsw fa4, -96(a1)
    fsw fa5, -64(a1)
    fsw fa6, -32(a1)
    fsw fa7, 0(a1)
    bne a1, t3, .L_n64_p2
    ret
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
.L_n128:
    lui t0, 0x40000
    fmv.w.x ft11, t0
    addi t3, a0, 512
.L_n128_p1:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    flw ft4, 16(a0)
    flw ft5, 20(a0)
    flw ft6, 24(a0)
    flw ft7, 28(a0)
    flw fa0, 32(a0)
    flw fa1, 36(a0)
    flw fa2, 40(a0)
    flw fa3, 44(a0)
    flw fa4, 48(a0)
    flw fa5, 52(a0)
    flw fa6, 56(a0)
    flw fa7, 60(a0)
    fadd.s ft0, ft0, ft1
    fnmsub.s ft1, ft11, ft1, ft0
    fadd.s ft2, ft2, ft3
    fnmsub.s ft3, ft11, ft3, ft2
    fadd.s ft4, ft4, ft5
    fnmsub.s ft5, ft11, ft5, ft4
    fadd.s ft6, ft6, ft7
    fnmsub.s ft7, ft11, ft7, ft6
    fadd.s fa0, fa0, fa1
    fnmsub.s fa1, ft11, fa1, fa0
    fadd.s fa2, fa2, fa3
    fnmsub.s fa3, ft11, fa3, fa2
    fadd.s fa4, fa4, fa5
    fnmsub.s fa5, ft11, fa5, fa4
    fadd.s fa6, fa6, fa7
    fnmsub.s fa7, ft11, fa7, fa6
    fadd.s ft0, ft0, ft2
    fnmsub.s ft2, ft11, ft2, ft0
    fadd.s ft1, ft1, ft3
    fnmsub.s ft3, ft11, ft3, ft1
    fadd.s ft4, ft4, ft6
    fnmsub.s ft6, ft11, ft6, ft4
    fadd.s ft5, ft5, ft7
    fnmsub.s ft7, ft11, ft7, ft5
    fadd.s fa0, fa0, fa2
    fnmsub.s fa2, ft11, fa2, fa0
    fadd.s fa1, fa1, fa3
    fnmsub.s fa3, ft11, fa3, fa1
    fadd.s fa4, fa4, fa6
    fnmsub.s fa6, ft11, fa6, fa4
    fadd.s fa5, fa5, fa7
    fnmsub.s fa7, ft11, fa7, fa5
    fadd.s ft0, ft0, ft4
    fnmsub.s ft4, ft11, ft4, ft0
    fadd.s ft1, ft1, ft5
    fnmsub.s ft5, ft11, ft5, ft1
    fadd.s ft2, ft2, ft6
    fnmsub.s ft6, ft11, ft6, ft2
    fadd.s ft3, ft3, ft7
    fnmsub.s ft7, ft11, ft7, ft3
    fadd.s fa0, fa0, fa4
    fnmsub.s fa4, ft11, fa4, fa0
    fadd.s fa1, fa1, fa5
    fnmsub.s fa5, ft11, fa5, fa1
    fadd.s fa2, fa2, fa6
    fnmsub.s fa6, ft11, fa6, fa2
    fadd.s fa3, fa3, fa7
    fnmsub.s fa7, ft11, fa7, fa3
    fadd.s ft0, ft0, fa0
    fnmsub.s fa0, ft11, fa0, ft0
    fadd.s ft1, ft1, fa1
    fnmsub.s fa1, ft11, fa1, ft1
    fadd.s ft2, ft2, fa2
    fnmsub.s fa2, ft11, fa2, ft2
    fadd.s ft3, ft3, fa3
    fnmsub.s fa3, ft11, fa3, ft3
    fadd.s ft4, ft4, fa4
    fnmsub.s fa4, ft11, fa4, ft4
    fadd.s ft5, ft5, fa5
    fnmsub.s fa5, ft11, fa5, ft5
    fadd.s ft6, ft6, fa6
    fnmsub.s fa6, ft11, fa6, ft6
    fadd.s ft7, ft7, fa7
    fnmsub.s fa7, ft11, fa7, ft7
    fsw ft0, 0(a1)
    fsw ft1, 4(a1)
    fsw ft2, 8(a1)
    fsw ft3, 12(a1)
    fsw ft4, 16(a1)
    fsw ft5, 20(a1)
    fsw ft6, 24(a1)
    fsw ft7, 28(a1)
    fsw fa0, 32(a1)
    fsw fa1, 36(a1)
    fsw fa2, 40(a1)
    fsw fa3, 44(a1)
    fsw fa4, 48(a1)
    fsw fa5, 52(a1)
    fsw fa6, 56(a1)
    fsw fa7, 60(a1)
    addi a0, a0, 64
    addi a1, a1, 64
    bne a0, t3, .L_n128_p1
    addi t3, a1, -64
.L_n128_p2:
    addi a1, a1, -4
    flw ft0, -448(a1)
    flw ft1, -384(a1)
    flw ft2, -320(a1)
    flw ft3, -256(a1)
    flw ft4, -192(a1)
    flw ft5, -128(a1)
    flw ft6, -64(a1)
    flw ft7, 0(a1)
    fadd.s fa0, ft0, ft1
    fsub.s fa1, ft0, ft1
    fadd.s fa2, ft2, ft3
    fsub.s fa3, ft2, ft3
    fadd.s fa4, ft4, ft5
    fsub.s fa5, ft4, ft5
    fadd.s fa6, ft6, ft7
    fsub.s fa7, ft6, ft7
    fadd.s ft0, fa0, fa2
    fsub.s ft2, fa0, fa2
    fadd.s ft1, fa1, fa3
    fsub.s ft3, fa1, fa3
    fadd.s ft4, fa4, fa6
    fsub.s ft6, fa4, fa6
    fadd.s ft5, fa5, fa7
    fsub.s ft7, fa5, fa7
    fadd.s fa0, ft0, ft4
    fsub.s fa4, ft0, ft4
    fadd.s fa1, ft1, ft5
    fsub.s fa5, ft1, ft5
    fadd.s fa2, ft2, ft6
    fsub.s fa6, ft2, ft6
    fadd.s fa3, ft3, ft7
    fsub.s fa7, ft3, ft7
    fsw fa0, -448(a1)
    fsw fa1, -384(a1)
    fsw fa2, -320(a1)
    fsw fa3, -256(a1)
    fsw fa4, -192(a1)
    fsw fa5, -128(a1)
    fsw fa6, -64(a1)
    fsw fa7, 0(a1)
    bne a1, t3, .L_n128_p2
    ret
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
.L_n256:
    lui t0, 0x40000
    fmv.w.x ft11, t0
    addi t3, a0, 1024
.L_n256_p1:
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    flw ft2, 8(a0)
    flw ft3, 12(a0)
    flw ft4, 16(a0)
    flw ft5, 20(a0)
    flw ft6, 24(a0)
    flw ft7, 28(a0)
    flw fa0, 32(a0)
    flw fa1, 36(a0)
    flw fa2, 40(a0)
    flw fa3, 44(a0)
    flw fa4, 48(a0)
    flw fa5, 52(a0)
    flw fa6, 56(a0)
    flw fa7, 60(a0)
    fadd.s ft0, ft0, ft1
    fnmsub.s ft1, ft11, ft1, ft0
    fadd.s ft2, ft2, ft3
    fnmsub.s ft3, ft11, ft3, ft2
    fadd.s ft4, ft4, ft5
    fnmsub.s ft5, ft11, ft5, ft4
    fadd.s ft6, ft6, ft7
    fnmsub.s ft7, ft11, ft7, ft6
    fadd.s fa0, fa0, fa1
    fnmsub.s fa1, ft11, fa1, fa0
    fadd.s fa2, fa2, fa3
    fnmsub.s fa3, ft11, fa3, fa2
    fadd.s fa4, fa4, fa5
    fnmsub.s fa5, ft11, fa5, fa4
    fadd.s fa6, fa6, fa7
    fnmsub.s fa7, ft11, fa7, fa6
    fadd.s ft0, ft0, ft2
    fnmsub.s ft2, ft11, ft2, ft0
    fadd.s ft1, ft1, ft3
    fnmsub.s ft3, ft11, ft3, ft1
    fadd.s ft4, ft4, ft6
    fnmsub.s ft6, ft11, ft6, ft4
    fadd.s ft5, ft5, ft7
    fnmsub.s ft7, ft11, ft7, ft5
    fadd.s fa0, fa0, fa2
    fnmsub.s fa2, ft11, fa2, fa0
    fadd.s fa1, fa1, fa3
    fnmsub.s fa3, ft11, fa3, fa1
    fadd.s fa4, fa4, fa6
    fnmsub.s fa6, ft11, fa6, fa4
    fadd.s fa5, fa5, fa7
    fnmsub.s fa7, ft11, fa7, fa5
    fadd.s ft0, ft0, ft4
    fnmsub.s ft4, ft11, ft4, ft0
    fadd.s ft1, ft1, ft5
    fnmsub.s ft5, ft11, ft5, ft1
    fadd.s ft2, ft2, ft6
    fnmsub.s ft6, ft11, ft6, ft2
    fadd.s ft3, ft3, ft7
    fnmsub.s ft7, ft11, ft7, ft3
    fadd.s fa0, fa0, fa4
    fnmsub.s fa4, ft11, fa4, fa0
    fadd.s fa1, fa1, fa5
    fnmsub.s fa5, ft11, fa5, fa1
    fadd.s fa2, fa2, fa6
    fnmsub.s fa6, ft11, fa6, fa2
    fadd.s fa3, fa3, fa7
    fnmsub.s fa7, ft11, fa7, fa3
    fadd.s ft0, ft0, fa0
    fnmsub.s fa0, ft11, fa0, ft0
    fadd.s ft1, ft1, fa1
    fnmsub.s fa1, ft11, fa1, ft1
    fadd.s ft2, ft2, fa2
    fnmsub.s fa2, ft11, fa2, ft2
    fadd.s ft3, ft3, fa3
    fnmsub.s fa3, ft11, fa3, ft3
    fadd.s ft4, ft4, fa4
    fnmsub.s fa4, ft11, fa4, ft4
    fadd.s ft5, ft5, fa5
    fnmsub.s fa5, ft11, fa5, ft5
    fadd.s ft6, ft6, fa6
    fnmsub.s fa6, ft11, fa6, ft6
    fadd.s ft7, ft7, fa7
    fnmsub.s fa7, ft11, fa7, ft7
    fsw ft0, 0(a1)
    fsw ft1, 4(a1)
    fsw ft2, 8(a1)
    fsw ft3, 12(a1)
    fsw ft4, 16(a1)
    fsw ft5, 20(a1)
    fsw ft6, 24(a1)
    fsw ft7, 28(a1)
    fsw fa0, 32(a1)
    fsw fa1, 36(a1)
    fsw fa2, 40(a1)
    fsw fa3, 44(a1)
    fsw fa4, 48(a1)
    fsw fa5, 52(a1)
    fsw fa6, 56(a1)
    fsw fa7, 60(a1)
    addi a0, a0, 64
    addi a1, a1, 64
    bne a0, t3, .L_n256_p1
    addi t3, a1, -64
.L_n256_p2:
    addi a1, a1, -4
    flw ft0, -960(a1)
    flw ft1, -896(a1)
    flw ft2, -832(a1)
    flw ft3, -768(a1)
    flw ft4, -704(a1)
    flw ft5, -640(a1)
    flw ft6, -576(a1)
    flw ft7, -512(a1)
    flw fa0, -448(a1)
    flw fa1, -384(a1)
    flw fa2, -320(a1)
    flw fa3, -256(a1)
    flw fa4, -192(a1)
    flw fa5, -128(a1)
    flw fa6, -64(a1)
    flw fa7, 0(a1)
    fadd.s ft0, ft0, ft1
    fnmsub.s ft1, ft11, ft1, ft0
    fadd.s ft2, ft2, ft3
    fnmsub.s ft3, ft11, ft3, ft2
    fadd.s ft4, ft4, ft5
    fnmsub.s ft5, ft11, ft5, ft4
    fadd.s ft6, ft6, ft7
    fnmsub.s ft7, ft11, ft7, ft6
    fadd.s fa0, fa0, fa1
    fnmsub.s fa1, ft11, fa1, fa0
    fadd.s fa2, fa2, fa3
    fnmsub.s fa3, ft11, fa3, fa2
    fadd.s fa4, fa4, fa5
    fnmsub.s fa5, ft11, fa5, fa4
    fadd.s fa6, fa6, fa7
    fnmsub.s fa7, ft11, fa7, fa6
    fadd.s ft0, ft0, ft2
    fnmsub.s ft2, ft11, ft2, ft0
    fadd.s ft1, ft1, ft3
    fnmsub.s ft3, ft11, ft3, ft1
    fadd.s ft4, ft4, ft6
    fnmsub.s ft6, ft11, ft6, ft4
    fadd.s ft5, ft5, ft7
    fnmsub.s ft7, ft11, ft7, ft5
    fadd.s fa0, fa0, fa2
    fnmsub.s fa2, ft11, fa2, fa0
    fadd.s fa1, fa1, fa3
    fnmsub.s fa3, ft11, fa3, fa1
    fadd.s fa4, fa4, fa6
    fnmsub.s fa6, ft11, fa6, fa4
    fadd.s fa5, fa5, fa7
    fnmsub.s fa7, ft11, fa7, fa5
    fadd.s ft0, ft0, ft4
    fnmsub.s ft4, ft11, ft4, ft0
    fadd.s ft1, ft1, ft5
    fnmsub.s ft5, ft11, ft5, ft1
    fadd.s ft2, ft2, ft6
    fnmsub.s ft6, ft11, ft6, ft2
    fadd.s ft3, ft3, ft7
    fnmsub.s ft7, ft11, ft7, ft3
    fadd.s fa0, fa0, fa4
    fnmsub.s fa4, ft11, fa4, fa0
    fadd.s fa1, fa1, fa5
    fnmsub.s fa5, ft11, fa5, fa1
    fadd.s fa2, fa2, fa6
    fnmsub.s fa6, ft11, fa6, fa2
    fadd.s fa3, fa3, fa7
    fnmsub.s fa7, ft11, fa7, fa3
    fadd.s ft0, ft0, fa0
    fnmsub.s fa0, ft11, fa0, ft0
    fadd.s ft1, ft1, fa1
    fnmsub.s fa1, ft11, fa1, ft1
    fadd.s ft2, ft2, fa2
    fnmsub.s fa2, ft11, fa2, ft2
    fadd.s ft3, ft3, fa3
    fnmsub.s fa3, ft11, fa3, ft3
    fadd.s ft4, ft4, fa4
    fnmsub.s fa4, ft11, fa4, ft4
    fadd.s ft5, ft5, fa5
    fnmsub.s fa5, ft11, fa5, ft5
    fadd.s ft6, ft6, fa6
    fnmsub.s fa6, ft11, fa6, ft6
    fadd.s ft7, ft7, fa7
    fnmsub.s fa7, ft11, fa7, ft7
    fsw ft0, -960(a1)
    fsw ft1, -896(a1)
    fsw ft2, -832(a1)
    fsw ft3, -768(a1)
    fsw ft4, -704(a1)
    fsw ft5, -640(a1)
    fsw ft6, -576(a1)
    fsw ft7, -512(a1)
    fsw fa0, -448(a1)
    fsw fa1, -384(a1)
    fsw fa2, -320(a1)
    fsw fa3, -256(a1)
    fsw fa4, -192(a1)
    fsw fa5, -128(a1)
    fsw fa6, -64(a1)
    fsw fa7, 0(a1)
    bne a1, t3, .L_n256_p2
    ret
    nop
    nop
    nop
    nop
    nop
    nop
.L_n512:
    addi sp, sp, -48
    fsw fs0, 0(sp)
    fsw fs1, 4(sp)
    fsw fs2, 8(sp)
    fsw fs3, 12(sp)
    fsw fs4, 16(sp)
    fsw fs5, 20(sp)
    fsw fs6, 24(sp)
    fsw fs7, 28(sp)
    fsw fs8, 32(sp)
    fsw fs9, 36(sp)
    fsw fs10, 40(sp)
    fsw fs11, 44(sp)
    lui t0, 0x40000
    fmv.w.x f31, t0
    li t3, 2048
    add t3, a0, t3
.L_n512_p1:
    flw f0, 0(a0)
    flw f1, 4(a0)
    flw f2, 8(a0)
    flw f3, 12(a0)
    flw f4, 16(a0)
    flw f5, 20(a0)
    flw f6, 24(a0)
    flw f7, 28(a0)
    flw f8, 32(a0)
    flw f9, 36(a0)
    flw f10, 40(a0)
    flw f11, 44(a0)
    flw f12, 48(a0)
    flw f13, 52(a0)
    flw f14, 56(a0)
    flw f15, 60(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 64(a0)
    flw f16, 68(a0)
    flw f17, 72(a0)
    flw f18, 76(a0)
    flw f19, 80(a0)
    flw f20, 84(a0)
    flw f21, 88(a0)
    flw f22, 92(a0)
    flw f23, 96(a0)
    flw f24, 100(a0)
    flw f25, 104(a0)
    flw f26, 108(a0)
    flw f27, 112(a0)
    flw f28, 116(a0)
    flw f29, 120(a0)
    flw f30, 124(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, 0(a1)
    fsw f15, 64(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, 4(a1)
    fsw f16, 68(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, 8(a1)
    fsw f17, 72(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, 12(a1)
    fsw f18, 76(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, 16(a1)
    fsw f19, 80(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, 20(a1)
    fsw f20, 84(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, 24(a1)
    fsw f21, 88(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, 28(a1)
    fsw f22, 92(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 32(a1)
    fsw f23, 96(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 36(a1)
    fsw f24, 100(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 40(a1)
    fsw f25, 104(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 44(a1)
    fsw f26, 108(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 48(a1)
    fsw f27, 112(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 52(a1)
    fsw f28, 116(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 56(a1)
    fsw f29, 120(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 60(a1)
    fsw f30, 124(a1)
    addi a0, a0, 128
    addi a1, a1, 128
    bne a0, t3, .L_n512_p1
    addi t3, a1, -128
.L_n512_p2:
    addi a1, a1, -4
    flw f0, -1920(a1)
    flw f1, -1792(a1)
    flw f2, -1664(a1)
    flw f3, -1536(a1)
    flw f4, -1408(a1)
    flw f5, -1280(a1)
    flw f6, -1152(a1)
    flw f7, -1024(a1)
    flw f8, -896(a1)
    flw f9, -768(a1)
    flw f10, -640(a1)
    flw f11, -512(a1)
    flw f12, -384(a1)
    flw f13, -256(a1)
    flw f14, -128(a1)
    flw f15, 0(a1)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, -1920(a1)
    fsw f1, -1792(a1)
    fsw f2, -1664(a1)
    fsw f3, -1536(a1)
    fsw f4, -1408(a1)
    fsw f5, -1280(a1)
    fsw f6, -1152(a1)
    fsw f7, -1024(a1)
    fsw f8, -896(a1)
    fsw f9, -768(a1)
    fsw f10, -640(a1)
    fsw f11, -512(a1)
    fsw f12, -384(a1)
    fsw f13, -256(a1)
    fsw f14, -128(a1)
    fsw f15, 0(a1)
    bne a1, t3, .L_n512_p2
    flw fs0, 0(sp)
    flw fs1, 4(sp)
    flw fs2, 8(sp)
    flw fs3, 12(sp)
    flw fs4, 16(sp)
    flw fs5, 20(sp)
    flw fs6, 24(sp)
    flw fs7, 28(sp)
    flw fs8, 32(sp)
    flw fs9, 36(sp)
    flw fs10, 40(sp)
    flw fs11, 44(sp)
    addi sp, sp, 48
    ret
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    nop
.L_gt512:
    li t0, 1024
    beq a2, t0, .L_n1024
    li t0, 2048
    beq a2, t0, .L_n2048
    j .L_general
.L_n1024:
    addi sp, sp, -48
    fsw fs0, 0(sp)
    fsw fs1, 4(sp)
    fsw fs2, 8(sp)
    fsw fs3, 12(sp)
    fsw fs4, 16(sp)
    fsw fs5, 20(sp)
    fsw fs6, 24(sp)
    fsw fs7, 28(sp)
    fsw fs8, 32(sp)
    fsw fs9, 36(sp)
    fsw fs10, 40(sp)
    fsw fs11, 44(sp)
    lui t0, 0x40000
    fmv.w.x f31, t0
    li t3, 4096
    add t3, a0, t3
.L_n1024_p1:
    flw f0, 0(a0)
    flw f1, 4(a0)
    flw f2, 8(a0)
    flw f3, 12(a0)
    flw f4, 16(a0)
    flw f5, 20(a0)
    flw f6, 24(a0)
    flw f7, 28(a0)
    flw f8, 32(a0)
    flw f9, 36(a0)
    flw f10, 40(a0)
    flw f11, 44(a0)
    flw f12, 48(a0)
    flw f13, 52(a0)
    flw f14, 56(a0)
    flw f15, 60(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 64(a0)
    flw f16, 68(a0)
    flw f17, 72(a0)
    flw f18, 76(a0)
    flw f19, 80(a0)
    flw f20, 84(a0)
    flw f21, 88(a0)
    flw f22, 92(a0)
    flw f23, 96(a0)
    flw f24, 100(a0)
    flw f25, 104(a0)
    flw f26, 108(a0)
    flw f27, 112(a0)
    flw f28, 116(a0)
    flw f29, 120(a0)
    flw f30, 124(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, 0(a1)
    fsw f15, 64(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, 4(a1)
    fsw f16, 68(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, 8(a1)
    fsw f17, 72(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, 12(a1)
    fsw f18, 76(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, 16(a1)
    fsw f19, 80(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, 20(a1)
    fsw f20, 84(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, 24(a1)
    fsw f21, 88(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, 28(a1)
    fsw f22, 92(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 32(a1)
    fsw f23, 96(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 36(a1)
    fsw f24, 100(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 40(a1)
    fsw f25, 104(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 44(a1)
    fsw f26, 108(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 48(a1)
    fsw f27, 112(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 52(a1)
    fsw f28, 116(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 56(a1)
    fsw f29, 120(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 60(a1)
    fsw f30, 124(a1)
    addi a0, a0, 128
    addi a1, a1, 128
    bne a0, t3, .L_n1024_p1
    addi a1, a1, -2048
    addi t3, a1, 128
.L_n1024_p2:
    flw f0, -2048(a1)
    flw f1, -1920(a1)
    flw f2, -1792(a1)
    flw f3, -1664(a1)
    flw f4, -1536(a1)
    flw f5, -1408(a1)
    flw f6, -1280(a1)
    flw f7, -1152(a1)
    flw f8, -1024(a1)
    flw f9, -896(a1)
    flw f10, -768(a1)
    flw f11, -640(a1)
    flw f12, -512(a1)
    flw f13, -384(a1)
    flw f14, -256(a1)
    flw f15, -128(a1)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 0(a1)
    flw f16, 128(a1)
    flw f17, 256(a1)
    flw f18, 384(a1)
    flw f19, 512(a1)
    flw f20, 640(a1)
    flw f21, 768(a1)
    flw f22, 896(a1)
    flw f23, 1024(a1)
    flw f24, 1152(a1)
    flw f25, 1280(a1)
    flw f26, 1408(a1)
    flw f27, 1536(a1)
    flw f28, 1664(a1)
    flw f29, 1792(a1)
    flw f30, 1920(a1)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, -2048(a1)
    fsw f15, 0(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, -1920(a1)
    fsw f16, 128(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, -1792(a1)
    fsw f17, 256(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, -1664(a1)
    fsw f18, 384(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, -1536(a1)
    fsw f19, 512(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, -1408(a1)
    fsw f20, 640(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, -1280(a1)
    fsw f21, 768(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, -1152(a1)
    fsw f22, 896(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, -1024(a1)
    fsw f23, 1024(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, -896(a1)
    fsw f24, 1152(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, -768(a1)
    fsw f25, 1280(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, -640(a1)
    fsw f26, 1408(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, -512(a1)
    fsw f27, 1536(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, -384(a1)
    fsw f28, 1664(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, -256(a1)
    fsw f29, 1792(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, -128(a1)
    fsw f30, 1920(a1)
    addi a1, a1, 4
    bne a1, t3, .L_n1024_p2
    flw fs0, 0(sp)
    flw fs1, 4(sp)
    flw fs2, 8(sp)
    flw fs3, 12(sp)
    flw fs4, 16(sp)
    flw fs5, 20(sp)
    flw fs6, 24(sp)
    flw fs7, 28(sp)
    flw fs8, 32(sp)
    flw fs9, 36(sp)
    flw fs10, 40(sp)
    flw fs11, 44(sp)
    addi sp, sp, 48
    ret
.L_n2048:
    addi sp, sp, -48
    fsw fs0, 0(sp)
    fsw fs1, 4(sp)
    fsw fs2, 8(sp)
    fsw fs3, 12(sp)
    fsw fs4, 16(sp)
    fsw fs5, 20(sp)
    fsw fs6, 24(sp)
    fsw fs7, 28(sp)
    fsw fs8, 32(sp)
    fsw fs9, 36(sp)
    fsw fs10, 40(sp)
    fsw fs11, 44(sp)
    lui t0, 0x40000
    fmv.w.x f31, t0
    li t3, 8192
    add t3, a0, t3
.L_n2048_p1:
    flw f0, 0(a0)
    flw f1, 4(a0)
    flw f2, 8(a0)
    flw f3, 12(a0)
    flw f4, 16(a0)
    flw f5, 20(a0)
    flw f6, 24(a0)
    flw f7, 28(a0)
    flw f8, 32(a0)
    flw f9, 36(a0)
    flw f10, 40(a0)
    flw f11, 44(a0)
    flw f12, 48(a0)
    flw f13, 52(a0)
    flw f14, 56(a0)
    flw f15, 60(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 64(a0)
    flw f16, 68(a0)
    flw f17, 72(a0)
    flw f18, 76(a0)
    flw f19, 80(a0)
    flw f20, 84(a0)
    flw f21, 88(a0)
    flw f22, 92(a0)
    flw f23, 96(a0)
    flw f24, 100(a0)
    flw f25, 104(a0)
    flw f26, 108(a0)
    flw f27, 112(a0)
    flw f28, 116(a0)
    flw f29, 120(a0)
    flw f30, 124(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, 0(a1)
    fsw f15, 64(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, 4(a1)
    fsw f16, 68(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, 8(a1)
    fsw f17, 72(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, 12(a1)
    fsw f18, 76(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, 16(a1)
    fsw f19, 80(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, 20(a1)
    fsw f20, 84(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, 24(a1)
    fsw f21, 88(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, 28(a1)
    fsw f22, 92(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 32(a1)
    fsw f23, 96(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 36(a1)
    fsw f24, 100(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 40(a1)
    fsw f25, 104(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 44(a1)
    fsw f26, 108(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 48(a1)
    fsw f27, 112(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 52(a1)
    fsw f28, 116(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 56(a1)
    fsw f29, 120(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 60(a1)
    fsw f30, 124(a1)
    flw f0, 128(a0)
    flw f1, 132(a0)
    flw f2, 136(a0)
    flw f3, 140(a0)
    flw f4, 144(a0)
    flw f5, 148(a0)
    flw f6, 152(a0)
    flw f7, 156(a0)
    flw f8, 160(a0)
    flw f9, 164(a0)
    flw f10, 168(a0)
    flw f11, 172(a0)
    flw f12, 176(a0)
    flw f13, 180(a0)
    flw f14, 184(a0)
    flw f15, 188(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 192(a0)
    flw f16, 196(a0)
    flw f17, 200(a0)
    flw f18, 204(a0)
    flw f19, 208(a0)
    flw f20, 212(a0)
    flw f21, 216(a0)
    flw f22, 220(a0)
    flw f23, 224(a0)
    flw f24, 228(a0)
    flw f25, 232(a0)
    flw f26, 236(a0)
    flw f27, 240(a0)
    flw f28, 244(a0)
    flw f29, 248(a0)
    flw f30, 252(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fmv.x.w t4, f30
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    flw f30, 0(a1)
    fadd.s f30, f30, f0
    fnmsub.s f0, f31, f0, f30
    fsw f30, 0(a1)
    fsw f0, 128(a1)
    flw f30, 64(a1)
    fadd.s f30, f30, f15
    fnmsub.s f15, f31, f15, f30
    fsw f30, 64(a1)
    fsw f15, 192(a1)
    fmv.w.x f0, t6
    fmv.w.x f15, t4
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    flw f30, 4(a1)
    fadd.s f30, f30, f1
    fnmsub.s f1, f31, f1, f30
    fsw f30, 4(a1)
    fsw f1, 132(a1)
    flw f30, 68(a1)
    fadd.s f30, f30, f16
    fnmsub.s f16, f31, f16, f30
    fsw f30, 68(a1)
    fsw f16, 196(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    flw f30, 8(a1)
    fadd.s f30, f30, f2
    fnmsub.s f2, f31, f2, f30
    fsw f30, 8(a1)
    fsw f2, 136(a1)
    flw f30, 72(a1)
    fadd.s f30, f30, f17
    fnmsub.s f17, f31, f17, f30
    fsw f30, 72(a1)
    fsw f17, 200(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    flw f30, 12(a1)
    fadd.s f30, f30, f3
    fnmsub.s f3, f31, f3, f30
    fsw f30, 12(a1)
    fsw f3, 140(a1)
    flw f30, 76(a1)
    fadd.s f30, f30, f18
    fnmsub.s f18, f31, f18, f30
    fsw f30, 76(a1)
    fsw f18, 204(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    flw f30, 16(a1)
    fadd.s f30, f30, f4
    fnmsub.s f4, f31, f4, f30
    fsw f30, 16(a1)
    fsw f4, 144(a1)
    flw f30, 80(a1)
    fadd.s f30, f30, f19
    fnmsub.s f19, f31, f19, f30
    fsw f30, 80(a1)
    fsw f19, 208(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    flw f30, 20(a1)
    fadd.s f30, f30, f5
    fnmsub.s f5, f31, f5, f30
    fsw f30, 20(a1)
    fsw f5, 148(a1)
    flw f30, 84(a1)
    fadd.s f30, f30, f20
    fnmsub.s f20, f31, f20, f30
    fsw f30, 84(a1)
    fsw f20, 212(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    flw f30, 24(a1)
    fadd.s f30, f30, f6
    fnmsub.s f6, f31, f6, f30
    fsw f30, 24(a1)
    fsw f6, 152(a1)
    flw f30, 88(a1)
    fadd.s f30, f30, f21
    fnmsub.s f21, f31, f21, f30
    fsw f30, 88(a1)
    fsw f21, 216(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    flw f30, 28(a1)
    fadd.s f30, f30, f7
    fnmsub.s f7, f31, f7, f30
    fsw f30, 28(a1)
    fsw f7, 156(a1)
    flw f30, 92(a1)
    fadd.s f30, f30, f22
    fnmsub.s f22, f31, f22, f30
    fsw f30, 92(a1)
    fsw f22, 220(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    flw f30, 32(a1)
    fadd.s f30, f30, f8
    fnmsub.s f8, f31, f8, f30
    fsw f30, 32(a1)
    fsw f8, 160(a1)
    flw f30, 96(a1)
    fadd.s f30, f30, f23
    fnmsub.s f23, f31, f23, f30
    fsw f30, 96(a1)
    fsw f23, 224(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    flw f30, 36(a1)
    fadd.s f30, f30, f9
    fnmsub.s f9, f31, f9, f30
    fsw f30, 36(a1)
    fsw f9, 164(a1)
    flw f30, 100(a1)
    fadd.s f30, f30, f24
    fnmsub.s f24, f31, f24, f30
    fsw f30, 100(a1)
    fsw f24, 228(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    flw f30, 40(a1)
    fadd.s f30, f30, f10
    fnmsub.s f10, f31, f10, f30
    fsw f30, 40(a1)
    fsw f10, 168(a1)
    flw f30, 104(a1)
    fadd.s f30, f30, f25
    fnmsub.s f25, f31, f25, f30
    fsw f30, 104(a1)
    fsw f25, 232(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    flw f30, 44(a1)
    fadd.s f30, f30, f11
    fnmsub.s f11, f31, f11, f30
    fsw f30, 44(a1)
    fsw f11, 172(a1)
    flw f30, 108(a1)
    fadd.s f30, f30, f26
    fnmsub.s f26, f31, f26, f30
    fsw f30, 108(a1)
    fsw f26, 236(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    flw f30, 48(a1)
    fadd.s f30, f30, f12
    fnmsub.s f12, f31, f12, f30
    fsw f30, 48(a1)
    fsw f12, 176(a1)
    flw f30, 112(a1)
    fadd.s f30, f30, f27
    fnmsub.s f27, f31, f27, f30
    fsw f30, 112(a1)
    fsw f27, 240(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    flw f30, 52(a1)
    fadd.s f30, f30, f13
    fnmsub.s f13, f31, f13, f30
    fsw f30, 52(a1)
    fsw f13, 180(a1)
    flw f30, 116(a1)
    fadd.s f30, f30, f28
    fnmsub.s f28, f31, f28, f30
    fsw f30, 116(a1)
    fsw f28, 244(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    flw f30, 56(a1)
    fadd.s f30, f30, f14
    fnmsub.s f14, f31, f14, f30
    fsw f30, 56(a1)
    fsw f14, 184(a1)
    flw f30, 120(a1)
    fadd.s f30, f30, f29
    fnmsub.s f29, f31, f29, f30
    fsw f30, 120(a1)
    fsw f29, 248(a1)
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    flw f30, 60(a1)
    fadd.s f30, f30, f0
    fnmsub.s f0, f31, f0, f30
    fsw f30, 60(a1)
    fsw f0, 188(a1)
    flw f30, 124(a1)
    fadd.s f30, f30, f15
    fnmsub.s f15, f31, f15, f30
    fsw f30, 124(a1)
    fsw f15, 252(a1)
    addi a0, a0, 256
    addi a1, a1, 256
    bne a0, t3, .L_n2048_p1
    addi a5, a1, -2048
    li t0, 4096
    sub a3, a5, t0
    addi t3, a3, 256
.L_n2048_p2:
    flw f0, -2048(a3)
    flw f1, -1792(a3)
    flw f2, -1536(a3)
    flw f3, -1280(a3)
    flw f4, -1024(a3)
    flw f5, -768(a3)
    flw f6, -512(a3)
    flw f7, -256(a3)
    flw f8, 0(a3)
    flw f9, 256(a3)
    flw f10, 512(a3)
    flw f11, 768(a3)
    flw f12, 1024(a3)
    flw f13, 1280(a3)
    flw f14, 1536(a3)
    flw f15, 1792(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, -2048(a5)
    flw f16, -1792(a5)
    flw f17, -1536(a5)
    flw f18, -1280(a5)
    flw f19, -1024(a5)
    flw f20, -768(a5)
    flw f21, -512(a5)
    flw f22, -256(a5)
    flw f23, 0(a5)
    flw f24, 256(a5)
    flw f25, 512(a5)
    flw f26, 768(a5)
    flw f27, 1024(a5)
    flw f28, 1280(a5)
    flw f29, 1536(a5)
    flw f30, 1792(a5)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, -2048(a3)
    fsw f15, -2048(a5)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, -1792(a3)
    fsw f16, -1792(a5)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, -1536(a3)
    fsw f17, -1536(a5)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, -1280(a3)
    fsw f18, -1280(a5)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, -1024(a3)
    fsw f19, -1024(a5)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, -768(a3)
    fsw f20, -768(a5)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, -512(a3)
    fsw f21, -512(a5)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, -256(a3)
    fsw f22, -256(a5)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 0(a3)
    fsw f23, 0(a5)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 256(a3)
    fsw f24, 256(a5)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 512(a3)
    fsw f25, 512(a5)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 768(a3)
    fsw f26, 768(a5)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 1024(a3)
    fsw f27, 1024(a5)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 1280(a3)
    fsw f28, 1280(a5)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 1536(a3)
    fsw f29, 1536(a5)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 1792(a3)
    fsw f30, 1792(a5)
    addi a3, a3, 4
    addi a5, a5, 4
    bne a3, t3, .L_n2048_p2
    flw fs0, 0(sp)
    flw fs1, 4(sp)
    flw fs2, 8(sp)
    flw fs3, 12(sp)
    flw fs4, 16(sp)
    flw fs5, 20(sp)
    flw fs6, 24(sp)
    flw fs7, 28(sp)
    flw fs8, 32(sp)
    flw fs9, 36(sp)
    flw fs10, 40(sp)
    flw fs11, 44(sp)
    addi sp, sp, 48
    ret
.L_general:
    li t0, 1
    bne a2, t0, .L_gen_gt1
    flw ft0, 0(a0)
    fsw ft0, 0(a1)
    ret
.L_gen_gt1:
    li t0, 2
    bne a2, t0, .L_gen_big
    flw ft0, 0(a0)
    flw ft1, 4(a0)
    fadd.s ft2, ft0, ft1
    fsub.s ft3, ft0, ft1
    fsw ft2, 0(a1)
    fsw ft3, 4(a1)
    ret
.L_gen_big:
    addi sp, sp, -64
    fsw fs0, 0(sp)
    fsw fs1, 4(sp)
    fsw fs2, 8(sp)
    fsw fs3, 12(sp)
    fsw fs4, 16(sp)
    fsw fs5, 20(sp)
    fsw fs6, 24(sp)
    fsw fs7, 28(sp)
    fsw fs8, 32(sp)
    fsw fs9, 36(sp)
    fsw fs10, 40(sp)
    fsw fs11, 44(sp)
    sw s0, 48(sp)
    sw s1, 52(sp)
    sw s2, 56(sp)
    lui t0, 0x40000
    fmv.w.x f31, t0
    mv s1, a1
    mv s2, a2
    slli t0, a2, 2
    add s0, a0, t0
    li t4, 4096
    li t0, 16384
    bge s2, t0, .L_big_p1_fast
.L_big_p1_blk:
    add t3, a0, t4
.L_big_p1_in:
    flw f0, 0(a0)
    flw f1, 4(a0)
    flw f2, 8(a0)
    flw f3, 12(a0)
    flw f4, 16(a0)
    flw f5, 20(a0)
    flw f6, 24(a0)
    flw f7, 28(a0)
    flw f8, 32(a0)
    flw f9, 36(a0)
    flw f10, 40(a0)
    flw f11, 44(a0)
    flw f12, 48(a0)
    flw f13, 52(a0)
    flw f14, 56(a0)
    flw f15, 60(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 64(a0)
    flw f16, 68(a0)
    flw f17, 72(a0)
    flw f18, 76(a0)
    flw f19, 80(a0)
    flw f20, 84(a0)
    flw f21, 88(a0)
    flw f22, 92(a0)
    flw f23, 96(a0)
    flw f24, 100(a0)
    flw f25, 104(a0)
    flw f26, 108(a0)
    flw f27, 112(a0)
    flw f28, 116(a0)
    flw f29, 120(a0)
    flw f30, 124(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, 0(a1)
    fsw f15, 64(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, 4(a1)
    fsw f16, 68(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, 8(a1)
    fsw f17, 72(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, 12(a1)
    fsw f18, 76(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, 16(a1)
    fsw f19, 80(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, 20(a1)
    fsw f20, 84(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, 24(a1)
    fsw f21, 88(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, 28(a1)
    fsw f22, 92(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 32(a1)
    fsw f23, 96(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 36(a1)
    fsw f24, 100(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 40(a1)
    fsw f25, 104(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 44(a1)
    fsw f26, 108(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 48(a1)
    fsw f27, 112(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 52(a1)
    fsw f28, 116(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 56(a1)
    fsw f29, 120(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 60(a1)
    fsw f30, 124(a1)
    addi a0, a0, 128
    addi a1, a1, 128
    bne a0, t3, .L_big_p1_in
    addi a1, a1, -2048
    addi t3, a1, 128
.L_big_p1_out:
    flw f0, -2048(a1)
    flw f1, -1920(a1)
    flw f2, -1792(a1)
    flw f3, -1664(a1)
    flw f4, -1536(a1)
    flw f5, -1408(a1)
    flw f6, -1280(a1)
    flw f7, -1152(a1)
    flw f8, -1024(a1)
    flw f9, -896(a1)
    flw f10, -768(a1)
    flw f11, -640(a1)
    flw f12, -512(a1)
    flw f13, -384(a1)
    flw f14, -256(a1)
    flw f15, -128(a1)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 0(a1)
    flw f16, 128(a1)
    flw f17, 256(a1)
    flw f18, 384(a1)
    flw f19, 512(a1)
    flw f20, 640(a1)
    flw f21, 768(a1)
    flw f22, 896(a1)
    flw f23, 1024(a1)
    flw f24, 1152(a1)
    flw f25, 1280(a1)
    flw f26, 1408(a1)
    flw f27, 1536(a1)
    flw f28, 1664(a1)
    flw f29, 1792(a1)
    flw f30, 1920(a1)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, -2048(a1)
    fsw f15, 0(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, -1920(a1)
    fsw f16, 128(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, -1792(a1)
    fsw f17, 256(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, -1664(a1)
    fsw f18, 384(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, -1536(a1)
    fsw f19, 512(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, -1408(a1)
    fsw f20, 640(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, -1280(a1)
    fsw f21, 768(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, -1152(a1)
    fsw f22, 896(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, -1024(a1)
    fsw f23, 1024(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, -896(a1)
    fsw f24, 1152(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, -768(a1)
    fsw f25, 1280(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, -640(a1)
    fsw f26, 1408(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, -512(a1)
    fsw f27, 1536(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, -384(a1)
    fsw f28, 1664(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, -256(a1)
    fsw f29, 1792(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, -128(a1)
    fsw f30, 1920(a1)
    addi a1, a1, 4
    bne a1, t3, .L_big_p1_out
    addi a1, a1, 1920
    bne a0, s0, .L_big_p1_blk
    beq s2, t4, .L_big_b4
    j .L_big_b8
.L_big_p1_fast:
.L_big_p1_fblk:
    add t3, a0, t4
.L_big_p1_fin:
    flw f0, 0(a0)
    flw f1, 4(a0)
    flw f2, 8(a0)
    flw f3, 12(a0)
    flw f4, 16(a0)
    flw f5, 20(a0)
    flw f6, 24(a0)
    flw f7, 28(a0)
    flw f8, 32(a0)
    flw f9, 36(a0)
    flw f10, 40(a0)
    flw f11, 44(a0)
    flw f12, 48(a0)
    flw f13, 52(a0)
    flw f14, 56(a0)
    flw f15, 60(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 64(a0)
    flw f16, 68(a0)
    flw f17, 72(a0)
    flw f18, 76(a0)
    flw f19, 80(a0)
    flw f20, 84(a0)
    flw f21, 88(a0)
    flw f22, 92(a0)
    flw f23, 96(a0)
    flw f24, 100(a0)
    flw f25, 104(a0)
    flw f26, 108(a0)
    flw f27, 112(a0)
    flw f28, 116(a0)
    flw f29, 120(a0)
    flw f30, 124(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, 0(a1)
    fsw f15, 64(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, 4(a1)
    fsw f16, 68(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, 8(a1)
    fsw f17, 72(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, 12(a1)
    fsw f18, 76(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, 16(a1)
    fsw f19, 80(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, 20(a1)
    fsw f20, 84(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, 24(a1)
    fsw f21, 88(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, 28(a1)
    fsw f22, 92(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 32(a1)
    fsw f23, 96(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 36(a1)
    fsw f24, 100(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 40(a1)
    fsw f25, 104(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 44(a1)
    fsw f26, 108(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 48(a1)
    fsw f27, 112(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 52(a1)
    fsw f28, 116(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 56(a1)
    fsw f29, 120(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 60(a1)
    fsw f30, 124(a1)
    flw f0, 128(a0)
    flw f1, 132(a0)
    flw f2, 136(a0)
    flw f3, 140(a0)
    flw f4, 144(a0)
    flw f5, 148(a0)
    flw f6, 152(a0)
    flw f7, 156(a0)
    flw f8, 160(a0)
    flw f9, 164(a0)
    flw f10, 168(a0)
    flw f11, 172(a0)
    flw f12, 176(a0)
    flw f13, 180(a0)
    flw f14, 184(a0)
    flw f15, 188(a0)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 192(a0)
    flw f16, 196(a0)
    flw f17, 200(a0)
    flw f18, 204(a0)
    flw f19, 208(a0)
    flw f20, 212(a0)
    flw f21, 216(a0)
    flw f22, 220(a0)
    flw f23, 224(a0)
    flw f24, 228(a0)
    flw f25, 232(a0)
    flw f26, 236(a0)
    flw f27, 240(a0)
    flw f28, 244(a0)
    flw f29, 248(a0)
    flw f30, 252(a0)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, 128(a1)
    fsw f15, 192(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, 132(a1)
    fsw f16, 196(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, 136(a1)
    fsw f17, 200(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, 140(a1)
    fsw f18, 204(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, 144(a1)
    fsw f19, 208(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, 148(a1)
    fsw f20, 212(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, 152(a1)
    fsw f21, 216(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, 156(a1)
    fsw f22, 220(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, 160(a1)
    fsw f23, 224(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, 164(a1)
    fsw f24, 228(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, 168(a1)
    fsw f25, 232(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, 172(a1)
    fsw f26, 236(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, 176(a1)
    fsw f27, 240(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, 180(a1)
    fsw f28, 244(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, 184(a1)
    fsw f29, 248(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, 188(a1)
    fsw f30, 252(a1)
    addi a0, a0, 256
    addi a1, a1, 256
    bne a0, t3, .L_big_p1_fin
    addi a1, a1, -2048
    addi t3, a1, 128
.L_big_p1_fout:
    flw f0, -2048(a1)
    flw f1, -1920(a1)
    flw f2, -1792(a1)
    flw f3, -1664(a1)
    flw f4, -1536(a1)
    flw f5, -1408(a1)
    flw f6, -1280(a1)
    flw f7, -1152(a1)
    flw f8, -1024(a1)
    flw f9, -896(a1)
    flw f10, -768(a1)
    flw f11, -640(a1)
    flw f12, -512(a1)
    flw f13, -384(a1)
    flw f14, -256(a1)
    flw f15, -128(a1)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 0(a1)
    flw f16, 128(a1)
    flw f17, 256(a1)
    flw f18, 384(a1)
    flw f19, 512(a1)
    flw f20, 640(a1)
    flw f21, 768(a1)
    flw f22, 896(a1)
    flw f23, 1024(a1)
    flw f24, 1152(a1)
    flw f25, 1280(a1)
    flw f26, 1408(a1)
    flw f27, 1536(a1)
    flw f28, 1664(a1)
    flw f29, 1792(a1)
    flw f30, 1920(a1)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, -2048(a1)
    fsw f15, 0(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, -1920(a1)
    fsw f16, 128(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, -1792(a1)
    fsw f17, 256(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, -1664(a1)
    fsw f18, 384(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, -1536(a1)
    fsw f19, 512(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, -1408(a1)
    fsw f20, 640(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, -1280(a1)
    fsw f21, 768(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, -1152(a1)
    fsw f22, 896(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, -1024(a1)
    fsw f23, 1024(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, -896(a1)
    fsw f24, 1152(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, -768(a1)
    fsw f25, 1280(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, -640(a1)
    fsw f26, 1408(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, -512(a1)
    fsw f27, 1536(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, -384(a1)
    fsw f28, 1664(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, -256(a1)
    fsw f29, 1792(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, -128(a1)
    fsw f30, 1920(a1)
    flw f0, -2044(a1)
    flw f1, -1916(a1)
    flw f2, -1788(a1)
    flw f3, -1660(a1)
    flw f4, -1532(a1)
    flw f5, -1404(a1)
    flw f6, -1276(a1)
    flw f7, -1148(a1)
    flw f8, -1020(a1)
    flw f9, -892(a1)
    flw f10, -764(a1)
    flw f11, -636(a1)
    flw f12, -508(a1)
    flw f13, -380(a1)
    flw f14, -252(a1)
    flw f15, -124(a1)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fmv.x.w t6, f15
    flw f15, 4(a1)
    flw f16, 132(a1)
    flw f17, 260(a1)
    flw f18, 388(a1)
    flw f19, 516(a1)
    flw f20, 644(a1)
    flw f21, 772(a1)
    flw f22, 900(a1)
    flw f23, 1028(a1)
    flw f24, 1156(a1)
    flw f25, 1284(a1)
    flw f26, 1412(a1)
    flw f27, 1540(a1)
    flw f28, 1668(a1)
    flw f29, 1796(a1)
    flw f30, 1924(a1)
    fadd.s f15, f15, f16
    fnmsub.s f16, f31, f16, f15
    fadd.s f17, f17, f18
    fnmsub.s f18, f31, f18, f17
    fadd.s f19, f19, f20
    fnmsub.s f20, f31, f20, f19
    fadd.s f21, f21, f22
    fnmsub.s f22, f31, f22, f21
    fadd.s f23, f23, f24
    fnmsub.s f24, f31, f24, f23
    fadd.s f25, f25, f26
    fnmsub.s f26, f31, f26, f25
    fadd.s f27, f27, f28
    fnmsub.s f28, f31, f28, f27
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f15, f15, f17
    fnmsub.s f17, f31, f17, f15
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f19, f19, f21
    fnmsub.s f21, f31, f21, f19
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f23, f23, f25
    fnmsub.s f25, f31, f25, f23
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f27, f27, f29
    fnmsub.s f29, f31, f29, f27
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fadd.s f15, f15, f19
    fnmsub.s f19, f31, f19, f15
    fadd.s f16, f16, f20
    fnmsub.s f20, f31, f20, f16
    fadd.s f17, f17, f21
    fnmsub.s f21, f31, f21, f17
    fadd.s f18, f18, f22
    fnmsub.s f22, f31, f22, f18
    fadd.s f23, f23, f27
    fnmsub.s f27, f31, f27, f23
    fadd.s f24, f24, f28
    fnmsub.s f28, f31, f28, f24
    fadd.s f25, f25, f29
    fnmsub.s f29, f31, f29, f25
    fadd.s f26, f26, f30
    fnmsub.s f30, f31, f30, f26
    fadd.s f15, f15, f23
    fnmsub.s f23, f31, f23, f15
    fadd.s f16, f16, f24
    fnmsub.s f24, f31, f24, f16
    fadd.s f17, f17, f25
    fnmsub.s f25, f31, f25, f17
    fadd.s f18, f18, f26
    fnmsub.s f26, f31, f26, f18
    fadd.s f19, f19, f27
    fnmsub.s f27, f31, f27, f19
    fadd.s f20, f20, f28
    fnmsub.s f28, f31, f28, f20
    fadd.s f21, f21, f29
    fnmsub.s f29, f31, f29, f21
    fadd.s f22, f22, f30
    fnmsub.s f30, f31, f30, f22
    fadd.s f0, f0, f15
    fnmsub.s f15, f31, f15, f0
    fsw f0, -2044(a1)
    fsw f15, 4(a1)
    fmv.w.x f0, t6
    fadd.s f1, f1, f16
    fnmsub.s f16, f31, f16, f1
    fsw f1, -1916(a1)
    fsw f16, 132(a1)
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fsw f2, -1788(a1)
    fsw f17, 260(a1)
    fadd.s f3, f3, f18
    fnmsub.s f18, f31, f18, f3
    fsw f3, -1660(a1)
    fsw f18, 388(a1)
    fadd.s f4, f4, f19
    fnmsub.s f19, f31, f19, f4
    fsw f4, -1532(a1)
    fsw f19, 516(a1)
    fadd.s f5, f5, f20
    fnmsub.s f20, f31, f20, f5
    fsw f5, -1404(a1)
    fsw f20, 644(a1)
    fadd.s f6, f6, f21
    fnmsub.s f21, f31, f21, f6
    fsw f6, -1276(a1)
    fsw f21, 772(a1)
    fadd.s f7, f7, f22
    fnmsub.s f22, f31, f22, f7
    fsw f7, -1148(a1)
    fsw f22, 900(a1)
    fadd.s f8, f8, f23
    fnmsub.s f23, f31, f23, f8
    fsw f8, -1020(a1)
    fsw f23, 1028(a1)
    fadd.s f9, f9, f24
    fnmsub.s f24, f31, f24, f9
    fsw f9, -892(a1)
    fsw f24, 1156(a1)
    fadd.s f10, f10, f25
    fnmsub.s f25, f31, f25, f10
    fsw f10, -764(a1)
    fsw f25, 1284(a1)
    fadd.s f11, f11, f26
    fnmsub.s f26, f31, f26, f11
    fsw f11, -636(a1)
    fsw f26, 1412(a1)
    fadd.s f12, f12, f27
    fnmsub.s f27, f31, f27, f12
    fsw f12, -508(a1)
    fsw f27, 1540(a1)
    fadd.s f13, f13, f28
    fnmsub.s f28, f31, f28, f13
    fsw f13, -380(a1)
    fsw f28, 1668(a1)
    fadd.s f14, f14, f29
    fnmsub.s f29, f31, f29, f14
    fsw f14, -252(a1)
    fsw f29, 1796(a1)
    fadd.s f0, f0, f30
    fnmsub.s f30, f31, f30, f0
    fsw f0, -124(a1)
    fsw f30, 1924(a1)
    addi a1, a1, 8
    bne a1, t3, .L_big_p1_fout
    addi a1, a1, 1920
    bne a0, s0, .L_big_p1_fblk
    srli a7, s2, 10
    li t0, 16
    bne a7, t0, .L_big_chk32
    j .L_big_b16
.L_big_chk32:
    li t0, 32
    bne a7, t0, .L_big_chk64
    j .L_big_b32
.L_big_chk64:
    li t0, 64
    beq a7, t0, .L_big_go64
    j .L_big_bfallback
.L_big_go64:
    j .L_big_b64
.L_big_b4:
    mv a3, s1
    add a4, a3, t4
    add a5, a4, t4
    add a6, a5, t4
    mv t3, a4
.L_big_b4_loop:
    flw f8, 0(a5)
    flw f9, 4(a5)
    flw f10, 8(a5)
    flw f11, 12(a5)
    flw f12, 0(a6)
    flw f13, 4(a6)
    flw f14, 8(a6)
    flw f15, 12(a6)
    flw f0, 0(a3)
    flw f1, 4(a3)
    flw f2, 8(a3)
    flw f3, 12(a3)
    flw f4, 0(a4)
    flw f5, 4(a4)
    flw f6, 8(a4)
    flw f7, 12(a4)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 0(a3)
    fsw f1, 4(a3)
    fsw f2, 8(a3)
    fsw f3, 12(a3)
    fsw f4, 0(a4)
    fsw f5, 4(a4)
    fsw f6, 8(a4)
    fsw f7, 12(a4)
    fsw f8, 0(a5)
    fsw f9, 4(a5)
    fsw f10, 8(a5)
    fsw f11, 12(a5)
    fsw f12, 0(a6)
    fsw f13, 4(a6)
    fsw f14, 8(a6)
    fsw f15, 12(a6)
    flw f8, 16(a5)
    flw f9, 20(a5)
    flw f10, 24(a5)
    flw f11, 28(a5)
    flw f12, 16(a6)
    flw f13, 20(a6)
    flw f14, 24(a6)
    flw f15, 28(a6)
    flw f0, 16(a3)
    flw f1, 20(a3)
    flw f2, 24(a3)
    flw f3, 28(a3)
    flw f4, 16(a4)
    flw f5, 20(a4)
    flw f6, 24(a4)
    flw f7, 28(a4)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 16(a3)
    fsw f1, 20(a3)
    fsw f2, 24(a3)
    fsw f3, 28(a3)
    fsw f4, 16(a4)
    fsw f5, 20(a4)
    fsw f6, 24(a4)
    fsw f7, 28(a4)
    fsw f8, 16(a5)
    fsw f9, 20(a5)
    fsw f10, 24(a5)
    fsw f11, 28(a5)
    fsw f12, 16(a6)
    fsw f13, 20(a6)
    fsw f14, 24(a6)
    fsw f15, 28(a6)
    flw f8, 32(a5)
    flw f9, 36(a5)
    flw f10, 40(a5)
    flw f11, 44(a5)
    flw f12, 32(a6)
    flw f13, 36(a6)
    flw f14, 40(a6)
    flw f15, 44(a6)
    flw f0, 32(a3)
    flw f1, 36(a3)
    flw f2, 40(a3)
    flw f3, 44(a3)
    flw f4, 32(a4)
    flw f5, 36(a4)
    flw f6, 40(a4)
    flw f7, 44(a4)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 32(a3)
    fsw f1, 36(a3)
    fsw f2, 40(a3)
    fsw f3, 44(a3)
    fsw f4, 32(a4)
    fsw f5, 36(a4)
    fsw f6, 40(a4)
    fsw f7, 44(a4)
    fsw f8, 32(a5)
    fsw f9, 36(a5)
    fsw f10, 40(a5)
    fsw f11, 44(a5)
    fsw f12, 32(a6)
    fsw f13, 36(a6)
    fsw f14, 40(a6)
    fsw f15, 44(a6)
    flw f8, 48(a5)
    flw f9, 52(a5)
    flw f10, 56(a5)
    flw f11, 60(a5)
    flw f12, 48(a6)
    flw f13, 52(a6)
    flw f14, 56(a6)
    flw f15, 60(a6)
    flw f0, 48(a3)
    flw f1, 52(a3)
    flw f2, 56(a3)
    flw f3, 60(a3)
    flw f4, 48(a4)
    flw f5, 52(a4)
    flw f6, 56(a4)
    flw f7, 60(a4)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 48(a3)
    fsw f1, 52(a3)
    fsw f2, 56(a3)
    fsw f3, 60(a3)
    fsw f4, 48(a4)
    fsw f5, 52(a4)
    fsw f6, 56(a4)
    fsw f7, 60(a4)
    fsw f8, 48(a5)
    fsw f9, 52(a5)
    fsw f10, 56(a5)
    fsw f11, 60(a5)
    fsw f12, 48(a6)
    fsw f13, 52(a6)
    fsw f14, 56(a6)
    fsw f15, 60(a6)
    addi a3, a3, 64
    addi a4, a4, 64
    addi a5, a5, 64
    addi a6, a6, 64
    bne a3, t3, .L_big_b4_loop
    j .L_big_epilogue
.L_big_b8:
    mv a0, s1
    add a1, a0, t4
    add a2, a1, t4
    add a3, a2, t4
    add a4, a3, t4
    add a5, a4, t4
    add a6, a5, t4
    add a7, a6, t4
    mv t3, a1
.L_big_b8_loop:
    flw f4, 0(a4)
    flw f12, 4(a4)
    flw f5, 0(a5)
    flw f13, 4(a5)
    flw f6, 0(a6)
    flw f14, 4(a6)
    flw f7, 0(a7)
    flw f15, 4(a7)
    flw f0, 0(a0)
    flw f8, 4(a0)
    flw f1, 0(a1)
    flw f9, 4(a1)
    flw f2, 0(a2)
    flw f10, 4(a2)
    flw f3, 0(a3)
    flw f11, 4(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 0(a0)
    fsw f8, 4(a0)
    fsw f1, 0(a1)
    fsw f9, 4(a1)
    fsw f2, 0(a2)
    fsw f10, 4(a2)
    fsw f3, 0(a3)
    fsw f11, 4(a3)
    fsw f4, 0(a4)
    fsw f12, 4(a4)
    fsw f5, 0(a5)
    fsw f13, 4(a5)
    fsw f6, 0(a6)
    fsw f14, 4(a6)
    fsw f7, 0(a7)
    fsw f15, 4(a7)
    flw f4, 8(a4)
    flw f12, 12(a4)
    flw f5, 8(a5)
    flw f13, 12(a5)
    flw f6, 8(a6)
    flw f14, 12(a6)
    flw f7, 8(a7)
    flw f15, 12(a7)
    flw f0, 8(a0)
    flw f8, 12(a0)
    flw f1, 8(a1)
    flw f9, 12(a1)
    flw f2, 8(a2)
    flw f10, 12(a2)
    flw f3, 8(a3)
    flw f11, 12(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 8(a0)
    fsw f8, 12(a0)
    fsw f1, 8(a1)
    fsw f9, 12(a1)
    fsw f2, 8(a2)
    fsw f10, 12(a2)
    fsw f3, 8(a3)
    fsw f11, 12(a3)
    fsw f4, 8(a4)
    fsw f12, 12(a4)
    fsw f5, 8(a5)
    fsw f13, 12(a5)
    fsw f6, 8(a6)
    fsw f14, 12(a6)
    fsw f7, 8(a7)
    fsw f15, 12(a7)
    flw f4, 16(a4)
    flw f12, 20(a4)
    flw f5, 16(a5)
    flw f13, 20(a5)
    flw f6, 16(a6)
    flw f14, 20(a6)
    flw f7, 16(a7)
    flw f15, 20(a7)
    flw f0, 16(a0)
    flw f8, 20(a0)
    flw f1, 16(a1)
    flw f9, 20(a1)
    flw f2, 16(a2)
    flw f10, 20(a2)
    flw f3, 16(a3)
    flw f11, 20(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 16(a0)
    fsw f8, 20(a0)
    fsw f1, 16(a1)
    fsw f9, 20(a1)
    fsw f2, 16(a2)
    fsw f10, 20(a2)
    fsw f3, 16(a3)
    fsw f11, 20(a3)
    fsw f4, 16(a4)
    fsw f12, 20(a4)
    fsw f5, 16(a5)
    fsw f13, 20(a5)
    fsw f6, 16(a6)
    fsw f14, 20(a6)
    fsw f7, 16(a7)
    fsw f15, 20(a7)
    flw f4, 24(a4)
    flw f12, 28(a4)
    flw f5, 24(a5)
    flw f13, 28(a5)
    flw f6, 24(a6)
    flw f14, 28(a6)
    flw f7, 24(a7)
    flw f15, 28(a7)
    flw f0, 24(a0)
    flw f8, 28(a0)
    flw f1, 24(a1)
    flw f9, 28(a1)
    flw f2, 24(a2)
    flw f10, 28(a2)
    flw f3, 24(a3)
    flw f11, 28(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 24(a0)
    fsw f8, 28(a0)
    fsw f1, 24(a1)
    fsw f9, 28(a1)
    fsw f2, 24(a2)
    fsw f10, 28(a2)
    fsw f3, 24(a3)
    fsw f11, 28(a3)
    fsw f4, 24(a4)
    fsw f12, 28(a4)
    fsw f5, 24(a5)
    fsw f13, 28(a5)
    fsw f6, 24(a6)
    fsw f14, 28(a6)
    fsw f7, 24(a7)
    fsw f15, 28(a7)
    flw f4, 32(a4)
    flw f12, 36(a4)
    flw f5, 32(a5)
    flw f13, 36(a5)
    flw f6, 32(a6)
    flw f14, 36(a6)
    flw f7, 32(a7)
    flw f15, 36(a7)
    flw f0, 32(a0)
    flw f8, 36(a0)
    flw f1, 32(a1)
    flw f9, 36(a1)
    flw f2, 32(a2)
    flw f10, 36(a2)
    flw f3, 32(a3)
    flw f11, 36(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 32(a0)
    fsw f8, 36(a0)
    fsw f1, 32(a1)
    fsw f9, 36(a1)
    fsw f2, 32(a2)
    fsw f10, 36(a2)
    fsw f3, 32(a3)
    fsw f11, 36(a3)
    fsw f4, 32(a4)
    fsw f12, 36(a4)
    fsw f5, 32(a5)
    fsw f13, 36(a5)
    fsw f6, 32(a6)
    fsw f14, 36(a6)
    fsw f7, 32(a7)
    fsw f15, 36(a7)
    flw f4, 40(a4)
    flw f12, 44(a4)
    flw f5, 40(a5)
    flw f13, 44(a5)
    flw f6, 40(a6)
    flw f14, 44(a6)
    flw f7, 40(a7)
    flw f15, 44(a7)
    flw f0, 40(a0)
    flw f8, 44(a0)
    flw f1, 40(a1)
    flw f9, 44(a1)
    flw f2, 40(a2)
    flw f10, 44(a2)
    flw f3, 40(a3)
    flw f11, 44(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 40(a0)
    fsw f8, 44(a0)
    fsw f1, 40(a1)
    fsw f9, 44(a1)
    fsw f2, 40(a2)
    fsw f10, 44(a2)
    fsw f3, 40(a3)
    fsw f11, 44(a3)
    fsw f4, 40(a4)
    fsw f12, 44(a4)
    fsw f5, 40(a5)
    fsw f13, 44(a5)
    fsw f6, 40(a6)
    fsw f14, 44(a6)
    fsw f7, 40(a7)
    fsw f15, 44(a7)
    flw f4, 48(a4)
    flw f12, 52(a4)
    flw f5, 48(a5)
    flw f13, 52(a5)
    flw f6, 48(a6)
    flw f14, 52(a6)
    flw f7, 48(a7)
    flw f15, 52(a7)
    flw f0, 48(a0)
    flw f8, 52(a0)
    flw f1, 48(a1)
    flw f9, 52(a1)
    flw f2, 48(a2)
    flw f10, 52(a2)
    flw f3, 48(a3)
    flw f11, 52(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 48(a0)
    fsw f8, 52(a0)
    fsw f1, 48(a1)
    fsw f9, 52(a1)
    fsw f2, 48(a2)
    fsw f10, 52(a2)
    fsw f3, 48(a3)
    fsw f11, 52(a3)
    fsw f4, 48(a4)
    fsw f12, 52(a4)
    fsw f5, 48(a5)
    fsw f13, 52(a5)
    fsw f6, 48(a6)
    fsw f14, 52(a6)
    fsw f7, 48(a7)
    fsw f15, 52(a7)
    flw f4, 56(a4)
    flw f12, 60(a4)
    flw f5, 56(a5)
    flw f13, 60(a5)
    flw f6, 56(a6)
    flw f14, 60(a6)
    flw f7, 56(a7)
    flw f15, 60(a7)
    flw f0, 56(a0)
    flw f8, 60(a0)
    flw f1, 56(a1)
    flw f9, 60(a1)
    flw f2, 56(a2)
    flw f10, 60(a2)
    flw f3, 56(a3)
    flw f11, 60(a3)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 56(a0)
    fsw f8, 60(a0)
    fsw f1, 56(a1)
    fsw f9, 60(a1)
    fsw f2, 56(a2)
    fsw f10, 60(a2)
    fsw f3, 56(a3)
    fsw f11, 60(a3)
    fsw f4, 56(a4)
    fsw f12, 60(a4)
    fsw f5, 56(a5)
    fsw f13, 60(a5)
    fsw f6, 56(a6)
    fsw f14, 60(a6)
    fsw f7, 56(a7)
    fsw f15, 60(a7)
    addi a0, a0, 64
    addi a1, a1, 64
    addi a2, a2, 64
    addi a3, a3, 64
    addi a4, a4, 64
    addi a5, a5, 64
    addi a6, a6, 64
    addi a7, a7, 64
    bne a0, t3, .L_big_b8_loop
    j .L_big_epilogue
.L_big_b16:
    li t5, -4096
    add sp, sp, t5
    li t5, 16384
    li t6, 49152
    mv a3, s1
    add t3, s1, t4
.L_big_b16_chunk:
    sub t1, a3, sp
    not t1, t1
    slli t1, t1, 20
    srli t1, t1, 31
    slli t1, t1, 11
    add s2, sp, t1
    add a5, a3, t6
    add a6, a5, t4
    add a7, a6, t4
    add t1, a7, t4
    addi t2, s2, 384
.L_big_b16_gather:
    flw f0, 0(a5)
    flw f1, 4(a5)
    flw f2, 8(a5)
    flw f3, 12(a5)
    flw f4, 0(a6)
    flw f5, 4(a6)
    flw f6, 8(a6)
    flw f7, 12(a6)
    flw f8, 0(a7)
    flw f9, 4(a7)
    flw f10, 8(a7)
    flw f11, 12(a7)
    flw f12, 0(t1)
    flw f13, 4(t1)
    flw f14, 8(t1)
    flw f15, 12(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 0(t2)
    fsw f1, 4(t2)
    fsw f2, 8(t2)
    fsw f3, 12(t2)
    fsw f4, 512(t2)
    fsw f5, 516(t2)
    fsw f6, 520(t2)
    fsw f7, 524(t2)
    fsw f8, 1024(t2)
    fsw f9, 1028(t2)
    fsw f10, 1032(t2)
    fsw f11, 1036(t2)
    fsw f12, 1536(t2)
    fsw f13, 1540(t2)
    fsw f14, 1544(t2)
    fsw f15, 1548(t2)
    flw f0, 16(a5)
    flw f1, 20(a5)
    flw f2, 24(a5)
    flw f3, 28(a5)
    flw f4, 16(a6)
    flw f5, 20(a6)
    flw f6, 24(a6)
    flw f7, 28(a6)
    flw f8, 16(a7)
    flw f9, 20(a7)
    flw f10, 24(a7)
    flw f11, 28(a7)
    flw f12, 16(t1)
    flw f13, 20(t1)
    flw f14, 24(t1)
    flw f15, 28(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 16(t2)
    fsw f1, 20(t2)
    fsw f2, 24(t2)
    fsw f3, 28(t2)
    fsw f4, 528(t2)
    fsw f5, 532(t2)
    fsw f6, 536(t2)
    fsw f7, 540(t2)
    fsw f8, 1040(t2)
    fsw f9, 1044(t2)
    fsw f10, 1048(t2)
    fsw f11, 1052(t2)
    fsw f12, 1552(t2)
    fsw f13, 1556(t2)
    fsw f14, 1560(t2)
    fsw f15, 1564(t2)
    flw f0, 32(a5)
    flw f1, 36(a5)
    flw f2, 40(a5)
    flw f3, 44(a5)
    flw f4, 32(a6)
    flw f5, 36(a6)
    flw f6, 40(a6)
    flw f7, 44(a6)
    flw f8, 32(a7)
    flw f9, 36(a7)
    flw f10, 40(a7)
    flw f11, 44(a7)
    flw f12, 32(t1)
    flw f13, 36(t1)
    flw f14, 40(t1)
    flw f15, 44(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 32(t2)
    fsw f1, 36(t2)
    fsw f2, 40(t2)
    fsw f3, 44(t2)
    fsw f4, 544(t2)
    fsw f5, 548(t2)
    fsw f6, 552(t2)
    fsw f7, 556(t2)
    fsw f8, 1056(t2)
    fsw f9, 1060(t2)
    fsw f10, 1064(t2)
    fsw f11, 1068(t2)
    fsw f12, 1568(t2)
    fsw f13, 1572(t2)
    fsw f14, 1576(t2)
    fsw f15, 1580(t2)
    flw f0, 48(a5)
    flw f1, 52(a5)
    flw f2, 56(a5)
    flw f3, 60(a5)
    flw f4, 48(a6)
    flw f5, 52(a6)
    flw f6, 56(a6)
    flw f7, 60(a6)
    flw f8, 48(a7)
    flw f9, 52(a7)
    flw f10, 56(a7)
    flw f11, 60(a7)
    flw f12, 48(t1)
    flw f13, 52(t1)
    flw f14, 56(t1)
    flw f15, 60(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 48(t2)
    fsw f1, 52(t2)
    fsw f2, 56(t2)
    fsw f3, 60(t2)
    fsw f4, 560(t2)
    fsw f5, 564(t2)
    fsw f6, 568(t2)
    fsw f7, 572(t2)
    fsw f8, 1072(t2)
    fsw f9, 1076(t2)
    fsw f10, 1080(t2)
    fsw f11, 1084(t2)
    fsw f12, 1584(t2)
    fsw f13, 1588(t2)
    fsw f14, 1592(t2)
    fsw f15, 1596(t2)
    flw f0, 64(a5)
    flw f1, 68(a5)
    flw f2, 72(a5)
    flw f3, 76(a5)
    flw f4, 64(a6)
    flw f5, 68(a6)
    flw f6, 72(a6)
    flw f7, 76(a6)
    flw f8, 64(a7)
    flw f9, 68(a7)
    flw f10, 72(a7)
    flw f11, 76(a7)
    flw f12, 64(t1)
    flw f13, 68(t1)
    flw f14, 72(t1)
    flw f15, 76(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 64(t2)
    fsw f1, 68(t2)
    fsw f2, 72(t2)
    fsw f3, 76(t2)
    fsw f4, 576(t2)
    fsw f5, 580(t2)
    fsw f6, 584(t2)
    fsw f7, 588(t2)
    fsw f8, 1088(t2)
    fsw f9, 1092(t2)
    fsw f10, 1096(t2)
    fsw f11, 1100(t2)
    fsw f12, 1600(t2)
    fsw f13, 1604(t2)
    fsw f14, 1608(t2)
    fsw f15, 1612(t2)
    flw f0, 80(a5)
    flw f1, 84(a5)
    flw f2, 88(a5)
    flw f3, 92(a5)
    flw f4, 80(a6)
    flw f5, 84(a6)
    flw f6, 88(a6)
    flw f7, 92(a6)
    flw f8, 80(a7)
    flw f9, 84(a7)
    flw f10, 88(a7)
    flw f11, 92(a7)
    flw f12, 80(t1)
    flw f13, 84(t1)
    flw f14, 88(t1)
    flw f15, 92(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 80(t2)
    fsw f1, 84(t2)
    fsw f2, 88(t2)
    fsw f3, 92(t2)
    fsw f4, 592(t2)
    fsw f5, 596(t2)
    fsw f6, 600(t2)
    fsw f7, 604(t2)
    fsw f8, 1104(t2)
    fsw f9, 1108(t2)
    fsw f10, 1112(t2)
    fsw f11, 1116(t2)
    fsw f12, 1616(t2)
    fsw f13, 1620(t2)
    fsw f14, 1624(t2)
    fsw f15, 1628(t2)
    flw f0, 96(a5)
    flw f1, 100(a5)
    flw f2, 104(a5)
    flw f3, 108(a5)
    flw f4, 96(a6)
    flw f5, 100(a6)
    flw f6, 104(a6)
    flw f7, 108(a6)
    flw f8, 96(a7)
    flw f9, 100(a7)
    flw f10, 104(a7)
    flw f11, 108(a7)
    flw f12, 96(t1)
    flw f13, 100(t1)
    flw f14, 104(t1)
    flw f15, 108(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 96(t2)
    fsw f1, 100(t2)
    fsw f2, 104(t2)
    fsw f3, 108(t2)
    fsw f4, 608(t2)
    fsw f5, 612(t2)
    fsw f6, 616(t2)
    fsw f7, 620(t2)
    fsw f8, 1120(t2)
    fsw f9, 1124(t2)
    fsw f10, 1128(t2)
    fsw f11, 1132(t2)
    fsw f12, 1632(t2)
    fsw f13, 1636(t2)
    fsw f14, 1640(t2)
    fsw f15, 1644(t2)
    flw f0, 112(a5)
    flw f1, 116(a5)
    flw f2, 120(a5)
    flw f3, 124(a5)
    flw f4, 112(a6)
    flw f5, 116(a6)
    flw f6, 120(a6)
    flw f7, 124(a6)
    flw f8, 112(a7)
    flw f9, 116(a7)
    flw f10, 120(a7)
    flw f11, 124(a7)
    flw f12, 112(t1)
    flw f13, 116(t1)
    flw f14, 120(t1)
    flw f15, 124(t1)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 112(t2)
    fsw f1, 116(t2)
    fsw f2, 120(t2)
    fsw f3, 124(t2)
    fsw f4, 624(t2)
    fsw f5, 628(t2)
    fsw f6, 632(t2)
    fsw f7, 636(t2)
    fsw f8, 1136(t2)
    fsw f9, 1140(t2)
    fsw f10, 1144(t2)
    fsw f11, 1148(t2)
    fsw f12, 1648(t2)
    fsw f13, 1652(t2)
    fsw f14, 1656(t2)
    fsw f15, 1660(t2)
    beq t2, s2, .L_big_b16_gdone
    sub a5, a5, t5
    sub a6, a6, t5
    sub a7, a7, t5
    sub t1, t1, t5
    addi t2, t2, -128
    j .L_big_b16_gather
.L_big_b16_gdone:
    mv a5, a3
    add a6, a5, t5
    add a7, a6, t5
    add t1, a7, t5
    mv t2, s2
    addi t0, s2, 1536
.L_big_b16_scatter:
    flw f0, 0(t2)
    flw f1, 4(t2)
    flw f2, 8(t2)
    flw f3, 12(t2)
    flw f4, 128(t2)
    flw f5, 132(t2)
    flw f6, 136(t2)
    flw f7, 140(t2)
    flw f8, 256(t2)
    flw f9, 260(t2)
    flw f10, 264(t2)
    flw f11, 268(t2)
    flw f12, 384(t2)
    flw f13, 388(t2)
    flw f14, 392(t2)
    flw f15, 396(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 0(a5)
    fsw f1, 4(a5)
    fsw f2, 8(a5)
    fsw f3, 12(a5)
    fsw f4, 0(a6)
    fsw f5, 4(a6)
    fsw f6, 8(a6)
    fsw f7, 12(a6)
    fsw f8, 0(a7)
    fsw f9, 4(a7)
    fsw f10, 8(a7)
    fsw f11, 12(a7)
    fsw f12, 0(t1)
    fsw f13, 4(t1)
    fsw f14, 8(t1)
    fsw f15, 12(t1)
    flw f0, 16(t2)
    flw f1, 20(t2)
    flw f2, 24(t2)
    flw f3, 28(t2)
    flw f4, 144(t2)
    flw f5, 148(t2)
    flw f6, 152(t2)
    flw f7, 156(t2)
    flw f8, 272(t2)
    flw f9, 276(t2)
    flw f10, 280(t2)
    flw f11, 284(t2)
    flw f12, 400(t2)
    flw f13, 404(t2)
    flw f14, 408(t2)
    flw f15, 412(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 16(a5)
    fsw f1, 20(a5)
    fsw f2, 24(a5)
    fsw f3, 28(a5)
    fsw f4, 16(a6)
    fsw f5, 20(a6)
    fsw f6, 24(a6)
    fsw f7, 28(a6)
    fsw f8, 16(a7)
    fsw f9, 20(a7)
    fsw f10, 24(a7)
    fsw f11, 28(a7)
    fsw f12, 16(t1)
    fsw f13, 20(t1)
    fsw f14, 24(t1)
    fsw f15, 28(t1)
    flw f0, 32(t2)
    flw f1, 36(t2)
    flw f2, 40(t2)
    flw f3, 44(t2)
    flw f4, 160(t2)
    flw f5, 164(t2)
    flw f6, 168(t2)
    flw f7, 172(t2)
    flw f8, 288(t2)
    flw f9, 292(t2)
    flw f10, 296(t2)
    flw f11, 300(t2)
    flw f12, 416(t2)
    flw f13, 420(t2)
    flw f14, 424(t2)
    flw f15, 428(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 32(a5)
    fsw f1, 36(a5)
    fsw f2, 40(a5)
    fsw f3, 44(a5)
    fsw f4, 32(a6)
    fsw f5, 36(a6)
    fsw f6, 40(a6)
    fsw f7, 44(a6)
    fsw f8, 32(a7)
    fsw f9, 36(a7)
    fsw f10, 40(a7)
    fsw f11, 44(a7)
    fsw f12, 32(t1)
    fsw f13, 36(t1)
    fsw f14, 40(t1)
    fsw f15, 44(t1)
    flw f0, 48(t2)
    flw f1, 52(t2)
    flw f2, 56(t2)
    flw f3, 60(t2)
    flw f4, 176(t2)
    flw f5, 180(t2)
    flw f6, 184(t2)
    flw f7, 188(t2)
    flw f8, 304(t2)
    flw f9, 308(t2)
    flw f10, 312(t2)
    flw f11, 316(t2)
    flw f12, 432(t2)
    flw f13, 436(t2)
    flw f14, 440(t2)
    flw f15, 444(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 48(a5)
    fsw f1, 52(a5)
    fsw f2, 56(a5)
    fsw f3, 60(a5)
    fsw f4, 48(a6)
    fsw f5, 52(a6)
    fsw f6, 56(a6)
    fsw f7, 60(a6)
    fsw f8, 48(a7)
    fsw f9, 52(a7)
    fsw f10, 56(a7)
    fsw f11, 60(a7)
    fsw f12, 48(t1)
    fsw f13, 52(t1)
    fsw f14, 56(t1)
    fsw f15, 60(t1)
    flw f0, 64(t2)
    flw f1, 68(t2)
    flw f2, 72(t2)
    flw f3, 76(t2)
    flw f4, 192(t2)
    flw f5, 196(t2)
    flw f6, 200(t2)
    flw f7, 204(t2)
    flw f8, 320(t2)
    flw f9, 324(t2)
    flw f10, 328(t2)
    flw f11, 332(t2)
    flw f12, 448(t2)
    flw f13, 452(t2)
    flw f14, 456(t2)
    flw f15, 460(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 64(a5)
    fsw f1, 68(a5)
    fsw f2, 72(a5)
    fsw f3, 76(a5)
    fsw f4, 64(a6)
    fsw f5, 68(a6)
    fsw f6, 72(a6)
    fsw f7, 76(a6)
    fsw f8, 64(a7)
    fsw f9, 68(a7)
    fsw f10, 72(a7)
    fsw f11, 76(a7)
    fsw f12, 64(t1)
    fsw f13, 68(t1)
    fsw f14, 72(t1)
    fsw f15, 76(t1)
    flw f0, 80(t2)
    flw f1, 84(t2)
    flw f2, 88(t2)
    flw f3, 92(t2)
    flw f4, 208(t2)
    flw f5, 212(t2)
    flw f6, 216(t2)
    flw f7, 220(t2)
    flw f8, 336(t2)
    flw f9, 340(t2)
    flw f10, 344(t2)
    flw f11, 348(t2)
    flw f12, 464(t2)
    flw f13, 468(t2)
    flw f14, 472(t2)
    flw f15, 476(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 80(a5)
    fsw f1, 84(a5)
    fsw f2, 88(a5)
    fsw f3, 92(a5)
    fsw f4, 80(a6)
    fsw f5, 84(a6)
    fsw f6, 88(a6)
    fsw f7, 92(a6)
    fsw f8, 80(a7)
    fsw f9, 84(a7)
    fsw f10, 88(a7)
    fsw f11, 92(a7)
    fsw f12, 80(t1)
    fsw f13, 84(t1)
    fsw f14, 88(t1)
    fsw f15, 92(t1)
    flw f0, 96(t2)
    flw f1, 100(t2)
    flw f2, 104(t2)
    flw f3, 108(t2)
    flw f4, 224(t2)
    flw f5, 228(t2)
    flw f6, 232(t2)
    flw f7, 236(t2)
    flw f8, 352(t2)
    flw f9, 356(t2)
    flw f10, 360(t2)
    flw f11, 364(t2)
    flw f12, 480(t2)
    flw f13, 484(t2)
    flw f14, 488(t2)
    flw f15, 492(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 96(a5)
    fsw f1, 100(a5)
    fsw f2, 104(a5)
    fsw f3, 108(a5)
    fsw f4, 96(a6)
    fsw f5, 100(a6)
    fsw f6, 104(a6)
    fsw f7, 108(a6)
    fsw f8, 96(a7)
    fsw f9, 100(a7)
    fsw f10, 104(a7)
    fsw f11, 108(a7)
    fsw f12, 96(t1)
    fsw f13, 100(t1)
    fsw f14, 104(t1)
    fsw f15, 108(t1)
    flw f0, 112(t2)
    flw f1, 116(t2)
    flw f2, 120(t2)
    flw f3, 124(t2)
    flw f4, 240(t2)
    flw f5, 244(t2)
    flw f6, 248(t2)
    flw f7, 252(t2)
    flw f8, 368(t2)
    flw f9, 372(t2)
    flw f10, 376(t2)
    flw f11, 380(t2)
    flw f12, 496(t2)
    flw f13, 500(t2)
    flw f14, 504(t2)
    flw f15, 508(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 112(a5)
    fsw f1, 116(a5)
    fsw f2, 120(a5)
    fsw f3, 124(a5)
    fsw f4, 112(a6)
    fsw f5, 116(a6)
    fsw f6, 120(a6)
    fsw f7, 124(a6)
    fsw f8, 112(a7)
    fsw f9, 116(a7)
    fsw f10, 120(a7)
    fsw f11, 124(a7)
    fsw f12, 112(t1)
    fsw f13, 116(t1)
    fsw f14, 120(t1)
    fsw f15, 124(t1)
    beq t2, t0, .L_big_b16_sdone
    add a5, a5, t4
    add a6, a6, t4
    add a7, a7, t4
    add t1, t1, t4
    addi t2, t2, 512
    j .L_big_b16_scatter
.L_big_b16_sdone:
    addi a3, a3, 128
    beq a3, t3, .L_big_b16_done
    j .L_big_b16_chunk
.L_big_b16_done:
    li t5, 4096
    add sp, sp, t5
    j .L_big_epilogue
.L_big_b32:
    li t5, -4096
    add sp, sp, t5
    li t5, 32768
    li t6, 98304
    mv a3, s1
    add t3, s1, t4
.L_big_b32_chunk:
    sub t1, a3, sp
    not t1, t1
    slli t1, t1, 20
    srli t1, t1, 31
    slli t1, t1, 11
    add s2, sp, t1
    add a0, a3, t6
    add a1, a0, t4
    add a2, a1, t4
    add a4, a2, t4
    add a5, a4, t4
    add a6, a5, t4
    add a7, a6, t4
    add t1, a7, t4
    addi t2, s2, 1536
.L_big_b32_gather:
    flw f4, 0(a5)
    flw f12, 4(a5)
    flw f5, 0(a6)
    flw f13, 4(a6)
    flw f6, 0(a7)
    flw f14, 4(a7)
    flw f7, 0(t1)
    flw f15, 4(t1)
    flw f0, 0(a0)
    flw f8, 4(a0)
    flw f1, 0(a1)
    flw f9, 4(a1)
    flw f2, 0(a2)
    flw f10, 4(a2)
    flw f3, 0(a4)
    flw f11, 4(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 0(t2)
    fsw f8, 4(t2)
    fsw f1, 64(t2)
    fsw f9, 68(t2)
    fsw f2, 128(t2)
    fsw f10, 132(t2)
    fsw f3, 192(t2)
    fsw f11, 196(t2)
    fsw f4, 256(t2)
    fsw f12, 260(t2)
    fsw f5, 320(t2)
    fsw f13, 324(t2)
    fsw f6, 384(t2)
    fsw f14, 388(t2)
    fsw f7, 448(t2)
    fsw f15, 452(t2)
    flw f4, 8(a5)
    flw f12, 12(a5)
    flw f5, 8(a6)
    flw f13, 12(a6)
    flw f6, 8(a7)
    flw f14, 12(a7)
    flw f7, 8(t1)
    flw f15, 12(t1)
    flw f0, 8(a0)
    flw f8, 12(a0)
    flw f1, 8(a1)
    flw f9, 12(a1)
    flw f2, 8(a2)
    flw f10, 12(a2)
    flw f3, 8(a4)
    flw f11, 12(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 8(t2)
    fsw f8, 12(t2)
    fsw f1, 72(t2)
    fsw f9, 76(t2)
    fsw f2, 136(t2)
    fsw f10, 140(t2)
    fsw f3, 200(t2)
    fsw f11, 204(t2)
    fsw f4, 264(t2)
    fsw f12, 268(t2)
    fsw f5, 328(t2)
    fsw f13, 332(t2)
    fsw f6, 392(t2)
    fsw f14, 396(t2)
    fsw f7, 456(t2)
    fsw f15, 460(t2)
    flw f4, 16(a5)
    flw f12, 20(a5)
    flw f5, 16(a6)
    flw f13, 20(a6)
    flw f6, 16(a7)
    flw f14, 20(a7)
    flw f7, 16(t1)
    flw f15, 20(t1)
    flw f0, 16(a0)
    flw f8, 20(a0)
    flw f1, 16(a1)
    flw f9, 20(a1)
    flw f2, 16(a2)
    flw f10, 20(a2)
    flw f3, 16(a4)
    flw f11, 20(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 16(t2)
    fsw f8, 20(t2)
    fsw f1, 80(t2)
    fsw f9, 84(t2)
    fsw f2, 144(t2)
    fsw f10, 148(t2)
    fsw f3, 208(t2)
    fsw f11, 212(t2)
    fsw f4, 272(t2)
    fsw f12, 276(t2)
    fsw f5, 336(t2)
    fsw f13, 340(t2)
    fsw f6, 400(t2)
    fsw f14, 404(t2)
    fsw f7, 464(t2)
    fsw f15, 468(t2)
    flw f4, 24(a5)
    flw f12, 28(a5)
    flw f5, 24(a6)
    flw f13, 28(a6)
    flw f6, 24(a7)
    flw f14, 28(a7)
    flw f7, 24(t1)
    flw f15, 28(t1)
    flw f0, 24(a0)
    flw f8, 28(a0)
    flw f1, 24(a1)
    flw f9, 28(a1)
    flw f2, 24(a2)
    flw f10, 28(a2)
    flw f3, 24(a4)
    flw f11, 28(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 24(t2)
    fsw f8, 28(t2)
    fsw f1, 88(t2)
    fsw f9, 92(t2)
    fsw f2, 152(t2)
    fsw f10, 156(t2)
    fsw f3, 216(t2)
    fsw f11, 220(t2)
    fsw f4, 280(t2)
    fsw f12, 284(t2)
    fsw f5, 344(t2)
    fsw f13, 348(t2)
    fsw f6, 408(t2)
    fsw f14, 412(t2)
    fsw f7, 472(t2)
    fsw f15, 476(t2)
    flw f4, 32(a5)
    flw f12, 36(a5)
    flw f5, 32(a6)
    flw f13, 36(a6)
    flw f6, 32(a7)
    flw f14, 36(a7)
    flw f7, 32(t1)
    flw f15, 36(t1)
    flw f0, 32(a0)
    flw f8, 36(a0)
    flw f1, 32(a1)
    flw f9, 36(a1)
    flw f2, 32(a2)
    flw f10, 36(a2)
    flw f3, 32(a4)
    flw f11, 36(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 32(t2)
    fsw f8, 36(t2)
    fsw f1, 96(t2)
    fsw f9, 100(t2)
    fsw f2, 160(t2)
    fsw f10, 164(t2)
    fsw f3, 224(t2)
    fsw f11, 228(t2)
    fsw f4, 288(t2)
    fsw f12, 292(t2)
    fsw f5, 352(t2)
    fsw f13, 356(t2)
    fsw f6, 416(t2)
    fsw f14, 420(t2)
    fsw f7, 480(t2)
    fsw f15, 484(t2)
    flw f4, 40(a5)
    flw f12, 44(a5)
    flw f5, 40(a6)
    flw f13, 44(a6)
    flw f6, 40(a7)
    flw f14, 44(a7)
    flw f7, 40(t1)
    flw f15, 44(t1)
    flw f0, 40(a0)
    flw f8, 44(a0)
    flw f1, 40(a1)
    flw f9, 44(a1)
    flw f2, 40(a2)
    flw f10, 44(a2)
    flw f3, 40(a4)
    flw f11, 44(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 40(t2)
    fsw f8, 44(t2)
    fsw f1, 104(t2)
    fsw f9, 108(t2)
    fsw f2, 168(t2)
    fsw f10, 172(t2)
    fsw f3, 232(t2)
    fsw f11, 236(t2)
    fsw f4, 296(t2)
    fsw f12, 300(t2)
    fsw f5, 360(t2)
    fsw f13, 364(t2)
    fsw f6, 424(t2)
    fsw f14, 428(t2)
    fsw f7, 488(t2)
    fsw f15, 492(t2)
    flw f4, 48(a5)
    flw f12, 52(a5)
    flw f5, 48(a6)
    flw f13, 52(a6)
    flw f6, 48(a7)
    flw f14, 52(a7)
    flw f7, 48(t1)
    flw f15, 52(t1)
    flw f0, 48(a0)
    flw f8, 52(a0)
    flw f1, 48(a1)
    flw f9, 52(a1)
    flw f2, 48(a2)
    flw f10, 52(a2)
    flw f3, 48(a4)
    flw f11, 52(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 48(t2)
    fsw f8, 52(t2)
    fsw f1, 112(t2)
    fsw f9, 116(t2)
    fsw f2, 176(t2)
    fsw f10, 180(t2)
    fsw f3, 240(t2)
    fsw f11, 244(t2)
    fsw f4, 304(t2)
    fsw f12, 308(t2)
    fsw f5, 368(t2)
    fsw f13, 372(t2)
    fsw f6, 432(t2)
    fsw f14, 436(t2)
    fsw f7, 496(t2)
    fsw f15, 500(t2)
    flw f4, 56(a5)
    flw f12, 60(a5)
    flw f5, 56(a6)
    flw f13, 60(a6)
    flw f6, 56(a7)
    flw f14, 60(a7)
    flw f7, 56(t1)
    flw f15, 60(t1)
    flw f0, 56(a0)
    flw f8, 60(a0)
    flw f1, 56(a1)
    flw f9, 60(a1)
    flw f2, 56(a2)
    flw f10, 60(a2)
    flw f3, 56(a4)
    flw f11, 60(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 56(t2)
    fsw f8, 60(t2)
    fsw f1, 120(t2)
    fsw f9, 124(t2)
    fsw f2, 184(t2)
    fsw f10, 188(t2)
    fsw f3, 248(t2)
    fsw f11, 252(t2)
    fsw f4, 312(t2)
    fsw f12, 316(t2)
    fsw f5, 376(t2)
    fsw f13, 380(t2)
    fsw f6, 440(t2)
    fsw f14, 444(t2)
    fsw f7, 504(t2)
    fsw f15, 508(t2)
    beq t2, s2, .L_big_b32_gdone
    sub a0, a0, t5
    sub a1, a1, t5
    sub a2, a2, t5
    sub a4, a4, t5
    sub a5, a5, t5
    sub a6, a6, t5
    sub a7, a7, t5
    sub t1, t1, t5
    addi t2, t2, -512
    j .L_big_b32_gather
.L_big_b32_gdone:
    mv a5, a3
    add a6, a5, t5
    add a7, a6, t5
    add t1, a7, t5
    mv t2, s2
    addi t0, s2, 384
.L_big_b32_scatter:
    flw f0, 0(t2)
    flw f1, 4(t2)
    flw f2, 8(t2)
    flw f3, 12(t2)
    flw f4, 512(t2)
    flw f5, 516(t2)
    flw f6, 520(t2)
    flw f7, 524(t2)
    flw f8, 1024(t2)
    flw f9, 1028(t2)
    flw f10, 1032(t2)
    flw f11, 1036(t2)
    flw f12, 1536(t2)
    flw f13, 1540(t2)
    flw f14, 1544(t2)
    flw f15, 1548(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 0(a5)
    fsw f1, 4(a5)
    fsw f2, 8(a5)
    fsw f3, 12(a5)
    fsw f4, 0(a6)
    fsw f5, 4(a6)
    fsw f6, 8(a6)
    fsw f7, 12(a6)
    fsw f8, 0(a7)
    fsw f9, 4(a7)
    fsw f10, 8(a7)
    fsw f11, 12(a7)
    fsw f12, 0(t1)
    fsw f13, 4(t1)
    fsw f14, 8(t1)
    fsw f15, 12(t1)
    flw f0, 16(t2)
    flw f1, 20(t2)
    flw f2, 24(t2)
    flw f3, 28(t2)
    flw f4, 528(t2)
    flw f5, 532(t2)
    flw f6, 536(t2)
    flw f7, 540(t2)
    flw f8, 1040(t2)
    flw f9, 1044(t2)
    flw f10, 1048(t2)
    flw f11, 1052(t2)
    flw f12, 1552(t2)
    flw f13, 1556(t2)
    flw f14, 1560(t2)
    flw f15, 1564(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 16(a5)
    fsw f1, 20(a5)
    fsw f2, 24(a5)
    fsw f3, 28(a5)
    fsw f4, 16(a6)
    fsw f5, 20(a6)
    fsw f6, 24(a6)
    fsw f7, 28(a6)
    fsw f8, 16(a7)
    fsw f9, 20(a7)
    fsw f10, 24(a7)
    fsw f11, 28(a7)
    fsw f12, 16(t1)
    fsw f13, 20(t1)
    fsw f14, 24(t1)
    fsw f15, 28(t1)
    flw f0, 32(t2)
    flw f1, 36(t2)
    flw f2, 40(t2)
    flw f3, 44(t2)
    flw f4, 544(t2)
    flw f5, 548(t2)
    flw f6, 552(t2)
    flw f7, 556(t2)
    flw f8, 1056(t2)
    flw f9, 1060(t2)
    flw f10, 1064(t2)
    flw f11, 1068(t2)
    flw f12, 1568(t2)
    flw f13, 1572(t2)
    flw f14, 1576(t2)
    flw f15, 1580(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 32(a5)
    fsw f1, 36(a5)
    fsw f2, 40(a5)
    fsw f3, 44(a5)
    fsw f4, 32(a6)
    fsw f5, 36(a6)
    fsw f6, 40(a6)
    fsw f7, 44(a6)
    fsw f8, 32(a7)
    fsw f9, 36(a7)
    fsw f10, 40(a7)
    fsw f11, 44(a7)
    fsw f12, 32(t1)
    fsw f13, 36(t1)
    fsw f14, 40(t1)
    fsw f15, 44(t1)
    flw f0, 48(t2)
    flw f1, 52(t2)
    flw f2, 56(t2)
    flw f3, 60(t2)
    flw f4, 560(t2)
    flw f5, 564(t2)
    flw f6, 568(t2)
    flw f7, 572(t2)
    flw f8, 1072(t2)
    flw f9, 1076(t2)
    flw f10, 1080(t2)
    flw f11, 1084(t2)
    flw f12, 1584(t2)
    flw f13, 1588(t2)
    flw f14, 1592(t2)
    flw f15, 1596(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 48(a5)
    fsw f1, 52(a5)
    fsw f2, 56(a5)
    fsw f3, 60(a5)
    fsw f4, 48(a6)
    fsw f5, 52(a6)
    fsw f6, 56(a6)
    fsw f7, 60(a6)
    fsw f8, 48(a7)
    fsw f9, 52(a7)
    fsw f10, 56(a7)
    fsw f11, 60(a7)
    fsw f12, 48(t1)
    fsw f13, 52(t1)
    fsw f14, 56(t1)
    fsw f15, 60(t1)
    add a5, a5, t4
    add a6, a6, t4
    add a7, a7, t4
    add t1, t1, t4
    flw f0, 64(t2)
    flw f1, 68(t2)
    flw f2, 72(t2)
    flw f3, 76(t2)
    flw f4, 576(t2)
    flw f5, 580(t2)
    flw f6, 584(t2)
    flw f7, 588(t2)
    flw f8, 1088(t2)
    flw f9, 1092(t2)
    flw f10, 1096(t2)
    flw f11, 1100(t2)
    flw f12, 1600(t2)
    flw f13, 1604(t2)
    flw f14, 1608(t2)
    flw f15, 1612(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 0(a5)
    fsw f1, 4(a5)
    fsw f2, 8(a5)
    fsw f3, 12(a5)
    fsw f4, 0(a6)
    fsw f5, 4(a6)
    fsw f6, 8(a6)
    fsw f7, 12(a6)
    fsw f8, 0(a7)
    fsw f9, 4(a7)
    fsw f10, 8(a7)
    fsw f11, 12(a7)
    fsw f12, 0(t1)
    fsw f13, 4(t1)
    fsw f14, 8(t1)
    fsw f15, 12(t1)
    flw f0, 80(t2)
    flw f1, 84(t2)
    flw f2, 88(t2)
    flw f3, 92(t2)
    flw f4, 592(t2)
    flw f5, 596(t2)
    flw f6, 600(t2)
    flw f7, 604(t2)
    flw f8, 1104(t2)
    flw f9, 1108(t2)
    flw f10, 1112(t2)
    flw f11, 1116(t2)
    flw f12, 1616(t2)
    flw f13, 1620(t2)
    flw f14, 1624(t2)
    flw f15, 1628(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 16(a5)
    fsw f1, 20(a5)
    fsw f2, 24(a5)
    fsw f3, 28(a5)
    fsw f4, 16(a6)
    fsw f5, 20(a6)
    fsw f6, 24(a6)
    fsw f7, 28(a6)
    fsw f8, 16(a7)
    fsw f9, 20(a7)
    fsw f10, 24(a7)
    fsw f11, 28(a7)
    fsw f12, 16(t1)
    fsw f13, 20(t1)
    fsw f14, 24(t1)
    fsw f15, 28(t1)
    flw f0, 96(t2)
    flw f1, 100(t2)
    flw f2, 104(t2)
    flw f3, 108(t2)
    flw f4, 608(t2)
    flw f5, 612(t2)
    flw f6, 616(t2)
    flw f7, 620(t2)
    flw f8, 1120(t2)
    flw f9, 1124(t2)
    flw f10, 1128(t2)
    flw f11, 1132(t2)
    flw f12, 1632(t2)
    flw f13, 1636(t2)
    flw f14, 1640(t2)
    flw f15, 1644(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 32(a5)
    fsw f1, 36(a5)
    fsw f2, 40(a5)
    fsw f3, 44(a5)
    fsw f4, 32(a6)
    fsw f5, 36(a6)
    fsw f6, 40(a6)
    fsw f7, 44(a6)
    fsw f8, 32(a7)
    fsw f9, 36(a7)
    fsw f10, 40(a7)
    fsw f11, 44(a7)
    fsw f12, 32(t1)
    fsw f13, 36(t1)
    fsw f14, 40(t1)
    fsw f15, 44(t1)
    flw f0, 112(t2)
    flw f1, 116(t2)
    flw f2, 120(t2)
    flw f3, 124(t2)
    flw f4, 624(t2)
    flw f5, 628(t2)
    flw f6, 632(t2)
    flw f7, 636(t2)
    flw f8, 1136(t2)
    flw f9, 1140(t2)
    flw f10, 1144(t2)
    flw f11, 1148(t2)
    flw f12, 1648(t2)
    flw f13, 1652(t2)
    flw f14, 1656(t2)
    flw f15, 1660(t2)
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f4, f4, f12
    fnmsub.s f12, f31, f12, f4
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f1, f1, f9
    fnmsub.s f9, f31, f9, f1
    fadd.s f5, f5, f13
    fnmsub.s f13, f31, f13, f5
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f2, f2, f10
    fnmsub.s f10, f31, f10, f2
    fadd.s f6, f6, f14
    fnmsub.s f14, f31, f14, f6
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fadd.s f3, f3, f11
    fnmsub.s f11, f31, f11, f3
    fadd.s f7, f7, f15
    fnmsub.s f15, f31, f15, f7
    fsw f0, 48(a5)
    fsw f1, 52(a5)
    fsw f2, 56(a5)
    fsw f3, 60(a5)
    fsw f4, 48(a6)
    fsw f5, 52(a6)
    fsw f6, 56(a6)
    fsw f7, 60(a6)
    fsw f8, 48(a7)
    fsw f9, 52(a7)
    fsw f10, 56(a7)
    fsw f11, 60(a7)
    fsw f12, 48(t1)
    fsw f13, 52(t1)
    fsw f14, 56(t1)
    fsw f15, 60(t1)
    beq t2, t0, .L_big_b32_sdone
    addi t2, t2, 128
    add a5, a5, t4
    add a6, a6, t4
    add a7, a7, t4
    add t1, t1, t4
    j .L_big_b32_scatter
.L_big_b32_sdone:
    addi a3, a3, 64
    beq a3, t3, .L_big_b32_done
    j .L_big_b32_chunk
.L_big_b32_done:
    li t5, 4096
    add sp, sp, t5
    j .L_big_epilogue
.L_big_b64:
    li t5, -8192
    add sp, sp, t5
    li t5, 32768
    li t6, 229376
    mv a3, s1
    add t3, s1, t4
.L_big_b64_chunk:
    sub t1, a3, sp
    not t1, t1
    slli t1, t1, 20
    srli t1, t1, 31
    slli t1, t1, 11
    add s2, sp, t1
    add s0, s2, t4
    add a0, a3, t6
    add a1, a0, t4
    add a2, a1, t4
    add a4, a2, t4
    add a5, a4, t4
    add a6, a5, t4
    add a7, a6, t4
    add t1, a7, t4
    addi t2, s2, 1792
    addi t0, s0, 1792
.L_big_b64_gather:
    flw f4, 0(a5)
    flw f12, 4(a5)
    flw f5, 0(a6)
    flw f13, 4(a6)
    flw f6, 0(a7)
    flw f14, 4(a7)
    flw f7, 0(t1)
    flw f15, 4(t1)
    flw f0, 0(a0)
    flw f8, 4(a0)
    flw f1, 0(a1)
    flw f9, 4(a1)
    flw f2, 0(a2)
    flw f10, 4(a2)
    flw f3, 0(a4)
    flw f11, 4(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 0(t2)
    fsw f8, 4(t2)
    fsw f1, 64(t2)
    fsw f9, 68(t2)
    fsw f2, 128(t2)
    fsw f10, 132(t2)
    fsw f3, 192(t2)
    fsw f11, 196(t2)
    fsw f4, 0(t0)
    fsw f12, 4(t0)
    fsw f5, 64(t0)
    fsw f13, 68(t0)
    fsw f6, 128(t0)
    fsw f14, 132(t0)
    fsw f7, 192(t0)
    fsw f15, 196(t0)
    flw f4, 8(a5)
    flw f12, 12(a5)
    flw f5, 8(a6)
    flw f13, 12(a6)
    flw f6, 8(a7)
    flw f14, 12(a7)
    flw f7, 8(t1)
    flw f15, 12(t1)
    flw f0, 8(a0)
    flw f8, 12(a0)
    flw f1, 8(a1)
    flw f9, 12(a1)
    flw f2, 8(a2)
    flw f10, 12(a2)
    flw f3, 8(a4)
    flw f11, 12(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 8(t2)
    fsw f8, 12(t2)
    fsw f1, 72(t2)
    fsw f9, 76(t2)
    fsw f2, 136(t2)
    fsw f10, 140(t2)
    fsw f3, 200(t2)
    fsw f11, 204(t2)
    fsw f4, 8(t0)
    fsw f12, 12(t0)
    fsw f5, 72(t0)
    fsw f13, 76(t0)
    fsw f6, 136(t0)
    fsw f14, 140(t0)
    fsw f7, 200(t0)
    fsw f15, 204(t0)
    flw f4, 16(a5)
    flw f12, 20(a5)
    flw f5, 16(a6)
    flw f13, 20(a6)
    flw f6, 16(a7)
    flw f14, 20(a7)
    flw f7, 16(t1)
    flw f15, 20(t1)
    flw f0, 16(a0)
    flw f8, 20(a0)
    flw f1, 16(a1)
    flw f9, 20(a1)
    flw f2, 16(a2)
    flw f10, 20(a2)
    flw f3, 16(a4)
    flw f11, 20(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 16(t2)
    fsw f8, 20(t2)
    fsw f1, 80(t2)
    fsw f9, 84(t2)
    fsw f2, 144(t2)
    fsw f10, 148(t2)
    fsw f3, 208(t2)
    fsw f11, 212(t2)
    fsw f4, 16(t0)
    fsw f12, 20(t0)
    fsw f5, 80(t0)
    fsw f13, 84(t0)
    fsw f6, 144(t0)
    fsw f14, 148(t0)
    fsw f7, 208(t0)
    fsw f15, 212(t0)
    flw f4, 24(a5)
    flw f12, 28(a5)
    flw f5, 24(a6)
    flw f13, 28(a6)
    flw f6, 24(a7)
    flw f14, 28(a7)
    flw f7, 24(t1)
    flw f15, 28(t1)
    flw f0, 24(a0)
    flw f8, 28(a0)
    flw f1, 24(a1)
    flw f9, 28(a1)
    flw f2, 24(a2)
    flw f10, 28(a2)
    flw f3, 24(a4)
    flw f11, 28(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 24(t2)
    fsw f8, 28(t2)
    fsw f1, 88(t2)
    fsw f9, 92(t2)
    fsw f2, 152(t2)
    fsw f10, 156(t2)
    fsw f3, 216(t2)
    fsw f11, 220(t2)
    fsw f4, 24(t0)
    fsw f12, 28(t0)
    fsw f5, 88(t0)
    fsw f13, 92(t0)
    fsw f6, 152(t0)
    fsw f14, 156(t0)
    fsw f7, 216(t0)
    fsw f15, 220(t0)
    flw f4, 32(a5)
    flw f12, 36(a5)
    flw f5, 32(a6)
    flw f13, 36(a6)
    flw f6, 32(a7)
    flw f14, 36(a7)
    flw f7, 32(t1)
    flw f15, 36(t1)
    flw f0, 32(a0)
    flw f8, 36(a0)
    flw f1, 32(a1)
    flw f9, 36(a1)
    flw f2, 32(a2)
    flw f10, 36(a2)
    flw f3, 32(a4)
    flw f11, 36(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 32(t2)
    fsw f8, 36(t2)
    fsw f1, 96(t2)
    fsw f9, 100(t2)
    fsw f2, 160(t2)
    fsw f10, 164(t2)
    fsw f3, 224(t2)
    fsw f11, 228(t2)
    fsw f4, 32(t0)
    fsw f12, 36(t0)
    fsw f5, 96(t0)
    fsw f13, 100(t0)
    fsw f6, 160(t0)
    fsw f14, 164(t0)
    fsw f7, 224(t0)
    fsw f15, 228(t0)
    flw f4, 40(a5)
    flw f12, 44(a5)
    flw f5, 40(a6)
    flw f13, 44(a6)
    flw f6, 40(a7)
    flw f14, 44(a7)
    flw f7, 40(t1)
    flw f15, 44(t1)
    flw f0, 40(a0)
    flw f8, 44(a0)
    flw f1, 40(a1)
    flw f9, 44(a1)
    flw f2, 40(a2)
    flw f10, 44(a2)
    flw f3, 40(a4)
    flw f11, 44(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 40(t2)
    fsw f8, 44(t2)
    fsw f1, 104(t2)
    fsw f9, 108(t2)
    fsw f2, 168(t2)
    fsw f10, 172(t2)
    fsw f3, 232(t2)
    fsw f11, 236(t2)
    fsw f4, 40(t0)
    fsw f12, 44(t0)
    fsw f5, 104(t0)
    fsw f13, 108(t0)
    fsw f6, 168(t0)
    fsw f14, 172(t0)
    fsw f7, 232(t0)
    fsw f15, 236(t0)
    flw f4, 48(a5)
    flw f12, 52(a5)
    flw f5, 48(a6)
    flw f13, 52(a6)
    flw f6, 48(a7)
    flw f14, 52(a7)
    flw f7, 48(t1)
    flw f15, 52(t1)
    flw f0, 48(a0)
    flw f8, 52(a0)
    flw f1, 48(a1)
    flw f9, 52(a1)
    flw f2, 48(a2)
    flw f10, 52(a2)
    flw f3, 48(a4)
    flw f11, 52(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 48(t2)
    fsw f8, 52(t2)
    fsw f1, 112(t2)
    fsw f9, 116(t2)
    fsw f2, 176(t2)
    fsw f10, 180(t2)
    fsw f3, 240(t2)
    fsw f11, 244(t2)
    fsw f4, 48(t0)
    fsw f12, 52(t0)
    fsw f5, 112(t0)
    fsw f13, 116(t0)
    fsw f6, 176(t0)
    fsw f14, 180(t0)
    fsw f7, 240(t0)
    fsw f15, 244(t0)
    flw f4, 56(a5)
    flw f12, 60(a5)
    flw f5, 56(a6)
    flw f13, 60(a6)
    flw f6, 56(a7)
    flw f14, 60(a7)
    flw f7, 56(t1)
    flw f15, 60(t1)
    flw f0, 56(a0)
    flw f8, 60(a0)
    flw f1, 56(a1)
    flw f9, 60(a1)
    flw f2, 56(a2)
    flw f10, 60(a2)
    flw f3, 56(a4)
    flw f11, 60(a4)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fadd.s f8, f8, f12
    fnmsub.s f12, f31, f12, f8
    fadd.s f9, f9, f13
    fnmsub.s f13, f31, f13, f9
    fadd.s f10, f10, f14
    fnmsub.s f14, f31, f14, f10
    fadd.s f11, f11, f15
    fnmsub.s f15, f31, f15, f11
    fsw f0, 56(t2)
    fsw f8, 60(t2)
    fsw f1, 120(t2)
    fsw f9, 124(t2)
    fsw f2, 184(t2)
    fsw f10, 188(t2)
    fsw f3, 248(t2)
    fsw f11, 252(t2)
    fsw f4, 56(t0)
    fsw f12, 60(t0)
    fsw f5, 120(t0)
    fsw f13, 124(t0)
    fsw f6, 184(t0)
    fsw f14, 188(t0)
    fsw f7, 248(t0)
    fsw f15, 252(t0)
    beq t2, s2, .L_big_b64_gdone
    sub a0, a0, t5
    sub a1, a1, t5
    sub a2, a2, t5
    sub a4, a4, t5
    sub a5, a5, t5
    sub a6, a6, t5
    sub a7, a7, t5
    sub t1, t1, t5
    addi t2, t2, -256
    addi t0, t0, -256
    j .L_big_b64_gather
.L_big_b64_gdone:
    li t0, 65536
    mv a0, a3
    add a1, a0, t5
    add a2, a0, t0
    add a4, a1, t0
    add a5, a2, t0
    add a6, a4, t0
    add a7, a5, t0
    add t1, a6, t0
    mv t2, s2
    addi t0, s2, 256
.L_big_b64_scatter:
    flw f0, 0(t2)
    flw f1, 256(t2)
    flw f2, 512(t2)
    flw f3, 768(t2)
    flw f4, 1024(t2)
    flw f5, 1280(t2)
    flw f6, 1536(t2)
    flw f7, 1792(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 0(a0)
    fsw f2, 0(a2)
    fsw f4, 0(a5)
    fsw f6, 0(a7)
    fsw f1, 256(t2)
    fsw f3, 768(t2)
    fsw f5, 1280(t2)
    fsw f7, 1792(t2)
    flw f0, 4(t2)
    flw f1, 260(t2)
    flw f2, 516(t2)
    flw f3, 772(t2)
    flw f4, 1028(t2)
    flw f5, 1284(t2)
    flw f6, 1540(t2)
    flw f7, 1796(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 4(a0)
    fsw f2, 4(a2)
    fsw f4, 4(a5)
    fsw f6, 4(a7)
    fsw f1, 260(t2)
    fsw f3, 772(t2)
    fsw f5, 1284(t2)
    fsw f7, 1796(t2)
    flw f0, 8(t2)
    flw f1, 264(t2)
    flw f2, 520(t2)
    flw f3, 776(t2)
    flw f4, 1032(t2)
    flw f5, 1288(t2)
    flw f6, 1544(t2)
    flw f7, 1800(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 8(a0)
    fsw f2, 8(a2)
    fsw f4, 8(a5)
    fsw f6, 8(a7)
    fsw f1, 264(t2)
    fsw f3, 776(t2)
    fsw f5, 1288(t2)
    fsw f7, 1800(t2)
    flw f0, 12(t2)
    flw f1, 268(t2)
    flw f2, 524(t2)
    flw f3, 780(t2)
    flw f4, 1036(t2)
    flw f5, 1292(t2)
    flw f6, 1548(t2)
    flw f7, 1804(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 12(a0)
    fsw f2, 12(a2)
    fsw f4, 12(a5)
    fsw f6, 12(a7)
    fsw f1, 268(t2)
    fsw f3, 780(t2)
    fsw f5, 1292(t2)
    fsw f7, 1804(t2)
    flw f0, 16(t2)
    flw f1, 272(t2)
    flw f2, 528(t2)
    flw f3, 784(t2)
    flw f4, 1040(t2)
    flw f5, 1296(t2)
    flw f6, 1552(t2)
    flw f7, 1808(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 16(a0)
    fsw f2, 16(a2)
    fsw f4, 16(a5)
    fsw f6, 16(a7)
    fsw f1, 272(t2)
    fsw f3, 784(t2)
    fsw f5, 1296(t2)
    fsw f7, 1808(t2)
    flw f0, 20(t2)
    flw f1, 276(t2)
    flw f2, 532(t2)
    flw f3, 788(t2)
    flw f4, 1044(t2)
    flw f5, 1300(t2)
    flw f6, 1556(t2)
    flw f7, 1812(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 20(a0)
    fsw f2, 20(a2)
    fsw f4, 20(a5)
    fsw f6, 20(a7)
    fsw f1, 276(t2)
    fsw f3, 788(t2)
    fsw f5, 1300(t2)
    fsw f7, 1812(t2)
    flw f0, 24(t2)
    flw f1, 280(t2)
    flw f2, 536(t2)
    flw f3, 792(t2)
    flw f4, 1048(t2)
    flw f5, 1304(t2)
    flw f6, 1560(t2)
    flw f7, 1816(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 24(a0)
    fsw f2, 24(a2)
    fsw f4, 24(a5)
    fsw f6, 24(a7)
    fsw f1, 280(t2)
    fsw f3, 792(t2)
    fsw f5, 1304(t2)
    fsw f7, 1816(t2)
    flw f0, 28(t2)
    flw f1, 284(t2)
    flw f2, 540(t2)
    flw f3, 796(t2)
    flw f4, 1052(t2)
    flw f5, 1308(t2)
    flw f6, 1564(t2)
    flw f7, 1820(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 28(a0)
    fsw f2, 28(a2)
    fsw f4, 28(a5)
    fsw f6, 28(a7)
    fsw f1, 284(t2)
    fsw f3, 796(t2)
    fsw f5, 1308(t2)
    fsw f7, 1820(t2)
    flw f0, 32(t2)
    flw f1, 288(t2)
    flw f2, 544(t2)
    flw f3, 800(t2)
    flw f4, 1056(t2)
    flw f5, 1312(t2)
    flw f6, 1568(t2)
    flw f7, 1824(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 32(a0)
    fsw f2, 32(a2)
    fsw f4, 32(a5)
    fsw f6, 32(a7)
    fsw f1, 288(t2)
    fsw f3, 800(t2)
    fsw f5, 1312(t2)
    fsw f7, 1824(t2)
    flw f0, 36(t2)
    flw f1, 292(t2)
    flw f2, 548(t2)
    flw f28, 804(t2)
    flw f4, 1060(t2)
    flw f29, 1316(t2)
    flw f6, 1572(t2)
    flw f30, 1828(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f28
    fnmsub.s f28, f31, f28, f2
    fadd.s f4, f4, f29
    fnmsub.s f29, f31, f29, f4
    fadd.s f6, f6, f30
    fnmsub.s f30, f31, f30, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f28
    fnmsub.s f28, f31, f28, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f29, f29, f30
    fnmsub.s f30, f31, f30, f29
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f29
    fnmsub.s f29, f31, f29, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f28, f28, f30
    fnmsub.s f30, f31, f30, f28
    fsw f0, 36(a0)
    fsw f2, 36(a2)
    fsw f4, 36(a5)
    fsw f6, 36(a7)
    fsw f1, 292(t2)
    flw f0, 40(t2)
    flw f1, 296(t2)
    flw f2, 552(t2)
    flw f3, 808(t2)
    flw f4, 1064(t2)
    flw f5, 1320(t2)
    flw f6, 1576(t2)
    flw f7, 1832(t2)
    fadd.s f0, f0, f1
    fnmsub.s f1, f31, f1, f0
    fadd.s f2, f2, f3
    fnmsub.s f3, f31, f3, f2
    fadd.s f4, f4, f5
    fnmsub.s f5, f31, f5, f4
    fadd.s f6, f6, f7
    fnmsub.s f7, f31, f7, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f1, f1, f3
    fnmsub.s f3, f31, f3, f1
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f5, f5, f7
    fnmsub.s f7, f31, f7, f5
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f1, f1, f5
    fnmsub.s f5, f31, f5, f1
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f3, f3, f7
    fnmsub.s f7, f31, f7, f3
    fsw f0, 40(a0)
    fsw f2, 40(a2)
    fsw f4, 40(a5)
    fsw f6, 40(a7)
    flw f0, 44(t2)
    flw f8, 300(t2)
    flw f2, 556(t2)
    flw f9, 812(t2)
    flw f4, 1068(t2)
    flw f10, 1324(t2)
    flw f6, 1580(t2)
    flw f11, 1836(t2)
    fadd.s f0, f0, f8
    fnmsub.s f8, f31, f8, f0
    fadd.s f2, f2, f9
    fnmsub.s f9, f31, f9, f2
    fadd.s f4, f4, f10
    fnmsub.s f10, f31, f10, f4
    fadd.s f6, f6, f11
    fnmsub.s f11, f31, f11, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f8, f8, f9
    fnmsub.s f9, f31, f9, f8
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f10, f10, f11
    fnmsub.s f11, f31, f11, f10
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f8, f8, f10
    fnmsub.s f10, f31, f10, f8
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f9, f9, f11
    fnmsub.s f11, f31, f11, f9
    fsw f0, 44(a0)
    fsw f2, 44(a2)
    fsw f4, 44(a5)
    fsw f6, 44(a7)
    flw f0, 48(t2)
    flw f12, 304(t2)
    flw f2, 560(t2)
    flw f13, 816(t2)
    flw f4, 1072(t2)
    flw f14, 1328(t2)
    flw f6, 1584(t2)
    flw f15, 1840(t2)
    fadd.s f0, f0, f12
    fnmsub.s f12, f31, f12, f0
    fadd.s f2, f2, f13
    fnmsub.s f13, f31, f13, f2
    fadd.s f4, f4, f14
    fnmsub.s f14, f31, f14, f4
    fadd.s f6, f6, f15
    fnmsub.s f15, f31, f15, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f12, f12, f13
    fnmsub.s f13, f31, f13, f12
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f14, f14, f15
    fnmsub.s f15, f31, f15, f14
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f12, f12, f14
    fnmsub.s f14, f31, f14, f12
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f13, f13, f15
    fnmsub.s f15, f31, f15, f13
    fsw f0, 48(a0)
    fsw f2, 48(a2)
    fsw f4, 48(a5)
    fsw f6, 48(a7)
    flw f0, 52(t2)
    flw f16, 308(t2)
    flw f2, 564(t2)
    flw f17, 820(t2)
    flw f4, 1076(t2)
    flw f18, 1332(t2)
    flw f6, 1588(t2)
    flw f19, 1844(t2)
    fadd.s f0, f0, f16
    fnmsub.s f16, f31, f16, f0
    fadd.s f2, f2, f17
    fnmsub.s f17, f31, f17, f2
    fadd.s f4, f4, f18
    fnmsub.s f18, f31, f18, f4
    fadd.s f6, f6, f19
    fnmsub.s f19, f31, f19, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f16, f16, f17
    fnmsub.s f17, f31, f17, f16
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f18, f18, f19
    fnmsub.s f19, f31, f19, f18
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f16, f16, f18
    fnmsub.s f18, f31, f18, f16
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f17, f17, f19
    fnmsub.s f19, f31, f19, f17
    fsw f0, 52(a0)
    fsw f2, 52(a2)
    fsw f4, 52(a5)
    fsw f6, 52(a7)
    flw f0, 56(t2)
    flw f20, 312(t2)
    flw f2, 568(t2)
    flw f21, 824(t2)
    flw f4, 1080(t2)
    flw f22, 1336(t2)
    flw f6, 1592(t2)
    flw f23, 1848(t2)
    fadd.s f0, f0, f20
    fnmsub.s f20, f31, f20, f0
    fadd.s f2, f2, f21
    fnmsub.s f21, f31, f21, f2
    fadd.s f4, f4, f22
    fnmsub.s f22, f31, f22, f4
    fadd.s f6, f6, f23
    fnmsub.s f23, f31, f23, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f20, f20, f21
    fnmsub.s f21, f31, f21, f20
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f22, f22, f23
    fnmsub.s f23, f31, f23, f22
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f20, f20, f22
    fnmsub.s f22, f31, f22, f20
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f21, f21, f23
    fnmsub.s f23, f31, f23, f21
    fsw f0, 56(a0)
    fsw f2, 56(a2)
    fsw f4, 56(a5)
    fsw f6, 56(a7)
    flw f0, 60(t2)
    flw f24, 316(t2)
    flw f2, 572(t2)
    flw f25, 828(t2)
    flw f4, 1084(t2)
    flw f26, 1340(t2)
    flw f6, 1596(t2)
    flw f27, 1852(t2)
    fadd.s f0, f0, f24
    fnmsub.s f24, f31, f24, f0
    fadd.s f2, f2, f25
    fnmsub.s f25, f31, f25, f2
    fadd.s f4, f4, f26
    fnmsub.s f26, f31, f26, f4
    fadd.s f6, f6, f27
    fnmsub.s f27, f31, f27, f6
    fadd.s f0, f0, f2
    fnmsub.s f2, f31, f2, f0
    fadd.s f24, f24, f25
    fnmsub.s f25, f31, f25, f24
    fadd.s f4, f4, f6
    fnmsub.s f6, f31, f6, f4
    fadd.s f26, f26, f27
    fnmsub.s f27, f31, f27, f26
    fadd.s f0, f0, f4
    fnmsub.s f4, f31, f4, f0
    fadd.s f24, f24, f26
    fnmsub.s f26, f31, f26, f24
    fadd.s f2, f2, f6
    fnmsub.s f6, f31, f6, f2
    fadd.s f25, f25, f27
    fnmsub.s f27, f31, f27, f25
    fsw f0, 60(a0)
    fsw f2, 60(a2)
    fsw f4, 60(a5)
    fsw f6, 60(a7)
    flw f0, 256(t2)
    flw f2, 768(t2)
    flw f4, 1280(t2)
    flw f6, 1792(t2)
    fsw f0, 0(a1)
    fsw f2, 0(a4)
    fsw f4, 0(a6)
    fsw f6, 0(t1)
    flw f0, 260(t2)
    flw f2, 772(t2)
    flw f4, 1284(t2)
    flw f6, 1796(t2)
    fsw f0, 4(a1)
    fsw f2, 4(a4)
    fsw f4, 4(a6)
    fsw f6, 4(t1)
    flw f0, 264(t2)
    flw f2, 776(t2)
    flw f4, 1288(t2)
    flw f6, 1800(t2)
    fsw f0, 8(a1)
    fsw f2, 8(a4)
    fsw f4, 8(a6)
    fsw f6, 8(t1)
    flw f0, 268(t2)
    flw f2, 780(t2)
    flw f4, 1292(t2)
    flw f6, 1804(t2)
    fsw f0, 12(a1)
    fsw f2, 12(a4)
    fsw f4, 12(a6)
    fsw f6, 12(t1)
    flw f0, 272(t2)
    flw f2, 784(t2)
    flw f4, 1296(t2)
    flw f6, 1808(t2)
    fsw f0, 16(a1)
    fsw f2, 16(a4)
    fsw f4, 16(a6)
    fsw f6, 16(t1)
    flw f0, 276(t2)
    flw f2, 788(t2)
    flw f4, 1300(t2)
    flw f6, 1812(t2)
    fsw f0, 20(a1)
    fsw f2, 20(a4)
    fsw f4, 20(a6)
    fsw f6, 20(t1)
    flw f0, 280(t2)
    flw f2, 792(t2)
    flw f4, 1304(t2)
    flw f6, 1816(t2)
    fsw f0, 24(a1)
    fsw f2, 24(a4)
    fsw f4, 24(a6)
    fsw f6, 24(t1)
    flw f0, 284(t2)
    flw f2, 796(t2)
    flw f4, 1308(t2)
    flw f6, 1820(t2)
    fsw f0, 28(a1)
    fsw f2, 28(a4)
    fsw f4, 28(a6)
    fsw f6, 28(t1)
    flw f0, 288(t2)
    flw f2, 800(t2)
    flw f4, 1312(t2)
    flw f6, 1824(t2)
    fsw f0, 32(a1)
    fsw f2, 32(a4)
    fsw f4, 32(a6)
    fsw f6, 32(t1)
    flw f0, 292(t2)
    fsw f0, 36(a1)
    fsw f28, 36(a4)
    fsw f29, 36(a6)
    fsw f30, 36(t1)
    fsw f1, 40(a1)
    fsw f3, 40(a4)
    fsw f5, 40(a6)
    fsw f7, 40(t1)
    fsw f8, 44(a1)
    fsw f9, 44(a4)
    fsw f10, 44(a6)
    fsw f11, 44(t1)
    fsw f12, 48(a1)
    fsw f13, 48(a4)
    fsw f14, 48(a6)
    fsw f15, 48(t1)
    fsw f16, 52(a1)
    fsw f17, 52(a4)
    fsw f18, 52(a6)
    fsw f19, 52(t1)
    fsw f20, 56(a1)
    fsw f21, 56(a4)
    fsw f22, 56(a6)
    fsw f23, 56(t1)
    fsw f24, 60(a1)
    fsw f25, 60(a4)
    fsw f26, 60(a6)
    fsw f27, 60(t1)
    add a0, a0, t4
    add a1, a1, t4
    add a2, a2, t4
    add a4, a4, t4
    add a5, a5, t4
    add a6, a6, t4
    add a7, a7, t4
    add t1, t1, t4
    addi t2, t2, 64
    bne t2, t0, .L_big_b64_scatter
    addi t2, s0, 256
    beq t0, t2, .L_big_b64_chunk_done
    mv t0, t2
    mv t2, s0
    j .L_big_b64_scatter
.L_big_b64_chunk_done:
    addi a3, a3, 64
    beq a3, t3, .L_big_b64_done
    j .L_big_b64_chunk
.L_big_b64_done:
    li t5, 8192
    add sp, sp, t5
    j .L_big_epilogue
.L_big_bfallback:
    li t0, 4096
    mv a1, s1
    slli a3, s2, 2
    add a4, a1, a3
.L_gen_stage:
    slli t4, t0, 2
    bgt t4, a3, .L_gen_r2
    mv t1, a1
.L_gen_r4_blk:
    add t2, t1, t0
    mv a5, t1
    add a6, a5, t0
    add a7, a6, t0
    add t6, a7, t0
.L_gen_r4_j:
    flw ft0, 0(a5)
    flw ft1, 0(a6)
    flw ft2, 0(a7)
    flw ft3, 0(t6)
    fadd.s ft0, ft0, ft1
    fnmsub.s ft1, f31, ft1, ft0
    fadd.s ft2, ft2, ft3
    fnmsub.s ft3, f31, ft3, ft2
    fadd.s ft0, ft0, ft2
    fnmsub.s ft2, f31, ft2, ft0
    fadd.s ft1, ft1, ft3
    fnmsub.s ft3, f31, ft3, ft1
    fsw ft0, 0(a5)
    fsw ft1, 0(a6)
    fsw ft2, 0(a7)
    fsw ft3, 0(t6)
    addi a5, a5, 4
    addi a6, a6, 4
    addi a7, a7, 4
    addi t6, t6, 4
    bne a5, t2, .L_gen_r4_j
    add t1, t1, t4
    bne t1, a4, .L_gen_r4_blk
    mv t0, t4
    blt t0, a3, .L_gen_stage
    j .L_big_epilogue
.L_gen_r2:
    bge t0, a3, .L_big_epilogue
    mv a5, a1
    add a6, a1, t0
    add t2, a1, t0
.L_gen_r2_j:
    flw ft0, 0(a5)
    flw ft1, 0(a6)
    fadd.s ft2, ft0, ft1
    fsub.s ft3, ft0, ft1
    fsw ft2, 0(a5)
    fsw ft3, 0(a6)
    addi a5, a5, 4
    addi a6, a6, 4
    bne a5, t2, .L_gen_r2_j
.L_big_epilogue:
    flw fs0, 0(sp)
    flw fs1, 4(sp)
    flw fs2, 8(sp)
    flw fs3, 12(sp)
    flw fs4, 16(sp)
    flw fs5, 20(sp)
    flw fs6, 24(sp)
    flw fs7, 28(sp)
    flw fs8, 32(sp)
    flw fs9, 36(sp)
    flw fs10, 40(sp)
    flw fs11, 44(sp)
    lw s0, 48(sp)
    lw s1, 52(sp)
    lw s2, 56(sp)
    addi sp, sp, 64
    ret
    nop
