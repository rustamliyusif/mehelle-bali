import json
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import mapping, shape

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "data" / "processed" / "slugs.geojson"
UTM = 32639
POINT_BUFFER_M = 100
SAME_AREA = 0.5
SIMPLIFY_M = 5
OWNER = ("page", "held")


def load(path: Path = REGISTRY) -> dict[str, dict]:
    if not path.exists():
        return {}
    rows = json.loads(path.read_text())["features"]
    return {r["properties"]["slug"]: {**r["properties"], "geometry": shape(r["geometry"]) if r["geometry"] else None} for r in rows}


def save(reg: dict[str, dict], path: Path = REGISTRY) -> None:
    lines = []
    for slug in sorted(reg):
        e = reg[slug]
        g = e["geometry"]
        props = {k: v for k, v in e.items() if k != "geometry"}
        lines.append(json.dumps({"type": "Feature", "properties": props, "geometry": mapping(g) if g is not None else None}, ensure_ascii=False, separators=(",", ":")))
    path.write_text('{"type":"FeatureCollection","features":[\n' + ",\n".join(lines) + "\n]}\n")


def slim(g):
    if g is None:
        return None
    m = gpd.GeoSeries([g], crs=UTM).simplify(SIMPLIFY_M).to_crs(4326).iloc[0]
    return shapely.set_precision(m, 1e-6)


def flat(g):
    if g is None:
        return None
    m = gpd.GeoSeries([g], crs=4326).to_crs(UTM).make_valid().iloc[0]
    return m if m.area > 0 else m.buffer(POINT_BUFFER_M)


def compare(e: dict, u: dict) -> tuple[int, float, float]:
    shared = len(set(e["osm"]) & set(u["osm"]))
    if e["area"] is None or u["area"] is None:
        return shared, 0.0, 0.0
    both = e["area"].intersection(u["area"]).area
    return shared, both / e["area"].union(u["area"]).area, both / e["area"].area


def owners(entries: dict[str, dict], units: list[dict]) -> dict[int, str]:
    pairs = []
    for slug, e in entries.items():
        for i, u in enumerate(units):
            if e["kind"] != u["kind"]:
                continue
            shared, iou, _ = compare(e, u)
            if shared or iou >= SAME_AREA:
                pairs.append((-(shared > 0) - iou, slug, i))
    out, used = {}, set()
    for _, slug, i in sorted(pairs):
        if i not in out and slug not in used:
            out[i] = slug
            used.add(slug)
    return out


def successor(e: dict, units: list[dict]) -> tuple[int, str] | None:
    best = None
    for i, u in enumerate(units):
        if e["kind"] != u["kind"]:
            continue
        shared, iou, cover = compare(e, u)
        if shared or iou >= SAME_AREA:
            rank = (iou, shared, -i)
            if best is None or rank > best[0]:
                why = [f"OSM ID: {', '.join(sorted(set(e['osm']) & set(u['osm'])))}"] if shared else []
                best = (rank, i, "; ".join([*why, f"köhnə ərazinin {100 * cover:.0f}%-i, kəsişmə/birləşmə {iou:.2f}"]))
    return best and best[1:]


def resolve(units: list[dict], reg: dict[str, dict], approved: dict[str, str] | None = None) -> tuple[list[str], dict[str, dict], list[str]]:
    units = [{**u, "area": flat(slim(u["geometry"]))} for u in units]
    live = {s: {**e, "area": flat(e["geometry"])} for s, e in reg.items() if e["status"] in OWNER}
    own = owners(live, units)
    taken = set(reg) | set(approved or {})
    names = [u["slug"] for u in units]
    slugs = []
    for i, u in enumerate(units):
        if i in own:
            slugs.append(own[i])
            continue
        tries = [f"{u['slug']}-{u['raion']}", f"{u['slug']}-{u['osm'][0]}"]
        if names.count(u["slug"]) == 1:
            tries.insert(0, u["slug"])
        s = next((t for t in tries if t not in taken), None)
        if s is None:
            raise SystemExit(f"{u['label']}: sərbəst slug yoxdur")
        taken.add(s)
        slugs.append(s)

    out, problems = {}, []
    for u, s in zip(units, slugs):
        was = reg.get(s, {}).get("status") == "page"
        if was and not u["page"]:
            problems.append(f"{s}: «{u['label']}» səhifə şərtini itirib (aşağı etibarlılıq {100 * u['low_share']:.0f}%)")
        out[s] = {"slug": s, "status": "page" if was or u["page"] else "held", "label": u["label"], "kind": u["kind"], "osm": sorted(u["osm"]), "geometry": slim(u["geometry"])}
    pages = {s for u, s in zip(units, slugs) if u["page"]}

    for s, e in live.items():
        if s in out or e["status"] != "page":
            continue
        hit = successor(e, units)
        if s in (approved or {}):
            to, why = approved[s], "istifadəçi təsdiqi"
        elif hit is None:
            problems.append(f"{s}: «{e['label']}» ({', '.join(e['osm'])}) üçün OSM ID və ya sərhədlə uyğun məhəllə yoxdur")
            continue
        else:
            to, why = slugs[hit[0]], hit[1]
        out[s] = {k: v for k, v in e.items() if k != "area"} | {"status": "redirect", "to": to, "why": why}
    for s, e in reg.items():
        if e["status"] == "redirect":
            out[s] = dict(e)
    for s, e in out.items():
        seen = {s}
        while e["status"] == "redirect" and out.get(e["to"], {}).get("status") == "redirect":
            if e["to"] in seen:
                problems.append(f"{s}: dövrəvi yönləndirmə")
                break
            seen.add(e["to"])
            e["to"] = out[e["to"]]["to"]
        if e["status"] == "redirect" and e["to"] not in pages:
            problems.append(f"{s}: yönləndiyi «{e['to']}» səhifəsi yoxdur")
    return slugs, out, problems


def redirects(reg: dict[str, dict]) -> dict[str, str]:
    return {s: e["to"] for s, e in sorted(reg.items()) if e["status"] == "redirect"}
