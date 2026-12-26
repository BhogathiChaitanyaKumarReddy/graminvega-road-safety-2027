"""Fetch exact NH-55 Odisha road geometry & curve radii from OpenStreetMap Overpass API."""

import json
from pathlib import Path
import urllib.parse
import urllib.request
from src.advanced_its import estimate_curve_radius_and_grade

QUERY = """
[out:json][timeout:20];
way["ref"~"55"]["highway"](20.55,85.00,20.90,85.75);
out geom;
"""


def main() -> None:
    req = urllib.request.Request(
        "https://overpass-api.de/api/interpreter",
        data=urllib.parse.urlencode({"data": QUERY}).encode(),
        headers={"User-Agent": "GraminVega-RoadSafety/1.0"},
    )
    res = json.loads(urllib.request.urlopen(req, timeout=25).read().decode())
    ways = [e for e in res.get("elements", []) if len(e.get("geometry", [])) >= 5]
    ways.sort(key=lambda w: len(w["geometry"]), reverse=True)

    corridors = []
    for w in ways[:3]:
        geom = w["geometry"]
        mid = len(geom) // 2
        p1 = (geom[max(0, mid - 2)]["lat"], geom[max(0, mid - 2)]["lon"], 100.0)
        p2 = (geom[mid]["lat"], geom[mid]["lon"], 99.0)
        p3 = (geom[min(len(geom) - 1, mid + 2)]["lat"], geom[min(len(geom) - 1, mid + 2)]["lon"], 98.0)
        curve = estimate_curve_radius_and_grade(p1, p2, p3)
        corridors.append(
            {
                "osm_way_id": w["id"],
                "name": w.get("tags", {}).get("name", "NH-55 Rural Stretch"),
                "ref": w.get("tags", {}).get("ref", "NH55"),
                "lat": round(p2[0], 6),
                "lon": round(p2[1], 6),
                "radius_m": curve["radius_m"],
                "polyline": [[round(pt["lat"], 6), round(pt["lon"], 6)] for pt in geom],
            }
        )

    out = Path(__file__).resolve().parent / "osm_corridors.json"
    out.write_text(json.dumps(corridors, indent=2), encoding="utf-8")
    print(f"Saved {len(corridors)} exact OSM road segments to {out.name}")
    for c in corridors:
        print(c["osm_way_id"], c["ref"], c["name"], c["lat"], c["lon"], "R=", c["radius_m"], "pts=", len(c["polyline"]))


if __name__ == "__main__":
    main()
