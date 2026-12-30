"""Export geolocated comparisons for the globe. No editorial ratings are inferred."""
import argparse
import json
import shutil
from pathlib import Path

if __package__:
    from . import atlas_findings
else:
    import atlas_findings

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "site/media/radar/context.json"
COMPARISONS = ("research/paired/T13.svg", "research/lada-north/LN04.png",
               "research/transects/four-strips/N20-03-S45-09.png")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def best_pair(scene, views):
    """Best common pose, distinct from checking the single-image winner."""
    pairs = []
    for look, view in views.items():
        pose = view["counts"].get("paired", {}).get("best")
        if not pose:
            continue
        left, right = pose["primary"]["score"], pose["opposite"]["score"]
        if look == "Right":
            left, right = right, left
        if (look not in {"Left", "Right"} or pose["score"] != min(left, right)
                or not -90 <= pose["lat"] <= 90 or not 0 <= pose["lon_e"] < 360):
            raise ValueError(f"Inconsistent paired measurement in {scene}")
        pairs.append(dict(id=scene, lat=pose["lat"], lon=pose["lon_e"],
                          deg=pose["deg"], side=pose["side_km"],
                          left=left, right=right, score=pose["score"], look=look))
    return max(pairs, key=lambda p: p["score"], default=None)


def template_poses(scene, views):
    # The reports keep threshold crossings in hits, separately from near misses.
    # Retain every crossing, otherwise show one comparison per window.
    hits = []
    for look, view in views.items():
        found = [hit for hit in view["hits"] if hit["kind"] == "pyramid"]
        for i, hit in enumerate(found, 1):
            tag = look[0] + (str(i) if len(found) > 1 else "")
            hits.append((look, hit, tag))
    if not hits:
        best = [(look, view["counts"]["pyramid"]["best"], "")
                for look, view in views.items() if view["counts"]["pyramid"]["best"]]
        if not best:
            return
        hits = [max(best, key=lambda row: row[1]["score"])]
    for look, hit, tag in hits:
        key = f"{scene}-{tag}" if len(hits) > 1 else scene
        yield key, look, hit


def templates(scene, views, source):
    pair = best_pair(scene, views)
    for key, look, hit in template_poses(scene, views):
        yield dict(id=key, lat=hit["lat"], lon=hit["lon_e"], score=hit["score"],
                   opposite=hit["opposite_score"], side=hit["side_km"],
                   look=look, source=source, deg=hit["deg"], pair=pair)


def pyramids():
    path = "research/layers/run.json"
    run = read(path)
    for scene in run["scenes"]:
        if scene["group"] == "nasa":  # JPEG pixels, no registered locations
            continue
        hits = [h for h in run["hits"] if h["scene"] == scene["id"]]
        yield from templates(scene["id"], {"Left": dict(scene, hits=hits)}, path)
    for region in ("artemis", "tellus", "tellus-north", "grid-v1"):
        yield from paired_templates(f"research/paired/{region}-run.json")


def paired_templates(path):
    for scene in read(path)["records"]:
        views = {look: scene[look] for look in ("Left", "Right")}
        yield from templates(scene["id"], views, path)


def archive():
    """Historical measurements only. No area, gallery row or priority is inferred."""
    yield from paired_templates("research/lada-north/lada-north-run.json")
    for name in ("equator", "north10", "north20", "north50", "south25", "south45"):
        yield from paired_templates(f"research/transects/{name}-run.json")


def coasts():
    for row in read("research/water/survey.json")["rows"]:
        x, y = row["cell"]  # Zero-based column and row within the radar tile.
        lat, lon = row["center"]
        flags = row["pass"]
        if len(flags) != 3 or not all(isinstance(value, bool) for value in flags):
            raise ValueError(f"Invalid template flags for {row['tile']}")
        yield {"id": f"{row['tile']}-{x}-{y}", "lat": lat, "lon": lon,
               "pass": flags, "alt": row["alt"],
               "zones": [row[gel] for gel in ("100", "310", "500")]}


def directions():
    def axis(value):
        return [value["angle"], value["km"]] if value else None

    for row in read("research/results.json"):
        yield dict(id=row["id"], lat=row["lat"], lon=row["lon_e"],
                   primary=axis(row.get("primary")), secondary=axis(row.get("secondary")))


def stereo_checks(points):
    """Attach fixed diagnostics only to the exact original single-view maxima."""
    by_id = {p["id"]: p for p in points}
    for path in sorted((ROOT / "research/survey").glob("B???-???-stereo.json")):
        evidence = read(path)
        if evidence["method"] != "fixed-left-stereo-v1":
            raise ValueError(f"Unknown stereo test in {path.name}")
        for r in evidence["records"]:
            p = by_id[r["id"]]
            pose = r["pose"]
            if ("stereo" in p or p["look"] != "Left" or
                    (p["lat"], p["lon"], p["side"], p["deg"], p["score"]) !=
                    (pose["lat"], pose["lon_e"], pose["side_km"], pose["deg"], pose["score"])):
                raise ValueError(f"Stereo pose mismatch for {r['id']}")
            test = r["stereo"]
            valid = [s for s in test["scores"] if s is not None]
            if len(valid) != test["tested"] or test["central"] != test["scores"][12]:
                raise ValueError(f"Invalid stereo diagnostic for {r['id']}")
            p["stereo"] = dict(central=test["central"], tested=len(valid),
                               maximum=max(valid, default=None), source="survey/" + path.name)


def build():
    layers = {
        "finding": atlas_findings.build(),
        "pyramid": sorted(pyramids(), key=lambda p: -p["score"]),
        "coast": sorted(coasts(), key=lambda p: -sum(p["pass"])),
        "archive": sorted(archive(), key=lambda p: -p["score"]),
        "direction": list(directions()),
        # Keep the review order and both looks. These notes never enter the finding shortlist.
        "visual": read("research/review/visual.json")["alerts"],
    }
    stereo_checks(layers["pyramid"])
    for kind, points in layers.items():
        if (not points and kind not in {"finding", "visual"}) or len({p["id"] for p in points}) != len(points):
            raise ValueError(f"Empty layer or duplicate IDs in {kind}")
        for p in points:
            if not (-90 <= p["lat"] <= 90 and 0 <= p["lon"] < 360):
                raise ValueError(f"Invalid coordinates in {kind} for {p['id']}")
    return json.dumps(layers, separators=(",", ":"), allow_nan=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = build()
    for src in COMPARISONS:
        original = ROOT / src
        target = OUTPUT.with_name(original.name)
        if args.write:
            shutil.copyfile(original, target)
        elif not target.exists() or original.read_bytes() != target.read_bytes():
            raise SystemExit(f"Refresh {target.name} with python tools/planet_context.py --write")
    if args.write:
        OUTPUT.write_text(data, encoding="utf-8")
    elif not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != data:
        raise SystemExit("Refresh context.json with python tools/planet_context.py --write")
