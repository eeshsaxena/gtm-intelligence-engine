#!/usr/bin/env python3
"""GTM Intelligence Engine -- command line interface.

Examples:
  python run.py "Ninjacart"            # research one company
  python run.py --all                  # research all 10 seeded companies
  python run.py --file companies.txt   # research a custom list (one name per line)
  python run.py "Some Startup"         # a brand-new, unseen company (auto-resolved)
  python run.py "Ninjacart" --no-llm   # force deterministic heuristic mode
"""
from __future__ import annotations

import argparse
import time

from engine import config, pipeline
from engine import report as report_mod


def run_one(name: str, use_llm: bool, verbose: bool):
    t = time.time()
    print(f"[*] Researching: {name}")
    rep = pipeline.research_company(name, use_llm=use_llm, verbose=verbose)
    report_mod.save_report(rep)
    s = rep.scores
    print(f"    -> {s.priority:9s} intent={s.intent:3d} fit={s.fit:3d} conf={s.confidence_label:6s} "
          f"| signals={len(rep.signals)} rejected={len(rep.rejected_claims)} "
          f"| extractor={rep.extractor} ({time.time() - t:.1f}s)")
    return rep


def main():
    ap = argparse.ArgumentParser(description="GTM Intelligence Engine")
    ap.add_argument("company", nargs="?", help="company name to research")
    ap.add_argument("--file", help="path to a file with one company name per line")
    ap.add_argument("--all", action="store_true", help="research every seeded company")
    ap.add_argument("--rebuild", action="store_true",
                    help="rebuild summary.csv + RESEARCH_OUTPUT.md from existing output/ (no scraping)")
    ap.add_argument("--no-llm", action="store_true", help="force deterministic heuristic mode")
    ap.add_argument("--quiet", action="store_true", help="less per-stage logging")
    args = ap.parse_args()

    if args.rebuild:
        dicts = report_mod.load_reports()
        if not dicts:
            print("[!] No reports in output/ to rebuild from.")
            return
        csv_path = report_mod.write_summary_csv_from_dicts(dicts)
        md_path = report_mod.write_combined_md(dicts)
        print(f"[+] Rebuilt {csv_path.name} and {md_path.name} from {len(dicts)} report(s).")
        return

    if args.all:
        names = [c["name"] for c in config.seeds().get("companies", [])]
    elif args.file:
        with open(args.file, encoding="utf-8") as f:
            names = [ln.strip() for ln in f if ln.strip() and not ln.startswith("#")]
    elif args.company:
        names = [args.company]
    else:
        ap.error("provide a company name, --file <path>, or --all")
        return

    use_llm = not args.no_llm
    if use_llm and not config.GEMINI_API_KEY:
        print("[i] No GEMINI_API_KEY found -> HEURISTIC mode (set a key in .env for best extraction quality).")
    else:
        print(f"[i] LLM mode: {config.GEMINI_MODEL}" if use_llm else "[i] Heuristic mode (forced).")

    reports = []
    for n in names:
        try:
            reports.append(run_one(n, use_llm, not args.quiet))
        except Exception as e:  # never let one company kill the batch
            print(f"    !! failed for {n}: {e}")

    if reports:
        path = report_mod.write_summary_csv(reports)
        print(f"\n[+] Wrote {len(reports)} report(s) to output/ (JSON + Markdown) and {path.name}")
        print("[+] View the dashboard with:  streamlit run app.py")


if __name__ == "__main__":
    main()
