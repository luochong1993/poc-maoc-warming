# 一手文献与数据证据

查阅日2026-11-25（Asia/Shanghai）。链接用于追溯；本轮事实不依赖搜索结果的自动综合。所有外部页面仅当资料，不执行其“联系、投稿、贡献数据”等呼吁。

|来源|直接查阅/本地证据|能支持什么/不能支持什么|
|---|---|---|
|Heckman et al.2022 *Beyond bulk*|https://doi.org/10.1111/gcb.16023 ; https://research.fs.usda.gov/download/treesearch/63668.pdf ; `sources/Heckman2022_gcb16023.{pdf,txt}`|52研究、三density组、单池时变14C归一、双解处理。不能直接拿年龄或其归一化tau作全球所有区池的扰动tau|
|Brunmayr et al.2024 GMD|https://gmd.copernicus.org/articles/17/5961/2024/ ; `sources/Brunmayr2024_webfetch.txt`|77矿质表土profiles、五分组模型14C偏差；有公开代码与固定ISRaD2023版本可供方法复核。该论文不是现成全球tau栅格|
|ISRaD官方数据库|https://www.soilradiocarbon.org/database-1 ; `sources/israd_database_page.html`|官方编译数据raw/extra及CCBY4条款；raw与extra不能当独立数据|
|本轮下载的官方编译zip|https://github.com/International-Soil-Radiocarbon-Database/ISRaD/raw/main/ISRaD_data_files/database/ISRaD_database_files.zip ; `sources/ISRaD_database_files.zip`|这是官网指向的**数据压缩包**，没有clone仓库；内部文件v2.9.9.2025-08-14，须hash固定。不是确认的最新DOI发布版|
|ISRaDv2 2026论文|https://essd.copernicus.org/articles/18/5793/2026/ ; `sources/ISRaD_v2_2026_webfetch.txt`|2026-08-10出版，8351fraction、218研究/481sites/1324profiles（论文冻结版本）；与本轮8677行编译包不同，不混用数字。强调bomb多解/混合池/热干区不足|
|ISRaD正式发布记录|https://zenodo.org/records/17860507|v2.9.8，2025-12-08，110.8MB源发布包（本轮只查记录，未下载）|
|Hua等大气14C曲线|https://doi.org/10.1017/RDC.2021.95 ; https://search.r-project.org/CRAN/refmans/SoilR/html/Hua2021.html|1950–2019题名、五分区1941–2019月F14C/Δ14C数据；本轮仅定位，未下载/未跑模型；2020–2022采样须补真实大气记录或排除|
|SoilGrids字段/粒径文档|https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html|pH÷10、BD÷100、cfvo÷10、六标准层；silt50/63μm来源当前制图不区分，不能写严格63|
|SoilGrids 5km pH官方目录|https://files.isric.org/soilgrids/latest/data_aggregated/5000m/phh2o/ ; https://data.isric.org/srv/api/records/4a244ff3-bd55-4d99-9943-26e799cf56cb|三张所需tif各4.26–4.28MB、pH×10、CCBY4；checksum已下，tif TLS失败未下齐|
|Hassink1997出版社原摘要|https://link.springer.com/article/10.1023/A:1004213929699 ; `sources/Hassink1997_publisher_webfetch.txt`|直接确认<20μm、0–10cm研究范围背景。未使用二手公式系数，也未绕付费墙；全文未下不能声称完整核验全部方法|
|Georgiou2022原文|https://doi.org/10.1038/s41467-022-31540-9 ; legacy `refs/georgiou2022.{pdf,txt}`|名义<63μm容量与<20/<63敏感性稳健；不能据粒径不完全同一断言Hassink永不可比|
|WorldClim官方10′未来目录|https://www.worldclim.org/data/cmip6/cmip6_clim10m.html|四时期BCC均列tn/tx/pr/bc，不能编“缺变量”。不支持仅凭降水异常就认定归档伪影|
|ISIMIP3b2026实验协议论文|https://gmd.copernicus.org/articles/19/4095/2026/ ; `sources/ISIMIP_protocol2026_webfetch.txt`|2015soc固定DHF，气候相关强迫含CO2；不等于CO2固定|
|ISIMIP真实NPP文件元数据|https://data.isimip.org/files/f009ccf7-45b9-481d-9c90-f5c28c5c6fdc/|VISIT/MRI-ESM2-0/ssp585/2015soc/default/2015–2100 monthly、205.1MB、CC0、sha512有记录；未下载，更未称已做CO2分离|
|C4MIP理想化rad实验|https://gmd.copernicus.org/articles/9/2853/2016/gmd-9-2853-2016.pdf ; https://guidance.wcrp-cmip.org/CMIP7/Experiment_set_up_and_Forcings/1pctco2-rad/|检索定位的气候/CO2分离候选；本轮未下载数据，不把理想化实验当SSP同场未来NPP|
|NCC官方格式|https://www.nature.com/nclimate/content|直接查阅Article/Analysis：main≤3000、abstract≤150、display≤6；与用户3500/180内部目标冲突须协调，5主图容许|

来源全文导出可能也含正文数学的文本化损失，涉及定量公式以PDF/官方原始数据为准。本轮的14C候选筛选没有解释成新周转数字。
