"""
IR-based traceability link recovery: documentation (requirements) -> source code.
Variants:  V1 baseline VSM | V2 +identifier splitting | V3 +abbreviation expansion | V4 +LSI
Run:  python traceability.py
Needs: numpy, pandas, scikit-learn, matplotlib   (nltk is used for stemming if installed)
"""
import re, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD          # TruncatedSVD on TF-IDF == LSI
from dataset import REQUIREMENTS, CODE, ANSWER_SET

# ---------------------------------------------------------------- pre-processing
JAVA_WORDS = set("""public private protected void return class int string new if else this null true false
static final import package boolean double list date throw throws extends implements""".split())
STOP = set(ENGLISH_STOP_WORDS) | JAVA_WORDS

ABBREV = {"cust": "customer", "qty": "quantity", "addr": "address", "pwd": "password",
          "msg": "message", "amt": "amount", "ord": "order", "prod": "product",
          "prods": "products", "cc": "credit card", "rcpt": "receipt", "inv": "invoice",
          "sms": "text message", "sess": "session", "req": "request", "repo": "repository"}

try:
    from nltk.stem import PorterStemmer
    _ps = PorterStemmer(); stem = _ps.stem
except Exception:                                   # tiny fallback stemmer (offline sandbox)
    def stem(w):
        for suf in ("ations", "ation", "ings", "ing", "ers", "er", "ed", "es", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 3:
                w = w[:-len(suf)]; break
        if len(w) > 3 and w[-1] == w[-2]: w = w[:-1]
        return w

def split_identifier(tok):
    """cancelOrder -> cancel order ; hash_pwd -> hash pwd ; SMSGateway -> sms gateway"""
    tok = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", tok)
    tok = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", tok)
    return tok.replace("_", " ").lower().split()

def preprocess(text, split=False, expand=False):
    raw = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text)
    tokens = []
    for t in raw:
        tokens += split_identifier(t) if split else [t.lower()]
    if expand:
        out = []
        for t in tokens: out += ABBREV.get(t, t).split()
        tokens = out
    return " ".join(stem(t) for t in tokens if t not in STOP and len(t) > 1)

# ---------------------------------------------------------------- model
def score_matrix(reqs, code, split=False, expand=False, lsi_k=None):
    """returns (req_ids, code_ids, similarity matrix [n_req x n_code])"""
    rid, cid = list(reqs), list(code)
    D = [preprocess(code[c], split, expand) for c in cid]
    Q = [preprocess(reqs[r], split, expand) for r in rid]
    vec = TfidfVectorizer(token_pattern=r"\S+", sublinear_tf=True)
    Xd = vec.fit_transform(D); Xq = vec.transform(Q)
    if lsi_k:
        svd = TruncatedSVD(n_components=lsi_k, random_state=0).fit(Xd)
        Xd, Xq = svd.transform(Xd), svd.transform(Xq)
    return rid, cid, cosine_similarity(Xq, Xd)

VARIANTS = {
    "V1 Baseline VSM":        dict(split=False, expand=False, lsi_k=None),
    "V2 + Identifier split":  dict(split=True,  expand=False, lsi_k=None),
    "V3 + Abbrev. expansion": dict(split=True,  expand=True,  lsi_k=None),
    "V4 + LSI (k=10)":        dict(split=True,  expand=True,  lsi_k=10),
}

# ---------------------------------------------------------------- evaluation
def is_true(r, c): return c in ANSWER_SET[r]

def topn_metrics(rid, cid, S, n):
    tp = ret = 0
    for i, r in enumerate(rid):
        top = np.argsort(-S[i])[:n]
        ret += len(top); tp += sum(is_true(r, cid[j]) for j in top)
    total = sum(len(v) for v in ANSWER_SET.values())
    return tp / total, tp / ret                       # recall, precision

def threshold_metrics(rid, cid, S, th):
    tp = ret = 0
    for i, r in enumerate(rid):
        for j, c in enumerate(cid):
            if S[i, j] >= th: ret += 1; tp += is_true(r, c)
    total = sum(len(v) for v in ANSWER_SET.values())
    return tp / total, (tp / ret if ret else 0.0)

def mean_avg_precision(rid, cid, S):
    aps = []
    for i, r in enumerate(rid):
        order = np.argsort(-S[i]); hits = 0; prec = []
        for rank, j in enumerate(order, 1):
            if is_true(r, cid[j]): hits += 1; prec.append(hits / rank)
        aps.append(np.mean(prec))
    return float(np.mean(aps))

def pr_curve(rid, cid, S):
    pairs = sorted(((S[i, j], is_true(r, cid[j])) for i, r in enumerate(rid) for j in range(len(cid))), key=lambda x: -x[0])
    total = sum(len(v) for v in ANSWER_SET.values()); tp = 0; R = []; P = []
    for k, (_, ok) in enumerate(pairs, 1):
        tp += ok; R.append(tp / total); P.append(tp / k)
    return R, P

# ---------------------------------------------------------------- main
if __name__ == "__main__":
    total = sum(len(v) for v in ANSWER_SET.values())
    print(f"Dataset: {len(REQUIREMENTS)} requirements, {len(CODE)} code files, {total} true links\n")

    results, curves, mats = [], {}, {}
    for name, cfg in VARIANTS.items():
        rid, cid, S = score_matrix(REQUIREMENTS, CODE, **cfg); mats[name] = (rid, cid, S)
        row = {"Variant": name}
        for n in (1, 3, 5):
            r, p = topn_metrics(rid, cid, S, n); row[f"R@{n}"] = r; row[f"P@{n}"] = p
        row["MAP"] = mean_avg_precision(rid, cid, S)
        results.append(row); curves[name] = pr_curve(rid, cid, S)
    df = pd.DataFrame(results).round(3)
    print("=== Top-N evaluation (R = recall, P = precision) ===")
    print(df.to_string(index=False))

    print("\n=== Threshold evaluation (Recall / Precision) ===")
    trows = []
    for name in VARIANTS:
        rid, cid, S = mats[name]; row = {"Variant": name}
        for th in (0.1, 0.2, 0.3, 0.4):
            r, p = threshold_metrics(rid, cid, S, th); row[f"th={th}"] = f"{r:.2f}/{p:.2f}"
        trows.append(row)
    print(pd.DataFrame(trows).to_string(index=False))

    print("\n=== LSI: effect of k (V3 pre-processing + LSI) ===")
    krows = []
    for k in (3, 5, 8, 10, 12, 14):
        rid, cid, S = score_matrix(REQUIREMENTS, CODE, True, True, k)
        r1, p1 = topn_metrics(rid, cid, S, 1)
        krows.append({"k": k, "R@1": round(r1, 3), "P@1": round(p1, 3), "MAP": round(mean_avg_precision(rid, cid, S), 3)})
    print(pd.DataFrame(krows).to_string(index=False))

    print("\n=== Example: R01 'cancel an order' - top-3 ranking per variant ===")
    for name in VARIANTS:
        rid, cid, S = mats[name]; i = rid.index("R01")
        top = np.argsort(-S[i])[:3]
        print(f"{name:26s}", [f"{cid[j]} ({S[i,j]:.2f}){'*' if is_true('R01', cid[j]) else ''}" for j in top])
    print("(* = correct link)")

    print("\n=== Example: R04 'basket ... quantity' - top-3 ranking per variant ===")
    for name in VARIANTS:
        rid, cid, S = mats[name]; i = rid.index("R04")
        top = np.argsort(-S[i])[:3]
        print(f"{name:26s}", [f"{cid[j]} ({S[i,j]:.2f}){'*' if is_true('R04', cid[j]) else ''}" for j in top])

    print("\n=== Missed links in best variant (not in top-3) ===")
    best = max(results, key=lambda x: x["MAP"])["Variant"]; rid, cid, S = mats[best]
    for i, r in enumerate(rid):
        top = [cid[j] for j in np.argsort(-S[i])[:3]]
        for c in ANSWER_SET[r]:
            if c not in top: print(f"  {r} -> {c} missed  ({REQUIREMENTS[r]})")

    df.to_csv("results.csv", index=False)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for name, (R, P) in curves.items(): ax[0].plot(R, P, label=name)
    ax[0].set_xlabel("Recall"); ax[0].set_ylabel("Precision"); ax[0].set_title("Precision-Recall curve"); ax[0].legend(); ax[0].grid(alpha=.3)
    ax[1].bar([n.split()[0] for n in df.Variant], df.MAP, color=["#999", "#6a9", "#69c", "#c76"])
    for x, v in enumerate(df.MAP): ax[1].text(x, v + .01, f"{v:.2f}", ha="center")
    ax[1].set_ylim(0, 1.05); ax[1].set_title("Mean Average Precision (MAP)"); ax[1].set_ylabel("MAP")
    plt.tight_layout(); plt.savefig("results.png", dpi=150)
    print("\nSaved: results.csv, results.png")
