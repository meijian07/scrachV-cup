/* spgemm baseline：COO 稀疏矩阵乘（SpGEMM），FP32。
 *
 * ABI 与平台一致（裸机 ABI，见平台 docs/08）：
 *   a0 -> 输入张量：
 *         头部 5 个 int32 = [M, K, N, nnzA, nnzB]
 *         ++ A 的 rowA[nnzA]、colA[nnzA]（int32）与 valA[nnzA]（float32）
 *         ++ B 的 rowB[nnzB]、colB[nnzB]（int32）与 valB[nnzB]（float32）
 *   a1 -> 输出 M·N 个 float32，按 [i][j] 行主序
 *   a2 = nnzA + nnzB（本题形状从头部读，不用这个标量）
 *
 * 为了让循环体一眼能看懂，下面把裸内存直接当成二维数组：用 C99
 * 「指向变长数组的指针」标出输出的一行，维度值运行时从头部读出。
 *
 * 做法：先把 B 按行聚成 CSR（行内保持输入顺序），再让 A 的每个非零元
 * 沿 B 的第 k 行散射累加。尺寸无关：形状全部从输入头读取。
 *
 * 编译（和平台评测同一套）：
 *   clang --target=riscv32-linux-gnu -march=rv32imf -mabi=ilp32 -O2 -fno-builtin -S \
 *         -o spgemm_baseline.s spgemm_baseline.c
 *
 * -fno-builtin 不能省：开 -O2 后编译器会把清零/拷贝循环改写成对
 * memset/memcpy 的调用，而平台链接用 -nostdlib、不带 libc，会报
 * undefined symbol: memcpy / memset。
 */

void cnn_entry(const void *vin, void *vout, int scale)
{
    (void)scale;
    const int *hdr = (const int *)vin;
    const int M = hdr[0], K = hdr[1], N = hdr[2];
    const int nnzA = hdr[3], nnzB = hdr[4];

    /* 输入的三段：A 的三元组在前，B 的紧跟在后面。 */
    const int *rowA = hdr + 5;
    const int *colA = rowA + nnzA;
    const float *valA = (const float *)(colA + nnzA);
    const int *rowB = (const int *)(valA + nnzA);
    const int *colB = rowB + nnzB;
    const float *valB = (const float *)(colB + nnzB);

    /* 输出：[i][j] 行主序 */
    float (*out)[N] = (float (*)[N])vout;

    /* 1) B 转 CSR：先数每行有多少个非零元，再做前缀和。 */
    int rowptr[K + 1];
    for (int k = 0; k <= K; k++)
        rowptr[k] = 0;
    for (int q = 0; q < nnzB; q++)
        rowptr[rowB[q] + 1]++;
    for (int k = 0; k < K; k++)
        rowptr[k + 1] += rowptr[k];

    /* 2) 把 B 的非零元按行装进 CSR 的值/列号数组（行内保持输入顺序）。 */
    int pos[K];
    for (int k = 0; k < K; k++)
        pos[k] = rowptr[k];
    int bcol[nnzB];
    float bval[nnzB];
    for (int q = 0; q < nnzB; q++) {
        int k = rowB[q];
        int d = pos[k]++;
        bcol[d] = colB[q];
        bval[d] = valB[q];
    }

    /* 3) 输出清零。 */
    for (int i = 0; i < M * N; i++)
        ((float *)vout)[i] = 0.0f;

    /* 4) C[i][j] += A[i][k] * B[k][j]：对 A 的每个非零元散射。 */
    for (int p = 0; p < nnzA; p++) {
        const int i = rowA[p], k = colA[p];
        const float a = valA[p];
        for (int q = rowptr[k]; q < rowptr[k + 1]; q++)
            out[i][bcol[q]] += a * bval[q];
    }
}
