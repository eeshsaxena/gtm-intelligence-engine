#!/usr/bin/env python3
"""Precision harness -- dump every extracted claim with its quote + source so it
can be hand-labelled TRUE / FALSE (correctly attributed & supported, or not).

    python evaluation/precision_check.py            # human-readable dump
    python evaluation/precision_check.py --csv       # labelling sheet (precision_labels.csv)

Automated proxies it prints (not a substitute for human judgement):
  * verified-rate: share of signals whose quote was found in source (should be 100%)
  * first-party share: T1/T2 evidence share (higher = more trustworthy)
"""
from __future__ import annotations

import csv
import glob
import json
import os
import sys

OUT = os.path.join(os.path.dirname(__file__), "..", "output")


def load():
    rows = []
    for p in sorted(glob.glob(os.path.join(OUT, "*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        evm = {e["id"]: e for e in d["evidence"]}
        for s in d["signals"]:
            ev = evm.get(s["evidence_id"], {})
            rows.append({
                "company": d["company"], "type": s["type"], "claim": s["claim"],
                "observed": s["observed"], "verified": s["verified"], "tier": ev.get("tier", ""),
                "quote": s["quote"].strip()[:200], "source": ev.get("url", ""),
            })
    return rows


def main():
    rows = load()
    if not rows:
        print("No reports found in output/. Run `python run.py --all` first.")
        return
    if "--csv" in sys.argv:
        path = os.path.join(os.path.dirname(__file__), "precision_labels.csv")
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["company", "type", "tier", "claim", "quote", "source", "label(TRUE/FALSE)"])
            w.writeheader()
            for r in rows:
                r2 = dict(r); r2["label(TRUE/FALSE)"] = ""
                r2.pop("observed"); r2.pop("verified")
                w.writerow(r2)
        print(f"Wrote labelling sheet: {path} ({len(rows)} claims)")
        return

    for r in rows:
        print(f"[{r['company']}] {r['type']}/{r['tier']} verified={r['verified']}")
        print(f"   claim: {r['claim']}")
        print(f"   quote: {r['quote']}")
        print(f"   src  : {r['source']}\n")

    n = len(rows)
    vr = sum(1 for r in rows if r["verified"]) / n
    fp = sum(1 for r in rows if r["tier"] in ("T1", "T2")) / n
    print("-" * 60)
    print(f"total claims: {n}")
    print(f"verified-rate: {vr:.0%}  (quote found in source)")
    print(f"first-party (T1/T2) share: {fp:.0%}")


if __name__ == "__main__":
    main()
