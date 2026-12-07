# 本轮修改日志

日期2026-11-25，Asia/Shanghai (UTC+8)。

## 已完成（只写本revision）
- 保全around1088原始转录文件，定位用户position349及转交选择卡；归档原样消息与SearchTranscripts缺段证据。明确服务端字面省略，不冒称逐字完整。
- 225个legacy文件baseline manifest/hash；schema、深度、关联容差、气候QC、GWL日期与依赖环境审计。
- 小下载：Heckman2022原PDF约1.67MB；官方ISRaD编译zip约26.7MB，仅读出raw/extra fraction约36.4MB；pH checksum564字节。未下载未来NPP全集合、250m土壤或源代码仓库。
- 新增只读复现脚本及审计JSON/CSV，保存候选ISRaD行但明确未验证，不估tau。
- 新增归一化需求、六项可行性/成本/证据、可执行设计、数据源说明与父代理待决清单。
- 独立`cleanups/parts/`四文件完成：去Hassink全文开放检索过程；用粒径定义/转换限制解释未做直接替代；在methods正文把Calyactivity1换可读名；修SI模板重复bootstrap计数。
- 所有作者/资助/利益冲突/代码URL等必要未知占位仍保留，并列为release blocker；不猜、不静默删。

## 仅准备、未验证成功
- `cleanups/layout_only_patch.py`准备Fig2/S1/S8/S9外边距和S1色标间距修复。首次运行缺cartopy，局部安装尝试因现有pip内部模块缺失失败。未生成任何新图；旧图未动。运行失败日志见同目录。
- pH官方目录/大小/单位和checksum已核验，但第一张tif在TLS握手EOF失败。未换网络路线、未关闭证书验证、未称数据已齐。

## 未执行/保持不动
- 未修改任何旧脚本、原表、旧numbers、旧docx或旧图；未正式实现新建模链；未训练模型/拟合tau/全量bootstrap/未来植被情景。
- 未上传Drive、投稿、联系作者、发外部消息或改动其他项目。
- 导入失败短暂产生旧目录pyc，已仅删除本轮产生的该pyc；最终hash与额外文件检查通过。
- 预估成本均为环境恢复后的粗估，不是已运行新结果。

## 完整性验收
`audit/legacy_integrity_check.json`：225个既有文件，changed=[]、missing=[]、new_outside_revision=[]、pass=true。

## 下一步（待父代理恢复）
先恢复revision独立锁定环境，再做Sun严格关联/分级/深度审查、同源协变量与面积支持、正式ISRaD版本配对；通过门槛才做2fold/2bootstrap/1GCM计时。尚未获恢复前，不启动全量计算。

## 2026-11-25 (Asia/Shanghai) Stage 2

- Created locked independent env at `env/.venv` with uv (Python 3.13.5). Did not upgrade gis-venv or the broken shared pip. All requested packages imported successfully (see `env/environment.json` and `env/requirements.lock.txt`).
- Gate B: Sun identity/quality tables under `observations/`. Primary HQ mineral 0–30 is 2829 rows (thresholds not loosened to keep 3250). Exact 1e-6 assignment reported separately (3272). True 15–30 cm intervals: 5 rows / 1 publication.
- Gate C first half: SoilGrids pH 5 km three layers downloaded with TLS verification; official SHA-256 matched. Same-source site extraction and 0.5° pH grid written. PET AI = MAP/PET locked (except PET==0 cells). BCC QC on existing 0.5° bioclim only; no exclusion cause invented. No raw monthly CMIP6 download.
- Gate E: Official ISRaD v2.9.8 (DOI 10.5281/zenodo.17860507) pinned; bundled compiled snapshot `v 2.9.9.2025-08-14` is byte-identical to the Stage-1 website zip. Strict pairing and identifiability written under `validation/`. Boreal paired studies = 4; scientific downgrade stated. Hua 1941–2019 extracted from the official R package; not extended as a constant. No tau fitted.
- Legacy 225-file hash check: changed=0, missing=0.
- No Drive upload, no submission, no author contact, no full modeling, no smoke test run (`pipeline/SMOKE_TEST_PLAN.md` written only).

## 2026-11-25 (Asia/Shanghai) Stage 3

- Locked main sample to exact 1e-6 mineral 0-30 identity (3272 rows). Sensitivity flag for the 1e-3 unambiguous subset only.
- Frozen same-source covariate scheme and 0.5° three-layer prediction grid (`covariates/predictor_schema.json`). NPP held out after official MUSES unit (gC m-2 yr-1, DN/10) vs conflicting Sun-table label. p_HM not in the main smoke model.
- Repaired MAOC_g_kg on the exact-1e-6 export (had been left as the 1e-3 assignment; 443 empty values filled from exact_1e-6_maoc_src_row). Mass-balance max relerr still 6.28e-9.
- Smoke test passed under `pipeline/smoke/` only: 2 folds, 2 paired boots, 1 GCM (CanESM5 ssp585 2 °C). Δ=0 when future climate is replaced by baseline (max abs delta 0 on 65055 cells, both pools). Wall 13.446 s, RSS 1040.7 MB. Models marked SMOKE_NOT_A_RESULT. No writes to legacy figures/numbers.
- MAOCstock 18-row audit: 9 pairs with swapped published stocks vs Env BD at the same MAOC value. Concentration identity unchanged.
- IntCal20 and SHCal20 downloaded from intcal.org and hash-locked; Hua not extended past 2019.
- Legacy 225-file hashes unchanged.

## 2026-11-25 23:20–23:40 (UTC+8) — box replacement recovery
- Box was replaced at ~23:16; dot-directories were lost, including `env/.venv`. 63 (PID 239356) was killed at ~member 40/104; `summaries/member_budgets.csv` had 32 member rows (copied to `summaries/member_budgets_run1_32members.csv`).
- Integrity after replacement: legacy 225 files SHA256 vs `audit/baseline_manifest.json`: changed 0, missing 0 (`audit/legacy_integrity_check_post_replacement.json`). ensembles/ (400 boot models + draws + smears + meta), models/, covariates/, validation/, proj_revision/aoa_fixed_support.parquet, topic1 104 climate members present.
- Rebuilt env with uv at `env/venv_py313` (not a dot-directory, not dist/build/out/coverage/target); `uv pip freeze` identical to `env/requirements.lock.txt`. Interpreter variable in `pipeline/env.sh` ($PY). `env/environment.json` updated. Older docs referencing `env/.venv` are historical.
- 63 now: sparse prediction of (land-cover, cell) rows with fraction>0 only (numerically identical cell stocks); resume from `summaries/member_budgets_run2_partial.csv` + `proj_revision/members/*_cell_delta.parquet` + `proj_revision/boot_globals/*.parquet`; saves per-member full-model cell Δ and per-boot global/subset/land-cover sums (enables pooled boot×GCM 95% and domain sensitivity); new members first, the 32 run1 members are recomputed last and compared with run1 (`validation/resume_reproducibility_vs_run1.json`). Old file kept as `pipeline/63_stream_project_run1.py.bak`.
