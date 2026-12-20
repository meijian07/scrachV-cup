/* conv2d baseline：直接滑窗卷积（SAME padding、stride=1、K∈{3,5}），FP32。
 *
 * ABI 与平台一致（裸机 ABI，见平台 docs/08）：
 *   a0 -> 输入张量：
 *         头部 6 个 int32 = [batch, H, W, Cin, Cout, K]
 *         ++ 特征图 batch·H·W·Cin 个 float，按 [b][h][w][c] 排布（通道在最内层）
 *         ++ 权重   Cout·Cin·K·K 个 float，按 [oc][c][kh][kw] 排布（OIHW）
 *   a1 -> 输出 batch·Cout·H·W 个 float，按 [b][oc][oh][ow] 排布
 *   a2 = batch·H·W·Cin（本题形状从头部读，不用这个标量）
 *
 * 为了让循环体一眼能看懂，下面把三段裸内存直接当成多维数组：
 * 用 C99「指向变长数组的指针」标出各维，维度值都是运行时从头部读出来的。
 *
 * 编译（和平台评测同一套）：
 *   clang --target=riscv32-linux-gnu -march=rv32imf -mabi=ilp32 -O2 -S \
 *         -o conv2d_baseline.s conv2d_baseline.c
 */

/* i 是否落在 [0, n) 内。写成无符号比较，负数也会被一次挡掉。 */
static int in_range(int i, int n)
{
    return (unsigned)i < (unsigned)n;
}

void cnn_entry(const void *vin, void *vout, int scale)
{
    (void)scale;
    const int *hdr = (const int *)vin;
    const int batch = hdr[0], H = hdr[1], W = hdr[2];
    const int Cin = hdr[3], Cout = hdr[4], K = hdr[5];
    const int pad = K / 2;

    /* 特征图：[b][h][w][c] */
    const float (*feat)[H][W][Cin] =
        (const float (*)[H][W][Cin])(hdr + 6);
    /* 权重紧跟在特征图后面：[oc][c][kh][kw] */
    const float (*wt)[Cin][K][K] =
        (const float (*)[Cin][K][K])(hdr + 6 + batch * H * W * Cin);
    /* 输出：[b][oc][oh][ow] */
    float (*out)[Cout][H][W] = (float (*)[Cout][H][W])vout;

    for (int b = 0; b < batch; b++) {
        const float (*fb)[W][Cin] = feat[b]; /* 本 batch 的特征图 */
        float (*ob)[H][W] = out[b];          /* 本 batch 的输出 */

        for (int oc = 0; oc < Cout; oc++) {
            const float (*woc)[K][K] = wt[oc]; /* 本输出通道的卷积核 */

            for (int oh = 0; oh < H; oh++) {
                for (int ow = 0; ow < W; ow++) {
                    float acc = 0.0f;

                    for (int c = 0; c < Cin; c++) {
                        for (int kh = 0; kh < K; kh++) {
                            const int ih = oh - pad + kh;
                            if (!in_range(ih, H))
                                continue;
                            for (int kw = 0; kw < K; kw++) {
                                const int iw = ow - pad + kw;
                                if (!in_range(iw, W))
                                    continue;
                                acc += fb[ih][iw][c] * woc[c][kh][kw];
                            }
                        }
                    }

                    ob[oc][oh][ow] = acc;
                }
            }
        }
    }
}
