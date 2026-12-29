"""Registered detections and separately selected comparisons for the globe."""
from functools import lru_cache
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "research/survey"
REVIEW = ROOT / "research/review/status.json"
LIMIT = 12


def read(path):
    return json.loads(path.read_bytes())


def rank(row):
    # Compare scores only within the same filter family.
    return (("both", "missing", "opposite_failed").index(row["status"]),
            ("pyramid", "grid", "row").index(row["family"]),
            -row["strength"], row["id"], row["look"])


def select(rows):
    # One representative per family and window, even if both looks triggered.
    best = {}
    for item in sorted(rows, key=rank):
        best.setdefault(item["id"], item)
    return list(best.values())[:LIMIT]


def marker(window, family, look, source, lat, lon, primary, opposite, passed, **details):
    box = window["boundsDeg"]
    if not (box["south"] <= lat <= box["north"] and
            (lon-box["west"]) % 360 < box["east"]-box["west"]):
        raise ValueError("Detection outside recorded window " + window["id"])
    if passed and opposite is None:
        raise ValueError("Missing opposite look")
    state = "both" if passed else "missing" if opposite is None else "opposite_failed"
    return dict(id=window["id"]+"-"+family, window=window["id"], family=family,
                look=look, lat=lat, lon=lon, primary=primary, opposite=opposite, status=state,
                strength=min(primary, opposite) if passed else primary,
                source=source, followUp=window["followUp"], **details)


def position(window, hit):
    """Zero-based pixel centre in the corrected raster."""
    h, w = window["shape"]
    box = window["boundsDeg"]
    lat = box["north"] - (hit["y"]+.5)/h * (box["north"]-box["south"])
    lon = box["west"] + (hit["x"]+.5)/w * (box["east"]-box["west"])
    return round(lat, 6), round(lon % 360, 6) % 360


def module(window, look, path, hit, limits):
    # The four stations describe one test. Pin the first station.
    lat, lon = position(window, hit)
    other = hit.get("opposite")

    def weakest(row):
        return min(row["first_three"], row["fourth"]) if row else None

    if not hit["passed"]:
        raise ValueError("Rejected row in accepted detections")
    return marker(window, "row", look, path, lat, lon,
                  weakest(hit), weakest(other), bool(other and other["passed"]),
                  side=round(.075*math.hypot(hit["dx"], hit["dy"]), 3),
                  threshold=limits["moduleCorrelation"])


def detections(window, source, limits):
    key, paths = window["id"], window["evidence"]
    for look, view in window["views"].items():
        if view.get("refineHits"):
            # Refinement includes the baseline. Never import injected controls.
            path = paths.get("refine-v1-paired") or paths["refine-v1-single"]
            record = source(path)[key]
            reports = (record.get("original") or record["refined"])["reports"]
            hits = reports[look] if isinstance(reports, dict) else reports
            if len(hits) != view["refineHits"]:
                raise ValueError("Refinement ledger mismatch for "+key)
            for hit in hits:
                if hit["score"] < limits["pyramid"]:
                    raise ValueError("Subthreshold entry in reports")
                passed = hit["joint"] is not None and hit["joint"] >= limits["pyramid"]
                yield marker(window, "pyramid", look, path, hit["lat"], hit["lon_e"],
                             hit["score"], hit["opposite"], passed, side=hit["side_km"],
                             deg=hit.get("deg"), threshold=limits["pyramid"], refined=hit["via"] == "refine")
        if view.get("gridHits") or view.get("pairPass"):
            path = paths["pyramid-grid-v1"]
            record = source(path)[key]
            raw = record.get("standard", record)
            side = raw.get(look, raw)
            for hit in side["hits"]:
                if hit["kind"] == "grid":
                    other = hit["opposite_score"]
                    yield marker(window, "grid", look, path, hit["lat"], hit["lon_e"],
                                 hit["score"], other, other is not None and other >= limits["grid"],
                                 side=hit["side_km"], threshold=limits["grid"])
            # Fixed pairs can pass even if suppressed from the single-look shortlist.
            if view.get("pairPass"):
                hit = side["counts"]["paired"]["best"]
                if hit["score"] < limits["pyramid"]:
                    raise ValueError("Pair count without a passing fixed pose")
                yield marker(window, "pyramid", look, path, hit["lat"], hit["lon_e"],
                             hit["primary"]["score"], hit["opposite"]["score"], True,
                             side=hit["side_km"], deg=hit.get("deg"), threshold=limits["pyramid"], refined=False)
        if view.get("moduleHits"):
            path = paths["module-rows-3"]
            record = source(path)[key]
            modules = record.get("modules") or record
            hits = modules.get(look, modules)["hits"]
            if len(hits) != view["moduleHits"]:
                raise ValueError("Module ledger mismatch for "+key)
            for hit in hits:
                yield module(window, look, path, hit, limits)


def review_points(window, look, path, view):
    """A follow-up on an older template is never evidence for a new test."""
    window = dict(window, followUp=None)
    for hit in view["shapes"]["sidelook"]["hits"]:
        if hit["strict"]:
            yield marker(window, "sidelook", look, path, *position(window, hit),
                         hit["score"], hit["opposite"], hit["oppositeStrict"] is True,
                         side=round(.075*hit["side_px"], 3), seams=hit["side_seams"])

    for hit in view["directions"]["hits"]:
        other = hit["opposite"]
        reference = window["id"] == "PIA00149" and hit["field"] == "A3"
        if hit["joint"] != 9 or (reference and look != "Left"):
            continue
        if not reference and not (other and other["full"] and other["alternate"]
                                  and other["joint"] >= 6):
            continue
        point = marker(window, "direction", look, path, *position(window, hit),
                       hit["joint"], other["joint"] if other else None, False,
                       angles=hit["angles"], km=hit["km"], field=hit["field"])
        controls = [r["joint"] for r in hit.get("neighbours", {}).values() if r is not None]
        point.update(neighbours=len(controls), neighbourMax=max(controls, default=None))
        point["id"] += "-" + hit["field"]
        point.update(status="reference" if reference else "comparison", strength=hit["score"])
        yield point

    for family in ("arc", "dark", "junction"):
        hit = view["contours"][family]["best"]
        # Local controls are shifted in the primary look alone.
        if not hit or hit["controls"] < 4 or hit["control_max"] is None or hit["opposite"] is None:
            continue
        weaker = min(hit["score"], hit["opposite"])
        if not (weaker > 0 and hit["score"] > hit["control_max"]):
            continue
        point = marker(window, family, look, path, *position(window, hit),
                       hit["score"], hit["opposite"], False, radius=round(.075*hit["radius_px"], 3),
                       controls=hit["controls"], controlMax=hit["control_max"])
        point.update(status="exploratory", strength=weaker)
        yield point


def highlights(windows, runs):
    """Keep the original shortlist intact. Compare scores only within each new family."""
    winners = {}
    for run in runs:
        path = run["source"]
        for record in read(ROOT/path)["records"]:
            window = windows.get(record["id"])
            if not window or not window["counted"]:
                continue
            for look, view in record["views"].items():
                if not view:
                    continue
                for point in review_points(window, look, path, view):
                    family = point["family"]
                    if family == "direction":
                        key = point["status"]
                        priority = -(point["opposite"] or 0)
                    elif family == "sidelook":
                        key = point["id"]  # One per window, even if both looks triggered.
                        priority = ("both", "missing", "opposite_failed").index(point["status"])
                    else:
                        key, priority = family, 0
                    order = (priority, -point["strength"], point["id"], look,
                             point["lat"], point["lon"], path)
                    if key not in winners or order < winners[key][0]:
                        winners[key] = order, point
    sides = sorted(item for item in winners.values() if item[1]["family"] == "sidelook")
    keys = ("reference", "comparison", "arc", "dark", "junction")
    return [p for _, p in sides[:2]] + [winners[k][1] for k in keys if k in winners]


def build():
    @lru_cache(maxsize=12)
    def source(path):
        data = read(ROOT/path)
        if "scenes" in data:
            return {r["id"]: dict(hits=[h for h in data["hits"] if h["scene"] == r["id"]])
                    for r in data["scenes"]}
        return {r.get("tile", r)["id"]: r for r in data.get("records", data.get("windows", []))}

    state = read(SURVEY/"status.json")
    with (SURVEY/"windows.jsonl").open(encoding="utf-8") as lines:
        windows = {w["id"]: w for w in map(json.loads, lines)
                   if w["counted"] and w["epoch"] in (None, state["epoch"])}
    original = select(hit for window in windows.values()
                      for hit in detections(window, source, state["limits"]))
    return original + (highlights(windows, read(REVIEW)["runs"]) if REVIEW.exists() else [])
