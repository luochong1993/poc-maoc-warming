# 独立revision执行设计（待父代理恢复后执行）

本文件是设计，不表示建模已完成。所有输出放本revision，legacy只读。不直接调用旧脚本main()；旧模块有硬编码numbers/figures写路径。

## 一、输出与契约

建议新目录：

```
revision_2026-11-25/
  sources/                      # 原始用户消息/文献/小下载，hash锁定
  audit/                        # 本轮只读诊断，不是新科学结论
  design/
  cleanups/                     # 无科学变更的独立文本副本/待验证绘图修复
  pipeline/                     # 后续新脚本（本轮未实现模型）
  observations/                 # Sun逐行identity/质量标记、同源协变量
  covariates/                   # 3层×静态/气候、单位/来源manifest
  validation/                   # site/space folds、内外折指标、GAM、AOA
  ensembles/                    # 成对site抽样、模型元数据、区域成员预算
  summaries/                    # numbers_revision.json、maps、traceability
  manuscript/parts/             # 结果冻结后才重写
  figures/{main,si}/
  deliverables/                  # docx + png/pdf/svg，明确版本
```

核心表：

- observation_id：原始xlsx sheet/row索引、POC/MAOC源行、坐标、site_id、study_id、top/bot、目标/单位、方法/阈值、关联证据、质量标记、排除理由；不能只有重排后NO。
- predictor_schema.json：每列名称、单位、观测支持（区间/中点/格网）、源/版本、时间基线、未来是否变动；pH_H2O与原HWSD pH分开；AI的MAP/PET方向写死。
- fold_assignments.parquet：site_id、outer_schema(site/block200/block500)、outer_fold、inner_fold；study/同坐标重复需审核，block几何/CRS/seed固化。
- bootstrap_site_draws：boot、draw_index、site_id；两池同序列，保留全部层/重复次数；不独立给每池抽一组。
- climate_manifest.csv：gcm/ssp/ensemble/原始窗口起止/实际center/用于气候插值center/版本/hash；不把2090截断偷偷写成到达时间；缺GWL不补模型。
- member_budget：boot×gcm×ssp×gwl×scenario×domain×zone×mineral_group×landuse，附P/M基线、未来、Δ、相对率、f双权重、AOA面积及时效参数draw索引。baseline与future一一配对。
- map产品：stock与浓度不同命名；三层库存和0–30积分不混用；成对Δ分位、GCM符号一致、boot符号概率、有效样本/范围、AOA。未经授权不上传。

## 二、Stage gates

### Gate B：观测身份/分级/深度

- 复核Sun MAOC行匹配：原M无site键，不能假定行序；严格深度/Thickness/Cβ/method、质量平衡与一一匹配证据；报告method冲突4条、严格唯一/同值多候选/不同值多候选。
- 核验C recovery误差是否测定差/舍入还是错配；预设阈值与敏感性，不因想保3250行而调整。
- Sun的pH/CS/BD/HM等是环境数据库协变量，不叫站点“实测pH/矿物”；实测深度和fraction目标分开写。
- 观测层0–10/0–20并不等于在5/10cm的点浓度。深度模型首选区间平均预测算子；若先用中点XGB，明确近似，报告deep15–30支持不足与区间敏感性。
- fractionation按size50/53/63、density阈值/分散方法记录，若原表只有粗方法标签则未知，不编精确阈值；capacity对齐只在可比操作定义下解释。
- 矿质操作阈值SOC≤120与O/H/Histosol/湿地边界核验，泥炭不外推为同机制。
- 输出新样本/点/研究数、各深度与landuse支持、排除流图后才能训练。

### Gate C：同源协变量与域

- SoilGrids三层（0–5/5–15/15–30）读取BD、cfvo、clay、silt、pH，数据版本固定；目前pH下载失败需正常重试，不降TLS验证。
- 原5km栅格重投影平均到0.5°，同时抽同源格网到所有训练点。Sun原HWSD协变量只作敏感性/对照，不训练一源、预测另一源而只在全样本事后线性校正。
- p_HM独立矿物图优先；若代理classifier，outer/inner折内crossfit并统一概率尺度；未来冻结baseline值。若无法无泄漏构建先作可选敏感性，不称直接矿物观测。
- PET=现有年Hargreaves近似；水分亏缺可定义max(PET−MAP,0)（mm/yr），但这是气候需水指标不是土壤实测含水。用共线性/消融选择AI或PET/deficit，不强塞全部后把SHAP当独立机理。
- NPP_2010若用作基线，所有点与格网同源、单位gC/m²/yr或kg明确换算；不得把Sun MOD17与gridMUSES混用。多年基线待真实数据，NDVI可替代不强求同时入模。
- mask与土地类支持明确定义：优先区域管理交集用固定lc_crop分数。若采用各类分数预测混合，stock_i=Σ_lc f_i,lc S_i,lc；土壤支持域的分数归一/裸地/湿地处理须预先说明。不能把整格dominant crop面积称农田实际面积。
- BCC先raw BIO12 vs Σmonthlypr、单位/比例、nodata、band、共同mask对照；异常不能直接证明产品错。若未定位错误，主结果全16模型、15模型敏感性；若证实数据错误则排除并保存客观证据。GWL4缺模型仅按真实窗口，不为凑15而填数。

### Gate D：小规模模型与验证，禁止直上大集合

建议首个受控试跑：两个outer folds、2 bootstrap、1 GCM、1 GWL、全部三个深度、两个池及GAM，各阶段日志记录CPU/RSS/磁盘。通过以下测试后估价和恢复全量。

- XGB目标log(POC)/log(MAOC)，共享数据行/特征/外层fold但允许池别超参数。候选max_depth∈{3,4}，min_child_weight适度网格，reg_alpha/reg_lambda窄搜索；不预承诺技能提升。
- inner grouped/space validation用于早停，outer测试不参与任何调参/树数选择；smear在训练内交叉拟合/内层残差估计并诊断偏差，不能外折test泄漏。
- 训练列不能缺失后reindex(fill_value=0)静默补数值特征；未知类别和数值缺失分开处理，类别编码schema冻结。
- siteCV与200/500km块CV并列。200可主、500敏感性（或预先选反向），不能选表现好的那个才报告；经纬度不直接当km，处理日期变更线和高纬。指标R²/RMSE/MAE/bias、原尺度、每池/每深度/地类/区、fold样本数、训练-OOF差均报。
- GAM可用loglink/惩罚样条s(MAT),s(MAP或AI),s(depth),s(CS),s(pH),s(NPP)+土地类/方法，限制自由度；空间/研究随机效应仅有可解释层级时加。外推尾部显式线性/边界规则；不能默认scikit样条就有可靠外推。
- 用相同grid未来变量检查高纬/热带XGB与GAM边界响应，发布部分依赖/ICE、训练范围/气候类AOA。若符号反转或AOA内不保持，降低全球结论而非“证明”目标结果。

### Gate E：14C可识别性（与D并行，小数据，先于时间主文）

1. 冻结正式ISRaD版本，优先DOI发布包；本轮main编译包仅探查。原始fraction索引/研究/source DOI保留；Heckman不是独立第二样本集，不能重复计数。
2. 按entry/site/profile/layer/**sampling year/fractionation sequence**配对，核验top/bot的矿质层原点、organic flags、frc_lower/upper阈值/sonication/frc_input层级；选择free与occluded合成时需C份额，不用soil mass份额直接替代。缺份额时仅单独报告两类约束，不声称总POC tau。
3. 原始Δ14C、测量误差、采样日、经纬度/半球/大气区、分组C份额与总C数据进入观测算子；缺σ不武断造精度，可质量等级/敏感性或剔除。
4. 大气记录：Hua et al.2022 DOI10.1017/RDC.2021.95的1941–2019分区bomb曲线；bomb前IntCal20（NH）/SHCal20（SH）等校准曲线，按数据约定正确转换F14C/Δ14C。2020–2022采样本轮候选存在，Hua2019末端不覆盖，须真实更新记录或把拟合期截至2019并列影响，不直接延常数冒充实测。
5. 单池基准质量守恒观测模型（F为现代标准化14C比例；需遵循Δ14C与采样年常规转换）：
   dC/dt = I(t) − k C;
   d(CF)/dt = I(t) F_atm(t−lag) − (k+λ) C F,
   λ=ln2/5730yr。稳态单池、无滞后时可估有效k，但现代bomb单测量可多解；完整保留短/长似然模态，不能仿Heckman默认只挑长支来“制造MAOC百年”。
6. free/occluded/heavy不是必然单一均质库。优先比较单池/两组分/转移模型的可识别性；层次log k~气候区/深度/方法+study部分汇聚。寒区目前heavy仅4profiles，不能单独拟出精细分布。不要强制tau_P<tau_M；若用排序先验必须单列先验敏感性，不能用其验证POC先行。
7. 14C约束的是在给定输入历史/池结构下的有效周转，不唯一确定气候扰动的松弛时间。若无法从同一个动力学结构建立对应，后续时间图必须标“conditional relaxation scenarios constrained by fraction radiocarbon”，而非观测已识别气候响应率。
8. 门槛：各池/区有效study数、年/深度支持、posterior predictive fit、双解/先验敏感、holdout study性能；若不足，部分汇聚广区间或只作SI机制敏感性，不向数据空白区硬套“数年–数百年”。

## 三、共同聚合与统计定义

### 分层库存

对层l与格i：
S_{j,i,l}(kgC/m²)=c_{j,i,l}(g/kg)×BD_{i,l}(g/cm³)×Δz_l(cm)×(1−cfvo_{i,l}/100)/100。
S_{j,i}=Σ_l S_{j,i,l}；PgC=Σ_i S_{j,i}×area_i(km²)/10^6（再按明确fraction面积权重）。

主三中点2.5/10/22.5仅是数值积分近似；若目标为depth-average应预测层均值。pH/texture随层，NPP气候无须伪造层变化。若先在5km计算密度/积分再升尺度，优于把各因子独立均值相乘，至少两方法差异作为支持误差。固定BD/砾石假设明确，不用未来土壤体积变化制造库存。

### 一致fPOC和变化

f_i=S_P,i/(S_P,i+S_M,i)。
f_area(t)=Σ_i A_i f_i(t)/Σ_i A_i；f_stock(t)=Σ_i A_i S_P,i(t)/Σ_i A_i[S_P,i(t)+S_M,i(t)]。

Δf_w=f_w(t)−f_w(0)，relative change=100×Δf_w/f_w(0)。同时保留百分点变化避免相对%混淆；baseline接近0的局部relative要掩膜/规则。stock权重随时间变化的global fraction是主要定义；可另给baseline固定库存权重作为构成/组成效应分解，不能混为一个数。

全部都在每个paired boot×GCM内计算，再做区间；不可ratio of ensemble means冒充mean of member ratios，两个估计量应标明。

相对损失rate_j=−ΔS_j/S_j,0×100；损失份额须注明分母净损失还是gross losses。若某池区域净增或净SOC近0，ratio不稳定/可超0–1，禁止强clip成漂亮1:1。

### AOA与不确定性

- 按outer folds估距离阈值，所有preprocessing折内；股票两池/三层共享可比较支持。传统AOA方法若做变体需说明，不直接抄旧混合normalizer。
- 每GCM未来共同域 A*=A0,P∩A0,M∩At,P∩At,M（及三层）上算成对Δ；A*外单列相同时间成对Δ、面积、分区支持。不把变化中的AOA面积损失算成碳损失。
- 首阶段报告每GCM bootstrap均值符号、同号GCM比例与bootstrap×GCM区间；“95%CI”需解释为样本重抽+集合spread，并非有概率解释的GCM随机抽样置信区间。若tau用posterior，单列该不确定性与气候模型spread，不假独立。
- 两池、baseline/future、容量斜率、矿物标签、depth支持、区域土地比例的随机draw如何共享必须写入draw索引，避免丢协方差。
- 若做像元显著性图，多重空间检验不等于逐格95%全局显著；用区间/符号一致性描述，不造统一“结构跃变温度”。

### 瞬态、百年与承诺

在确认tau与有效松弛率连接或明确条件化后：
dS_j(t)/dt=[S*_j(t)−S_j(t)]/tau_j。

S*(t)来自同一boot/gcm/scenario的平滑气候目标，baseline1985到各原始气候窗节点逐年插值；不直接把全部终态变化假设线性ramp再套通用比例。用半年度/年度步长+解析常数步更新检验收敛（如tau小于步长，不用不稳定Euler）。新三层tau证据不足则层共享/层次不确定性，不能独立填三套。

到达某GWL后固定该成员气候target运行100年：
- realized_to_arrival=S(t_arrive)−S0；
- realized_100yr_after_arrival=S(t_arrive+100)−S0；
- committed_equilibrium=S*(GWL)−S0；
- unrealized_commitment=S*(GWL)−S(t)。

若到达窗口只是20年平均中心，不称精确first crossing年份。若有overshoot不得忽略但本地数据不足可明确不含overshoot路径。库存减少不是排放，P/M转移、DOC/侵蚀/输入改变可影响库存与大气通量关系；不直接换算CO2预算扣款。

HM/LM×cropland/other等区域预算在每成员、同面积支持内聚合，容量固定时Δdeficit=−ΔMAOC作为校验，不作为第二独立发现。标出温带湿润∩cropland fraction∩HM概率（或分类）并给分类敏感性；不称唯一可管理区域。

## 四、最小测试集与验收

1. 合成常数浓度/BD/cf三层积分恰等解析30cm结果；层属性不同则不得退化为各自均值乘积。
2. 单格f=POC/(POC+MAOC)，0<f<1；area/stock两个聚合在总池密度相同时一致。
3. 同模型同输入baseline==future时每成员Δ及CI均为0；bootstrap配对打乱应使测试失败。
4. AOA缩小但碳场不变时固定共同域Δ=0；旧域差相减应被测试检测。
5. Δdeficit+ΔMAOC=0到数值精度；两池库存加和与SOC派生一致，不将原SOC误作完全回收两池总和。
6. 地图分位数从paired deltas计算，区域预算从原成员空间场聚合；成员mean和表中mean核对。
7. GWL真实日期保留2091与clim2090两个字段，缺GCM不补，GCM数每图/表匹配。
8. 对模型/表/图/文字numbers字段做路径追踪与单位校验，旧文件hash前后相同。
9. 文稿构建发现TODO、未知身份、未定义citation/equation、过150/3000字数即release fail，而不是静默删除。
10. 主图5张与SI全部PNG/PDF/SVG统一asset manifest；抽PDF/Word OMML及裁切目视QA，未知字段仅列阻断，不猜。

## 五、资源计划与停点

目前29101有效格、104个气候成员。全保存200boot×104气候×3层×2池×29101格float32约14.53GB（13.53GiB），两生产力情景约29GB，已接近/超过可用盘；再保101年即TB级。**必须分块、及时聚合**，不复制原topic1大数据，不解压1.1GB NPP除非确需。保留成对区域预算、boot模型、必要的GCM/boot地图分位诊断；三层库存可只保存均值/分位或单GWL块，峰值RAM控制<3–4GB。需要精确像元分位时按空间chunk存Nmember×Nchunk，不在内存pile全域float64。

建议磁盘上限新增6GB、临时峰值8GB；资源超限先停并报告，不清理其他项目。旧499s仅用于粗估，新硬件/新模型/类别混合可能显著更慢；先小试确定每GCM/每boot成本，经过父代理恢复才发全量。

本轮STOP：B/C尚未实施正式数据更新，D–H均未启动。下次先解决Sun身份/同源协变量和14C版本/配对门槛，再恢复建模。
