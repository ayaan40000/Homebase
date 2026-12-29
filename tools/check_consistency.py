#!/usr/bin/env python3
"""Publish guard for HomeBase (Phase 1, 2026-11-08).

FAILS (exit 1, plain messages) when any of these do not reconcile:
  1. canonical listing count != repo data/listings.json count
     (URL sets are compared too, so a same-count swap also fails);
  2. any src/data/top5.json entry is missing from data/listings.json;
  3. data/delta.json does not reconcile:
     previousCount + added - removed == currentCount == repo count;
  4. (Phase 2) data/delta-history.json, when present, does not open with
     the same run as data/delta.json, or src/data/delta.json (the app
     copy) differs from the history file — the app and the run reports
     must read the same delta the guard validated;
  5. delta/top5/coverage generated dates disagree with listings.json,
     top5 entries are missing by URL, duplicate listing URLs exist, or
     coverage counts (listings/domFilled/floodFilled) do not match the
     listings being published, or its src copy differs.

Run it after sync_data.py and BEFORE any push, on every publish path
(Sunday scan and Wednesday refresh alike). A red guard means: do not push.

Usage: python3 tools/check_consistency.py [canonical] [listings] [top5] [delta]
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_CANON = Path.home() / (
    "workspace/goals/houston-home-watch-250k-300k-sfh/hidden_files/"
    "listings-for-sortable-page.json"
)


def load(p: Path):
    return json.loads(p.read_text())


def main() -> int:
    canon_p = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CANON
    list_p = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "data" / "listings.json"
    top5_p = Path(sys.argv[3]) if len(sys.argv) > 3 else REPO / "src" / "data" / "top5.json"
    delta_p = Path(sys.argv[4]) if len(sys.argv) > 4 else REPO / "data" / "delta.json"
    problems = []
    for p in (canon_p, list_p, top5_p, delta_p):
        if not p.exists():
            print(f"FAIL: missing file: {p}")
            return 1
    try:
        canon_doc, repo_doc = load(canon_p), load(list_p)
        top5_doc, delta = load(top5_p), load(delta_p)
        canon, repo = canon_doc["listings"], repo_doc["listings"]
        top5 = top5_doc["top5"]
    except (ValueError, KeyError, TypeError) as e:
        print(f"FAIL: unparseable publish data: {e}")
        return 1

    if len(canon) != len(repo):
        problems.append(
            f"count mismatch: canonical has {len(canon)} listings, "
            f"repo data/listings.json has {len(repo)}")
    canon_urls = {l["url"] for l in canon}
    repo_urls = {l["url"] for l in repo}
    if canon_urls != repo_urls:
        only_c = sorted(canon_urls - repo_urls)
        only_r = sorted(repo_urls - canon_urls)
        problems.append(
            f"URL sets differ: {len(only_c)} only in canonical, "
            f"{len(only_r)} only in repo (e.g. {only_c[:1] or only_r[:1]})")

    if len(repo_urls) != len(repo):
        problems.append("duplicate listing URLs in repo data/listings.json")
    # Top5 by URL, not address: two homes can share a street address
    # string across areas, and an address match would mask a stale pick.
    for pick in top5:
        if pick.get("url") not in repo_urls:
            problems.append(
                f"top5 entry not in listings.json: {pick.get('address')} "
                f"({pick.get('url')})")
    generated = repo_doc.get("generated")
    for label, doc in (("delta", delta), ("top5", top5_doc)):
        if doc.get("generated") != generated:
            problems.append(
                f"{label} generated {doc.get('generated')} != listings "
                f"generated {generated}")
    cov_p = REPO / "data/coverage.json"
    src_cov_p = REPO / "src/data/coverage.json"
    if cov_p.exists():
        try:
            cov = load(cov_p)
            counts = {
                "listings": len(repo),
                "domFilled": sum(l.get("dom") is not None for l in repo),
                "floodFilled": sum(l.get("flood") is not None for l in repo),
            }
            if cov.get("runDate") != generated:
                problems.append(
                    f"coverage runDate {cov.get('runDate')} != listings "
                    f"generated {generated} (stale coverage stamp)")
            for key, want in counts.items():
                if cov.get(key) != want:
                    problems.append(
                        f"coverage {key}={cov.get(key)} != listings {want}")
            if not src_cov_p.exists() or load(src_cov_p) != cov:
                problems.append("src/data/coverage.json differs from "
                                "data/coverage.json")
        except (ValueError, KeyError, TypeError) as e:
            problems.append(f"coverage.json unparseable: {e}")

    added = len(delta.get("added", []))
    removed = len(delta.get("removed", []))
    reconciled = delta.get("previousCount", -1) + added - removed
    if reconciled != delta.get("currentCount"):
        problems.append(
            f"delta does not reconcile: previous {delta.get('previousCount')} "
            f"+ {added} added - {removed} removed = {reconciled}, "
            f"but delta currentCount says {delta.get('currentCount')}")
    if delta.get("currentCount") != len(repo):
        problems.append(
            f"delta currentCount {delta.get('currentCount')} != "
            f"repo listings count {len(repo)}")

    # Local scored copies must describe the same listings: the app bundles
    # src/data/scored.json, and a stale copy (found Dec 29: Oct 25, 128
    # homes vs 252 listings) makes every local build/preview wrong even
    # though CI regenerates it in the runner. Remedy (local only, scored
    # is never in the bulk push): run the Rust scorer to data/scored.json
    # and copy it to src/data/scored.json.
    for scored_p in (REPO / "data/scored.json",
                     REPO / "src/data/scored.json"):
        if not scored_p.exists():
            problems.append(f"{scored_p.relative_to(REPO)} missing")
            continue
        try:
            scored = load(scored_p)
            if scored.get("generated") != generated or \
                    len(scored.get("listings", [])) != len(repo):
                problems.append(
                    f"{scored_p.relative_to(REPO)} stale: generated "
                    f"{scored.get('generated')}, "
                    f"{len(scored.get('listings', []))} listings vs "
                    f"listings.json {generated}, {len(repo)} — regenerate "
                    "with the Rust scorer (local only, never pushed)")
        except (ValueError, KeyError, TypeError) as e:
            problems.append(f"{scored_p.relative_to(REPO)} unparseable: {e}")

    hist_p = REPO / "data" / "delta-history.json"
    app_delta_p = REPO / "src" / "data" / "delta.json"
    if hist_p.exists():
        hist = load(hist_p)
        runs = hist.get("runs", [])
        if not runs:
            problems.append("delta-history.json has no runs")
        else:
            head = runs[0]
            for key in ("generated", "previousCount", "currentCount"):
                if head.get(key) != delta.get(key):
                    problems.append(
                        f"delta-history newest run {key}={head.get(key)} "
                        f"!= delta.json {key}={delta.get(key)}")
            for key in ("added", "removed", "priceChanged", "statusChanged"):
                if len(head.get(key, [])) != len(delta.get(key, [])):
                    problems.append(
                        f"delta-history newest run has {len(head.get(key, []))} "
                        f"{key}, delta.json has {len(delta.get(key, []))}")
        if not app_delta_p.exists():
            problems.append("src/data/delta.json missing (app copy of history)")
        elif load(app_delta_p) != hist:
            problems.append("src/data/delta.json differs from data/delta-history.json")

    if problems:
        for p in problems:
            print(f"FAIL: {p}")
        return 1
    print(f"OK: {len(repo)} listings; canonical == repo; top5 all present; "
          f"delta reconciles ({delta['previousCount']} + {added} - {removed} "
          f"= {delta['currentCount']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
