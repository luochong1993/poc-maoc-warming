## Methods

### Observations

POC and MAOC concentrations (g kg^{−1}) were taken from the mineral-soil subset of Sun et al., who report a known 0–30 cm sampling depth, fractionation method and a high- or low-activity mineral label (mineral-activity class)[@sun2026]. After excluding organic soils with SOC > 120 g kg^{−1} (n = {{ORG_N}}), {{ANT_ROWS}} Antarctic rows that fall outside the 0.5° analysis grid, and rows lacking essential covariates, {{SUN_ROWS}} observations at {{SUN_SITES}} sites remained. Fractionation methods in this set are particle-size ({{METHOD_PS}} rows), combined particle-size and density ({{METHOD_PSD}}) and density ({{METHOD_D}}). fPOC was defined as POC / (POC + MAOC):

$$eq:fpoc
f_{\mathrm{POC}} = \frac{\mathrm{POC}}{\mathrm{POC}+\mathrm{MAOC}}
$$

A second fPOC compilation added the samples of Liu et al.[@liu2025], whose reported stocks (Mg C ha^{−1}) cannot be pooled with Sun concentrations, but whose fPOC is commensurable. Only Liu rows flagged as strict duplicates—same 0.01° cell, same land cover and |ΔfPOC| ≤ 0.02—were removed ({{LIU_DUP}} rows). Liu records have no per-row sampling depth; depth midpoint was filled as 20 cm. The merged fPOC table has {{FPOC_ROWS}} rows at {{FPOC_SITES}} sites (Sun {{SUN_FPOC_ROWS}} / {{SUN_SITES_FPOC}} sites; Liu {{LIU_ROWS}} / {{LIU_SITES}} sites). Mineral-activity labels at Sun sites follow Ito and Wagai, the same source used by Georgiou et al.[@ito2017; @georgiou2022]. High-activity minerals are 2:1 phyllosilicates (and poorly crystalline minerals grouped with them in the synthesis); low-activity minerals are 1:1 kaolinite–gibbsite.

### Capacity, saturation and the CS adjustment

Site-level MOC~max~ was computed from the Georgiou 95th-quantile, zero-intercept model[@georgiou2022],

$$eq:mocmax
\mathrm{MOC}_{\max} = \beta \times \mathrm{CS}\,(\%)
$$

with β = {{BETA_HM}} ± {{BETA_HM_CI}} g C kg^{−1} per percent CS for high-activity minerals (β_HM) and β = {{BETA_LM}} ± {{BETA_LM_CI}} for low-activity minerals (β_LM); the intercept is forced through the origin. Saturation and the deficit are

$$eq:deficit
D = \mathrm{MOC}_{\max} - \mathrm{MAOC}
$$

$$eq:sat
S = \frac{\mathrm{MAOC}}{\mathrm{MOC}_{\max}}
$$

Predictions are not capped at MOC~max~. The organo-mineral association that underlies this capacity is a surface interaction, not an unlimited sink[@kleber2007; @six2002]. Sun site CS is the 1 km Harmonized World Soil Database value used in that compilation[@hwsd2]; the prediction grid uses SoilGrids 0–30 cm clay plus silt[@poggio2021]. The two CS products have Pearson r = {{CS_R}} (n = {{CS_N}}), with a median Sun − SoilGrids difference of {{CS_MED}} percentage points. For the main maps we therefore used

$$eq:csadj
\mathrm{CS}_{\mathrm{adj}} = \mathrm{clip}(a + b \times \mathrm{CS}_{\mathrm{SG}},\, 0,\, 100)
$$

with a = {{CS_A}} and b = {{CS_B}} fitted on the Sun mineral sites (r^{2} = {{CS_R2}}), and repeated the projection with raw SoilGrids CS as a sensitivity at baseline and at 2 °C and 4 °C under SSP5-8.5. A Hassink-type capacity calculation was not applied directly because its <20 μm particle-size fraction is not interchangeable with the nominal <63 μm fraction used to derive the Georgiou capacity relation (Supplementary Note 1)[@hassink1997; @georgiou2022].

On the 0.5° grid, mineral activity is not observed. A logistic classifier was trained on site-level HM/LM labels using mean annual temperature (MAT), aridity index (AI), mean annual precipitation (MAP), SoilGrids clay, SoilGrids CS and latitude, with the same site-grouped 10-fold scheme as the stock models (cross-validated AUC {{HM_AUC}}, accuracy {{HM_ACC}}, n = {{HM_N}}). The predicted probability p_HM was used to form a soft slope,

$$eq:softbeta
\beta = \beta_{\mathrm{LM}} + (\beta_{\mathrm{HM}} - \beta_{\mathrm{LM}})\, p_{\mathrm{HM}}
$$

and MOC~max~ = β × CS as in equation ({{EQ:mocmax}}). Because texture and mineralogy are held fixed, Δdeficit = −ΔMAOC at every grid cell:

$$eq:ddef
\Delta D = -\Delta \mathrm{MAOC}
$$

### Statistical models

POC, MAOC and fPOC were modelled with extreme gradient boosting[@chen2016]. Numeric predictors were MAT, diurnal temperature range, temperature seasonality, MAP, precipitation seasonality, AI, elevation, CS (Sun CS at sites; CS_adj or raw SoilGrids CS on the grid) and depth midpoint. Categorical predictors were fractionation method and land-cover class. POC and MAOC were modelled on the natural-log scale and retransformed with a smearing estimator fitted on training residuals of each cross-validation fold and, for projection, on the full mineral training set[@duan1983]:

$$eq:smear
\hat{y} = \exp(\hat{\mu}) \times \frac{1}{n}\sum_{j=1}^{n}\exp(e_j)
$$

where ŷ is the retransformed concentration (g kg^{−1}), μ̂ is the model's prediction on the natural-log scale, and e_j = y_j − μ̂_j are the training residuals of that fold (or of the full mineral training set, for projection). fPOC was modelled on the raw scale and clipped to [0, 1]. Fixed hyperparameters, selected before the projection, were {{XGB_NEST}} trees, maximum depth {{XGB_DEPTH}}, learning rate {{XGB_LR}}, subsample and column subsample {{XGB_SUB}}, minimum child weight {{XGB_MCW}}, histogram tree method and random seed {{SEED}}. Cross-validation was a site-grouped random 10-fold scheme (unique location to six decimal degrees); it was not spatially blocked, so the reported skill may be optimistic relative to a geographically blocked assessment[@ploton2020; @roberts2017; @valavi2019; @wadoux2020]. Training-scale SHAP values were computed for interpretation only[@lundberg2020]. A Sun-only fPOC model, using the same predictors except that the Liu mixed method is absent, was trained as a control.

### Grid, stocks and climate

The analysis grid is 0.5°, from 90° N to 60° S. The mineral vegetated mask requires finite climate, CS, elevation, bulk density, coarse fragments and area, SoilGrids 0–30 cm SOC ≤ 120 g kg^{−1}, a vegetated fraction (tree + shrub + herb + crop) ≥ 0.10, water and snow fractions each < 0.50, and latitude ≥ −60°. The analysis is restricted to the top 30 cm, a depth that contains a large share of global SOC but not the whole profile[@jobbagy2000; @jackson2017]. Land cover on the grid was taken from a global consensus product[@tuanmu2014] and assigned to cropland, forest, grassland, shrubland or tundra (the last defined as MAT < 0 °C and a dominant herb or shrub cover). Climate zones follow a simple rule, not a biome map: dryland if AI < 0.65; tropical humid if MAT ≥ 20 °C and AI ≥ 0.65; boreal–polar if MAT < 0 °C; otherwise temperate humid. Grid projections used method = particle-size and depth midpoint = 15 cm. Concentration was converted to stock as

$$eq:stock
\mathrm{stock}\ (\mathrm{kg\,C\,m^{-2}}) = \frac{\mathrm{conc} \times \mathrm{BD} \times 30 \times (1-\mathrm{cfvo}/100)}{100}
$$

where conc is the predicted concentration (g kg^{−1}), BD is bulk density (g cm^{−3}), 30 is the depth in centimetres and cfvo is the coarse-fragment volume (%); Pg C is the area-weighted sum. Bulk density and coarse-fragment volume are SoilGrids 0–30 cm means[@poggio2021].

Climate at each GWL was taken from an existing WorldClim CMIP6 0.5° archive built on Hauser warming-level windows[@fick2017; @eyring2016; @hauser_gwl]. Fifteen models were retained after excluding BCC-CSM2-MR, as in the companion total-carbon analysis: ACCESS-CM2, ACCESS-ESM1-5, CanESM5, CMCC-ESM2, CNRM-CM6-1, CNRM-ESM2-1, EC-Earth3-Veg-LR, GISS-E2-1-G, HadGEM3-GC31-LL, INM-CM5-0, IPSL-CM6A-LR, MIROC6, MPI-ESM1-2-HR, MRI-ESM2-0 and UKESM1-0-LL. The ensemble follows the ScenarioMIP design for the SSP5-8.5 and SSP2-4.5 pathways and their associated greenhouse-gas concentrations[@oneill2016; @oneill2017; @riahi2017; @meinshausen2020]. Under SSP5-8.5 the ensemble size is {{nGCM_15}} at 1.5, 2 and 3 °C and {{nGCM_4}} at 4 °C; under SSP2-4.5 it is {{nGCM245_15}} at 1.5 and 2 °C, {{nGCM245_3}} at 3 °C and {{nGCM245_4}} at 4 °C ({{GCM4_245}}). The 4 °C SSP2-4.5 case is reported only as a sensitivity and is excluded from formal fPOC threshold tests. Land use and texture are held at the present in all projections.

### Uncertainty, AOA and threshold tests

For each of {{NBOOT}} site-grouped bootstrap replicates (sites drawn with replacement, all rows of a drawn site retained; seed {{SEED}}), the three models were refitted and applied to every GCM × GWL × SSP climate field. Reported intervals are the 2.5th–97.5th percentiles of the pooled bootstrap × GCM members. {{NBOOT}} is a computational compromise and does not capture the full posterior of the learning algorithm (Supplementary Note 3). The area of applicability was estimated from a SHAP-weighted, standardized feature space following Meyer and Pebesma[@meyer2021], with dissimilarity index

$$eq:aoa
\mathrm{DI} = d_{\mathrm{NN}} / \bar{d}
$$

and a Tukey threshold of

$$eq:aoathr
t = Q_3 + 1.5 \times \mathrm{IQR}
$$

A row-level leave-one-row-out DI for merged fPOC collapsed ({{AOA_ROW_ZERO}}% of training rows had DI = 0 because of same-site near-duplicates), producing a threshold of zero. The merged fPOC AOA was therefore recomputed with a site-grouped nearest neighbour (the nearest training row from a different site; threshold {{AOA_FPOC_THR}}). Only the fPOC AOA maps were overwritten; POC and MAOC AOA and the member budgets were left unchanged (Supplementary Note 2). AOA-restricted stock totals use the intersection of the POC and MAOC AOA ({{AOA_PM}}% of the mask at baseline; {{AOA_PM_4}}% at 4 °C under SSP5-8.5). Before inspecting the projections we declared that a change in area-weighted fPOC is detectable if its 95% interval excludes zero,

$$eq:detect
0 \notin \mathrm{CI}_{95}(\Delta f_{\mathrm{POC}})
$$

and a structure shift if |ΔfPOC| ≥ 0.02 and the interval excludes zero,

$$eq:shift
|\Delta f_{\mathrm{POC}}| \ge 0.02 \quad \mathrm{and} \quad 0 \notin \mathrm{CI}_{95}(\Delta f_{\mathrm{POC}})
$$

formally on SSP5-8.5.

### Committed versus realized change

The main results are space-for-time equilibria. As a sensitivity, reported only in the Supplementary Information, we applied a first-order ramp-response,

$$eq:ramp
f = 1 - \frac{\tau}{\Delta t}\bigl(1 - \exp(-\Delta t/\tau)\bigr)
$$

with Δt equal to the centre year of the GWL window minus 1985, following the companion total-carbon analysis. A fast bound set τ to stock/NPP, clipped to 1–1,000 years for POC and 5–5,000 years for MAOC, with NPP from a global MUSES product[@muses_npp], using the exact bounds

$$eq:taufast
\tau_{\mathrm{POC,fast}} = \mathrm{clip}(\mathrm{POC}/\mathrm{NPP},\, 1,\, 1000),\qquad \tau_{\mathrm{MAOC,fast}} = \mathrm{clip}((\mathrm{POC}+\mathrm{MAOC})/\mathrm{NPP},\, 5,\, 5000)
$$

in years, with stocks and NPP in kg C m^{−2} and kg C m^{−2} yr^{−1} (the MAOC fast bound uses the combined POC + MAOC stock). A slow bound used bulk 0–30 cm 14C-inferred ages[@shi2020; @shi2020_data]. Median τ is {{TAU_P_FAST}} years (interquartile range {{TAU_P_FAST_IQR}}) for the POC fast bound, {{TAU_M_FAST}} years ({{TAU_M_FAST_IQR}}) for the MAOC fast bound, and {{TAU_SLOW}} years ({{TAU_SLOW_IQR}}) for the 14C bound. The fast bound is optimistic (stock/NPP underestimates turnover time); the 14C bound overestimates the inertia of faster-cycling fractions[@carvalhais2014].
