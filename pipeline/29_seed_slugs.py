import sys
from importlib import import_module
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "pipeline")]
import slugs as registry  # noqa: E402
from api.store import Store  # noqa: E402

P = import_module("10_places")


def rows(pbf: str, store: Store, published: str):
    units, _, shapes = P.build(P.collect(Path(pbf)), store)
    seen = pd.read_parquet(published).set_index("slug")
    units["page"] = True
    named, _, _ = P.keep_slugs(units, shapes, {})
    if set(named["slug"]) != set(seen.index):
        raise SystemExit(f"{published}: slug-lar uyğun deyil: {sorted(set(named['slug']) ^ set(seen.index))}")
    units["page"] = seen["page"].reindex(named["slug"]).to_numpy()
    units["low_share"] = seen["low_share"].reindex(named["slug"]).to_numpy()
    return named["slug"].tolist(), units, shapes


def main(old_pbf: str, old_places: str, new_pbf: str, new_places: str):
    store = Store()
    slugs, units, shapes = rows(new_pbf, store, new_places)
    _, reg, problems = P.keep_slugs(units, shapes, {})
    was, before, outline = rows(old_pbf, store, old_places)
    now = [{"kind": k, "osm": o, "area": registry.flat(registry.slim(g))} for k, o, g in zip(units["kind"], units["osm"], shapes)]
    for s, u, g in zip(was, before.itertuples(), outline):
        if s in reg or not u.page:
            continue
        e = {"slug": s, "status": "redirect", "label": u.label, "kind": u.kind, "osm": sorted(u.osm), "geometry": registry.slim(g)}
        hit = registry.successor(e | {"area": registry.flat(e["geometry"])}, now)
        if hit is None or not units["page"].iloc[hit[0]]:
            problems.append(f"{s}: «{u.label}» ({', '.join(u.osm)}) üçün uyğun səhifə yoxdur")
            continue
        reg[s] = e | {"to": slugs[hit[0]], "why": hit[1]}
        print(f"{s} -> {slugs[hit[0]]} | {u.label} -> {units['label'].iloc[hit[0]]} | {hit[1]}")
    registry.save(reg)
    print(f"reyestr: {len(reg)}, səhifə {sum(e['status'] == 'page' for e in reg.values())}, yönləndirmə {len(registry.redirects(reg))}")
    print("\n".join(problems) or "uyğunsuz köhnə ünvan yoxdur")


if __name__ == "__main__":
    main(*sys.argv[1:])
