## Methods

### Observations and predictors

POC and MAOC concentrations (g C kg^{−1}) were obtained from the global compilation of Sun et al.[@sun2026], restricted to mineral soils with complete metadata, a sampling interval within 0–30 cm and complete predictor coverage. This yielded {{N_ROWS}} paired observations from {{N_SITES}} sites across {{N_PUBS}} publications. The compilation spans particle-size, density and combined fractionation protocols[@lavallee2020; @poeplau2018], which were included as a categorical predictor. Each observation was treated as the mean concentration over its sampled depth interval, with interval top, bottom and thickness included as predictors; no separate model was fitted for the 15–30 cm layer. All environmental predictors were extracted from identical global products at both training sites and prediction grid cells. Climate predictors comprised WorldClim 2.1 baseline (1970–2000) MAT, diurnal temperature range (DTR), temperature seasonality, mean annual precipitation (MAP), precipitation seasonality and PET[@fick2017], together with moisture deficit (PET − MAP) and aridity index (MAP/PET; computed where PET > 1 mm yr^{−1}). Elevation was also included. SoilGrids 2.0 pH, coarse-fragment volume (cfvo), clay, silt, sand and clay plus silt (CS)[@poggio2021] were depth-averaged over the 0–5, 5–15 and 15–30 cm layers matching each sample interval. Land cover was included as a categorical predictor, yielding {{N_FEAT}} predictor features after one-hot encoding of fractionation scheme and land cover. SoilGrids bulk density (BD) was excluded as a concentration predictor to prevent circularity from a mapped property tightly coupled to organic carbon content; it was used solely to convert concentrations to stocks (equation (2)). Site-reported pH, CS, BD and mineral class were likewise omitted to maintain strict site–grid predictor consistency. Baseline net primary productivity (NPP) was also excluded: holding a fixed productivity map constant under warming would sever the indirect climate-to-carbon-input pathway via natural vegetation productivity, whereas omitting NPP allows the spatial climate gradient to capture the equilibrium net effect of climate-driven productivity and decomposition.

### Grid, domain and stocks

Projections were performed on a 0.5° global grid. The mineral-soil domain comprises cells meeting the following criteria: SoilGrids 0–30 cm SOC ≤ 120 g kg^{−1}, organic-pixel fraction < 0.5, vegetated land-cover fraction ≥ 10%, water and snow fractions each < 50%, latitude ≥ 60° S and complete predictors. This domain encompasses {{N_CELLS}} cells covering {{AREA_DOMAIN}} Mkm^{2}, excluding 6,110 organic or peat-rich cells (8.4 Mkm^{2}). Consensus land-cover fractions[@tuanmu2014] served as area weights for cropland, forest, grassland, shrubland and tundra budgets, with herbaceous and shrub cover at baseline MAT < 0 °C assigned to tundra and held fixed under warming. Climate zones were defined rule-based: dryland (aridity index < 0.65), tropical humid (MAT ≥ 20 °C), boreal–polar (MAT < 0 °C) and temperate humid (all remaining cells). On the grid, each cell was predicted three times—once per fractionation scheme encoded as a hard one-hot vector—and averaged using the training prevalences πₘ as fixed weights:
c_l = sum_{m=1}^{3} π_m c_l(x, e_m)   (1)
so that all projected changes arise solely from climate. For each layer l (0–5, 5–15 and 15–30 cm) of thickness h_l, predicted concentration c_l was converted to carbon stock and summed over layers:
S_cell = sum_{l=1}^{3} [ c_l ρ_l h_l (1 − v_l / 100) ] / 100   (2)
where S is stock (kg C m^{−2}), c is concentration (g C kg^{−1}), ρ is SoilGrids BD (g cm^{−3}, used only here), h is layer thickness (cm) and v is cfvo (%). Global and regional totals (Pg C) were computed as:
S_Pg = 10⁻⁶ sum_i S_i A_i   (3)
where A_i is cell or land-cover area (km[@toddbrown2014]). A legacy-like sensitivity domain (29,090 cells, {{AREA_LEGACY}} Mkm^{2}) replicated the stricter water and snow thresholds of an earlier mask.

$$eq:method
\hat{c}_{l} = \sum_{m=1}^{3} \pi_{m}\,\hat{c}_{l}\bigl(\mathbf{x}, \mathbf{e}_{m}\bigr)
$$

$$eq:stock
S_{\mathrm{cell}} = \sum_{l=1}^{3} \frac{c_{l}\,\rho_{l}\,h_{l}\,(1-v_{l}/100)}{100}
$$

$$eq:pg
S_{\mathrm{Pg}} = 10^{-6}\sum_{i} S_{i}\,A_{i}
$$

### POC fraction with two weightings

To ensure internal consistency with stock budgets, fPOC was derived directly from predicted POC and MAOC stocks rather than modelled independently. Area-weighted and stock-weighted fPOC were defined as:
f_area = [ sum_i A_i POC_i / (POC_i + MAOC_i) ] / sum_i A_i   (4)
f_stock = [ sum_i A_i POC_i ] / [ sum_i A_i (POC_i + MAOC_i) ]   (5)
We report ΔfPOC in percentage points and relative to baseline, alongside 95% intervals and the fraction of ensemble members with ΔfPOC < 0, without imposing an arbitrary threshold for a "structural shift".

$$eq:fpoc_area
f_{\mathrm{area}} = \frac{\sum_{i} A_{i}\,\mathrm{POC}_{i}/(\mathrm{POC}_{i}+\mathrm{MAOC}_{i})}{\sum_{i} A_{i}}
$$

$$eq:fpoc_stock
f_{\mathrm{stock}} = \frac{\sum_{i} A_{i}\,\mathrm{POC}_{i}}{\sum_{i} A_{i}\,(\mathrm{POC}_{i}+\mathrm{MAOC}_{i})}
$$

### Statistical models and validation

Log-transformed POC and MAOC concentrations were modelled using gradient-boosted trees (XGBoost)[@chen2016] with fixed regularization hyperparameters (maximum depth 4, minimum child weight 10, L2 penalty 2.0, L1 penalty 0.5; 221 trees for POC and 280 for MAOC). Predictions were back-transformed using Duan's smearing estimator[@duan1983] fitted exclusively on the training rows of each model:
ĉ = exp(μ̂) × (1/n) sum_{j=1}^{n} exp(e_j)   (6)
where μ̂ is the log-scale prediction and e_j are training residuals (full-data smearing factors: 1.158 for POC and 1.098 for MAOC). Predictive skill was evaluated under three cross-validation schemes: site-grouped tenfold CV ({{N_SITES}} groups) and tenfold spatial-block CV using 200 km (618 groups) and 500 km (295 groups) spherical blocks[@roberts2017; @valavi2019]⁻⁶⁴. Hyperparameters, tree counts and smearing factors were never tuned on outer test folds. In-sample R[@toddbrown2014] values (0.69 for POC; 0.66 for MAOC) exceed out-of-fold values, reflecting stronger fit to training sites than to new locations. As a structural check, a GAM with identical predictors[@wood2011] was compared against boosted trees along the MAT gradient (with other predictors held at training medians; Supplementary Fig. 2, evaluated within {{MAT_P5}}–{{MAT_P95}} °C because log-scale splines are unbounded outside this range, with 5 cold-end curves flagged). Because this one-dimensional check holds collinear PET and aridity fixed while varying MAT, we also projected both model classes under joint CMIP6 climate fields at 2 °C and 4 °C (Supplementary Note 1). SHAP values[@lundberg2020] were used for feature attribution and AOA weighting.

$$eq:smear
\hat{c} = \exp(\hat{\mu})\,\frac{1}{n}\sum_{j=1}^{n}\exp(e_{j})
$$

### Uncertainty

For each of {{NBOOT}} site-grouped bootstrap replicates[@efron1979], sites were resampled with replacement, all rows of each drawn site were retained, and the same draws were used for POC and MAOC. Both models were then refitted with frozen hyperparameters and their own smearing factors. For member *g* and replicate *b*, the paired change is

$$eq:boot
\Delta S_{g,b} = S_{b}\bigl(\mathbf{x}^{\mathrm{fut}}_{g}\bigr) - S_{b}\bigl(\mathbf{x}^{\mathrm{base}}\bigr)
$$

Every projected change, share or ratio reported in the text, figures and tables is the median of the pooled *b* × *g* members, with equal weight per member, and its interval is the 2.5th and 97.5th percentiles of the same members. Ratios and shares were computed within each member before pooling. Because each quantity is summarized by its member-level median, medians of sums or differences can differ slightly from sums or differences of medians. The intervals combine parameter (training-sample) and GCM spread but not cross-validated prediction error or uncertainty in model structure. {{NBOOT}} replicates is a computational compromise. Baseline stocks are from the full-data models, which involve no GCM.

### Climate projections and model selection

GWL climates were derived from the WorldClim 2.1 downscaled CMIP6 archive[@fick2017; @eyring2016] for SSP5-8.5 (main) and SSP2-4.5 (sensitivity)[@oneill2016]⁻⁷⁰. For each GCM, the 20-year window centred on the crossing of 1.5, 2, 3 and 4 °C above 1850–1900[@hauser_gwl] was mapped to downscaled periods via linear interpolation between the 1970–2000 baseline and future 20-year windows. Models not reaching a given GWL were not imputed. All changes were paired: each future climate field was evaluated with the same model replicate and differenced against its own baseline prediction. BCC-CSM2-MR was excluded from the main ensemble because its downscaled WorldClim precipitation diverges sharply from its raw CMIP6 output: under SSP5-8.5 (2021–2040), land-mean WorldClim BIO12 increases by 254.8 mm yr^{−1} versus 15.4 mm yr^{−1} in raw CMIP6 (ratio 16.5, compared with 0.21–0.96 across all other models; Supplementary Fig. 3). Archived files were byte-identical to the official distribution, with no published erratum. Results for the full {{NGCM_SSP585_20_16}}-model ensemble are reported as a sensitivity analysis.

Uncertainty
We generated 200 paired site-grouped bootstrap replicates[@efron1979] by resampling sites with replacement (retaining all observations per drawn site) and refitting both POC and MAOC models with frozen hyperparameters and replicate-specific smearing factors. For GCM g and bootstrap replicate b, the paired change is:
ΔS_{g,b} = S_b(x_g^fut) − S_b(x^base)   (7)
Every projected change, share or ratio reported in the text, figures and tables is the median across pooled b × g members (weighted equally per member), with 95% intervals given by the 2.5th and 97.5th percentiles. Ratios and shares were computed within each member prior to pooling. Because each quantity is summarized by its member-level median, medians of sums or differences can differ slightly from sums or differences of medians. Reported intervals combine training-sample and GCM spread but exclude cross-validated prediction error and structural model uncertainty. Running 200 replicates represents a computational compromise. Baseline stocks are taken from the full-data models, which involve no GCM.

### Area of applicability

The AOA[@meyer2021] was computed in a reduced space of {{N_AOA_FEAT}} continuous predictors, retaining CS as the sole texture axis (climate, elevation, pH, cfvo and CS; BD excluded). Predictors were standardized using training means and standard deviations, and each variable j was weighted by w_j, its share of the arithmetic mean of the mean absolute SHAP values from the full POC and MAOC models (defining a single shared AOA mask). Cell dissimilarity is the weighted Euclidean distance to the nearest training site s:
d_NN(i) = min_s [ sum_j w_j (z_{ij} − z_{sj})[@toddbrown2014] ]^(1/2)   (8)
and the AOA is defined as:
AOA = { i : d_NN(i) ≤ Q_0.95(d_NN^LOSO) }   (9)
where the threshold (0.32) is the 95th percentile of leave-one-site-out (LOSO) training distances. The mask was computed once at baseline and held fixed so that inside- and outside-AOA budgets are paired on a constant spatial support. Climatic novelty at 4 °C (SSP5-8.5) was assessed separately by recomputing d_NN for each GCM using the baseline weights, standardization and threshold; shifts in AOA area are not counted as carbon changes.

$$eq:di
d_{\mathrm{NN}}(i) = \min_{s}\Bigl[\sum_{j} w_{j}\,\bigl(z_{ij} - z_{sj}\bigr)^{2}\Bigr]^{1/2}
$$

$$eq:aoa
\mathrm{AOA} = \{\, i : d_{\mathrm{NN}}(i) \le Q_{0.95}\bigl(d^{\mathrm{LOSO}}_{\mathrm{NN}}\bigr) \}
$$

### Mineral capacity, saturation and deficit

Mineral classes were derived from the topsoil clay-mineral map of Ito and Wagai[@ito2017], where p_HM is the proportion of 2:1 phyllosilicates (illite/mica, smectite, vermiculite and chlorite) relative to those minerals plus kaolinite and gibbsite; cells with p_HM ≥ 0.5 were classified as HM. Treated as a fixed baseline stratifier rather than a predictor, this classification matches the site mineral labels in Sun et al.[@sun2026] (which were extracted from the same map) at 100% of {{PHM_NSITES}} classified sites. Following Georgiou et al.[@georgiou2022], protective capacity is:
MOC_max = β_k × CS   (10)
with β_HM = 0.86 ± 0.09 and β_LM = 0.48 ± 0.06 g C kg^{−1} per % CS (90% intervals), integrated over the same three soil layers as equation ({{EQ:stock}}). Saturation deficit (D) and saturation (s) are:
D = MOC_max − MAOC,   s = MAOC / MOC_max   (11)
and, under fixed texture and mineralogy:
ΔD = −ΔMAOC   (12)
A Hassink-type capacity relation[@hassink1997] was not substituted because it is defined for the <20 µm fraction, which is not interchangeable with the nominal <63 µm fraction used here and by Georgiou et al.[@georgiou2022].

$$eq:cap
\mathrm{MOC}_{\max} = \beta_{k}\,\mathrm{CS}
$$

$$eq:deficit
D = \mathrm{MOC}_{\max} - \mathrm{MAOC},\qquad s = \mathrm{MAOC}/\mathrm{MOC}_{\max}
$$

$$eq:ddef
\Delta D = -\Delta \mathrm{MAOC}
$$

### Radiocarbon turnover times

Fraction Δ^{14}C measurements were extracted from ISRaD[@heckman2022; @lawrence2020], restricted to density-fraction records within 0–30 cm in non-organic soils sampled up to 2019 (31 post-2019 MAOC rows were excluded). Although the Sun et al.[@sun2026] training set is predominantly particle-size based whereas ISRaD is density-based (heavy versus light fractions), the density heavy fraction and particle-size <53/63 µm MAOC are widely treated as comparable functional pools in global syntheses[@lavallee2020; @poeplau2018]. For a homogeneous steady-state pool with turnover time τ = 1/k, the modern-fraction ratio F′ = Δ^{14}C/1000 + 1 evolves as[@sierra2014; @stuiver1977]:
dF′/dt = k F′_atm(t) − (k + λ) F′   (13)
with λ = ln(2)/5,730 yr^{−1}, spun up from 50,000 years BP. Atmospheric Δ^{14}C combines IntCal20 and SHCal20 through 1940[@reimer2020; @hogg2020] with the annual hemispheric series for 1941–2019[@hua2022], without post-2019 extrapolation. Turnover times were pooled hierarchically:
log(τ_i) ~ N(μ + u_{s(i)}, σ~w~[@toddbrown2014]),   u_s ~ N(0, σ~b~[@toddbrown2014]),   Δ^{14}C_i ~ N(Δ^{14}C(τ_i), σ~m~[@toddbrown2014])   (14)
Posteriors were evaluated on a grid over (μ, σ~w~, σ~b~) with τ constrained to 1–10[@melillo2017] years, integrating over multimodal bomb-era likelihoods. Because ISRaD records lack measurement uncertainties, we set σ~m~ = 20‰ (with 10‰ and 40‰ as sensitivities) and verified predictive coverage via fivefold study-grouped cross-validation. Here τ represents an effective single-pool turnover time rather than a radiocarbon age[@trumbore2000; @shi2020]. To test regional applicability where MAOC losses peak, the model was refitted by climate zone after matching each profile to baseline grid climate (Supplementary Note 4).

$$eq:c14
\frac{dF'}{dt} = k\,F'_{\mathrm{atm}}(t) - (k+\lambda)\,F'
$$

$$eq:hier
\log\tau_{i} \sim \mathcal{N}\bigl(\mu + u_{s(i)},\,\sigma_{w}^{2}\bigr),\quad u_{s} \sim \mathcal{N}(0,\sigma_{b}^{2}),\quad \Delta^{14}\mathrm{C}_{i} \sim \mathcal{N}\bigl(\Delta^{14}\mathrm{C}(\tau_{i}),\,\sigma_{m}^{2}\bigr)
$$

### Conditional relaxation scenarios

Trajectories integrate equation ({{EQ:relax}}). For each ensemble member, committed stock S*(t) ramps linearly from zero in 1985 through that member's changes at its GWL window-centre years and remains constant at the target GWL after arrival. Realized stock S(t) relaxes towards S*(t) as:
dS/dt = [ S*(t) − S(t) ] / τ   (15)
integrated with Δt = 0.1 years (maximum difference from Δt = 0.01 years: <10⁻⁴). Accounting for inter-site heterogeneity, the aggregate trajectory is the expectation of the single-pool response over log(τ) ~ N(μ, σ~w~[@toddbrown2014] + σ~b~[@toddbrown2014]), assuming τ is independent of cell-level committed change. Pairing bootstrap replicate b with posterior draw b (σ~m~ = 20‰) yields the realized fraction:
φ(t) = [ S(t) − S_0 ] / [ S*(t_arr) − S_0 ]   (16)
jointly propagating bootstrap, GCM and τ uncertainty. Arrival times correspond to 20-year window centres rather than first-crossing years, and overshoot pathways were not considered. A single-τ variant (τ = exp(μ)) is provided in the Supplementary Information. To test the constant-τ assumption, turnover was allowed to accelerate with warming (equation ({{EQ:q10}})):
τ(t) = τ_0 × *Q₁₀*^(−ΔT(t)/10)   (17)
with τ_0 drawn from the same population distribution, ΔT(t) rising linearly from 1985 to (GWL − 0.5) °C at arrival (accounting for ≈0.5 °C of warming by 1985), and *Q₁₀* = 1, 1.5 and 2 evaluated on the same integrator (Supplementary Note 5; *Q₁₀* = 1 recovers the main-text constant-τ results). MAOC trajectories use the heavy-fraction posterior; POC trajectories use the free plus occluded light-fraction posterior (with unspecified light fractions as a variant) and are treated strictly as sensitivity bounds because POC turnover is not identifiable.

$$eq:frac
\phi(t) = \frac{S(t) - S_{0}}{S^{*}(t_{\mathrm{arr}}) - S_{0}}
$$

$$eq:q10
\tau(t) = \tau_{0}\,Q_{10}^{-\Delta T(t)/10}
$$

$$eq:relax
\frac{dS}{dt} = \frac{S^{*}(t) - S(t)}{\tau}
$$
