"""configs/protocol.yaml and the constants in code must agree."""

from pathlib import Path

from diabetes.calibration import STATES
from diabetes.experiments.ablation import OVERRIDES
from diabetes.io import load_yaml
from diabetes.models.base import EARLY_STOPPING_ROUNDS, MAX_ROUNDS
from diabetes.models.ordcal.model import MAX_EPOCHS, PATIENCE
from diabetes.models.ordcal.penalty import EPS, MIN_CELL_ROWS, N_BINS

ROOT = Path(__file__).resolve().parents[1]


def test_protocol_matches_code():
    proto = load_yaml(ROOT / "configs" / "protocol.yaml")
    assert proto["seeds"] == [3, 4, 5]
    assert proto["n_splits"] == 5
    assert proto["tuning"]["n_iter"] == 30
    assert proto["ordcal"]["max_epochs"] == MAX_EPOCHS == 200
    assert proto["ordcal"]["patience"] == PATIENCE == 10
    assert proto["ordcal"]["penalty_eps"] == EPS == 1.0
    assert proto["ordcal"]["min_cell_rows"] == MIN_CELL_ROWS == 50
    assert proto["ece"]["n_bins"] == N_BINS == 10
    assert MAX_ROUNDS == 2000
    assert EARLY_STOPPING_ROUNDS == 50
    assert proto["bootstrap"]["n_boot"] == 2000


def test_protocol_model_lists():
    proto = load_yaml(ROOT / "configs" / "protocol.yaml")
    assert proto["models"] == [
        "logreg",
        "lightgbm",
        "xgboost",
        "catboost",
        "ordcal",
    ]
    assert set(proto["baselines"]) <= set(proto["models"])


def test_protocol_lists_match_code():
    proto = load_yaml(ROOT / "configs" / "protocol.yaml")
    assert proto["ablations"] == list(OVERRIDES)
    assert tuple(proto["calibration"]["states"]) == STATES
