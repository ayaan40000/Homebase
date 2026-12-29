#!/usr/bin/env python3
"""Mechanically diff two listings payloads and emit data/delta.json.

Compares the previous published data/listings.json with the new one and
records: added, removed, price-changed (with $ and %), status-changed.
Keyed by listing URL. No prose, no reconstruction — pure set/field diff.

Phase 2 (2026-11-17): each run's delta is also prepended to the run
history at data/delta-history.json (newest first, capped) and copied to
src/data/delta.json, which is what the app's "What changed" view renders
and what the Wednesday/Sunday run reports lead with — one delta, three
readers, never re-derived.

Usage: python3 tools/make_delta.py [prev_json] [new_json] [out_json] [extra_copy]
Defaults: prev = data/listings.json.prev (written by sync_data.py before
          it overwrites data/listings.json), new = data/listings.json,
          out  = data/delta.json, extra copy = the goal's
          hidden_files/delta-latest.json.
"""
import json
import os
import sys
import tempfile
from pathlib import Path


def atomic_write_text(path: Path, text: str) -> None:
    """Write via temp file + rename so a crash mid-write cannot leave a
    truncated JSON file where the publish guard will read it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

REPO = Path(__file__).resolve().parent.parent
GOAL_HIDDEN = Path.home() / (
    "workspace/goals/houston-home-watch-250k-300k-sfh/hidden_files"
)


def _by_url(payload: dict, label: str) -> dict:
    by = {}
    for listing in payload.get("listings", []):
        url = listing.get("url") if isinstance(listing, dict) else None
        if not url:
            raise ValueError(f"{label} listing without a url: {listing!r:.120}")
        if url in by:
            # A dict comprehension would silently collapse the duplicate
            # and the delta would reconcile to the wrong count.
            raise ValueError(f"duplicate url in {label}: {url}")
        by[url] = listing
    return by


def compute_delta(prev: dict, new: dict, generated: str) -> dict:
    prev_by = _by_url(prev, "prev")
    new_by = _by_url(new, "new")
    added = [
        {"address": l["address"], "url": url, "price": l["price"]}
        for url, l in new_by.items() if url not in prev_by
    ]
    removed = [
        {"address": l["address"], "url": url, "price": l["price"]}
        for url, l in prev_by.items() if url not in new_by
    ]
    price_changed, status_changed = [], []
    for url, l in new_by.items():
        p = prev_by.get(url)
        if p is None:
            continue
        if p["price"] != l["price"]:
            price_changed.append({
                "address": l["address"], "url": url,
                "from": p["price"], "to": l["price"],
                "change": l["price"] - p["price"],
                "pct": (round((l["price"] - p["price"]) / p["price"] * 100, 2)
                        if p["price"] else 0.0),
            })
        # status is only comparable when both sides carry the field
        if p.get("status") is not None and l.get("status") is not None \
                and p["status"] != l["status"]:
            status_changed.append({
                "address": l["address"], "url": url,
                "from": p["status"], "to": l["status"],
            })
    # Deterministic order (address, then url) so re-running a sync on the
    # same inputs produces byte-identical delta/history files.
    for rows in (added, removed, price_changed, status_changed):
        rows.sort(key=lambda r: (r["address"], r["url"]))
    return {
        "generated": generated,
        "previousCount": len(prev_by),
        "currentCount": len(new_by),
        "added": added,
        "removed": removed,
        "priceChanged": price_changed,
        "statusChanged": status_changed,
    }


HISTORY_CAP = 12


def update_history(delta: dict, history_path: Path, app_copy_path: Path,
                   cap: int = HISTORY_CAP) -> int:
    """Prepend one run's delta to the history file and refresh the app copy.

    Dedupes on the run's `generated` date: re-running a sync for the same
    run replaces that run's entry instead of duplicating it. Returns the
    number of runs kept.
    """
    runs = []
    if history_path.exists():
        # A corrupt history must stop the sync, not silently erase the
        # last 12 runs the app renders.
        try:
            runs = json.loads(history_path.read_text()).get("runs", [])
        except (ValueError, AttributeError) as e:
            raise ValueError(
                f"delta history {history_path} is corrupt ({e}); "
                "refusing to overwrite it") from e
        if not isinstance(runs, list):
            raise ValueError(f"delta history {history_path} has no runs list")
    runs = [r for r in runs if r.get("generated") != delta.get("generated")]
    runs.insert(0, delta)
    runs = runs[:cap]
    payload = {"generated": runs[0].get("generated", ""), "runs": runs}
    text = json.dumps(payload, indent=1)
    atomic_write_text(history_path, text)
    atomic_write_text(app_copy_path, text)
    return len(runs)


def main() -> int:
    prev_path = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "data" / "listings.json.prev"
    new_path = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "data" / "listings.json"
    out_path = Path(sys.argv[3]) if len(sys.argv) > 3 else REPO / "data" / "delta.json"
    extra = Path(sys.argv[4]) if len(sys.argv) > 4 else GOAL_HIDDEN / "delta-latest.json"
    if not prev_path.exists() or not new_path.exists():
        print("prev or new listings file missing", file=sys.stderr)
        return 1
    prev = json.loads(prev_path.read_text())
    new = json.loads(new_path.read_text())
    delta = compute_delta(prev, new, new.get("generated", ""))
    text = json.dumps(delta, indent=1)
    atomic_write_text(out_path, text)
    try:
        extra.write_text(text)
    except OSError:
        pass
    kept = update_history(delta, REPO / "data" / "delta-history.json",
                          REPO / "src" / "data" / "delta.json")
    print(f"delta: prev {delta['previousCount']} + {len(delta['added'])} new "
          f"- {len(delta['removed'])} removed = {delta['currentCount']}; "
          f"{len(delta['priceChanged'])} price-changed, "
          f"{len(delta['statusChanged'])} status-changed -> {out_path}; "
          f"history keeps {kept} run(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
