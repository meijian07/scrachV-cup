# Stage 2 全范围随机压测与引擎分发审计报告

生成时间: 2026-12-19 14:09:59

## FWHT（共 30 例）
- **Stage 2 (`out/`)**: 28/30 PASS | 最差精度占用 `71.1% tol` (`N=16384_mixed`, `max_err=1.95e-03 (71.1% tol)`) | geomean=`6758.1`
- **Round 6 (`bak_r6/`)**: 28/30 PASS | 最差精度占用 `71.1% tol` (`N=16384_mixed`, `max_err=1.95e-03 (71.1% tol)`) | geomean=`6775.7`
- **头对头对比 (`out/` vs `bak_r6/`)**: Stage2 胜 `6` / R6 胜 `0` / 平 `22`
- **[FAIL] Stage 2 失败用例 (2)**:
  - `N=32768_mixed`: idx 27253: got -0.436523, exp -0.438232, err=1.709e-03 > tol=1.044e-03 (cost=873269, -1.0% tol)
  - `N=65536_mixed`: idx 5759: got 15.2471, exp 15.2443, err=2.808e-03 > tol=2.524e-03 (cost=1877935, -1.0% tol)
- **[FAIL] Round 6 失败用例 (2)**:
  - `N=32768_mixed`: idx 27253: got -0.436523, exp -0.438232, err=1.709e-03 > tol=1.044e-03 (cost=887532, -1.0% tol)
  - `N=65536_mixed`: idx 5759: got 15.2471, exp 15.2443, err=2.808e-03 > tol=2.524e-03 (cost=1882861, -1.0% tol)

## Conv2D（共 134 例）
- **Stage 2 (`out/`)**: 123/134 PASS | 最差精度占用 `51.7% tol` (`wstress_wide_3_1x16x16_c6->6_k3`, `max_err=4.88e-04 (51.7% tol)`) | geomean=`43852.1`
- **Round 6 (`bak_r6/`)**: 120/134 PASS | 最差精度占用 `15.4% tol` (`cur_1x16x16_c5->7_k3`, `max_err=1.78e-05 (15.4% tol)`) | geomean=`46697.6`
- **头对头对比 (`out/` vs `bak_r6/`)**: Stage2 胜 `78` / R6 胜 `42` / 平 `0`
- **[FAIL] Stage 2 失败用例 (11)**:
  - `wstress_wide_0_1x16x16_c4->8_k3`: idx 11: got -3.21931, exp -3.21826, err=1.057e-03 > tol=4.218e-04 (cost=99318, -1.0% tol)
  - `wstress_cancel_0_1x16x16_c4->8_k3`: idx 43: got -0.585083, exp -0.584808, err=2.747e-04 > tol=1.585e-04 (cost=99318, -1.0% tol)
  - `wstress_wide_1_1x16x16_c8->4_k3`: idx 80: got 2.77051, exp 2.77095, err=4.418e-04 > tol=3.771e-04 (cost=112594, -1.0% tol)
  - `wstress_cancel_1_1x16x16_c8->4_k3`: idx 9: got 0.183594, exp 0.183258, err=3.357e-04 > tol=1.183e-04 (cost=112594, -1.0% tol)
  - `wstress_wide_2_1x16x16_c5->8_k3`: idx 5: got -0.244293, exp -0.24459, err=2.972e-04 > tol=1.245e-04 (cost=117388, -1.0% tol)
  - `wstress_cancel_2_1x16x16_c5->8_k3`: idx 159: got 4.16064, exp 4.16121, err=5.646e-04 > tol=5.161e-04 (cost=117388, -1.0% tol)
  - `wstress_cancel_3_1x16x16_c6->6_k3`: idx 354: got -2.39582, exp -2.39547, err=3.476e-04 > tol=3.395e-04 (cost=126008, -1.0% tol)
  - `wstress_wide_8_1x16x16_c5->7_k3`: idx 15: got -0.42749, exp -0.431619, err=4.129e-03 > tol=1.432e-04 (cost=121096, -1.0% tol)
  - `wstress_cancel_8_1x16x16_c5->7_k3`: idx 111: got 1.43213, exp 1.43082, err=1.312e-03 > tol=2.431e-04 (cost=121096, -1.0% tol)
  - `wstress_wide_9_1x16x16_c6->7_k3`: idx 252: got 58.4258, exp 58.4197, err=6.115e-03 > tol=5.942e-03 (cost=137770, -1.0% tol)
  - `wstress_cancel_9_1x16x16_c6->7_k3`: idx 4: got -0.509804, exp -0.509987, err=1.831e-04 > tol=1.510e-04 (cost=137770, -1.0% tol)
- **[FAIL] Round 6 失败用例 (14)**:
  - `wstress_wide_0_1x16x16_c4->8_k3`: idx 11: got -3.21931, exp -3.21826, err=1.057e-03 > tol=4.218e-04 (cost=100728, -1.0% tol)
  - `wstress_cancel_0_1x16x16_c4->8_k3`: idx 43: got -0.585083, exp -0.584808, err=2.747e-04 > tol=1.585e-04 (cost=100728, -1.0% tol)
  - `wstress_wide_1_1x16x16_c8->4_k3`: idx 80: got 2.77051, exp 2.77095, err=4.418e-04 > tol=3.771e-04 (cost=113489, -1.0% tol)
  - `wstress_cancel_1_1x16x16_c8->4_k3`: idx 9: got 0.183594, exp 0.183258, err=3.357e-04 > tol=1.183e-04 (cost=113489, -1.0% tol)
  - `wstress_wide_2_1x16x16_c5->8_k3`: idx 5: got -0.244293, exp -0.24459, err=2.972e-04 > tol=1.245e-04 (cost=117342, -1.0% tol)
  - `wstress_cancel_2_1x16x16_c5->8_k3`: idx 159: got 4.16064, exp 4.16121, err=5.646e-04 > tol=5.161e-04 (cost=117342, -1.0% tol)
  - `wstress_wide_3_1x16x16_c6->6_k3`: idx 4: got -0.470596, exp -0.470386, err=2.104e-04 > tol=1.470e-04 (cost=132249, -1.0% tol)
  - `wstress_cancel_3_1x16x16_c6->6_k3`: idx 14: got 0.0537109, exp 0.0539932, err=2.823e-04 > tol=1.054e-04 (cost=132249, -1.0% tol)
  - `wstress_wide_4_1x16x16_c7->5_k3`: idx 7: got 3.99512, exp 3.99212, err=2.996e-03 > tol=4.992e-04 (cost=143501, -1.0% tol)
  - `wstress_cancel_4_1x16x16_c7->5_k3`: idx 144: got 0.738068, exp 0.738319, err=2.518e-04 > tol=1.738e-04 (cost=143501, -1.0% tol)
  - `wstress_wide_8_1x16x16_c5->7_k3`: idx 15: got -0.42749, exp -0.431619, err=4.129e-03 > tol=1.432e-04 (cost=120557, -1.0% tol)
  - `wstress_cancel_8_1x16x16_c5->7_k3`: idx 111: got 1.43213, exp 1.43082, err=1.312e-03 > tol=2.431e-04 (cost=120557, -1.0% tol)
  - `wstress_wide_9_1x16x16_c6->7_k3`: idx 252: got 58.4258, exp 58.4197, err=6.115e-03 > tol=5.942e-03 (cost=137246, -1.0% tol)
  - `wstress_cancel_9_1x16x16_c6->7_k3`: idx 4: got -0.509804, exp -0.509987, err=1.831e-04 > tol=1.510e-04 (cost=137246, -1.0% tol)
- **R6 领先幅度最大的前 5 例**:
  - `rnd_1x10x5_c8->4_k3`: S2=`24808` vs R6=`21994` (R6 快 `11.34%`)
  - `rnd_2x9x5_c4->6_k3`: S2=`33149` vs R6=`30255` (R6 快 `8.73%`)
  - `cur_8x4x4_c2->4_k3`: S2=`17115` vs R6=`15806` (R6 快 `7.65%`)
  - `cur_1x23x5_c2->4_k3`: S2=`15152` vs R6=`14637` (R6 快 `3.40%`)
  - `rnd_3x1x48_c3->2_k5`: S2=`12249` vs R6=`12138` (R6 快 `0.91%`)

### Conv2D 分发偏差审计（抽样 60 例，阈值 `> 1%` 且差值 `> 100`）
- 无超过 1% 的分发偏差！

## SpGEMM（共 100 例）
- **Stage 2 (`out/`)**: 100/100 PASS | 最差精度占用 `0.3% tol` (`str_skewed_10_96x128x32_1100+500`, `max_err=3.13e-07 (0.3% tol)`) | geomean=`34912.8`
- **Round 6 (`bak_r6/`)**: 100/100 PASS | 最差精度占用 `0.3% tol` (`str_skewed_10_96x128x32_1100+500`, `max_err=3.13e-07 (0.3% tol)`) | geomean=`35132.7`
- **头对头对比 (`out/` vs `bak_r6/`)**: Stage2 胜 `89` / R6 胜 `11` / 平 `0`
- **R6 领先幅度最大的前 5 例**:
  - `rnd_3_512x96x6_3884+66`: S2=`93606` vs R6=`85742` (R6 快 `8.40%`)
  - `rnd_6_170x192x12_1226+157`: S2=`35030` vs R6=`33567` (R6 快 `4.18%`)
  - `rnd_57_96x64x8_472+34`: S2=`11558` vs R6=`11222` (R6 快 `2.91%`)
  - `rnd_26_512x64x8_3915+65`: S2=`103194` vs R6=`101120` (R6 快 `2.01%`)
  - `rnd_47_170x32x16_640+23`: S2=`19482` vs R6=`19178` (R6 快 `1.56%`)

### SpGEMM 分发偏差审计（抽样 60 例，阈值 `> 1%` 且差值 `> 100`）
- `rnd_57_96x64x8_472+34`: 默认=`11558` vs 最优 `Path2A`=`11195`（差距 **`3.14%`**）
- `rnd_47_170x32x16_640+23`: 默认=`19482` vs 最优 `Path2A`=`19151`（差距 **`1.70%`**）
- `rnd_55_64x384x16_1399+225`: 默认=`35058` vs 最优 `Path2B`=`34517`（差距 **`1.54%`**）
- `rnd_10_128x48x8_287+53`: 默认=`10670` vs 最优 `Path2A`=`10552`（差距 **`1.11%`**）
- `rnd_16_192x96x6_1175+74`: 默认=`28703` vs 最优 `Path2A`=`28400`（差距 **`1.06%`**）

总耗时: `77.5s`