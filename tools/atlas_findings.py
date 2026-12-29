"""Shortlist for the globe. Only real, registered detections."""
from functools import lru_cache
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SURVEY = ROOT / "research/survey"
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


def module(window, look, path, hit, limits):
    # The four stations describe one test. Pin the first station.
    h, w = window["shape"]
    box = window["boundsDeg"]
    lat = box["north"] - (hit["y"]+.5)/h * (box["north"]-box["south"])
    lon = box["west"] + (hit["x"]+.5)/w * (box["east"]-box["west"])
    other = hit.get("opposite")

    def weakest(row):
        return min(row["first_three"], row["fourth"]) if row else None

    if not hit["passed"]:
        raise ValueError("Rejected row in accepted detections")
    return marker(window, "row", look, path, round(lat, 6), round(lon % 360, 6),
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
                             threshold=limits["pyramid"], refined=hit["via"] == "refine")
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
                             side=hit["side_km"], threshold=limits["pyramid"], refined=False)
        if view.get("moduleHits"):
            path = paths["module-rows-3"]
            record = source(path)[key]
            modules = record.get("modules") or record
            hits = modules.get(look, modules)["hits"]
            if len(hits) != view["moduleHits"]:
                raise ValueError("Module ledger mismatch for "+key)
            for hit in hits:
                yield module(window, look, path, hit, limits)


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
        return select(hit for window in map(json.loads, lines)
                      if window["counted"] and window["epoch"] in (None, state["epoch"])
                      for hit in detections(window, source, state["limits"]))
