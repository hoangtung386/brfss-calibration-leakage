"""Leakage audit runs on the real data and returns the four settings."""

from diabetes.experiments.leakage_audit import audit


def test_leakage_audit(raw_df):
    sample = raw_df.sample(20000, random_state=0)
    table = audit(sample, n_estimators=50)
    settings = set(zip(table["dedup"], table["split"], strict=True))
    assert settings == {
        ("none", "random"),
        ("none", "signature"),
        ("exact", "random"),
        ("exact", "signature"),
    }
    assert table["auroc"].between(0, 1).all()
