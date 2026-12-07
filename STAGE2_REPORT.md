# Stage 2 报告（2026-11-25，Asia/Shanghai，UTC+8）

本轮按 `design/EXECUTION_PLAN.md` 执行 A、Gate B、Gate C 前半、Gate E。
未做全量建模、全 GCM 投影、全 bootstrap，未启动 Gate D 训练，未跑烟雾测试。
旧稿与 legacy 目录只读；输出仅在 `/workspace/topic2_POC_MAOC/revision_2026-11-25/`。
无 Drive 上传、投稿、联系作者或外发。全部数字来自本 revision 脚本，不用文献区间或旧结论填数。

**本轮停点：** 诊断完成，不进入训练。待父代理/用户先决定高质量身份规则，并接受深度与 14C 的科学降级方案后，才可按已写明的烟雾测试计划授权计时试验。

---

## A. 独立锁定环境

- 路径：`/workspace/topic2_POC_MAOC/revision_2026-11-25/env/.venv`
- 工具：`uv venv --python 3.13`（CPython 3.13.5）。**没有**在破损的共享 pip 或 `/workspace/gis-venv` 上升级。
- 锁定文件：`env/requirements.lock.txt`（sha256 见 `env/environment.json`）
- 安装日志：`env/install_log.txt`
- 元数据：`env/environment.json`（`required_all_ok: true`，失败列表为空）

成功导入的版本（脚本记录）：

| 包 | 版本 | 退出码 |
|---|---|---|
| numpy | 2.5.5 | core_exit=0 |
| pandas | 3.1.1 | 0 |
| scipy | 1.16.3 | 0 |
| matplotlib | 3.11.2 | 0 |
| rasterio | 1.5.2 | 0 |
| scikit-learn | 1.9.1 | models_exit=0 |
| xgboost | 3.4.1 | 0 |
| shap | 0.54.1 | 0 |
| statsmodels | 0.15.0 | 0 |
| pygam | 0.12.0 | pygam_exit=0 |
| cartopy | 0.26.0 | cartopy_exit=0 |
| pyshp | 3.1.9 | 0 |
| python-docx | 1.2.0 | 0 |
| pyproj | 3.8.0 | 0 |
| shapely | 2.2.0 | 0 |
| openpyxl | 3.1.5 | 0 |
| pyarrow | 26.0.1 | 0 |
| pyreadr | 已装，用于读取官方 Hua_2021.rda | 0 |

cartopy 来自 wheel，未改系统 GEOS/PROJ。无失败项。

---

## B. Gate B：Sun 原表身份与高质量审查

脚本：`pipeline/10_gate_b_sun_identity.py`、`pipeline/11_gate_b_exact_and_intervals.py`
汇总：`observations/gate_b_summary.json`

### 源与行对齐（不假定 MAOC 行序）

- 源表：`/workspace/wosis_ideas/poc_maoc_merge/sun2026_data.xlsx`
- 原始行数：3284。Env / POC / SOC / publications **按行完全对齐**（`env_NO` = 1..3284，与 publications 一致；POC 与 SOC 的 DEPTHtop / DEPTHbotton / Thickness / Cβ 一致率均为 1.0）。
- MAOC 表无站点/文献键，**不能按行序匹配**（此点与 Stage 1 一致，本轮独立重做）。

### 候选分类（键 = 深度顶底 + Thickness + Cβ；另报是否要求 method）

在 **keys+method** 下：

| 相对误差容差 | 无候选 | 唯一 | 同值多候选 | 不同值多候选 |
|---|---:|---:|---:|---:|
| 1e-6 | 5 | 3218 | 61 | 0 |
| 1e-3（预设主规则） | 4 | 2787 | 51 | 442 |
| 0.05（仅敏感性，不用作 HQ） | 0 | 491 | 0 | 2793 |

keys-only 在 1e-6 时：无 5、唯一 3206、同值多 73、不同值多 0。放宽到 5% 会把绝大多数行变成不同值多候选，这是旧 5% 规则不能作为身份证明的原因。

### 预设高质量规则（事先写在脚本中，不为保住 3250 而调整）

主规则（PRIMARY_REL=1e-3，要求 method 一致、一对一、SOC>0、POC≥0、MAOC>0）：

- 只接受 **唯一** 或 **同值多候选**（同值多候选 51 行已一一分配）。
- **不同值多候选 442 行不进入 HQ**（1e-3 下出现近邻歧义）。
- 无候选 5；method 无一致候选 1；1e-3 下另有 1 对唯一候选争用同一 MAOC 行，双方均不分配。

结果：

- 主规则 `hq_identity`：**2836** 行（质量平衡相对误差最大 6.28e-9，全部 ≤1e-6；与舍入一致，不是错配量级）。
- 其中 SOC>120 g/kg 操作有机：**7** 行排除。
- 深度区间均已落在 [0, 30] cm，本步未再排除。
- **主规则高质量矿质 0–30 cm：2829 行、1787 站点、447 篇文献。**
- 其中纬度域 90°N–60°S 内 2825 行；域外 4 行均为 Prater et al., 2021，纬度 −63.93 / −62.20（域过滤不是观测质量问题）。

对比（仅作差异，不回改门槛）：legacy 对齐清洗 3261 行；legacy 矿质且 in-grid 分析集 3250 行；按旧 npy 在 5% + MAOC>0 下可保留 3261。本轮不采用该松门槛。

### 精确 1e-6 身份集（并列报告，不事后替换主规则）

在 1e-6 下没有不同值多候选。一对一分配 3279 行（唯一 3218 + 同值多 61；无 5）。
矿质 0–30：**3272 行、1961 站点、469 篇文献**，质量平衡最大相对误差同样为 6.28e-9。
路径：`observations/sun_high_quality_mineral_0_30_assigned_at_1e-6.csv`

**需要父代理/用户决定：** 主分析用「1e-3 歧义感知、2829 行」还是「精确 1e-6、3272 行」。二者都由脚本产生，本轮不以保行数为由改门槛。

### 与旧 npy 的差异

- 旧分配 3264 行（20 行 asg=−1）；本主规则分配 2836。
- 两边都分配且行号相同：2800；两边都分配但行号不同：21；本有旧无：15；旧有本无：443。
- 旧分配中 **method 冲突 4 条**（脚本列出 poc_row 489/1164/2072/2117）：其中两条旧相对误差已达 0.029 与 0.041。本主规则不把 method 不一致当作身份成立。

### C recovery 与储量恒等式

- 发表 C recovery 范围 0.80–1.199，中位数 1.0；恰为 0.8 的 2 行，无 <0.8 或 >1.2（可能是原表截断，不作更多推断）。
- 分配后经验 C recovery 与发表值相对误差最大 6.03e-10。
- `POCstock = POC × 表 BD × Thickness / 100` 对全部 3284 行相对误差 ≤1e-6（成立率 1.0）。SOC 储量同样 1.0。
- 分配后 MAOCstock 恒等式成立率 0.9937；主 HQ 中有 **18** 行相对误差 >1e-6（最大 0.359）。BD 来自环境因子表，不得称站点实测。这 18 行需后续单独核对，不在本轮改身份规则。

### 排除流（主规则，顺序）

| 步骤 | 剩余行 | 本步排除 | 站点 | 文献 |
|---|---:|---:|---:|---:|
| 原表行 | 3284 | 0 | 1969 | 470 |
| 一对一 + 键 + method + 1e-3 | 2836 | 448 | 1793 | 447 |
| hq_identity | 2836 | 0 | 1793 | 447 |
| 矿质 SOC≤120 g/kg | 2829 | 7 | 1787 | 447 |
| 区间含于 [0, 30] cm | 2829 | 0 | 1787 | 447 |

### 深度与土地利用支持（主 HQ 2829 行）

按**真实采样区间**（不是把 0–30 整层中点当成 15–30 层）：

- 0–10 cm：946 行 / 599 站 / 158 文献
- 0–5 cm：357 / 211 / 105
- 0–20 cm：617 / 421 / 102
- 0–15 cm：268 / 69 / 37
- **0–30 cm 整层混合：212 / 143 / 29**
- **真正 15–30 cm 一类区间：5 行 / 5 站 / 1 篇文献**（无一条精确 15–30 标准层）
- 精确 5–15：0

按中点分箱会把 212 条 0–30 整层（中点 15 cm）算进 mid_15_30，造成深层支持被高估。三层积分的 15–30 cm 层在观测上几乎没有独立支持；深度模型必须把 0–30 整层当作区间平均，不能当作 22.5 cm 点浓度。

土地利用（主 HQ）：Cropland 957 行 / 531 站 / 235 文献；Forest 961 / 543 / 168；Grassland 640 / 558 / 123；Shrubland 248 / 219 / 31；**Tundra 23 / 20 / 11**。

方法（主 HQ）：particle_size 2122，particle_size+density 363，density 344。原表只有粗方法标签，不编造 50/53/63 μm 或密度阈值。

### 协变量不得称站点实测

环境因子表中的 pH、CS、Bulk.density、Calyactivity1、NPP、AI、MAP、MAT、ET 等记录为 **表内协变量**。标签说明中甚至没有 pH、Bulk.density、Elevation 的单位行。实测对象仅是深度区间与 POC/MAOC/SOC/method/C recovery。Cβ 标签为 “relative reduction rate of carbon”，只作匹配键，未在本轮重新推导。

### 身份/质量表路径

- 全表（3284 行，含标记）：`observations/sun_observation_identity.csv`
- 主规则 HQ：`observations/sun_high_quality_mineral_0_30.csv`
- 1e-6 集：`observations/sun_high_quality_mineral_0_30_assigned_at_1e-6.csv`
- 排除流：`observations/exclusion_flow.csv`
- 深度×土地利用：`observations/depth_landuse_support_hq_mineral_0_30.csv`
- 真实区间支持：`observations/interval_class_support.csv`
- 方法计数：`observations/method_counts.csv`

---

## C. Gate C 前半：pH、单位、同源抽取、PET/NPP、BCC

脚本：`pipeline/20_gate_c_covariates.py`；汇总：`covariates/gate_c_summary.json`、`covariates/gate_c_addendum.json`

### SoilGrids pH 5 km 三层

源：`https://files.isric.org/soilgrids/latest/data_aggregated/5000m/phh2o/`
下载用 `curl --tlsv1.2`，**未降低 TLS 验证**。初次握手有 EOF，重试后成功。

| 文件 | 官方 SHA-256 | 一致 | 解译 pH 中位数（÷10） | 范围 | 值域合理 |
|---|---|---|---:|---|---|
| phh2o_0-5cm_mean_5000.tif | 是 | 是 | 6.3 | 3.4–9.7 | 是 |
| phh2o_5-15cm_mean_5000.tif | 是 | 是 | 6.3 | 3.4–9.8 | 是 |
| phh2o_15-30cm_mean_5000.tif | 是 | 是 | 6.3 | 3.3–9.9 | 是 |

栅格 CRS 均为 ESRI:54052，尺寸 7962×2902。文件在 `sources/soilgrids_ph/`。

### 既有 BD / cfvo / 质地单位与源

源目录（只读）：`/workspace/topic1_TC/data/soilgrids/`，同为 SoilGrids 5 km mean，CRS 同为 ESRI:54052。

按 ISRIC 标度解译并与值域核对：bdod÷100 → g/cm³（0–5 cm 中位数 1.25，最小 0.14；脚本里 0.3 下限过严，**不是单位错误**，低值符合有机土）；cfvo÷10 → vol%；clay/silt/sand÷10 → 质量%。cfvo/质地 range_sane 均为真。质地仍有 USDA 50 μm 与 ISO 63 μm 粉粒界线混用问题，容量模型若按 <63 μm 解释必须写明不兼容。

### 同源抽取方案与已实作表

原则：训练与预测使用同一套 5 km 三层；Sun 表 pH/CS/BD/HM 只作敏感性对照，主链不得「一源训练、另一源预测再事后线性校正」。
深度算子：用观测区间与 0–5 / 5–15 / 15–30 的重叠厚度加权，不用单一 0–30 平均 × 15 cm 中点。

已写出：

- 站点同源表：`covariates/sun_same_source_soilgrids_covariates.csv`（三层 pH/BD/cfvo/clay/silt/sand + 区间加权）
- 0.5° pH 平均：`covariates/grid_phh2o_0p5.parquet`（含 0–30 厚度加权）

对照（诊断，不授权混源）：主 HQ 上表 pH 与区间加权 SoilGrids pH，n=2655，Pearson 0.711，MAE 0.740，表均值低 0.224。表 CS 对 SG CS：n=3090，Pearson 0.598，MAE 15.2，表均值低 6.45。表 BD 对 SG BD：n=3076，Pearson 0.482，MAE 0.186，均值差仅 0.003。5 km 区间加权 pH 与 0.5° 格网 pH：Pearson 0.936，MAE 0.257。

### PET / 水分亏缺 / NPP 溯源

- 锁定：WorldClim/topic1 基线 **AI = MAP/PET**（越大越湿）；**水分亏缺 = PET − MAP**（mm/yr，正值表示需求大于降水）。
- 在 PET>1 mm/yr 的 67602 个有限单元格上，基线 AI 与 MAP/PET **完全相等**（最大绝对差 0）。
- PET==0 的 2315 个单元格上，表内 AI **等于 MAP**（不是湿度指数）。这些单元格不得把 AI 当干旱指数用。
- Sun 表 AI 与 MAP/ET：n=3284，Pearson 1.0，MAE 2.50e-10，即 Sun 的 ET 在表内扮演 PET，AI 方向与 WC 相同。Sun AI 与 ET/MAP 的 Pearson 为 −0.569，可排除相反定义。
- 格网 NPP：`grid_static_v2.parquet:npp`，topic1 记录为 MUSES 2010（Zenodo 10.5281/zenodo.13346415），**单年 2010，不是多年平均**。
- Sun 表 NPP 标签单位是 kg C m-2 yr-1，但取值 6.10–1831.6（中位数 516.5），作为 kg 不合理，更像 g C m-2 yr-1。MUSES 0.5° 存盘值也在 0–1762 量级。**本轮不擅自换算或混用**，须先核对官方栅格单位。二者按存盘值对照：n=3280，Pearson 0.558，MAE 204。不能当作同一产品。

### BCC 更细 QC（只用已有 0.5° bioclim，未下原始月资料）

- 104 个 `clim_gwl*.parquet`，16 个模式。BCC-CSM2-MR 缓存中有 5 个成员：GWL 1.5/2.0 的 ssp245 与 ssp585，以及 3.0 ssp585。同样只有 5 个成员的还有 INM-CM5-0、MIROC6、MPI-ESM1-2-HR。这是文件清单，不是排除理由。
- 在面积加权、有限基线 MAP 掩膜上，BCC 的 MAP 相对基线比值为 **1.271–1.277**（约 +27%），在全部 5 个成员上都**落在其他模式范围之外**（16/16 最高）。AI、PSEAS 同样 5/5 次出界。MAT、PET 不出界。
- Stage 1 曾报约 +35%，掩膜不同则比值不同；本轮不把任一比值写成「产品错误」。
- 「WorldClim 缺 BCC 变量」仍为假。默认路径不变：保留全部模式，另做 15 模式敏感性，除非日后找到独立、可记录的产品错误。**本轮不编造排除成因。**

表：`covariates/bcc_bioclim_qc_existing_0p5.csv`、`covariates/bcc_ranks_vs_ensemble.csv`

---

## E. 正式 ISRaD 发布版、配对与可识别性

脚本：`pipeline/30_gate_e_israd.py`；汇总：`validation/gate_e_summary.json`

### 版本锁定

- 官方软件发布：**ISRaD v2.9.8**，DOI **10.5281/zenodo.17860507**，GitHub commit `4649815`，zip MD5 `3f459aec7f7e29597adfe66b8e1c604c` 已核对。
- 该发布包内编译库为 `ISRaD_data_files/database/ISRaD_database_files.zip`，内部版本名 **v 2.9.9.2025-08-14**（文件时间 2025-08-15）。R 包 DESCRIPTION 亦写 Version 2.9.9。
- 该编译 zip 的 sha256 与 Stage 1 从网站取得的 `ISRaD_database_files.zip` **字节级相同**（`d37558b9aeded060619a80763cc9a29c7f15717a2aba20b434ffcca4d0a45df1`）。本轮分析钉在此捆绑快照，不再拉未钉住的网站最新包。
- 许可：CC BY 4.0；引用 Lawrence et al. 2020 及上述版本字符串。

### 严格配对

键：`entry_name || site_name || pro_name || lyr_name || sample_year || frc_scheme || frc_input`。
密度分级代理（名称/属性/方案规则写在脚本中；粒级单独标记，不与密度 POC/MAOC 互换）：free light / occluded light / 未分的 light / heavy。
排除泥炭、Histosol、O/H 层等有机标记字段。必须有 14C 或 fraction modern。未拟合 tau。

- 原始 fraction 行：8677。
- 合格密度 14C、非有机标记行：1892。
- 仍有大量未映射/粒级/仅截止值行，清单在 `validation/israd_unmapped_fraction_names.csv`，不把未映射行算进配对。

### 可识别性（纬度带，|lat|<23.5 热带，23.5–50 温带，≥50 寒区/极地；不是 Köppen）

配对 light+heavy：

| 区 | 配对键 | 研究数（entry） | 0–30 cm 键 | C 份额完整且 0–30 | 年范围 |
|---|---:|---:|---:|---:|---|
| 寒区/极地 | 38 | **4** | 22 | 22 | 2004–2016（全在 bomb 窗） |
| 温带 | 347 | 25 | 235 | 208（22 个研究，C 份额完整子集） | 1949–2020 |
| 热带 | 129 | 10 | 77 | 61（8 个研究） | 1988–2018 |
| 合计 | 514 | 35 | 334 | 291 / 30 研究 | 1949–2020 |

三池齐备（free+occluded+heavy）：寒区仅 **1 个研究、20 键，且全是 2004 年**；全球 13 个研究。

寒区合格行：重质 43 行 / 5 研究（pool 表）；free light 与 occluded 更少（见 `validation/israd_pool_zone_counts.csv`）。C 份额在寒区配对 0–30 的 22 键上完整；bomb 窗样本双解风险已标记，不静默单根反演。部分样品年迟于 2019（温带上限 2020/2022），超出 Hua 记录末端。

### 科学降级（寒区不足，已触发）

`too_sparse_for_independent_regional_tau = true`（寒区配对研究 4，低于预设 8；0–30 亦为 4）。

**不得**拟合全球各区独立 tau，**不得**用「数年至数十年 / 数十年至数百年」文献区间填数。若仍使用 14C 约束：层次部分汇聚 + 对先验的敏感性；并且/或者主文 **不保证** 21 世纪 POC 主导、MAOC 接力的定量时间（不给碳债年份）。14C 年龄不是 tau。大气记录不得在 2019 之后按常数外延；bomb 期需处理双解，前 bomb 需 IntCal/SHCal。

### Hua 大气记录

已从官方 v2.9.8 R 包 `Hua_2021.rda` 合法提取：`sources/atmosphere/Hua_2021_ISRaD_Rpkg_Hua_2021.csv`。
79 年，**1941–2019**，列 Year.AD / NH14C / SH14C，无缺测。
这是包装后的年均值、南北半球两区（原五个区与季节分辨已被包内平滑）。**不得当作五区亚年序列，也不得在 2019 后常数延拓。** 本轮未下载 IntCal20/SHCal20。

其他路径：`validation/israd_pair_keys.csv`、`validation/israd_identifiability.csv`、`validation/israd_eligible_density_14c_rows.csv`、`validation/israd_pool_zone_counts.csv`。

---

## 烟雾测试与 legacy

环境已就绪，主 HQ 表已清楚，但**未跑** 2fold/2boot/1GCM 计时试验。原因与若授权后的约束见 `pipeline/SMOKE_TEST_PLAN.md`：身份规则未选定、15–30 cm 支持几乎为零、寒区 14C 不可独立分区、尚无保证不写入旧 `figures/` 与 `numbers.json` 的新训练脚本。

Legacy 225 个基线文件哈希复核：**changed=0，missing=0**。

---

## 下一步明确停点

1. 请父代理/用户在「主规则 2829 行（1e-3 歧义感知）」与「精确 1e-6 的 3272 行」之间选择，或规定如何把 442 条不同值多候选纳入敏感性而不进入主文。
2. 接受观测深度现实：真正 15–30 cm 只有 5 行 / 1 篇文献；0–30 整层 212 条不能当作深层点。三层积分可以在栅格上做，但观测约束几乎全在浅层与整层混合。
3. 接受 14C 降级：层次部分汇聚 + 敏感性，或主文不对 POC 先损失 / MAOC 接力作定量保证。禁止独立分区 tau 与文献区间填数。
4. pH 已就绪，同源站点表已开始；下一步可冻结训练用协变量列（含 PET−MAP、是否纳入 NPP 须先澄清单位），Sun 表 pH/CS/BD 只保留为对照。
5. BCC 仍不排除。若仅做烟雾计时，必须先按 `SMOKE_TEST_PLAN.md` 书面确认，输出只进 `revision_2026-11-25/pipeline/smoke/`。
6. 可选：合法获取 IntCal20/SHCal20（不外延 Hua）；核对那 18 行 MAOCstock 不符；评估未映射 ISRaD 分级名是否还有可辩护的密度样本。

未授权事项仍然禁止：Drive 上传、投稿、联系作者、外发、全量训练/投影/bootstrap。
