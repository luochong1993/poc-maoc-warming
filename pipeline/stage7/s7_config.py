"""Stage-7 (V2) paths and the no-BD feature list. Does not write to V1 output dirs."""
from pathlib import Path
import sys
sys.path.insert(0, "/workspace/topic2_POC_MAOC/revision_2026-11-25/pipeline")
import revutil as U

REV = U.REV
NUM_NOBD = [c for c in U.NUM if c != "sg_bdod_interval_weighted"]
assert "sg_bdod_interval_weighted" not in NUM_NOBD
assert "sg_cfvo_interval_weighted" in NUM_NOBD

# V3 outputs — never these V1 locations: models/, ensembles/, proj_revision/,
# summaries/*.json used by V1, figures_v2/, manuscript_v2/output_docs/
MODELS = REV / "models_v3"
ENSEMBLES = REV / "ensembles_v3"
PROJ = REV / "proj_revision_v3"
SUMMARIES = REV / "summaries_v3"
VALIDATION = REV / "validation_v3"
FIGURES = REV / "figures_v3"
MANUSCRIPT = REV / "manuscript_v3"
LOGS = REV / "logs"

for p in (MODELS, ENSEMBLES, PROJ, SUMMARIES, VALIDATION, FIGURES, MANUSCRIPT, LOGS):
    p.mkdir(parents=True, exist_ok=True)

# Texture axes excluded from AOA (collinear with CS). BD is also excluded (not a no-BD feature).
AOA_DROP = {"sg_clay", "sg_silt", "sg_sand", "sg_bdod"}
# Keep CS as the single texture axis; cfvo stays.


def patch_num():
    """Point revutil.design() at the no-BD numeric list for this process only."""
    U.NUM = list(NUM_NOBD)
    return U
