    .option norvc
    .text
    .globl cnn_entry
    .type cnn_entry, @function
cnn_entry:
    lw t2, 8(a0)
    addi t0, t2, -1
    bnez t0, .L_not_n1
    j .L_chk_p0a
.L_not_n1:
    li t0, 24
    bgt a2, t0, .L_main
    j .L_chk_tiny
.L_main:
    addi sp, sp, -48
    sw s0, 0(sp)
    sw s1, 4(sp)
    sw s2, 8(sp)
    sw s3, 12(sp)
    sw s4, 16(sp)
    sw s5, 20(sp)
    sw s6, 24(sp)
    sw s7, 28(sp)
    sw s8, 32(sp)
    sw s9, 36(sp)
    sw s10, 40(sp)
    sw s11, 44(sp)
    lw s8, 0(a0)
    lw s0, 4(a0)
    lw s1, 8(a0)
    lw s2, 12(a0)
    lw s3, 16(a0)
    beqz s2, .L_z_jmp
    bnez s3, .L_nonempty
.L_z_jmp:
    j .L_z_empty
.L_nonempty:
    addi s4, a0, 20
    slli t0, s2, 2
    add s5, s4, t0
    add s6, s5, t0
    add s9, s6, t0
    slli t1, s3, 2
    add s7, s9, t1
    add s10, s7, t1
.L_chk_p1:
    li t2, 6
    mul t2, s0, t2
    blt s3, t2, .L_go_gust
    slli t2, s0, 2
    blt s2, t2, .L_go_gust
    li t2, 512
    bgt s0, t2, .L_go_gust
    mul t0, s8, s1
    slli t1, t0, 2
    li t2, 24576
    bgt t1, t2, .L_go_gust
    add t2, s2, s3
    li t3, 3
    mul t2, t2, t3
    addi t2, t2, 5
    slli t2, t2, 3
    li t3, 8192
    bgt t2, t3, .L_p1_avail
    mv t2, t3
.L_p1_avail:
    addi t2, t2, -512
    addi t0, s0, 1
    slli t0, t0, 2
    slli t1, s2, 3
    add t0, t0, t1
    addi t0, t0, 15
    andi t0, t0, -16
    addi t0, t0, 80
    bgt t0, t2, .L_go_gust
    j .L_path_csc
.L_go_gust:
    slli t0, s2, 1
    li t1, 11
    mul t1, s0, t1
    blt t0, t1, .L_gust_a2
    blt s3, s0, .L_gust_a2
    add t2, s2, s3
    li t3, 3
    mul t2, t2, t3
    addi t2, t2, 5
    slli t2, t2, 3
    li t3, 8192
    bgt t2, t3, .L_aos_avail
    mv t2, t3
.L_aos_avail:
    addi t2, t2, -512
    slli t0, s0, 3
    slli t1, s3, 3
    add t0, t0, t1
    addi t0, t0, 64
    bgt t0, t2, .L_gust_a2
    li t0, 32
    bgt s1, t0, .L_gust_aos
    li t0, 512
    bgt s0, t0, .L_gust_aos
    mul t0, s8, s1
    li t1, 4096
    bgt t0, t1, .L_gust_aos
    mul t0, t0, s0
    li t1, 6
    mul t0, t0, t1
    mul t1, s2, s3
    mulhu t3, s2, s3
    bnez t3, .L_p3_ws
    bltu t1, t0, .L_gust_aos
.L_p3_ws:
    mv t1, s0
    ble s0, s3, .L_p3_mink
    mv t1, s3
.L_p3_mink:
    add t1, s3, t1
    slli t1, t1, 3
    slli t0, s0, 2
    add t0, t0, t1
    addi t0, t0, 128
    bgt t0, t2, .L_gust_aos
    j .L_path_regrow
.L_gust_a2:
    slli t0, s0, 3
    addi t0, t0, 15
    andi s11, t0, -16
    sub sp, sp, s11
    li t0, 9
    mul t0, s8, t0
    bge s2, t0, .L_fna_dense
    slli t0, s3, 1
    li t1, 3
    mul t1, s0, t1
    bge t0, t1, .L_fna_nospb
    j .L_fna_spb
.L_fna_nospb:
    lla a3, .L_gn_next
    lla a6, .L_gn_r0
    j .L_fna_go
.L_fna_dense:
    lla a3, .L_gn2_next
    lla a6, .L_gn2_r0
.L_fna_go:
    mv t0, sp
    srli t1, s0, 3
    beqz t1, .L_fna_t
.L_fna_8:
    sw a3, 4(t0)
    sw a3, 12(t0)
    sw a3, 20(t0)
    sw a3, 28(t0)
    sw a3, 36(t0)
    sw a3, 44(t0)
    sw a3, 52(t0)
    sw a3, 60(t0)
    addi t0, t0, 64
    addi t1, t1, -1
    bnez t1, .L_fna_8
.L_fna_t:
    andi t1, s0, 7
    beqz t1, .L_fna_done
.L_fna_1:
    sw a3, 4(t0)
    addi t0, t0, 8
    addi t1, t1, -1
    bnez t1, .L_fna_1
.L_fna_done:
    sub s10, s10, s7
    lla a7, .L_gn_long
    mv t2, s9
    slli t4, s3, 2
    add t3, s9, t4
    addi a2, t3, -16
    li a0, 64
    sub a4, s7, s9
.L_rna_lp:
    lw t1, 0(t2)
    mv a5, t2
    addi t2, t2, 4
    beq t2, t3, .L_rna_set
    lw t5, 0(t2)
    bne t5, t1, .L_rna_set
    addi t2, t2, 4
.L_rna_adv4:
    bgt t2, a2, .L_rna_adv1
    lw t5, 12(t2)
    bne t5, t1, .L_rna_adv1
    addi t2, t2, 16
    j .L_rna_adv4
.L_rna_adv1:
    beq t2, t3, .L_rna_set
    lw t5, 0(t2)
    bne t5, t1, .L_rna_set
.L_rna_adv1_in:
    addi t2, t2, 4
    beq t2, t3, .L_rna_set
    lw t5, 0(t2)
    beq t5, t1, .L_rna_adv1_in
.L_rna_set:
    sub t6, t2, a5
    add t5, a4, a5
    slli t1, t1, 3
    add t1, sp, t1
    sw t5, 0(t1)
    bgt t6, a0, .L_rna_lng
    addi t6, t6, -4
    slli t5, t6, 3
    sub t5, t5, t6
    sub t5, a6, t5
    sw t5, 4(t1)
    bne t2, t3, .L_rna_lp
    j .L_rna_done
.L_rna_lng:
    sw a7, 4(t1)
    bne t2, t3, .L_rna_lp
.L_rna_done:
    mv a2, t3
    slli s1, s1, 2
    slli t0, s2, 2
    add a5, s4, t0
    li t0, 9
    mul t0, s8, t0
    bge s2, t0, .L_gn2_prep
    lw s3, 0(s4)
    mul a4, s3, s1
    add a4, a1, a4
    bltz a3, .L_gn_spb_prep
    li a0, 0
    j .L_gz_common
.L_gn_spb_prep:
    li a0, 4
    j .L_gz_common
.L_gn2_prep:
    sub s3, s5, s4
    addi s0, a5, -32
    addi s2, a5, -16
    li a0, 2
    j .L_gz_common
.L_gn_newi:
    mv s3, t0
    mul a4, t0, s1
    add a4, a1, a4
    j .L_gn_samei
.L_gn_loop:
    lw t0, 0(s4)
    bne t0, s3, .L_gn_newi
.L_gn_samei:
    lw t1, 0(s5)
    flw fa0, 0(s6)
    slli t0, t1, 3
    add t0, sp, t0
    lw t4, 0(t0)
    lw t3, 4(t0)
    add t5, t4, s10
    jr t3
    lw t0, 60(t4)
    flw ft0, 60(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 56(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 52(t4)
    flw ft0, 52(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 48(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 44(t4)
    flw ft0, 44(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 40(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 36(t4)
    flw ft0, 36(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 32(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 28(t4)
    flw ft0, 28(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 24(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 20(t4)
    flw ft0, 20(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 16(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 12(t4)
    flw ft0, 12(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 8(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 4(t4)
    flw ft0, 4(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gn_r0:
    lw t0, 0(t4)
    flw ft0, 0(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gn_next:
    addi s4, s4, 4
    addi s5, s5, 4
    addi s6, s6, 4
    bne s4, a5, .L_gn_loop
    add sp, sp, s11
    j .L_epi
.L_gust_aos:
    slli t0, s0, 3
    slli t1, s3, 3
    add t2, t0, t1
    addi t2, t2, 15
    andi s11, t2, -16
    sub sp, sp, s11
    add a2, sp, t0
    li t0, 9
    mul t0, s8, t0
    bge s2, t0, .L_fnb_densea
    slli t0, s3, 1
    li t1, 3
    mul t1, s0, t1
    blt t0, t1, .L_fnb_spb
    lla a3, .L_gp_next
    lla a6, .L_gt_r0
    j .L_fnb_go
.L_fnb_spb:
    li a3, 0
    lla a6, .L_gts_r0
    j .L_fnb_go
.L_fnb_densea:
    mul t0, s8, s1
    slli t0, t0, 2
    slli t1, s2, 3
    slli t2, s2, 2
    add t1, t1, t2
    add t0, t0, t1
    li t1, 40960
    bgt t0, t1, .L_fnb_denseaz
    lla a3, .L_gp2_next
    lla a6, .L_gt2_r0
    j .L_fnb_go
.L_fnb_denseaz:
    lla a3, .L_gp2z_next
    lla a6, .L_gt2z_r0
.L_fnb_go:
    mv t0, sp
    srli t1, s0, 3
    beqz t1, .L_fnb_t
.L_fnb_8:
    sw a3, 4(t0)
    sw a3, 12(t0)
    sw a3, 20(t0)
    sw a3, 28(t0)
    sw a3, 36(t0)
    sw a3, 44(t0)
    sw a3, 52(t0)
    sw a3, 60(t0)
    addi t0, t0, 64
    addi t1, t1, -1
    bnez t1, .L_fnb_8
.L_fnb_t:
    andi t1, s0, 7
    beqz t1, .L_fnb_done
.L_fnb_1:
    sw a3, 4(t0)
    addi t0, t0, 8
    addi t1, t1, -1
    bnez t1, .L_fnb_1
.L_fnb_done:
    mv t2, s9
    mv t3, s7
    mv t4, s10
    mv t5, a2
    slli t0, s3, 2
    add a3, s9, t0
    addi a3, a3, -12
    li a0, 128
    lla a7, .L_g8
    lw a4, 0(s9)
    mv a5, a2
    slli s7, a4, 3
    add s7, sp, s7
.L_fb_4:
    bgeu t2, a3, .L_fb_tail
    lw t0, 0(t2)
    lw t1, 12(t2)
    bne t0, t1, .L_fb_slow4
    beq t0, a4, .L_fb_go4
    mv t6, t5
    jal t1, .L_fb_flush
.L_fb_go4:
    lw t0, 0(t3)
    slli t0, t0, 2
    sw t0, 0(t5)
    flw ft0, 0(t4)
    fsw ft0, 4(t5)
    lw t0, 4(t3)
    slli t0, t0, 2
    sw t0, 8(t5)
    flw ft0, 4(t4)
    fsw ft0, 12(t5)
    lw t0, 8(t3)
    slli t0, t0, 2
    sw t0, 16(t5)
    flw ft0, 8(t4)
    fsw ft0, 20(t5)
    lw t0, 12(t3)
    slli t0, t0, 2
    sw t0, 24(t5)
    flw ft0, 12(t4)
    fsw ft0, 28(t5)
    addi t2, t2, 16
    addi t3, t3, 16
    addi t4, t4, 16
    addi t5, t5, 32
    j .L_fb_4
.L_fb_slow4:
    beq t0, a4, .L_fbs_0
    mv t6, t5
    jal t1, .L_fb_flush
.L_fbs_0:
    lw t0, 0(t3)
    slli t0, t0, 2
    sw t0, 0(t5)
    flw ft0, 0(t4)
    fsw ft0, 4(t5)
    lw t0, 4(t2)
    beq t0, a4, .L_fbs_1
    addi t6, t5, 8
    jal t1, .L_fb_flush
.L_fbs_1:
    lw t0, 4(t3)
    slli t0, t0, 2
    sw t0, 8(t5)
    flw ft0, 4(t4)
    fsw ft0, 12(t5)
    lw t0, 8(t2)
    beq t0, a4, .L_fbs_2
    addi t6, t5, 16
    jal t1, .L_fb_flush
.L_fbs_2:
    lw t0, 8(t3)
    slli t0, t0, 2
    sw t0, 16(t5)
    flw ft0, 8(t4)
    fsw ft0, 20(t5)
    lw t0, 12(t2)
    beq t0, a4, .L_fbs_3
    addi t6, t5, 24
    jal t1, .L_fb_flush
.L_fbs_3:
    lw t0, 12(t3)
    slli t0, t0, 2
    sw t0, 24(t5)
    flw ft0, 12(t4)
    fsw ft0, 28(t5)
    addi t2, t2, 16
    addi t3, t3, 16
    addi t4, t4, 16
    addi t5, t5, 32
    j .L_fb_4
.L_fb_tail:
    addi a3, a3, 12
    beq t2, a3, .L_fb_fin
.L_fb_t1:
    lw t0, 0(t2)
    beq t0, a4, .L_fbt_go
    mv t6, t5
    jal t1, .L_fb_flush
.L_fbt_go:
    lw t0, 0(t3)
    slli t0, t0, 2
    sw t0, 0(t5)
    flw ft0, 0(t4)
    fsw ft0, 4(t5)
    addi t2, t2, 4
    addi t3, t3, 4
    addi t4, t4, 4
    addi t5, t5, 8
    bne t2, a3, .L_fb_t1
.L_fb_fin:
    mv t0, zero
    mv t6, t5
    jal t1, .L_fb_flush
    j .L_fb_done
.L_fb_flush:
    sw a5, 0(s7)
    sub t6, t6, a5
    add a5, a5, t6
    mv a4, t0
    bgt t6, a0, .L_fbf_lng
    addi t6, t6, -8
    slli a2, t6, 1
    add t6, a2, t6
    sub t6, a6, t6
    sw t6, 4(s7)
    slli s7, t0, 3
    add s7, sp, s7
    jr t1
.L_fbf_lng:
    sw a7, 4(s7)
    slli s7, t0, 3
    add s7, sp, s7
    jr t1
.L_fb_done:
    slli t0, s0, 3
    add s7, sp, t0
    slli s1, s1, 2
    slli t0, s2, 2
    add a5, s4, t0
    li t0, 9
    mul t0, s8, t0
    bge s2, t0, .L_gp2_prep
    slli t0, s3, 1
    li t1, 3
    mul t1, s0, t1
    lw s3, 0(s4)
    mul a4, s3, s1
    add a4, a1, a4
    blt t0, t1, .L_gp_spb_prep
    li a0, 1
    j .L_gz_common
.L_gp_spb_prep:
    li a0, 5
    j .L_gz_common
.L_gp2_prep:
    lla t0, .L_gt2z_r0
    beq a6, t0, .L_gp2z_prep
    sub s3, s5, s4
    addi s0, a5, -32
    addi s2, a5, -16
    li a0, 3
    j .L_gz_common
.L_gp2z_prep:
    mul s10, s8, s1
    add s10, a1, s10
    mv a0, a1
    sub s3, s5, s4
    addi s0, a5, -32
    addi s2, a5, -16
    j .L_gp2z_row
.L_gp_newi:
    mv s3, t0
    mul a4, t0, s1
    add a4, a1, a4
    j .L_gp_samei
.L_gp_loop:
    lw t0, 0(s4)
    bne t0, s3, .L_gp_newi
.L_gp_samei:
    lw t1, 0(s5)
    flw fa0, 0(s6)
    slli t0, t1, 3
    add t0, sp, t0
    lw t4, 0(t0)
    lw t3, 4(t0)
    jr t3
    lw t0, 120(t4)
    flw ft0, 124(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 112(t4)
    flw ft0, 116(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 104(t4)
    flw ft0, 108(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 96(t4)
    flw ft0, 100(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 88(t4)
    flw ft0, 92(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 80(t4)
    flw ft0, 84(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 72(t4)
    flw ft0, 76(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 64(t4)
    flw ft0, 68(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 60(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 52(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 44(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 36(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 28(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 20(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 12(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gt_r0:
    lw t0, 0(t4)
    flw ft0, 4(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gp_next:
    addi s4, s4, 4
    addi s5, s5, 4
    addi s6, s6, 4
    bne s4, a5, .L_gp_loop
    add sp, sp, s11
    j .L_epi
.L_gz_common:
    srli s1, s1, 2
    mul t0, s8, s1
    mv t1, a1
    srli t2, t0, 5
    beqz t2, .L_gz_16
.L_gz_32:
    sw zero, 0(t1)
    sw zero, 4(t1)
    sw zero, 8(t1)
    sw zero, 12(t1)
    sw zero, 16(t1)
    sw zero, 20(t1)
    sw zero, 24(t1)
    sw zero, 28(t1)
    sw zero, 32(t1)
    sw zero, 36(t1)
    sw zero, 40(t1)
    sw zero, 44(t1)
    sw zero, 48(t1)
    sw zero, 52(t1)
    sw zero, 56(t1)
    sw zero, 60(t1)
    sw zero, 64(t1)
    sw zero, 68(t1)
    sw zero, 72(t1)
    sw zero, 76(t1)
    sw zero, 80(t1)
    sw zero, 84(t1)
    sw zero, 88(t1)
    sw zero, 92(t1)
    sw zero, 96(t1)
    sw zero, 100(t1)
    sw zero, 104(t1)
    sw zero, 108(t1)
    sw zero, 112(t1)
    sw zero, 116(t1)
    sw zero, 120(t1)
    sw zero, 124(t1)
    addi t1, t1, 128
    addi t2, t2, -1
    bnez t2, .L_gz_32
.L_gz_16:
    andi t2, t0, 31
    srli t3, t2, 2
    beqz t3, .L_gz_1t
.L_gz_4:
    sw zero, 0(t1)
    sw zero, 4(t1)
    sw zero, 8(t1)
    sw zero, 12(t1)
    addi t1, t1, 16
    addi t3, t3, -1
    bnez t3, .L_gz_4
.L_gz_1t:
    andi t2, t2, 3
    beqz t2, .L_gz_done
.L_gz_1:
    sw zero, 0(t1)
    addi t1, t1, 4
    addi t2, t2, -1
    bnez t2, .L_gz_1
.L_gz_done:
    slli s1, s1, 2
    beqz a0, .L_gn_loop
    li t0, 1
    beq a0, t0, .L_gp_loop
    li t0, 2
    beq a0, t0, .L_gn2_row
    li t0, 3
    beq a0, t0, .L_gp2_row
    li t0, 5
    beq a0, t0, .L_gps_loop
    j .L_gni_loop
.L_epi:
    lw s0, 0(sp)
    lw s1, 4(sp)
    lw s2, 8(sp)
    lw s3, 12(sp)
    lw s4, 16(sp)
    lw s5, 20(sp)
    lw s6, 24(sp)
    lw s7, 28(sp)
    lw s8, 32(sp)
    lw s9, 36(sp)
    lw s10, 40(sp)
    lw s11, 44(sp)
    addi sp, sp, 48
    ret
.L_gn_long:
    sub t2, t4, s7
    add t2, s9, t2
    mv t0, t2
    addi t2, t2, 64
.L_gnl_scan:
    beq t2, a2, .L_gnl_go
    lw t6, 0(t2)
    bne t6, t1, .L_gnl_go
    addi t2, t2, 4
    j .L_gnl_scan
.L_gnl_go:
    sub t6, t2, t0
    li t2, 64
.L_gnl_lp:
    lw t0, 0(t4)
    flw ft0, 0(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 4(t4)
    flw ft0, 4(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 8(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 12(t4)
    flw ft0, 12(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 16(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 20(t4)
    flw ft0, 20(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 24(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 28(t4)
    flw ft0, 28(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    addi t4, t4, 32
    addi t5, t5, 32
    addi t6, t6, -32
    bgt t6, t2, .L_gnl_lp
    addi t1, t6, -4
    slli t3, t1, 3
    sub t3, t3, t1
    sub t3, a6, t3
    jr t3
.L_g8:
    sub t2, t4, s7
    srli t2, t2, 1
    add t2, s9, t2
    mv t0, t2
    addi t2, t2, 64
.L_g8_scan:
    beq t2, a3, .L_g8_go
    lw t6, 0(t2)
    bne t6, t1, .L_g8_go
    addi t2, t2, 4
    j .L_g8_scan
.L_g8_go:
    sub t6, t2, t0
    li t2, 64
.L_g8_lp:
    lw t0, 0(t4)
    flw ft0, 4(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 12(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 20(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 28(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 36(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 44(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 52(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 60(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    addi t4, t4, 64
    addi t6, t6, -32
    bgt t6, t2, .L_g8_lp
    addi t1, t6, -4
    slli t3, t1, 2
    slli t1, t1, 1
    add t3, t3, t1
    sub t3, a6, t3
    jr t3
.L_gn2_row:
    lw t0, 0(s4)
    mul a4, t0, s1
    add a4, a1, a4
    addi s4, s4, 4
.L_gn2_adv8:
    bgt s4, s0, .L_gn2_adv4
    lw t5, 28(s4)
    bne t5, t0, .L_gn2_adv4
    addi s4, s4, 32
    j .L_gn2_adv8
.L_gn2_adv4:
    bgt s4, s2, .L_gn2_adv1
    lw t5, 12(s4)
    bne t5, t0, .L_gn2_adv1
    addi s4, s4, 16
    j .L_gn2_adv4
.L_gn2_adv1:
    beq s4, a5, .L_gn2_got
    lw t5, 0(s4)
    bne t5, t0, .L_gn2_got
.L_gn2_adv1_in:
    addi s4, s4, 4
    beq s4, a5, .L_gn2_got
    lw t5, 0(s4)
    beq t5, t0, .L_gn2_adv1_in
.L_gn2_got:
    add s8, s4, s3
.L_gn2_p:
    lw t1, 0(s5)
    flw fa0, 0(s6)
    slli t0, t1, 3
    add t0, sp, t0
    lw t4, 0(t0)
    lw t3, 4(t0)
    add t5, t4, s10
    jr t3
    lw t0, 60(t4)
    flw ft0, 60(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 56(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 52(t4)
    flw ft0, 52(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 48(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 44(t4)
    flw ft0, 44(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 40(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 36(t4)
    flw ft0, 36(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 32(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 28(t4)
    flw ft0, 28(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 24(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 20(t4)
    flw ft0, 20(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 16(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 12(t4)
    flw ft0, 12(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 8(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 4(t4)
    flw ft0, 4(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gn2_r0:
    lw t0, 0(t4)
    flw ft0, 0(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gn2_next:
    addi s5, s5, 4
    addi s6, s6, 4
    bne s5, s8, .L_gn2_p
    bne s4, a5, .L_gn2_row
    add sp, sp, s11
    j .L_epi
.L_gp2_row:
    lw t0, 0(s4)
    mul a4, t0, s1
    add a4, a1, a4
    addi s4, s4, 4
.L_gp2_adv8:
    bgt s4, s0, .L_gp2_adv4
    lw t5, 28(s4)
    bne t5, t0, .L_gp2_adv4
    addi s4, s4, 32
    j .L_gp2_adv8
.L_gp2_adv4:
    bgt s4, s2, .L_gp2_adv1
    lw t5, 12(s4)
    bne t5, t0, .L_gp2_adv1
    addi s4, s4, 16
    j .L_gp2_adv4
.L_gp2_adv1:
    beq s4, a5, .L_gp2_got
    lw t5, 0(s4)
    bne t5, t0, .L_gp2_got
.L_gp2_adv1_in:
    addi s4, s4, 4
    beq s4, a5, .L_gp2_got
    lw t5, 0(s4)
    beq t5, t0, .L_gp2_adv1_in
.L_gp2_got:
    add s8, s4, s3
.L_gp2_p:
    lw t1, 0(s5)
    slli t0, t1, 3
    add t0, sp, t0
    lw t3, 4(t0)
    flw fa0, 0(s6)
    lw t4, 0(t0)
    jr t3
    lw t0, 120(t4)
    flw ft0, 124(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 112(t4)
    flw ft0, 116(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 104(t4)
    flw ft0, 108(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 96(t4)
    flw ft0, 100(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 88(t4)
    flw ft0, 92(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 80(t4)
    flw ft0, 84(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 72(t4)
    flw ft0, 76(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 64(t4)
    flw ft0, 68(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 60(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 52(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 44(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 36(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 28(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 20(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 12(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gt2_r0:
    lw t0, 0(t4)
    flw ft0, 4(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gp2_next:
    addi s5, s5, 4
    addi s6, s6, 4
    bne s5, s8, .L_gp2_p
    bne s4, a5, .L_gp2_row
    add sp, sp, s11
    j .L_epi
.L_gps_newi:
    mv s3, t2
    mul a4, t2, s1
    add a4, a1, a4
    j .L_gps_samei
.L_gps_loop:
    lw t1, 0(s5)
    slli t0, t1, 3
    add t0, sp, t0
    lw t3, 4(t0)
    beqz t3, .L_gps_next
    lw t2, 0(s4)
    bne t2, s3, .L_gps_newi
.L_gps_samei:
    flw fa0, 0(s6)
    lw t4, 0(t0)
    jr t3
    lw t0, 120(t4)
    flw ft0, 124(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 112(t4)
    flw ft0, 116(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 104(t4)
    flw ft0, 108(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 96(t4)
    flw ft0, 100(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 88(t4)
    flw ft0, 92(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 80(t4)
    flw ft0, 84(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 72(t4)
    flw ft0, 76(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 64(t4)
    flw ft0, 68(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 60(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 52(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 44(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 36(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 28(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 20(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 12(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gts_r0:
    lw t0, 0(t4)
    flw ft0, 4(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gps_next:
    addi s4, s4, 4
    addi s5, s5, 4
    addi s6, s6, 4
    bne s4, a5, .L_gps_loop
    add sp, sp, s11
    j .L_epi
.L_path_csc:
    addi t0, s0, 1
    slli t0, t0, 2
    slli t1, s2, 3
    add t2, t0, t1
    addi t2, t2, 15
    andi s11, t2, -16
    sub sp, sp, s11
    add a3, sp, t0
    mv t0, sp
    srli t1, s0, 3
    beqz t1, .L_ccz_t
.L_ccz_8:
    sw zero, 0(t0)
    sw zero, 4(t0)
    sw zero, 8(t0)
    sw zero, 12(t0)
    sw zero, 16(t0)
    sw zero, 20(t0)
    sw zero, 24(t0)
    sw zero, 28(t0)
    addi t0, t0, 32
    addi t1, t1, -1
    bnez t1, .L_ccz_8
.L_ccz_t:
    andi t1, s0, 7
    beqz t1, .L_ccz_done
.L_ccz_1:
    sw zero, 0(t0)
    addi t0, t0, 4
    addi t1, t1, -1
    bnez t1, .L_ccz_1
.L_ccz_done:
    mv t0, s5
    srli t2, s2, 3
    beqz t2, .L_ccc_t
.L_ccc_8:
    lw t3, 0(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 4(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 8(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 12(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 16(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 20(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 24(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    lw t3, 28(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    addi t0, t0, 32
    addi t2, t2, -1
    bnez t2, .L_ccc_8
.L_ccc_t:
    andi t2, s2, 7
    beqz t2, .L_ccc_done
.L_ccc_1:
    lw t3, 0(t0)
    slli t3, t3, 2
    add t3, sp, t3
    lw t4, 0(t3)
    addi t4, t4, 8
    sw t4, 0(t3)
    addi t0, t0, 4
    addi t2, t2, -1
    bnez t2, .L_ccc_1
.L_ccc_done:
    mv t0, sp
    srli t1, s0, 2
    mv t3, a3
    beqz t1, .L_ccp_t
.L_ccp_4:
    lw t4, 0(t0)
    add t3, t3, t4
    sw t3, 0(t0)
    lw t4, 4(t0)
    add t3, t3, t4
    sw t3, 4(t0)
    lw t4, 8(t0)
    add t3, t3, t4
    sw t3, 8(t0)
    lw t4, 12(t0)
    add t3, t3, t4
    sw t3, 12(t0)
    addi t0, t0, 16
    addi t1, t1, -1
    bnez t1, .L_ccp_4
.L_ccp_t:
    andi t1, s0, 3
    beqz t1, .L_ccp_done
.L_ccp_1:
    lw t4, 0(t0)
    add t3, t3, t4
    sw t3, 0(t0)
    addi t0, t0, 4
    addi t1, t1, -1
    bnez t1, .L_ccp_1
.L_ccp_done:
    sw t3, 0(t0)
    slli a2, s1, 2
    slli t6, s2, 2
    addi t6, t6, -4
    add t0, s4, t6
    add t1, s5, t6
    add t2, s6, t6
    addi a0, s4, -4
    addi a6, s4, 12
    addi a7, s4, 28
    lw a4, 0(t0)
    mul a5, a4, a2
    add a5, a1, a5
    li t3, 12
    mul t3, s8, t3
    blt s2, t3, .L_ccs_4_only
.L_ccs_8:
    bltu t0, a7, .L_ccs_4
    lw t3, 0(t0)
    lw t4, -28(t0)
    bne t3, t4, .L_ccs_4
    beq t3, a4, .L_ccs_8_go
    mv a4, t3
    mul a5, t3, a2
    add a5, a1, a5
.L_ccs_8_go:
    lw t4, 0(t1)
    lw t5, 0(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -4(t1)
    lw t5, -4(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -8(t1)
    lw t5, -8(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -12(t1)
    lw t5, -12(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -16(t1)
    lw t5, -16(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -20(t1)
    lw t5, -20(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -24(t1)
    lw t5, -24(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -28(t1)
    lw t5, -28(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    addi t0, t0, -32
    addi t1, t1, -32
    addi t2, t2, -32
    bne t0, a0, .L_ccs_8
    j .L_ccs_done
.L_ccs_4:
    bltu t0, a6, .L_ccs_1
    lw t3, 0(t0)
    lw t4, -12(t0)
    bne t3, t4, .L_ccs_1
    beq t3, a4, .L_ccs_4_go
    mv a4, t3
    mul a5, t3, a2
    add a5, a1, a5
.L_ccs_4_go:
    lw t4, 0(t1)
    lw t5, 0(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -4(t1)
    lw t5, -4(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -8(t1)
    lw t5, -8(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -12(t1)
    lw t5, -12(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    addi t0, t0, -16
    addi t1, t1, -16
    addi t2, t2, -16
    beq t0, a0, .L_ccs_done
    lw t3, 0(t0)
    beq t3, a4, .L_ccs_1_si
    j .L_ccs_8
.L_ccs_1:
    lw t3, 0(t0)
    beq t3, a4, .L_ccs_1_si
    mv a4, t3
    mul a5, t3, a2
    add a5, a1, a5
.L_ccs_1_si:
    lw t4, 0(t1)
    lw t5, 0(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    addi t0, t0, -4
    addi t1, t1, -4
    addi t2, t2, -4
    beq t0, a0, .L_ccs_done
    lw t3, 0(t0)
    beq t3, a4, .L_ccs_1_si
    j .L_ccs_8
    j .L_ccs_done
.L_ccs_4_only:
    bltu t0, a6, .L_ccs_1o
    lw t3, 0(t0)
    lw t4, -12(t0)
    bne t3, t4, .L_ccs_1o
    beq t3, a4, .L_ccs_4_only_go
    mv a4, t3
    mul a5, t3, a2
    add a5, a1, a5
.L_ccs_4_only_go:
    lw t4, 0(t1)
    lw t5, 0(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -4(t1)
    lw t5, -4(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -8(t1)
    lw t5, -8(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    lw t4, -12(t1)
    lw t5, -12(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    addi t0, t0, -16
    addi t1, t1, -16
    addi t2, t2, -16
    bne t0, a0, .L_ccs_4_only
    j .L_ccs_done
.L_ccs_1o:
    lw t3, 0(t0)
    beq t3, a4, .L_ccs_1o_si
    mv a4, t3
    mul a5, t3, a2
    add a5, a1, a5
.L_ccs_1o_si:
    lw t4, 0(t1)
    lw t5, 0(t2)
    slli t4, t4, 2
    add t4, sp, t4
    lw t6, 0(t4)
    addi t6, t6, -8
    sw t6, 0(t4)
    sw a5, 0(t6)
    sw t5, 4(t6)
    addi t0, t0, -4
    addi t1, t1, -4
    addi t2, t2, -4
    beq t0, a0, .L_ccs_done
    lw t3, 0(t0)
    beq t3, a4, .L_ccs_1o_si
    j .L_ccs_4_only
.L_ccs_done:
    mul t0, s8, s1
    mv t1, a1
    srli t2, t0, 5
    beqz t2, .L_cz_16
.L_cz_32:
    sw zero, 0(t1)
    sw zero, 4(t1)
    sw zero, 8(t1)
    sw zero, 12(t1)
    sw zero, 16(t1)
    sw zero, 20(t1)
    sw zero, 24(t1)
    sw zero, 28(t1)
    sw zero, 32(t1)
    sw zero, 36(t1)
    sw zero, 40(t1)
    sw zero, 44(t1)
    sw zero, 48(t1)
    sw zero, 52(t1)
    sw zero, 56(t1)
    sw zero, 60(t1)
    sw zero, 64(t1)
    sw zero, 68(t1)
    sw zero, 72(t1)
    sw zero, 76(t1)
    sw zero, 80(t1)
    sw zero, 84(t1)
    sw zero, 88(t1)
    sw zero, 92(t1)
    sw zero, 96(t1)
    sw zero, 100(t1)
    sw zero, 104(t1)
    sw zero, 108(t1)
    sw zero, 112(t1)
    sw zero, 116(t1)
    sw zero, 120(t1)
    sw zero, 124(t1)
    addi t1, t1, 128
    addi t2, t2, -1
    bnez t2, .L_cz_32
.L_cz_16:
    andi t2, t0, 31
    srli t3, t2, 2
    beqz t3, .L_cz_1t
.L_cz_4:
    sw zero, 0(t1)
    sw zero, 4(t1)
    sw zero, 8(t1)
    sw zero, 12(t1)
    addi t1, t1, 16
    addi t3, t3, -1
    bnez t3, .L_cz_4
.L_cz_1t:
    andi t2, t2, 3
    beqz t2, .L_cz_done
.L_cz_1:
    sw zero, 0(t1)
    addi t1, t1, 4
    addi t2, t2, -1
    bnez t2, .L_cz_1
.L_cz_done:
    mv s0, s9
    slli t0, s3, 2
    add s1, s9, t0
    mv s2, sp
    sub s3, s7, s9
    sub s4, s10, s9
    lla s5, .L_cm2_r0
    addi sp, sp, -32
    sw s11, 16(sp)
    sw ra, 20(sp)
    sw zero, 24(sp)
.L_ck_lp:
    beq s0, s1, .L_ck_done
    lw t2, 0(s0)
    mv t1, s0
    addi s0, s0, 4
    addi t4, s1, -16
.L_ck_adv4:
    bgt s0, t4, .L_ck_adv1
    lw t5, 12(s0)
    bne t5, t2, .L_ck_adv1
    addi s0, s0, 16
    j .L_ck_adv4
.L_ck_adv1:
    beq s0, s1, .L_ck_gotq
    lw t5, 0(s0)
    bne t5, t2, .L_ck_gotq
.L_ck_adv1_in:
    addi s0, s0, 4
    beq s0, s1, .L_ck_gotq
    lw t5, 0(s0)
    beq t5, t2, .L_ck_adv1_in
.L_ck_gotq:
    slli t5, t2, 2
    add t4, s2, t5
    lw t2, 0(t4)
    lw t6, 4(t4)
    sub t6, t6, t2
    beqz t6, .L_ck_lp
    add t3, t1, s3
    add t4, t1, s4
    add t5, s0, s3
    li t0, 120
    bgt t6, t0, .L_ck_multi
    addi t0, t6, -8
    slli t1, t0, 2
    sub t6, s5, t1
    addi t1, s5, -492
    sub t1, t1, t0
    jr t1
.L_cl_r14:
    flw ft8, 116(t2)
    lw s11, 112(t2)
    flw ft7, 108(t2)
    lw ra, 104(t2)
    flw ft6, 100(t2)
    lw s9, 96(t2)
    flw ft5, 92(t2)
    lw s8, 88(t2)
    flw ft4, 84(t2)
    lw s7, 80(t2)
    flw ft3, 76(t2)
    lw s6, 72(t2)
    flw ft2, 68(t2)
    lw a7, 64(t2)
    flw fa7, 60(t2)
    lw a6, 56(t2)
    flw fa6, 52(t2)
    lw a5, 48(t2)
    flw fa5, 44(t2)
    lw a4, 40(t2)
    flw fa4, 36(t2)
    lw a3, 32(t2)
    flw fa3, 28(t2)
    lw a2, 24(t2)
    flw fa2, 20(t2)
    lw a1, 16(t2)
    flw fa1, 12(t2)
    lw a0, 8(t2)
.L_cl_r0:
    flw fa0, 4(t2)
    lw t2, 0(t2)
    addi t5, t5, -4
    bgeu t3, t5, .L_cm_q1_tail
.L_cm_q2:
    lw t0, 0(t3)
    lw s10, 4(t3)
    flw ft0, 0(t4)
    flw ft9, 4(t4)
    slli t0, t0, 2
    slli s10, s10, 2
    jr t6
    add t1, s11, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft8, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s11, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft8, ft9, ft1
    fsw ft1, 0(t1)
    add t1, ra, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft7, ft0, ft1
    fsw ft1, 0(t1)
    add t1, ra, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft7, ft9, ft1
    fsw ft1, 0(t1)
    add t1, s9, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft6, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s9, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft6, ft9, ft1
    fsw ft1, 0(t1)
    add t1, s8, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft5, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s8, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft5, ft9, ft1
    fsw ft1, 0(t1)
    add t1, s7, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft4, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s7, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft4, ft9, ft1
    fsw ft1, 0(t1)
    add t1, s6, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft3, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s6, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft3, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a7, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft2, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a7, s10
    flw ft1, 0(t1)
    fmadd.s ft1, ft2, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a6, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa7, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a6, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa7, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a5, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa6, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a5, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa6, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a4, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa5, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a4, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa5, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a3, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa4, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a3, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa4, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a2, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa3, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a2, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa3, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a1, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa2, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a1, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa2, ft9, ft1
    fsw ft1, 0(t1)
    add t1, a0, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa1, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a0, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa1, ft9, ft1
    fsw ft1, 0(t1)
.L_cm2_r0:
    add t1, t2, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t1)
    add t1, t2, s10
    flw ft1, 0(t1)
    fmadd.s ft1, fa0, ft9, ft1
    fsw ft1, 0(t1)
    addi t3, t3, 8
    addi t4, t4, 8
    bltu t3, t5, .L_cm_q2
.L_cm_q1_tail:
    bne t3, t5, .L_cm_kdone
    sub t1, s5, t6
    srli t1, t1, 1
    addi t6, s5, 304
    sub t6, t6, t1
    lw t0, 0(t3)
    flw ft0, 0(t4)
    slli t0, t0, 2
    jr t6
    add t1, s11, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft8, ft0, ft1
    fsw ft1, 0(t1)
    add t1, ra, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft7, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s9, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft6, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s8, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft5, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s7, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft4, ft0, ft1
    fsw ft1, 0(t1)
    add t1, s6, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft3, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a7, t0
    flw ft1, 0(t1)
    fmadd.s ft1, ft2, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a6, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa7, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a5, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa6, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a4, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa5, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a3, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa4, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a2, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa3, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a1, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa2, ft0, ft1
    fsw ft1, 0(t1)
    add t1, a0, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa1, ft0, ft1
    fsw ft1, 0(t1)
.L_cm1_r0:
    add t1, t2, t0
    flw ft1, 0(t1)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t1)
.L_cm_kdone:
    lw t6, 24(sp)
    beqz t6, .L_ck_lp
    j .L_ck_mnext
.L_ck_multi:
    sw t3, 0(sp)
    sw t4, 4(sp)
    sw t5, 8(sp)
    j .L_ck_mlp_go
.L_ck_mlp:
    lw t3, 0(sp)
    lw t4, 4(sp)
    lw t5, 8(sp)
.L_ck_mlp_go:
    addi t0, t2, 120
    sw t0, 12(sp)
    addi t6, t6, -120
    sw t6, 24(sp)
    addi t6, s5, -448
    j .L_cl_r14
.L_ck_mnext:
    lw t2, 12(sp)
    li t0, 120
    bgt t6, t0, .L_ck_mlp
    lw t3, 0(sp)
    lw t4, 4(sp)
    lw t5, 8(sp)
    sw zero, 24(sp)
    addi t0, t6, -8
    slli t1, t0, 2
    sub t6, s5, t1
    addi t1, s5, -492
    sub t1, t1, t0
    jr t1
.L_ck_done:
    lw s11, 16(sp)
    lw ra, 20(sp)
    addi sp, sp, 32
    add sp, sp, s11
    j .L_epi
.L_gp2z_row:
    lw t0, 0(s4)
    mul a4, t0, s1
    add a4, a1, a4
    add t6, a4, s1
    addi t1, t6, -64
    bgtu a0, t1, .L_gp2zz_z4c
.L_gp2zz_z16:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    sw zero, 16(a0)
    sw zero, 20(a0)
    sw zero, 24(a0)
    sw zero, 28(a0)
    sw zero, 32(a0)
    sw zero, 36(a0)
    sw zero, 40(a0)
    sw zero, 44(a0)
    sw zero, 48(a0)
    sw zero, 52(a0)
    sw zero, 56(a0)
    sw zero, 60(a0)
    addi a0, a0, 64
    bleu a0, t1, .L_gp2zz_z16
.L_gp2zz_z4c:
    beq a0, t6, .L_gp2z_zd
    addi t1, t6, -16
    bgtu a0, t1, .L_gp2zz_z1
.L_gp2zz_z4:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    addi a0, a0, 16
    bleu a0, t1, .L_gp2zz_z4
    beq a0, t6, .L_gp2z_zd
.L_gp2zz_z1:
    sw zero, 0(a0)
    addi a0, a0, 4
    bne a0, t6, .L_gp2zz_z1
.L_gp2z_zd:
    addi s4, s4, 4
.L_gp2z_adv8:
    bgt s4, s0, .L_gp2z_adv4
    lw t5, 28(s4)
    bne t5, t0, .L_gp2z_adv4
    addi s4, s4, 32
    j .L_gp2z_adv8
.L_gp2z_adv4:
    bgt s4, s2, .L_gp2z_adv1
    lw t5, 12(s4)
    bne t5, t0, .L_gp2z_adv1
    addi s4, s4, 16
    j .L_gp2z_adv4
.L_gp2z_adv1:
    beq s4, a5, .L_gp2z_got
    lw t5, 0(s4)
    bne t5, t0, .L_gp2z_got
.L_gp2z_adv1_in:
    addi s4, s4, 4
    beq s4, a5, .L_gp2z_got
    lw t5, 0(s4)
    beq t5, t0, .L_gp2z_adv1_in
.L_gp2z_got:
    add s8, s4, s3
.L_gp2z_p:
    lw t1, 0(s5)
    slli t0, t1, 3
    add t0, sp, t0
    lw t3, 4(t0)
    flw fa0, 0(s6)
    lw t4, 0(t0)
    jr t3
    lw t0, 120(t4)
    flw ft0, 124(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 112(t4)
    flw ft0, 116(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 104(t4)
    flw ft0, 108(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 96(t4)
    flw ft0, 100(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 88(t4)
    flw ft0, 92(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 80(t4)
    flw ft0, 84(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 72(t4)
    flw ft0, 76(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 64(t4)
    flw ft0, 68(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 60(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 52(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 44(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 36(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 28(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 20(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 12(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gt2z_r0:
    lw t0, 0(t4)
    flw ft0, 4(t4)
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gp2z_next:
    addi s5, s5, 4
    addi s6, s6, 4
    bne s5, s8, .L_gp2z_p
    bne s4, a5, .L_gp2z_row
    beq a0, s10, .L_gp2z_fin
    addi t1, s10, -64
    bgtu a0, t1, .L_gp2zt_z4c
.L_gp2zt_z16:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    sw zero, 16(a0)
    sw zero, 20(a0)
    sw zero, 24(a0)
    sw zero, 28(a0)
    sw zero, 32(a0)
    sw zero, 36(a0)
    sw zero, 40(a0)
    sw zero, 44(a0)
    sw zero, 48(a0)
    sw zero, 52(a0)
    sw zero, 56(a0)
    sw zero, 60(a0)
    addi a0, a0, 64
    bleu a0, t1, .L_gp2zt_z16
.L_gp2zt_z4c:
    beq a0, s10, .L_gp2z_fin
    addi t1, s10, -16
    bgtu a0, t1, .L_gp2zt_z1
.L_gp2zt_z4:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    addi a0, a0, 16
    bleu a0, t1, .L_gp2zt_z4
    beq a0, s10, .L_gp2z_fin
.L_gp2zt_z1:
    sw zero, 0(a0)
    addi a0, a0, 4
    bne a0, s10, .L_gp2zt_z1
.L_gp2z_fin:
    add sp, sp, s11
    j .L_epi
.L_fna_spb:
    li a3, -2
    lla a6, .L_gni_r0
    mv t0, sp
    srli t1, s0, 3
    beqz t1, .L_fnai_t
.L_fnai_8:
    sw a3, 0(t0)
    sw a3, 8(t0)
    sw a3, 16(t0)
    sw a3, 24(t0)
    sw a3, 32(t0)
    sw a3, 40(t0)
    sw a3, 48(t0)
    sw a3, 56(t0)
    addi t0, t0, 64
    addi t1, t1, -1
    bnez t1, .L_fnai_8
.L_fnai_t:
    andi t1, s0, 7
    beqz t1, .L_fnai_done
.L_fnai_1:
    sw a3, 0(t0)
    addi t0, t0, 8
    addi t1, t1, -1
    bnez t1, .L_fnai_1
.L_fnai_done:
    sub s10, s10, s7
    lla a7, .L_gn_long
    mv t2, s9
    slli t4, s3, 2
    add t3, s9, t4
    addi a2, t3, -16
    li a0, 64
    sub a4, s7, s9
.L_rni_lp:
    lw t1, 0(t2)
    mv a5, t2
    addi t2, t2, 4
    beq t2, t3, .L_rni_1
    lw t5, 0(t2)
    bne t5, t1, .L_rni_1
    addi t2, t2, 4
.L_rni_adv4:
    bgt t2, a2, .L_rni_adv1
    lw t5, 12(t2)
    bne t5, t1, .L_rni_adv1
    addi t2, t2, 16
    j .L_rni_adv4
.L_rni_adv1:
    beq t2, t3, .L_rni_set
    lw t5, 0(t2)
    bne t5, t1, .L_rni_set
.L_rni_adv1_in:
    addi t2, t2, 4
    beq t2, t3, .L_rni_set
    lw t5, 0(t2)
    beq t5, t1, .L_rni_adv1_in
.L_rni_set:
    sub t6, t2, a5
    add t5, a4, a5
    ori t4, t5, 1
    slli t1, t1, 3
    add t1, sp, t1
    sw t4, 0(t1)
    bgt t6, a0, .L_rni_lng
    addi t6, t6, -4
    slli t5, t6, 3
    sub t5, t5, t6
    sub t5, a6, t5
    sw t5, 4(t1)
    bne t2, t3, .L_rni_lp
    j .L_rna_done
.L_rni_lng:
    sw a7, 4(t1)
    bne t2, t3, .L_rni_lp
    j .L_rna_done
.L_rni_1:
    add t5, a4, a5
    lw t6, 0(t5)
    add t5, t5, s10
    lw t4, 0(t5)
    slli t6, t6, 2
    slli t1, t1, 3
    add t1, sp, t1
    sw t6, 0(t1)
    sw t4, 4(t1)
    bne t2, t3, .L_rni_lp
    j .L_rna_done
.L_gni_newi:
    mv s3, t2
    mul a4, t2, s1
    add a4, a1, a4
    j .L_gni_samei
.L_gni_loop:
    lw t1, 0(s5)
    slli t0, t1, 3
    add t0, sp, t0
    lw t3, 0(t0)
    bltz t3, .L_gni_next
    lw t2, 0(s4)
    bne t2, s3, .L_gni_newi
.L_gni_samei:
    flw fa0, 0(s6)
    andi t6, t3, 1
    bnez t6, .L_gni_multi
    flw ft0, 4(t0)
    add t0, a4, t3
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gni_next:
    addi s4, s4, 4
    addi s5, s5, 4
    addi s6, s6, 4
    bne s4, a5, .L_gni_loop
    add sp, sp, s11
    j .L_epi
.L_gni_multi:
    addi t4, t3, -1
    lw t3, 4(t0)
    add t5, t4, s10
    jr t3
    lw t0, 60(t4)
    flw ft0, 60(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 56(t4)
    flw ft0, 56(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 52(t4)
    flw ft0, 52(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 48(t4)
    flw ft0, 48(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 44(t4)
    flw ft0, 44(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 40(t4)
    flw ft0, 40(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 36(t4)
    flw ft0, 36(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 32(t4)
    flw ft0, 32(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 28(t4)
    flw ft0, 28(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 24(t4)
    flw ft0, 24(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 20(t4)
    flw ft0, 20(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 16(t4)
    flw ft0, 16(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 12(t4)
    flw ft0, 12(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 8(t4)
    flw ft0, 8(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    lw t0, 4(t4)
    flw ft0, 4(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
.L_gni_r0:
    lw t0, 0(t4)
    flw ft0, 0(t5)
    slli t0, t0, 2
    add t0, a4, t0
    flw ft1, 0(t0)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(t0)
    addi s4, s4, 4
    addi s5, s5, 4
    addi s6, s6, 4
    bne s4, a5, .L_gni_loop
    add sp, sp, s11
    j .L_epi
.L_path_regrow:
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
    slli t0, s0, 2
    mv t1, s0
    ble s0, s3, .L_p3_mink2
    mv t1, s3
.L_p3_mink2:
    add t1, s3, t1
    slli t1, t1, 3
    add t2, t0, t1
    addi t2, t2, 23
    andi s11, t2, -16
    sub sp, sp, s11
    add a3, sp, t0
    lla t6, .L_dt_next_p
    sw t6, 0(a3)
    sw zero, 4(a3)
    mv t0, sp
    srli t1, s0, 3
    beqz t1, .L_dtr_t
.L_dtr_8:
    sw a3, 0(t0)
    sw a3, 4(t0)
    sw a3, 8(t0)
    sw a3, 12(t0)
    sw a3, 16(t0)
    sw a3, 20(t0)
    sw a3, 24(t0)
    sw a3, 28(t0)
    addi t0, t0, 32
    addi t1, t1, -1
    bnez t1, .L_dtr_8
.L_dtr_t:
    andi t1, s0, 7
    beqz t1, .L_dtr_done
.L_dtr_1:
    sw a3, 0(t0)
    addi t0, t0, 4
    addi t1, t1, -1
    bnez t1, .L_dtr_1
.L_dtr_done:
    addi t5, a3, 8
    mv t2, s9
    mv t3, s7
    mv t4, s10
    slli t0, s3, 2
    add a2, s9, t0
    addi a2, a2, -12
    lw a4, 0(s9)
    slli t0, a4, 2
    add t0, sp, t0
    sw t5, 0(t0)
    lla a6, .L_dt_s0
    addi a7, a6, 580
    mv s7, t6
    li s9, 29
.L_dtb_4:
    bgeu t2, a2, .L_dtb_tail
    lw t0, 0(t2)
    lw t1, 12(t2)
    bne t0, t1, .L_dtb_slow4
    beq t0, a4, .L_dtb_go4
    jal a3, .L_dtb_flush
.L_dtb_go4:
    lw t0, 0(t3)
    flw f31, 0(t4)
    bltu t0, s9, .L_dtbg0_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbg0_st
.L_dtbg0_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbg0_st:
    sw t0, 0(t5)
    fsw f31, 4(t5)
    lw t0, 4(t3)
    flw f31, 4(t4)
    bltu t0, s9, .L_dtbg1_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbg1_st
.L_dtbg1_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbg1_st:
    sw t0, 8(t5)
    fsw f31, 12(t5)
    lw t0, 8(t3)
    flw f31, 8(t4)
    bltu t0, s9, .L_dtbg2_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbg2_st
.L_dtbg2_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbg2_st:
    sw t0, 16(t5)
    fsw f31, 20(t5)
    lw t0, 12(t3)
    flw f31, 12(t4)
    bltu t0, s9, .L_dtbg3_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbg3_st
.L_dtbg3_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbg3_st:
    sw t0, 24(t5)
    fsw f31, 28(t5)
    addi t2, t2, 16
    addi t3, t3, 16
    addi t4, t4, 16
    addi t5, t5, 32
    j .L_dtb_4
.L_dtb_slow4:
    beq t0, a4, .L_dtbs_0
    jal a3, .L_dtb_flush
.L_dtbs_0:
    lw t0, 0(t3)
    flw f31, 0(t4)
    bltu t0, s9, .L_dtbs0_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbs0_st
.L_dtbs0_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbs0_st:
    sw t0, 0(t5)
    fsw f31, 4(t5)
    addi t5, t5, 8
    lw t0, 4(t2)
    beq t0, a4, .L_dtbs_1
    jal a3, .L_dtb_flush
.L_dtbs_1:
    lw t0, 4(t3)
    flw f31, 4(t4)
    bltu t0, s9, .L_dtbs1_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbs1_st
.L_dtbs1_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbs1_st:
    sw t0, 0(t5)
    fsw f31, 4(t5)
    addi t5, t5, 8
    lw t0, 8(t2)
    beq t0, a4, .L_dtbs_2
    jal a3, .L_dtb_flush
.L_dtbs_2:
    lw t0, 8(t3)
    flw f31, 8(t4)
    bltu t0, s9, .L_dtbs2_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbs2_st
.L_dtbs2_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbs2_st:
    sw t0, 0(t5)
    fsw f31, 4(t5)
    addi t5, t5, 8
    lw t0, 12(t2)
    beq t0, a4, .L_dtbs_3
    jal a3, .L_dtb_flush
.L_dtbs_3:
    lw t0, 12(t3)
    flw f31, 12(t4)
    bltu t0, s9, .L_dtbs3_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbs3_st
.L_dtbs3_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbs3_st:
    sw t0, 0(t5)
    fsw f31, 4(t5)
    addi t5, t5, 8
    addi t2, t2, 16
    addi t3, t3, 16
    addi t4, t4, 16
    j .L_dtb_4
.L_dtb_tail:
    addi a2, a2, 12
    beq t2, a2, .L_dtb_fin
.L_dtb_t1:
    lw t0, 0(t2)
    beq t0, a4, .L_dtbt_go
    jal a3, .L_dtb_flush
.L_dtbt_go:
    lw t0, 0(t3)
    flw f31, 0(t4)
    bltu t0, s9, .L_dtbt_lt
    addi t0, t0, -29
    slli t1, t0, 5
    slli t0, t0, 2
    sub t0, t1, t0
    add t0, a7, t0
    j .L_dtbt_st
.L_dtbt_lt:
    slli t1, t0, 4
    slli t0, t0, 2
    add t0, t0, t1
    add t0, a6, t0
.L_dtbt_st:
    sw t0, 0(t5)
    fsw f31, 4(t5)
    addi t2, t2, 4
    addi t3, t3, 4
    addi t4, t4, 4
    addi t5, t5, 8
    bne t2, a2, .L_dtb_t1
.L_dtb_fin:
    sw s7, 0(t5)
    sw zero, 4(t5)
    j .L_dtb_done
.L_dtb_flush:
    sw s7, 0(t5)
    sw zero, 4(t5)
    addi t5, t5, 8
    mv a4, t0
    slli t6, t0, 2
    add t6, sp, t6
    sw t5, 0(t6)
    jr a3
.L_dtb_done:
    slli s1, s1, 2
    mul t0, s8, s1
    add s7, a1, t0
    slli t0, s2, 2
    add a5, s4, t0
    sub s3, s5, s4
    addi s0, a5, -32
    addi s2, a5, -16
    mv a0, a1
    srli t0, s1, 2
    addi t1, t0, -1
    slli t1, t1, 2
    lla a6, .L_dt_z0
    sub a6, a6, t1
    li t1, 29
    ble t0, t1, .L_dt_kreg_ok
    mv t0, t1
.L_dt_kreg_ok:
    addi t0, t0, -1
    slli t0, t0, 2
    lla a7, .L_dt_st0
    sub a7, a7, t0
.L_dt_row:
    lw t0, 0(s4)
    mul a4, t0, s1
    add a4, a1, a4
    addi s4, s4, 4
.L_dt_adv8:
    bgt s4, s0, .L_dt_adv4
    lw t5, 28(s4)
    bne t5, t0, .L_dt_adv4
    addi s4, s4, 32
    j .L_dt_adv8
.L_dt_adv4:
    bgt s4, s2, .L_dt_adv1
    lw t5, 12(s4)
    bne t5, t0, .L_dt_adv1
    addi s4, s4, 16
    j .L_dt_adv4
.L_dt_adv1:
    beq s4, a5, .L_dt_got
    lw t5, 0(s4)
    bne t5, t0, .L_dt_got
.L_dt_adv1_in:
    addi s4, s4, 4
    beq s4, a5, .L_dt_got
    lw t5, 0(s4)
    beq t5, t0, .L_dt_adv1_in
.L_dt_got:
    add s8, s4, s3
    bgeu a0, a4, .L_dt_zregs
    addi t1, a4, -64
    bgtu a0, t1, .L_dtz_z4c
.L_dtz_z16:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    sw zero, 16(a0)
    sw zero, 20(a0)
    sw zero, 24(a0)
    sw zero, 28(a0)
    sw zero, 32(a0)
    sw zero, 36(a0)
    sw zero, 40(a0)
    sw zero, 44(a0)
    sw zero, 48(a0)
    sw zero, 52(a0)
    sw zero, 56(a0)
    sw zero, 60(a0)
    addi a0, a0, 64
    bleu a0, t1, .L_dtz_z16
.L_dtz_z4c:
    beq a0, a4, .L_dt_zregs
    addi t1, a4, -16
    bgtu a0, t1, .L_dtz_z1
.L_dtz_z4:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    addi a0, a0, 16
    bleu a0, t1, .L_dtz_z4
    beq a0, a4, .L_dt_zregs
.L_dtz_z1:
    sw zero, 0(a0)
    addi a0, a0, 4
    bne a0, a4, .L_dtz_z1
.L_dt_zregs:
    jr a6
.L_dt_zm32:
    sw zero, 124(a4)
.L_dt_zm31:
    sw zero, 120(a4)
.L_dt_zm30:
    sw zero, 116(a4)
.L_dt_z28:
    fmv.w.x f28, zero
.L_dt_z27:
    fmv.w.x f27, zero
.L_dt_z26:
    fmv.w.x f26, zero
.L_dt_z25:
    fmv.w.x f25, zero
.L_dt_z24:
    fmv.w.x f24, zero
.L_dt_z23:
    fmv.w.x f23, zero
.L_dt_z22:
    fmv.w.x f22, zero
.L_dt_z21:
    fmv.w.x f21, zero
.L_dt_z20:
    fmv.w.x f20, zero
.L_dt_z19:
    fmv.w.x f19, zero
.L_dt_z18:
    fmv.w.x f18, zero
.L_dt_z17:
    fmv.w.x f17, zero
.L_dt_z16:
    fmv.w.x f16, zero
.L_dt_z15:
    fmv.w.x f15, zero
.L_dt_z14:
    fmv.w.x f14, zero
.L_dt_z13:
    fmv.w.x f13, zero
.L_dt_z12:
    fmv.w.x f12, zero
.L_dt_z11:
    fmv.w.x f11, zero
.L_dt_z10:
    fmv.w.x f10, zero
.L_dt_z9:
    fmv.w.x f9, zero
.L_dt_z8:
    fmv.w.x f8, zero
.L_dt_z7:
    fmv.w.x f7, zero
.L_dt_z6:
    fmv.w.x f6, zero
.L_dt_z5:
    fmv.w.x f5, zero
.L_dt_z4:
    fmv.w.x f4, zero
.L_dt_z3:
    fmv.w.x f3, zero
.L_dt_z2:
    fmv.w.x f2, zero
.L_dt_z1:
    fmv.w.x f1, zero
.L_dt_z0:
    fmv.w.x f0, zero
.L_dt_p:
    lw t1, 0(s5)
    flw f30, 0(s6)
    slli t1, t1, 2
    add t1, sp, t1
    lw t4, 0(t1)
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_next_p:
    addi s5, s5, 4
    addi s6, s6, 4
    bne s5, s8, .L_dt_p
    jr a7
.L_dt_st28:
    fsw f28, 112(a4)
.L_dt_st27:
    fsw f27, 108(a4)
.L_dt_st26:
    fsw f26, 104(a4)
.L_dt_st25:
    fsw f25, 100(a4)
.L_dt_st24:
    fsw f24, 96(a4)
.L_dt_st23:
    fsw f23, 92(a4)
.L_dt_st22:
    fsw f22, 88(a4)
.L_dt_st21:
    fsw f21, 84(a4)
.L_dt_st20:
    fsw f20, 80(a4)
.L_dt_st19:
    fsw f19, 76(a4)
.L_dt_st18:
    fsw f18, 72(a4)
.L_dt_st17:
    fsw f17, 68(a4)
.L_dt_st16:
    fsw f16, 64(a4)
.L_dt_st15:
    fsw f15, 60(a4)
.L_dt_st14:
    fsw f14, 56(a4)
.L_dt_st13:
    fsw f13, 52(a4)
.L_dt_st12:
    fsw f12, 48(a4)
.L_dt_st11:
    fsw f11, 44(a4)
.L_dt_st10:
    fsw f10, 40(a4)
.L_dt_st9:
    fsw f9, 36(a4)
.L_dt_st8:
    fsw f8, 32(a4)
.L_dt_st7:
    fsw f7, 28(a4)
.L_dt_st6:
    fsw f6, 24(a4)
.L_dt_st5:
    fsw f5, 20(a4)
.L_dt_st4:
    fsw f4, 16(a4)
.L_dt_st3:
    fsw f3, 12(a4)
.L_dt_st2:
    fsw f2, 8(a4)
.L_dt_st1:
    fsw f1, 4(a4)
.L_dt_st0:
    fsw f0, 0(a4)
    add a0, a4, s1
    bne s4, a5, .L_dt_row
    beq a0, s7, .L_dt_fin
    addi t1, s7, -64
    bgtu a0, t1, .L_dtt_z4c
.L_dtt_z16:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    sw zero, 16(a0)
    sw zero, 20(a0)
    sw zero, 24(a0)
    sw zero, 28(a0)
    sw zero, 32(a0)
    sw zero, 36(a0)
    sw zero, 40(a0)
    sw zero, 44(a0)
    sw zero, 48(a0)
    sw zero, 52(a0)
    sw zero, 56(a0)
    sw zero, 60(a0)
    addi a0, a0, 64
    bleu a0, t1, .L_dtt_z16
.L_dtt_z4c:
    beq a0, s7, .L_dt_fin
    addi t1, s7, -16
    bgtu a0, t1, .L_dtt_z1
.L_dtt_z4:
    sw zero, 0(a0)
    sw zero, 4(a0)
    sw zero, 8(a0)
    sw zero, 12(a0)
    addi a0, a0, 16
    bleu a0, t1, .L_dtt_z4
    beq a0, s7, .L_dt_fin
.L_dtt_z1:
    sw zero, 0(a0)
    addi a0, a0, 4
    bne a0, s7, .L_dtt_z1
.L_dt_fin:
    add sp, sp, s11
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
    j .L_epi
.L_dt_s0:
    fmadd.s f0, f30, f31, f0
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s1:
    fmadd.s f1, f30, f31, f1
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s2:
    fmadd.s f2, f30, f31, f2
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s3:
    fmadd.s f3, f30, f31, f3
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s4:
    fmadd.s f4, f30, f31, f4
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s5:
    fmadd.s f5, f30, f31, f5
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s6:
    fmadd.s f6, f30, f31, f6
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s7:
    fmadd.s f7, f30, f31, f7
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s8:
    fmadd.s f8, f30, f31, f8
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s9:
    fmadd.s f9, f30, f31, f9
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s10:
    fmadd.s f10, f30, f31, f10
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s11:
    fmadd.s f11, f30, f31, f11
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s12:
    fmadd.s f12, f30, f31, f12
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s13:
    fmadd.s f13, f30, f31, f13
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s14:
    fmadd.s f14, f30, f31, f14
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s15:
    fmadd.s f15, f30, f31, f15
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s16:
    fmadd.s f16, f30, f31, f16
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s17:
    fmadd.s f17, f30, f31, f17
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s18:
    fmadd.s f18, f30, f31, f18
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s19:
    fmadd.s f19, f30, f31, f19
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s20:
    fmadd.s f20, f30, f31, f20
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s21:
    fmadd.s f21, f30, f31, f21
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s22:
    fmadd.s f22, f30, f31, f22
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s23:
    fmadd.s f23, f30, f31, f23
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s24:
    fmadd.s f24, f30, f31, f24
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s25:
    fmadd.s f25, f30, f31, f25
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s26:
    fmadd.s f26, f30, f31, f26
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s27:
    fmadd.s f27, f30, f31, f27
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s28:
    fmadd.s f28, f30, f31, f28
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s29:
    flw f29, 116(a4)
    fmadd.s f29, f30, f31, f29
    fsw f29, 116(a4)
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s30:
    flw f29, 120(a4)
    fmadd.s f29, f30, f31, f29
    fsw f29, 120(a4)
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_dt_s31:
    flw f29, 124(a4)
    fmadd.s f29, f30, f31, f29
    fsw f29, 124(a4)
    lw t0, 0(t4)
    flw f31, 4(t4)
    addi t4, t4, 8
    jr t0
.L_chk_p0a:
    lw t1, 4(a0)
    addi t0, t1, -2
    bnez t0, .L_p0_main
    lw t4, 16(a0)
    bne t4, t1, .L_p0_main
    lw t3, 12(a0)
    addi t0, t3, -6
    bnez t0, .L_p0_main
    addi a3, a0, 20
    lw t1, 72(a3)
    bnez t1, .L_p0_main
    lw t1, 76(a3)
    addi t1, t1, -1
    bnez t1, .L_p0_main
    flw ft2, 88(a3)
    flw ft3, 92(a3)
    lw t0, 0(a0)
    mv t6, a1
    slli t0, t0, 2
    add t0, a1, t0
    addi t2, t0, -4
.L_s2_zv2:
    sw zero, 0(t6)
    sw zero, 4(t6)
    addi t6, t6, 8
    bltu t6, t2, .L_s2_zv2
.L_s2_zvt:
    beq t6, t0, .L_s2_zd
    sw zero, 0(t6)
    addi t6, t6, 4
    j .L_s2_zvt
.L_s2_zd:
    addi t5, a3, 24
.L_s2_a:
    lw t0, 0(a3)
    lw t1, 24(a3)
    flw fa0, 48(a3)
    slli t0, t0, 2
    add t0, a1, t0
    flw ft1, 0(t0)
    beqz t1, .L_s2_b0
    fmadd.s ft1, fa0, ft3, ft1
    j .L_s2_st
.L_s2_b0:
    fmadd.s ft1, fa0, ft2, ft1
.L_s2_st:
    fsw ft1, 0(t0)
    addi a3, a3, 4
    bne a3, t5, .L_s2_a
    ret
.L_p0_main:
    j .L_main
.L_chk_tiny:
    lw t4, 16(a0)
    li t5, 6
    bgt t4, t5, .L_p0_main
    lw t0, 0(a0)
    lw t3, 12(a0)
    mul t5, t0, t2
    beqz t5, .L_t_ret
    mv t6, a1
    slli t5, t5, 2
    add t5, a1, t5
.L_t_zero:
    sw zero, 0(t6)
    addi t6, t6, 4
    bne t6, t5, .L_t_zero
    beqz t3, .L_t_ret
    beqz t4, .L_t_ret
    addi a3, a0, 20
    slli t5, t3, 2
    add a4, a3, t5
    add a5, a4, t5
    add a6, a5, t5
    slli t1, t4, 2
    add a7, a6, t1
    add t6, a7, t1
    slli a0, t2, 2
    add t5, a3, t5
.L_t_p:
    lw t0, 0(a3)
    lw t2, 0(a4)
    flw fa0, 0(a5)
    mul t0, t0, a0
    add t0, a1, t0
    li t3, 0
.L_t_q:
    add t4, a6, t3
    lw a2, 0(t4)
    bgt a2, t2, .L_t_pn
    bne a2, t2, .L_t_qn
    add t4, a7, t3
    lw a2, 0(t4)
    add t4, t6, t3
    flw ft0, 0(t4)
    slli a2, a2, 2
    add a2, t0, a2
    flw ft1, 0(a2)
    fmadd.s ft1, fa0, ft0, ft1
    fsw ft1, 0(a2)
.L_t_qn:
    addi t3, t3, 4
    bne t3, t1, .L_t_q
.L_t_pn:
    addi a3, a3, 4
    addi a4, a4, 4
    addi a5, a5, 4
    bne a3, t5, .L_t_p
.L_t_ret:
    ret
.L_z_empty:
    mul t0, s8, s1
    mv t1, a1
    beqz t0, .L_ze_done
    slli t0, t0, 2
    add t0, a1, t0
.L_ze_lp:
    sw zero, 0(t1)
    addi t1, t1, 4
    bne t1, t0, .L_ze_lp
.L_ze_done:
    j .L_epi
