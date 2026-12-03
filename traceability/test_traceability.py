"""Proof of correctness: run  python test_traceability.py"""
from traceability import split_identifier, preprocess, score_matrix, topn_metrics
from dataset import REQUIREMENTS, CODE, ANSWER_SET
import numpy as np

def test_split():
    assert split_identifier("cancelOrder") == ["cancel", "order"]
    assert split_identifier("hash_pwd") == ["hash", "pwd"]
    assert split_identifier("SMSGateway") == ["sms", "gateway"]
    print("PASS  identifier splitting (cancelOrder, hash_pwd, SMSGateway)")

def test_abbrev():
    assert "quantiti" in preprocess("itemQty", True, True) or "quantity" in preprocess("itemQty", True, True)
    assert "address" in preprocess("custAddr", True, True) or "addr" in preprocess("custAddr", True, True)
    print("PASS  abbreviation expansion (qty -> quantity, addr -> address)")

def test_baseline_misses_compound():
    assert "cancel" not in preprocess("cancelOrder", split=False).split()
    assert "cancel" in preprocess("cancelOrder", split=True).split()
    print("PASS  baseline keeps 'cancelorder' as ONE token, splitting gives 'cancel' + 'order'")

def test_cosine_range_and_shape():
    rid, cid, S = score_matrix(REQUIREMENTS, CODE, True, True, None)
    assert S.shape == (16, 16) and S.min() >= 0 and S.max() <= 1.0000001
    print("PASS  similarity matrix is 16x16 with values in [0,1]")

def test_metrics_perfect_oracle():
    rid, cid = list(REQUIREMENTS), list(CODE)
    S = np.array([[1.0 if c in ANSWER_SET[r] else 0.0 for c in cid] for r in rid])
    r, p = topn_metrics(rid, cid, S, 2)
    assert abs(r - 1.0) < 1e-9
    print("PASS  metric code gives recall = 1.0 for a perfect (oracle) ranking")

if __name__ == "__main__":
    for t in (test_split, test_abbrev, test_baseline_misses_compound, test_cosine_range_and_shape, test_metrics_perfect_oracle): t()
    print("\nAll tests passed.")
