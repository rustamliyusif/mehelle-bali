import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
import slugs as registry  # noqa: E402
from api.store import Store  # noqa: E402

P = import_module("10_places")


def pages(pbf: str, published: str):
    units, _, shapes = P.build(P.collect(Path(pbf)), Store())
    seen = pd.read_parquet(published).set_index("slug")
    units["page"] = True
    named, _, _ = P.keep_slugs(units, shapes, {})
    if set(named["slug"]) != set(seen.index):
        raise SystemExit(f"{published}: slug-lar uyğun deyil: {sorted(set(named['slug']) ^ set(seen.index))}")
    units["page"] = seen["page"].reindex(named["slug"]).to_numpy()
    units["low_share"] = seen["low_share"].reindex(named["slug"]).to_numpy()
    _, reg, problems = P.keep_slugs(units, shapes, {})
    registry.save(reg)
    report(reg, problems)


def moved(old: str):
    reg, problems = registry.load(), []
    now = [e | {"area": registry.flat(e["geometry"])} for e in reg.values() if e["status"] in registry.OWNER]
    for r in gpd.read_file(old).itertuples():
        if r.slug in reg:
            continue
        e = {"slug": r.slug, "status": "redirect", "label": r.label, "kind": r.kind, "osm": r.osm.split(","), "geometry": r.geometry}
        hit = registry.successor(e | {"area": registry.flat(r.geometry)}, now)
        if hit is None or now[hit[0]]["status"] != "page":
            problems.append(f"{r.slug}: «{r.label}» ({r.osm}) üçün uyğun səhifə yoxdur")
            continue
        to = now[hit[0]]
        reg[r.slug] = e | {"to": to["slug"], "why": hit[1]}
        print(f"{r.slug} -> {to['slug']} | {r.label} -> {to['label']} | {r.osm} -> {','.join(to['osm'])} | {hit[1]}")
    registry.save(reg)
    report(reg, problems)


def report(reg: dict, problems: list[str]):
    print(f"reyestr: {len(reg)}, səhifə {sum(e['status'] == 'page' for e in reg.values())}, yönləndirmə {len(registry.redirects(reg))}")
    print("\n".join(problems) or "uyğunsuz ünvan yoxdur")


if __name__ == "__main__":
    {"pages": pages, "moved": moved}[sys.argv[1]](*sys.argv[2:])
