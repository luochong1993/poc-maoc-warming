# Stage 3 报告（2026-11-25，Asia/Shanghai，UTC+8）

已落实父代理/用户科学决定。旧稿只读；输出仅在 `/workspace/topic2_POC_MAOC/revision_2026-11-25/`。无 Drive 上传、投稿、外发。使用锁定环境 `env/.venv`。未把烟雾测试指标或全球损失当作结论。全部数字来自脚本。

---

## 决定落实

1. **主分析样本** = 精确 1e-6 身份、矿质 0–30 cm。源表 `observations/sun_high_quality_mineral_0_30_assigned_at_1e-6.csv`（3272 行 / 1961 点 / 469 文献）。主规则 2829 行仅作敏感性子集列 `in_sensitivity_1e-3_unambiguous`，不进主训练。
2. **深度**：无独立 15–30 cm 层模型。训练目标是观测区间平均浓度；预测对 0–5 / 5–15 / 15–30 cm 分别做区间平均，再用层 BD 与 cfvo 积分到 0–30 cm。0–30 整层记录按区间平均处理，不当作 22.5 cm 点浓度。观测端真正 15–30 cm 一类区间仍只有 5 行 / 1 篇文献。
3. **14C**：本轮未拟合 tau，未填数年–数百年，未给 POC/MAOC 接力年份。已合法锁定 IntCal20 / SHCal20（0–55000 cal BP）与 Hua 1941–2019；Hua 不得在 2019 后常数外延。
4. **BCC 不排除**。Sun 表 pH/CS/BD/HM 不称实测，不进入主特征。

训练前发现并已修复：Stage 2 的 1e-6 导出表把 `MAOC_g_kg` 留成了 1e-3 分配值，导致仅在 1e-6 下成立的 443 行 MAOC 为空。现已按 `exact_1e-6_maoc_src_row` 从原 MAOC 表回填，质量平衡最大相对误差仍为 6.28e-9。身份行数未改。

---

## A. 冻结的训练协变量

方案：`covariates/predictor_schema.json`

**主特征（同源，不混 Sun 表）**

- 气候（WorldClim 2.1 / topic1 0.5° 基线 1970–2000）：MAT, DTR, TSEAS, MAP, PSEAS, PET
- 水分亏缺 = PET − MAP（mm/yr，正值为亏缺）
- AI = MAP/PET，**仅 PET>1**；否则不用（PET=0 时基线 AI 等于 MAP，不是干旱指数）
- 高程 elev
- SoilGrids 2.0 三层区间加权：pH(H2O)、BD、cfvo、clay、silt、sand、CS（与 0.5° 预测栅格同一套 5 km 层；单位 pH=raw/10，BD=raw/100 g/cm³，cfvo=raw/10 vol%，质地=raw/10%）
- 深度区间：depth_top_cm, depth_bot_cm, thickness_cm
- 分类：method、landcover（表内植被类型）

**明确不进主模型**：Sun 表 pH/CS/BD/HM/NPP/气候；NPP（见下）；p_HM（若日后做敏感性，只能用基线静态制图并在升温中冻结，不称矿物实测，不用随气候变化的分类器）；单独的 depth_mid。

**建模完整集**（特征齐全，不是放宽身份）：3272 行中 **3012 行、1786 站、432 文献**。排除 260 行：4 行在 60°S 以南无气候格网；约 192–206 行缺 SoilGrids 像元。敏感性子集在完整集中为 2599 行。

路径：

- 全部身份行：`covariates/training_table_main_exact1e6.csv`
- 完整建模表：`covariates/training_table_main_exact1e6_complete.csv`
- 0.5° 三层土 + 气候预测格网：`covariates/grid_soil_climate_0p5.parquet`（可预测单元格 65055）

### NPP 单位结论

官方 MUSES（Zenodo 10.5281/zenodo.13346415）：**单位 gC m⁻² yr⁻¹，NPP = DN / 10**。Amazon 等地 DN≈13850，0.5° 列≈1376，与 DN/10 的空间平均一致。topic1 分析脚本将该列再除以 1000 得到 kg C m⁻² yr⁻¹，与「存盘为 g C m⁻² yr⁻¹」相符。

Sun 表标签为 kg C m⁻² yr⁻¹，取值 6.10–1831.6（中位数 516.5），作为 kg 不合理，量级像 g。标签不予改写。即使单位同为 g，它与 MUSES 2010 仍是不同产品，**不得混源**。主模型与烟雾测试均未纳入 NPP。详见 `covariates/npp_unit_conclusion.json`。

### p_HM

未进入烟雾主模型。无泄漏构建若以后需要：只用 Ito & Wagai / 表内 Calyactivity1 的基线静态类，升温时冻结；不用会随未来气候而变的分类器。不称站点矿物观测。

---

## B. 烟雾测试（通过）

计划：`pipeline/SMOKE_TEST_PLAN.md`。脚本：`pipeline/50_smoke_test.py`（硬编码只写 `pipeline/smoke/`）。
环境：`env/.venv`。上限：2 折站点分组、2 次成对站点 bootstrap、1 个 GCM × 1 个 GWL（CanESM5、ssp585、2.0 °C，仅作计时载体）。XGB 烟雾参数：80 棵树、深度 3，不是论文模型。产物均标记 `SMOKE_NOT_A_RESULT`。

计时与资源（脚本 `pipeline/smoke/smoke_report.json`，Asia/Shanghai）：

| 步骤 | 墙钟 (s) | 备注 |
|---|---:|---|
| 读表 | 0.103 | 3012 行 / 1786 站；65055 个可预测格点 |
| 2 折 × 两池 | 0.255 | 成对同一 site 划分 |
| 2 次成对 bootstrap × 两池 | 11.698 | 主要耗在按站点拼接样本，不是拟合 |
| 全样本拟合两池 | 0.104 | |
| Δ=0 检验（未来气候:=基线） | 0.362 | **POC 与 MAOC 的 0–30 储量差最大均为 0，65055 格全通过** |
| 1 个 GCM 区间预测（全模型+2 boot） | 0.412 | 1,170,990 次有限层预测；**未计算、未报告全球损失** |
| 写出 | 0.085 | |
| **合计** | **13.446** | 峰值 RSS **1040.7 MB**；tracemalloc 峰值 282 MB；smoke 目录 461,824 字节 |

Δ=0 证明区间积分算子在气候不变时储量为恒等。土地覆盖与 method 在格点上用了占位值，但两次预测共用同一设计矩阵，差分为零仍有效。

未写入旧 `figures/`、`numbers.json`、`manuscript/`、`models/`、`proj/`。Legacy 225 文件哈希：changed=0，missing=0。`numbers.json` / `figures` / `models` 时间戳仍为 2026-11-21。

烟雾 OOF 指标存在 `pipeline/smoke/smoke_oof_and_folds.csv`，**不得引用为论文拟合质量**。

### 全量跑可行估价（外推，不是新实测）

以本次烟雾为基准，并计入计划中的正则化主模型（更多树/折/成员）：

- 10 折 CV + 两池全拟合：秒级到约 1 分钟量级（树增至数百、深度 3–4 后按比例放大）。
- 100–200 次成对 bootstrap：若仍用按站点逐条拼接，可能数十分钟；应先改成索引抽样（烟雾里 11.7 s 几乎全在拼接）。改完后拟合本身大约数分钟。
- 16 模式 × 各 GWL/SSP（缓存约 104 个成员）×（1 个全模型 + 100–200 boot）× 两池 × 三层积分：按本次 1 成员、2 boot、0.412 s 线性外推，约 **0.5–1.5 小时** 量级，另加写图与成员预算。须流式汇总，避免把全部成员×boot 栅格同时留在内存。
- 内存：烟雾峰值约 1.0 GB；全量若一次只持有一个成员应仍在数 GB 内。磁盘：`/workspace` 仍余约 25 GB，够用，但不要把 104×200 张全球栅格全部存成独立 tif。
- 空间块 CV（200/500 km）未在烟雾中计时，需另加，但仍远小于投影。
- 14C 层次模型不在本估价内，且不得上独立分区 tau。

结论：管线与 Δ=0 已通；全量在本机可行，但必须先优化 bootstrap 抽样，并坚持流式投影。

---

## C. 可选核查

**MAOCstock 18 行**：完整审计见 `covariates/maocstock_audit.json` 与 `covariates/maocstock_discrepancy_rows.csv`。18 行恰好组成 **9 对**，每对 MAOC 浓度相同，A 的发表储量等于 B 按环境表 BD×厚度公式的值，反之亦然。浓度身份不受影响（POC/SOC 储量在这些行上仍与 Env BD 一致）。这与「同值多候选对浓度可互换、但对哪一行的 BD 被用来写 MAOCstock 不可互换」相符。本轮未用隐含 BD 做决胜，未改 3272 行集。主模型目标是浓度，不是这些发表储量。

**大气记录**（`sources/atmosphere/atmosphere_curves_manifest.json`）：

- IntCal20：`https://intcal.org/curves/intcal20.14c`，Reimer et al. 2020，9501 行，0–55000 cal BP，sha256 `974a66649f2ac8a53e6c99e256b019ac6982f999b12dcf7193162d4c1c09168e`
- SHCal20：`https://intcal.org/curves/shcal20.14c`，Hogg et al. 2020，同样 0–55000 cal BP，sha256 `e214d987bc4dbddfbc91c0aca4573a71db22a17c93d8bc55fa609bb58ae39b0d`
- Hua 仍为 1941–2019 年均值两半球。政策：前 bomb 用 IntCal/SHCal，1950–2019 用 Hua，**2019 后不得常数外延，也不得把常数接到 IntCal 上**。本轮未做 14C 反演。

---

## 下一步停点

1. 优化成对 bootstrap 的站点索引后再启动正式训练（主样本=完整 3012 行；2829/2599 为敏感性）。
2. 正式 XGB：站点分组 CV + 200/500 km 空间块 CV，100–200 成对 bootstrap，正则化与早停；写入只许在 revision。
3. 投影：全部缓存成员（含 BCC），三层区间积分；基线气候复制必须保持 Δ=0。仍不报告未经验证的全球损失，直到全量脚本与清单齐备。
4. 保持科学限制：无独立 15–30 模型；无分区独立 tau；NPP 默认仍不入主模型；Sun 表与 SoilGrids 不混源；p_HM 若做则冻结在基线。
5. 可选：用隐含 BD 仅对 9 对同值候选做敏感性决胜，不回改主身份规则除非用户要求。

未授权事项仍然禁止：Drive 上传、投稿、联系作者、外发、把烟雾模型当论文结果。
