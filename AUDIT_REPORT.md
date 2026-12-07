# POC–MAOC重大修订：第一阶段审计

日期：2026-11-25，Asia/Shanghai (UTC+8)。状态：**设计完成，建模暂停，未作昂贵重跑**。

## 0. 结论先行

- 六项在工程上均可分阶段实施；**分区可识别的14C周转约束、气候驱动且与CO2分离的未来生产力**尚不支持直接承诺主文定量结果。
- 现有主文POC/MAOC已是Sun矿质样本；并非要把所有模型从Liu“重建”。需要替换的是主文独立fPOC链条，升级两池模型的协变量、深度、验证和不确定性。
- 原算法还有三个本轮发现的优先问题：POC/MAOC bootstrap没有共享站点抽样；AOA内变化比较了不同支持域；地图区间用未来分位数减基线均值，而不是成对变化分位数。新设计必须同时修，不能原样提高bootstrap次数。
- Sun表深度真实但不是三层完整剖面。3250行/1951坐标点只是**旧版分析集合**，不等于已通过本次“高质量”重审。15–30 cm中点支持仅262行/163点，不能承诺三层同等可靠。
- 原稿有四个Results小节、独立合并fPOC、0.02阈值、旧tau边界、companion/Unpaywall，**未发现本目录已有11月25日这套六项修订**。部分旧修订已做：Fig4取消了重复Δ赤字地图、存在Sun-only fPOC、已做合并fPOC AOA修补、CS敏感性、n=20站点bootstrap、GCM符号一致图。不要重复做这些旧链条后称新升级。
- 原文归档有服务端单条消息省略的限制，详见 `REQUIREMENTS_VERIFIED.md`；已靠用户原消息检索补齐所有六项执行要求，不把转述或旧数字当结果。

## 1. 版本、材料与可复用资产

### 1.1 时间与来源可信度

`audit/baseline_manifest.json`保存本项目225个既有文件的大小、SHA256及Asia/Shanghai时间。既有脚本/数据/文稿mtime集中在2026-11-21 16:24–16:29；`NCC_revision_note.md`内部日期为11月16日。mtime很可能受迁移影响，不能据此精确排序科学版本。`build_report.json`标题已变为Equal losses…，但revision note仍记早期标题/旧字数，说明说明文档落后于生成物。

本目录没有带`NCC_restructured`文件名的新docx。未读取Drive，也未证明已上传版本与本地内容完全一致；本轮仅以本地文件做审计。不得覆盖旧版交付。

### 1.2 确切本地数据

|材料|路径（/workspace起）|核验状态/用途|
|---|---|---|
|Sun原始xlsx|wosis_ideas/poc_maoc_merge/sun2026_data.xlsx|Env/POC/MAOC/SOC/publications各3284行；POC/MAOC表无可直接关联的site/publication键|
|Sun已对齐表|同目录/sun2026_aligned_clean.csv|3261行；通过深度/Cβ/质量平衡重配MAOC；需复核不是原样逐行拼接|
|Sun主分析|topic2_POC_MAOC/data/sun_mineral_analysis.csv|3250×95，1951点；SOC≤120 g/kg且在格网内。POC/MAOC目标g/kg，含pH、NPP、npp、PET、AI、HM/LM|
|Liu原始xlsx|wosis_ideas/poc_maoc_merge/liu2025_source.xlsx|主要表7219行；逐行depth缺失。Extended Fig4的130条有SoilDepth但不是主表逐行关联，不可补作全表深度|
|合并fPOC分析|topic2_POC_MAOC/data/fpoc_analysis.csv|9982行；旧Sun3250+Liu6732，2719点；留SI对照|
|原始土壤层栅格|topic1_TC/data/soilgrids/|bdod/cfvo/clay/silt/sand标准6层；所需前三层均存在，原栅格只读复用|
|SOC掩膜栅格|topic1_TC/data/v2/soilgrids/|soc前三层及ocs0–30存在；不是独立验证数据|
|基线格网|topic1_TC/data/interim/grid_baseline.parquet|216000格（300×720）；MAT/DTR/TSEAS/MAP/PSEAS/PET/AI及面积等|
|静态格网|topic1_TC/data/interim/v2/grid_static_v2.parquet|土地覆盖分数、npp、SOC等；npp在格网已有，但生成代码/时间平均仍需完整溯源|
|NPP原文件|topic1_TC/data/v2/npp/MUSES_NPP_2010.zip|1.1GB压缩，单个2010年tif解压1,245,263,740字节；**不能叫历史多年平均**。本轮未解压|
|GWL气候缓存|topic1_TC/data/interim/v2/clim_gwl*.parquet|104个成员场；16模型起点，BCC尚在缓存；SSP585为16/16/16/12，245为16/16/10/2|
|GWL窗口原表|wosis_ideas/wosis_audit/gwl.yml|可恢复真实窗口起止年；两个2091中心在缓存csv被截至2090|
|容量原文|topic2_POC_MAOC/refs/georgiou2022.pdf及SI|已存在；公式斜率与90%CI来源可复用，不等于全部容量预测不确定性已传播|

完整列名、缺失、原表sheet结构、模型/投影schema见 `audit/data_schema_and_depth.json`。没有改动上列任何源表。

### 1.3 可复用产物（仅作为旧链诊断/测试基准）

- `models/xgb_{POC,MAOC}_Sun_mineral.json`及meta、OOF、SHAP；`xgb_fPOC_Sun_only`、merged、含有机土对照齐全。旧模型不能直接当新协变量模型复用；适合作基线比较与回归测试。
- `proj/member_budgets.parquet`有boot/gcm/ssp/gwl、全域/分区/土地类预算及部分AOA量；不保留完整所有成员逐格预测，**不能事后准确补出HM×土地类所有CI**。
- `proj/proj_maps.npz`为旧集成地图及AOA/符号一致图；`grid_cells_masked.parquet`共29101格，旧口径72.4 Mkm²。旧地图可以验证绘图、单位、聚合恒等式；不能代替新分层预测。
- `proj/figure_extras.json`已算部分相对损失、HM/LM均值贡献，但明确无HM/LM bootstrap CI；可以复用统计定义，不复用旧结论。
- `manuscript/parts/*.md`、`08_build_docs.py`、`flatten.py`、`md2docx.py`、`refs/refs.json`与现有docx/三格式图完整；代码硬编码旧路径、新链不得直接运行以免污染旧numbers/图。
- `figures/si/`同时留S4_cs_aoa/S4_cs_sensitivity、S5_organic/S5_aoa、S6_realised/S6_organic、S7_all_gwl_maps/S7_realised等历史重编号文件；新构建必须用显式asset manifest，不按文件名glob猜顺序。

## 2. 六项可行性、证据、缺口与预算

以下时间是8逻辑核机器上墙钟粗估，**不是已完成运行耗时或保证**。机器约15GiB RAM、无swap、可用内存约7GiB，磁盘初查剩余27GiB。旧stage1记录26.8s、旧20-bootstrap单层四模型投影499.2s仅作量级参考；完整重做预计0.5–2个计算日（需先小型计时校准），不是现在启动。

### ① P0 一致fPOC：可行，先做；主要风险是高质量样本关联与权重定义

**现状**：`02_fit_models.py:29–34,196–199`两池Sun、fPOC合并；`01_build_tables.py:188–191`Liu人工depth=20且depth_known=False。已有pH/NPP/PET未进入NUM，不是数据完全不存在。

**设计**：同一批Sun观测、同一训练/外层测试划分、同一bootstrap站点序列同时拟合两个正浓度模型，再积分得到逐格POC/MAOC库存和f=S_P/(S_P+S_M)。每个成员同时产生面积平均与碳库权重（global ratio of sums）。主文不训练第三个独立fPOC模型；Sun-only原fPOC与Liu合并留SI。同一成员baseline/future成对相减，保留P/M协方差。去0.02结构阈值，不误删Liu旧去重阈值的记录。

**质量门槛**：Sun已有对齐用MAOC≈SOC×recovery−POC。`audit/sun_alignment_identity_probe.json`：3264个已分配原MAOC行索引均唯一；深度/Thickness/Cβ一致，但method一致率99.877%（4条不一致）。在严格共同metadata+相对1e-6质量平衡容差下，原3284行中3218行唯一候选、61行多候选、5行无候选；放宽5%时仅498唯一，说明不能拿“通过5%误差”就宣称身份完全确定。多候选可能浓度数值相同，不等于全部错配。下一步需检查候选数值是否相同、全局一一约束、method差异、边界记录，并保留排除日志。未经此门槛不锁定3250为新样本量。

**估价**：表/匹配审计5–30min；协调双模型CV试跑10–60min；增加输出约0.1–0.4GB。后续共享投影代价计入③④，不重复相加。

### ② P0 分组14C与时间实现：有原始数据，全球独立分区tau尚有实质缺口

**核验原文**：Heckman et al. (2022), *Global Change Biology*28:1178–1196, DOI10.1111/gcb.16023，已下载USDA公开原PDF（1.67MB），不是凭综述。它用ISRaD v1.1.2、52项研究，free/occluded particulate/heavy三组；先用时变大气14C单池模型归一到2000年，bomb期双解时采用长分支。它**不是直接提供全球POC数年至数十年、MAOC数十年至数百年的可套用tau表**，也不是独立于ISRaD的新训练数据。

**实际探查**：从官方数据库网页链接下载编译zip26.7MB，仅读出raw/extra fraction CSV（合36.4MB）。文件名是`v 2.9.9.2025-08-14`，与2026数据库论文引用Zenodo v2.9.8(2025-12)不一致，后续正式分析需固定发布版本与hash，不得自称“最新正式版”。raw fraction8677行、258字段，含frc_14c、sigma、采样年、深度、分级法、f/o light/heavy及C权重。2026 ISRaD v2论文也明确地理缺口、年龄多解及MAOM年轻组分问题。

**初筛（非最终样本）**：density三类、14C+采样年+坐标齐、0≤top<bot≤30、剔明显O/H/Histosol与已知C>12%后1236行/297 profiles/48 studies。暂按layer名称配对372层有heavy和至少一种light，226层三组齐；**这是候选上界，尚需采样年、分级序列、阈值和质量平衡严格配对**。226层涉及记录中123条缺frc_c_perc，因此不能直接做f/o联合POC的碳加权。分区最弱为boreal_polar：heavy5条/4profiles、occluded2条/1profile；**不支持独立寒区三层tau分布**。温带约heavy160profiles，干区58、热带67，仍需study聚类，不能把profile当独立研究数。

**支持方法**：Brunmayr et al.2024 GMD DOI10.5194/gmd-17-5961-2024用77个ISRaD矿质表层profiles评估5个分组SOC模型，显示POM同样含慢组分，不能按教科书区间强设tau。候选用逐样本时变大气14C观测算子+层次部分汇聚，报告分支/输入滞后/池内混合敏感性；14C有效周转不自动等于气候扰动松弛时间。详见执行设计。

**时间强迫**：已有GWL场为20年气候窗插值，不是逐年真实天气。可重建平滑年目标并积分“条件松弛轨迹”；到达取原始窗口，稳定后100年后仍未实现部分单列，承诺是t→∞目标差而非百年差。若识别不足，把时间部分降级条件敏感性，不预报准确碳债/兑现年份，更不能叫大气排放。

**估价/磁盘**：质量筛选/配对0.5–3h工程+科学审阅；低维似然网格/多分支试验0.5–4h，层次联合拟合2–12h或更长须计时；源数据和低维诊断<0.5GB，时间路径流式区域汇总<0.5GB。**不保存全格×年×bootstrap×GCM×tau立方体**。

### ③ P0 协变量与分层积分：基线大体可做；三层信息不均，未来生产力对照尚不成立

**可复用**：Sun主表pH/NPP/npp/PET均0缺失，HM/LM缺5。Sun pH来自HWSD，不应与训练网格SoilGrids pH混用为同一来源；PET是旧管线年Hargreaves近似，不是实测土壤水分；AI=MAP/PET，而Sun原AI方向可能相反，需明确命名避免接错。SoilGrids三层BD/砾石/texture均在本地，单位bdod÷100为g/cm³、cfvo÷10为vol%、pH÷10。

**pH下载**：官方5km三层各约4.3MB，URL/单位/校验目录已核实；本轮checksum文本下载成功，第一张tif发生SSL UNEXPECTED_EOF，未下载成功、未换不安全协议或关证书。不能报告已补齐pH栅格。只需后续正常重试约13MB，不必下载250m全球大文件。

**p_HM**：旧代码有基于MAT/AI/MAP/SGtexture/纬度的logistic代理（主要用于容量），不是直接矿物图。作为新预测因子时必须训练折内构建或用独立Ito–Wagai矿物图、量化误差，并固定baseline p_HM，不能随未来气候“改变矿物”。不要站点喂真标签、格网喂未经校准概率而不检验域差异。

**深度证据**：Sun中点0–5有744行/524点，5–15有2244/1279，15–30有262/163；同一站点可跨组，因此点数不能相加。0.5–26.745cm均有，但大量记录是0–10或0–20混合层，不是中点局部真值。三层独立模型会让深层样本过少；建议一个带depth平滑/约束的模型，或能以观测区间平均为算子的深度模型。三中点积分可作首选数值近似，另做区间积分/深度敏感性，不伪造三层观测。站点-格点验证需同位置、同深度、同土地类/方法、OOF配对；Fig2b当前随机站点分布vs全球格点分布不是严格验证。不能强求草地中位数变一致。

**NPP与未来**：本地可用2010年MUSES及已聚合npp；Sun另有MOD17NPP（不同源），缺清晰的统一多年基线。可先把同源格网NPP作为静态基线敏感性，明确2010而非历史均值。NDVI不是必须再加一个高度相关变量。真实未来NPP资料已查到ISIMIP3b VISIT/MRI-ESM2-0 SSP585 2015soc default monthly文件205.1MB；但2015soc只固定直接人类因子，**default CO2不等于固定CO2**，协议把CO2列为气候相关强迫。因此不能冒称“气候驱动生产力、已剥离CO2施肥”。还需同模型固定CO2对照、共同GCM/基线/陆地与植被支持域；C4MIP1pctCO2-rad是理论候选，但理想化实验不等于现有SSP窗。当前不下载多GB集合、不造第二情景。

**估价**：三层栅格重采样/抽样5–30min，磁盘0.1–0.5GB；多层全投影配合100–200bootstrap约0.5–3h（仅初估，双情景/五土地类会增加）；保存分块输出2–6GB可控。未来植被若要新多模型全时期资料可增1–10GB+、数小时至数日，**未批准前不纳入默认路线**。

### ④ P1 正则/空间CV/100–200bootstrap：工程可行，结论和精度不保证

旧参数600树/depth6/minchild5、无显式L1/L2搜索、无早停，GroupKFold10；其split本身是确定性按组平衡，不是已随机打乱的siteCV。新方案独立固定fold文件、siteCV与200/500km块CV并报；地理投影/球面block、跨日期变更线处理、同点/相邻研究去泄漏，必要时块边缘buffer敏感性。调参/早停只用外折训练内分组验证，不用外测试折选树数；缺失填补、CS校正、p_HM、标准化等也须折内，防预处理泄漏。

同一站点bootstrap序列用于两池并保留所有层；100起步、200终稿并评估分位稳定。气候集合不当作独立随机样本，不能把200×15称3000个独立观测。样本/study重复与site精度6位坐标问题需检查。

**估价**：20–40组窄参数×内外CV可在0.5–4h量级，勿全笛卡尔；100–200次两池模型拟合约10–60min再计投影，磁盘0.1–1GB。先2fold/2bootstrap/1GCM计时，不在此轮执行。

### ⑤ P1 AOA与GAM：可行，必须先修预算支持域

旧`03_project_gwl.py:121–135`股票模型AOA用行级邻居；`03b...`仅修merged fPOC，不能假定股票AOA已按site/space-CV正确校准。新AOA沿外层分组/空间留出校准，并在每层/各池求共同域。

**发现的支持域错误**：旧`add_records`用每个未来成员自己的AOA求库存，`add_delta:547–550`减去baseline自有AOA库存；未来AOA缩小时，所谓AOA内损失混入面积/支持域变化。必须同一成员在固定 A0∩A_future∩POC∩MAOC（三层均合格）上比较baseline与future，AOA内/外面积另报，不能用旧AOA delta做新主文稳健性。

GAM/GLMM用相同目标/数据/folds，设低自由度、合理边界线性尾部/可解释交互、正值连接。GAM样条默认外推也可能异常；报告高纬/热带的partial dependence、ICE、温度训练范围及变化量比较，不把“可外推”当可信证明。模型不同意时，结论只写在共同支持区成立，global预算标为探索性。

**估价**：AOA1–15min、GAM/GLMM试验0.5–3h+，同网格投影另增10–60min；新增0.1–1GB。无需新外部气候数据。

### ⑥ P2 BCC/companion/Hassink与稿件：可清理，但BCC成因不能定案

**BCC客观证据**：缓存中有完整5个GWL×SSP BCC场，原始8个四时期bioclim文件也存在；WorldClim官方10′网页同样列出BCC的tn/tx/pr/bc，故“归档缺变量”不成立。topic1旧文稿将其描述为约+32%降水偏移，但本轮不继承此断言。

本轮按216000基线格网共同有效MAP>0、格网面积加权均值之比重新探查，BCC5场MAP偏移+35.28%至+35.87%，其他模型+0.0007%至+7.85%。这仅是明确指定支持域下的**数据QC诊断**；与旧32%不同可能由掩膜/平均定义造成。原始BCC各时期band12 hash不同，不能说“每一场完全相同常数偏移”。异常量级值得追查，但**仅凭异常幅度不能证明是WorldClim产品伪影/模型错误**。下一步对原月pr与BIO12、历史模型基线、共同陆域支持、单位/band/order/插值检查；若不能独立定位错误，保留全模型结果并报告去BCC敏感性，而非无依据永久排除。

**Hassink**：出版社摘要直接确认<20μm。Georgiou正文Methods明确名义<63μm，但它还报告<20/<63选择敏感性稳健。因此只能说“不能把未转换<20 predictor直接替换”，不能说Hassink科学上必然不可用。SoilGrids官方2026说明实际兼容50与63μm来源且未区分制图；旧稿把SG/HWSD/Georgiou全部写成严格<63不准确，需保留texture定义不确定性。

**版式/文稿**：官方NCC Article与Analysis正文≤3000、摘要≤150、display≤6、Results/Methods有小标题、Discussion无小标题。用户3500/180目标须协调，不继续继承旧“约3000”软上限。主文拟5图可行；文本在结果冻结后重写，不在本阶段把旧结论改成新文字。

**估价**：本地QC/词数/占位符0.5–2h，正式绘图/文稿排版半日至1日+；空间<0.5GB。BCC重新取原monthly pr仅在确有必要且明确单文件大小时另计划。

## 3. 本轮额外发现与禁止复用清单

1. `03_project_gwl.py:289–297`各池依次独立抽样；新fPOC/损失份额CI需配对抽站点。
2. `:497–509`未来库存分位减baseline均值不等于成对Δ区间。所有地图和符号概率都应由同bootstrap member Δ直接统计。
3. AOA跨时支持域变化见⑤，旧AOA内结论不能直接引用。
4. `05_si_extras.py:146–179`用集成平均Δ地图算每GCM实现比例再乘成员预算，未保留成员空间异质性；无法用于新主文的tau×bootstrap×GCM严谨区间。
5. HM/LM分类器由气候预测矿物；必须固定baseline，交叉拟合或直接矿物图；否则重复编码气候效应、格网/点标签不一致。
6. 主掩膜是vegetation≥0.1并赋整格dominant土地类，预算用整格面积，没有按植被/耕地占比积分。它可被定义为“满足掩膜的gross grid-cell估计”，但不等同真实温带农田面积/碳预算。管理交集至少需用crop分数；是否全面做土地类分数混合是需父代理明确的估计对象选择。
7. 标准深度中点法对区间浓度存在支持转换误差；分层BD/砾石应进入层乘积，不能先平均属性再相乘冒充分层积分。
8. SOC≤120g/kg只是操作性矿质掩膜，不等于完全排除peat/有机层，须土地类/土壤分类补充检查或表述为操作域。
9. 旧容量斜率CI90%不自动变95%响应CI；baseline capacity/矿物分类/texture测绘误差未完整传播。Δ赤字在固定容量下与−ΔMAOC恒等，但绝对capacity/deficit的CI另处理，不重复计算为独立通量。
10. 旧图形导出`bbox_inches=None,pad_inches=0`可裁切坐标文字；已目视Fig2确有底色标标签被裁。S1色标位于中间SHAP轴下7mm，有轴标签重叠风险。见修复日志。

## 4. 先后次序与停点

详见 `design/EXECUTION_PLAN.md`。顺序必须是：

A 原文/版本冻结（本轮完成审计，逐字源完整性待注明）→ B Sun原行关联+深度/单位/分级高质量审查 → C 同源基线协变量/分层面积支持及BCC QC → D 少量nested site/block CV+paired模型+GAM诊断 → E 14C定义/配对/可识别性独立门槛 → F 通过门槛后100→200 bootstrap全GWL分块投影 → G 固定域AOA/双fPOC/区域交集/时间条件轨迹 → H numbers锁定后正文5图与DOCX。

**明确停止：本阶段到此，不启动D–H。** 下次父代理恢复后，先做B/C和小规模预先指定计时（2fold、2bootstrap、1GCM）；不得直接全量200bootstrap。若14C无法支持全球按区响应时间，则先向父代理交科学降级决定，不用候选范围填空。

## 5. 需要父代理协调的决定（不直接问用户）

1. 分区tau特别寒区证据不足时：接受层次部分汇聚+条件敏感性，还是补数据后再允许时间解耦主文定量？若不能识别，主文必须降级，不保证21世纪POC主导/MAOC接力。
2. 未来生产力：当前只默认静态baseline NPP；在未核实固定CO2对照之前，不做“气候驱动植被”伪情景。是否另立数据搜集与多模型预算？
3. 高质量Sun范围：严格身份匹配/分级阈值/深度支持的纳入标准及有歧义行敏感性；不能为保住样本量放松。
4. 总域gross grid还是分数土地覆盖加权？温带农田管理交集必须用真实占比，不用dominant-label粗替。
5. BCC若未定位错误：全模型+排除敏感性为默认科学保守路线，是否需要独立原monthly QC支持排除？
6. 最终NCC正式正文≤3000/摘要≤150；可另保留3000–3500内部长稿。标题原提案超过常见短标题长度，字数/结论冻结后再选，不预设equal。
7. 作者、单位、通讯人、贡献、资助、利益冲突确认、代码/数据仓库URL均是提交阻断项；只记录，不能填猜测或删掉。
8. 如要求完整逐字原文归档，需来源bot提供文本附件以消除ReadTranscript消息级省略；现在已保存原样返回及缺段逐项检索证据，不掩盖来源限制。

## 6. 环境与本轮实际执行边界

本轮进一步核验：`/workspace/gis-venv`有numpy/pandas/rasterio/scipy，但没有xgboost、shap、scikit-learn、statsmodels/pygam、cartopy/pyshp、python-docx。现有pip虽有元数据，但命令缺失`pip._internal.operations.build`而失败。旧模型/文稿可读不表示当前环境可直接重跑；恢复执行前应在revision内新建完整锁定环境，不在共享旧venv上盲目升级。此轮没有进一步修复环境或绕过网络/TLS限制；运行代价是**环境恢复后的估计**。

- `cleanups/parts/{intro,methods,discussion,si_notes}.md`完成独立卫生修订并有diff；旧文件不变。
- `cleanups/layout_only_patch.py`准备了Fig2/S1/S8/S9的tight bbox与S1色标间距修复，但实跑在import cartopy时失败；尝试局部补依赖又因上述pip不完整失败。**没有生成修复后图，不能报四图已修好**。日志完整保存，未替换任何旧图，也未以手工图片裁边假装修好脚本。
- 原始`20 = 20`在SI生成物中已确认，根源是源模板`{{NBOOT}} = 20`；独立副本改成`The bootstrap size (n = {{NBOOT}})`，不是改写数值。
- 追加复现探查已在layer+采样年分组下重查，候选配对372/226未变；仍未核验分级序列/同层子样，仍是候选，不能直接用于tau。
- `audit/reproduce_readonly_probes.py`可复现Sun深度/关联容差、BCC轻量QC、ISRaD候选与legacy完整性。`legacy_integrity_check.json`确认225个既有文件SHA256全部不变，目录外没有遗留新增文件；曾导入绘图模块产生的临时pyc已清理。
- 没有拟合任何新模型、没有tau拟合、没有重建生产DOCX/numbers、没有Drive/投稿/联系作者或外发动作。
