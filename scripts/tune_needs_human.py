"""Tune the needs_human thresholds (SPEC promise 5) on the validation split.

Usage: uv run python -W ignore::FutureWarning scripts/tune_needs_human.py

A petition goes to a human when   top-department probability < CONF   OR   second probability >= TOP2.
We train e5_rules on the train side of the seeded 80/20 split (the same split_val that kural.eval
uses), predict the val side, and sweep both thresholds. For each pair we print:
  share      = share of val petitions sent to a human
  acc_rest   = department accuracy on the petitions NOT sent to a human
  caught     = wrong department predictions that were sent to a human (out of all wrong ones)
  multi      = multi-issue petitions (data/generated/multi_issue_ids.txt) in val that were flagged
Choice rule: among pairs with 10-25% sent to a human, take the one that catches the most wrong
predictions; ties go to the smaller share. Saved to results/needs_human_<time>.json, which
pipeline.py reads.
"""
import json
from datetime import datetime

import numpy as np

import kural.config as cfg  # first: sets HF_HOME inside the repo
from kural.eval import SEED, split_val
from kural.models import E5Rules
from kural.multi_issue import fragment_predictions, two_problem_departments
from kural.schema import load_jsonl

CONF_GRID = [round(0.10 + 0.05 * i, 2) for i in range(0, 15)]       # 0.10 .. 0.80
TOP2_GRID = [round(0.10 + 0.05 * i, 2) for i in range(0, 10)] + [1.01]  # 1.01 = rule off
SHARE_MIN, SHARE_MAX = 0.10, 0.25  # wanted share sent to a human (task brief)
P_SENT_GRID = [round(0.30 + 0.05 * i, 2) for i in range(0, 15)]  # 0.30 .. 1.00 (1.0 = rule off)
MAX_FALSE_TWO = 0.05  # allowed share of single-problem petitions wrongly flagged as two problems


def tune_two_problem(setup, val, val_rows, conf, top2, multi_ids, records):
    """Sweep P_SENT. Part A: val split only. Part B: all petitions, using the SAME classifier
    trained on the train split only (more multi-issue examples, 15 instead of 3).
    CAVEAT for part B: train-side petitions are in-sample for the whole-petition classifier,
    though it never saw their sentence fragments as separate examples; so the false-two-problem
    rate on train-side singles is probably optimistic. Part A is the unbiased one."""
    split_name = {}
    for clauses in (False, True):
        # fragment predictions for every petition, computed once per splitting variant
        preds = {r.id: fragment_predictions(setup, r.text, clauses) for r in records}
        split_name[clauses] = preds
    whole = {r.id: setup.predict([r.text])[0]["department"] for r in records}
    val_ids = {r.id for r in val}
    # old rule (D23) per val petition: True if already sent to a human
    old_flag = {r.id: (c < conf or s >= top2) for r, (c, s, _, _) in zip(val, val_rows)}

    def rates(frag, p, ids, want_multi):
        sel = [i for i in ids if (i in multi_ids) == want_multi]
        return sum(two_problem_departments(whole[i], frag[i], p) is not None for i in sel), len(sel)

    out = {}
    for clauses, frag in split_name.items():
        table = []
        for p in P_SENT_GRID:
            row = {"p_sent": p}
            for name, ids in (("val", val_ids), ("all", {r.id for r in records})):
                m, nm = rates(frag, p, ids, True)
                f, nf = rates(frag, p, ids, False)
                row[name] = {"multi_flagged": m, "n_multi": nm, "false_two": f, "n_single": nf,
                             "false_two_rate": round(f / nf, 4)}
            flagged = [old_flag[r.id] or two_problem_departments(whole[r.id], frag[r.id], p) is not None
                       for r in val]
            row["share_to_human_val_combined"] = round(sum(flagged) / len(val), 4)
            table.append(row)
        out[clauses] = table
    return out


def main():
    records = load_jsonl(cfg.DATA_DIR / "generated" / "petitions.jsonl")
    train, val = split_val(records, seed=SEED)
    multi_ids = set((cfg.DATA_DIR / "generated" / "multi_issue_ids.txt").read_text().split())

    setup = E5Rules()
    setup.fit([r.text for r in train], [r.department for r in train], [r.urgency for r in train])
    preds = setup.predict([r.text for r in val])

    # Per petition: top prob, second prob, was the top department right, is it a multi-issue one.
    rows = []
    for r, p in zip(val, preds):
        ranked = sorted(p["dept_proba"].values(), reverse=True)
        rows.append((ranked[0], ranked[1], p["department"] == r.department, r.id in multi_ids))
    n, n_wrong, n_multi = len(rows), sum(not ok for *_, ok, _ in rows), sum(m for *_, m in rows)
    print(f"val n={n}, wrong={n_wrong}, multi-issue in val={n_multi}, "
          f"dept accuracy overall={(n - n_wrong) / n:.3f}")

    table = []
    for conf in CONF_GRID:
        for top2 in TOP2_GRID:
            flagged = [(c < conf or s >= top2) for c, s, _, _ in rows]
            kept = [ok for f, (_, _, ok, _) in zip(flagged, rows) if not f]
            table.append({
                "conf_threshold": conf, "top2_threshold": top2,
                "share_to_human": round(sum(flagged) / n, 4),
                "dept_acc_on_rest": round(sum(kept) / len(kept), 4) if kept else None,
                "wrong_caught": sum(f and not ok for f, (_, _, ok, _) in zip(flagged, rows)),
                "multi_flagged": sum(f and m for f, (_, _, _, m) in zip(flagged, rows)),
            })

    pool = [t for t in table if SHARE_MIN <= t["share_to_human"] <= SHARE_MAX]
    if not pool:
        raise SystemExit("no threshold pair sends 10-25% to a human; widen the grids")
    best = max(pool, key=lambda t: (t["wrong_caught"], t["multi_flagged"], -t["share_to_human"]))

    print("conf  top2   share  acc_rest  caught  multi")
    for t in sorted(pool, key=lambda t: -t["wrong_caught"])[:15]:
        mark = "  <== chosen" if t is best else ""
        print(f"{t['conf_threshold']:.2f}  {t['top2_threshold']:.2f}  {t['share_to_human']:.3f}  "
              f"{t['dept_acc_on_rest']:.3f}     {t['wrong_caught']:>3}/{n_wrong}  "
              f"{t['multi_flagged']:>2}/{n_multi}{mark}")
    base = next(t for t in table if t["conf_threshold"] == 0.50 and t["top2_threshold"] == 0.30)
    print("old guess 0.50/0.30:", base)

    # ---- two-problem detection (multi_issue.py)
    conf, top2 = best["conf_threshold"], best["top2_threshold"]
    two = tune_two_problem(setup, val, rows, conf, top2, multi_ids, records)
    base_share = best["share_to_human"]
    print(f"\nTwo-problem sweep (D23 rule {conf}/{top2} alone sends {base_share:.3f} of val)")
    for clauses, table in two.items():
        print(f"split on 'also'/'மேலும்'/'और' too: {clauses}")
        print("p_sent | val multi  val false | ALL multi  ALL false(rate) | share val combined")
        for t in table:
            v, a = t["val"], t["all"]
            print(f" {t['p_sent']:.2f}  |  {v['multi_flagged']}/{v['n_multi']}      {v['false_two']}/{v['n_single']}"
                  f"      |  {a['multi_flagged']}/{a['n_multi']}     {a['false_two']}/{a['n_single']} ({a['false_two_rate']:.3f})"
                  f"  |  {t['share_to_human_val_combined']:.3f}")
    # Choice: the false rate must be <= 5% on val singles AND on all singles; among those take the
    # variant and p_sent with most multi-issue flagged out of all 15; ties go to the higher p_sent.
    cands = [(clauses, t) for clauses, table in two.items() for t in table
             if t["val"]["false_two_rate"] <= MAX_FALSE_TWO and t["all"]["false_two_rate"] <= MAX_FALSE_TWO]
    clauses, pick = max(cands, key=lambda c: (c[1]["all"]["multi_flagged"], not c[0], c[1]["p_sent"]))
    best = {**best, "p_sent": pick["p_sent"], "split_clauses": clauses}
    print("chosen:", clauses, pick)

    out = cfg.REPO_ROOT / "results" / f"needs_human_{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps({
        "setup": "e5_rules", "split": "val", "seed": SEED, "n_val": n, "n_wrong": n_wrong,
        "n_multi_in_val": n_multi, "rule": f"share {SHARE_MIN}-{SHARE_MAX}, max wrong_caught",
        "chosen": best, "two_problem": {"max_false_two_rate": MAX_FALSE_TWO,
        "caveat": "'all' columns: classifier trained on train split only; train-side petitions are "
                  "in-sample for the whole-petition classifier (fragments never seen as examples), "
                  "so false rates there may be optimistic. 'val' columns are unbiased but tiny.",
        "tables": {("with_clause_split" if k else "sentence_split"): v for k, v in two.items()}},
        "old_guess_0.5_0.3": base, "table": table,
    }, indent=1))
    print("saved", out.name)


if __name__ == "__main__":
    main()
