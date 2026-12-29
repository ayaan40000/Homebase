#!/usr/bin/env python3
"""Copy the canonical home-watch listings JSON into this repo as data/listings.json.

Field-for-field copy, no transforms — transforms belong to the Rust scorer.
Also runs the pre-push privacy scan (hard gate): any phone-number pattern,
email address, or personal string hit stops the sync with a non-zero exit.

Phase 1 (2026-11-08): before overwriting, the previous data/listings.json
is kept at data/listings.json.prev, and after the copy a mechanical delta
(make_delta.compute_delta) is written to data/delta.json plus a copy in
the goal's hidden_files/delta-latest.json. tools/check_consistency.py
must pass before any push.

Phase 2 (2026-11-17): the delta also goes into the run history
(data/delta-history.json, newest first) with an app copy at
src/data/delta.json — the "What changed" view and both run reports read
that one delta.

Usage: python3 tools/sync_data.py [source_json] [dest_json]
Defaults: source = the goal's canonical listings file on the VM,
          dest   = data/listings.json relative to the repo root.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = Path.home() / (
    "workspace/goals/houston-home-watch-250k-300k-sfh/hidden_files/"
    "listings-for-sortable-page.json"
)

PHONE_RE = re.compile(r"(\(?\d{3}\)?[\s.\-]\d{3}[\s.\-]\d{4})")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PERSONAL_TERMS = ["1020 Brand", "Brand Lane", "Silverbrooke"]

# Allowlisted phone numbers (digits only). Exactly one entry: the home
# inspector's published BUSINESS number (Liju Varghese, Calv's Inspection
# Services LLC), which sits in the listings disclaimer. Ayaan's decision,
# 2026-10-28: "Keep the phone number and allow it in the scan."
# Every other phone-like pattern still hard-stops the sync.
ALLOWED_PHONES = {"8328129675"}


def privacy_scan(text: str) -> list[str]:
    hits = []
    for m in PHONE_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if digits in ALLOWED_PHONES:
            continue
        hits.append(f"phone-like: {m.group(0)}")
    hits += [f"email-like: {m.group(0)}" for m in EMAIL_RE.finditer(text)]
    hits += [f"personal term: {t}" for t in PERSONAL_TERMS if t in text]
    return hits


def main() -> int:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "data" / "listings.json"
    if not source.exists():
        print(f"source not found: {source}", file=sys.stderr)
        return 1
    data = json.loads(source.read_text())
    if "listings" not in data or not isinstance(data["listings"], list):
        print("source has no listings array", file=sys.stderr)
        return 1
    # Preflight everything that can fail BEFORE overwriting the published
    # payload: a half-synced repo (new listings, stale delta) is exactly
    # what the publish guard exists to catch, so don't create one.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from make_delta import atomic_write_text, compute_delta, update_history
    if not data.get("generated"):
        print("source has no 'generated' date — sync stopped", file=sys.stderr)
        return 1
    text = json.dumps(data, indent=1)
    hits = privacy_scan(text)
    if hits:
        print("PRIVACY SCAN FAILED — sync stopped:", file=sys.stderr)
        for h in hits:
            print(f"  {h}", file=sys.stderr)
        return 2
    prev = None
    prev_text = None
    if dest.exists():
        prev_text = dest.read_text()
        prev = json.loads(prev_text)
    try:
        delta = compute_delta(prev or {"listings": []}, data,
                              data.get("generated", ""))
        hist_path = dest.parent / "delta-history.json"
        if hist_path.exists():
            json.loads(hist_path.read_text())  # corrupt history stops sync
    except ValueError as e:
        print(f"sync stopped before writing anything: {e}", file=sys.stderr)
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    if prev_text is not None:
        atomic_write_text(dest.with_suffix(".json.prev"), prev_text)
    atomic_write_text(dest, text)
    print(f"synced {len(data['listings'])} listings -> {dest} (privacy scan clean)")
    # Phase 1: mechanical run delta vs the previous published payload.
    # Phase 2: the same delta is prepended to data/delta-history.json and
    # copied to src/data/delta.json for the app's "What changed" view.
    delta_text = json.dumps(delta, indent=1)
    atomic_write_text(dest.parent / "delta.json", delta_text)
    goal_copy = Path.home() / (
        "workspace/goals/houston-home-watch-250k-300k-sfh/hidden_files/delta-latest.json")
    try:
        goal_copy.write_text(delta_text)
    except OSError:
        pass
    kept = update_history(delta, dest.parent / "delta-history.json",
                          REPO / "src" / "data" / "delta.json")
    print(f"delta: prev {delta['previousCount']} + {len(delta['added'])} new "
          f"- {len(delta['removed'])} removed = {delta['currentCount']}; "
          f"{len(delta['priceChanged'])} price-changed, "
          f"{len(delta['statusChanged'])} status-changed; "
          f"history keeps {kept} run(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
