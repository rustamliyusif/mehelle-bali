import gzip
import json
import logging
import math
import os
from contextlib import asynccontextmanager

import h3
import h3.api.numpy_int as h3n
import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from api.models import (CompareResponse, Component, DataFile, FeatureCollection, Health, Info, Location,
                        PlaceInfo, ScoreResponse, ScoringConfig, SearchResponse, SearchResult)
from api.places import meters
from api.store import AGG_RES, COMPONENTS, LEVELS, WEIGHT_MAX, WEIGHT_MIN, Store, log

ATTRIBUTION = ("© OpenStreetMap contributors (ODbL); © Overture Maps Foundation (places CDLA-Permissive-2.0, Apache-2.0, CC0-1.0; buildings ODbL: OpenStreetMap, Microsoft); opendata.az (CC0, CC-BY); Copernicus DEM GLO-90; Copernicus Sentinel-2; USGS Landsat; geoBoundaries (CC BY-SA 3.0)")
MAX_FEATURES = 20000
API_VERSION = "0.3.0"
COMMIT_ENV = ("RENDER_GIT_COMMIT", "RAILWAY_GIT_COMMIT_SHA", "VERCEL_GIT_COMMIT_SHA", "GIT_COMMIT")


def git_commit() -> str | None:
    for k in COMMIT_ENV:
        v = os.environ.get(k)
        if v:
            return v[:7]
    return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    store = Store()
    app.state.store = store
    log.info("Commit %s; data: %s; computed_at %s", git_commit() or "?",
             ", ".join(f"{f['name']} {f['sha256']} ({f['size']} B)" for f in store.files), store.computed_at)
    yield


app = FastAPI(title="Məhəllə Balı API", version=API_VERSION, lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1000, compresslevel=6)
def cors_origins(raw: str | None) -> list[str]:
    items = [o.strip().rstrip("/") for o in (raw or "*").split(",")]
    items = [o for o in items if o]
    return ["*"] if not items or "*" in items else items


app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins(os.environ.get("CORS_ORIGINS")),
    allow_methods=["GET"],
    allow_headers=["*"],
)


def get_store(request: Request) -> Store:
    return request.app.state.store


def weight_params(
    w_transport: float | None = Query(None, ge=WEIGHT_MIN, le=WEIGHT_MAX),
    w_education: float | None = Query(None, ge=WEIGHT_MIN, le=WEIGHT_MAX),
    w_daily: float | None = Query(None, ge=WEIGHT_MIN, le=WEIGHT_MAX),
    w_green: float | None = Query(None, ge=WEIGHT_MIN, le=WEIGHT_MAX),
    w_noise: float | None = Query(None, ge=WEIGHT_MIN, le=WEIGHT_MAX),
    w_heat: float | None = Query(None, ge=WEIGHT_MIN, le=WEIGHT_MAX),
    store: Store = Depends(get_store),
) -> dict[str, float]:
    w = store.weights({"transport": w_transport, "education": w_education, "daily": w_daily,
                       "green": w_green, "noise": w_noise, "heat": w_heat})
    if sum(w.values()) <= 0:
        raise HTTPException(422, "Çəkilərin cəmi sıfırdan böyük olmalıdır")
    return w


def cell_polygon(h3_id: str) -> dict:
    ring = [[round(lon, 6), round(lat, 6)] for lat, lon in h3.cell_to_boundary(h3_id)]
    ring.append(ring[0])
    return {"type": "Polygon", "coordinates": [ring]}


def weights_pct(w: dict[str, float]) -> dict[str, float]:
    total = sum(w.values())
    return {k: round(v / total * 100, 1) for k, v in w.items()}


def component_list(S, eff, heat_est: bool = False) -> list[Component]:
    out = []
    for j, (k, (_, label)) in enumerate(COMPONENTS.items()):
        s = None if math.isnan(S[j]) else round(float(S[j]), 1)
        out.append(Component(key=k, label=label, score=s, weight_pct=round(float(eff[j]), 1), available=s is not None, estimated=True if heat_est and k == "heat" else None))
    return out


def scored(store: Store, i: int, S, eff, w: dict[str, float], mean: float, final: float, weak: list[str], level: int, heat_est: bool = False) -> dict:
    comps = component_list(S, eff, heat_est)
    return dict(is_residential=True, near_place=store.near_place_of(i), final_score=round(final, 1), weighted_mean=round(mean, 1),
                weakest_penalty=round(max(mean - final, 0.0), 1), weakest_components=weak, reliability=LEVELS[level], components=comps,
                missing_components=[c.label for c in comps if not c.available], explanations=store.explanations(i),
                weights=weights_pct(w), sources=store.sources_of(i), computed_at=store.computed_at)


def where(store: Store, pt: Location, i: int) -> dict:
    found = store.reverse(pt.lat, pt.lon, store.raion_of(i), store.region_of(i))
    return dict(region=found["region"], raion=found["raion"], neighbourhood=found["neighbourhood"],
                place=PlaceInfo(**found["place"]) if found["place"] else None)


def outside(h3_id: str, query: Location | None) -> ScoreResponse:
    return ScoreResponse(h3_id=h3_id, in_coverage=False, is_residential=False, query=query, geometry=cell_polygon(h3_id),
                         message="Bu nöqtə hazırkı data əhatəsindən kənardadır")


def build_score(store: Store, h3_id: str, w: dict[str, float], query: Location | None = None, snap_m: float | None = None) -> ScoreResponse:
    i = store.row(h3_id)
    if i is None:
        return outside(h3_id, query)
    center = Location(lat=float(store.lat[i]), lon=float(store.lon[i]))
    base = dict(h3_id=h3_id, resolution=store.res, in_coverage=True, query=query, center=center, geometry=cell_polygon(h3_id),
                **where(store, query or center, i if snap_m is None else store.row(store.cell(query.lat, query.lon))))
    if not store.residential[i]:
        base.pop("neighbourhood")
        if store.nonres[i]:
            return ScoreResponse(**base, is_residential=False, nonres=True, explanations=store.explanations(i), sources=store.sources_of(i), computed_at=store.computed_at,
                                 message="Bura yaşayış ərazisi deyil, bal verilmir")
        return ScoreResponse(**base, is_residential=False, message="Bu hexagon yaşayış ərazisi kimi işarələnməyib, bal verilmir")
    _, eff = store.final_scores(np.array([i]), w)
    mean, final, weak = store.breakdown(store.S[i], w)
    msg = None if snap_m is None else f"Nöqtənin hexagonunda yaşayış binası yoxdur, ən yaxın yaşayış hexagonunun (~{round(snap_m, -1):.0f} m) balı göstərilir"
    return ScoreResponse(**base, **scored(store, i, store.S[i], eff[0], w, mean, final, weak, store.level[i], bool(store.heat_est[i])), is_estimate=bool(store.estimate[i]),
                         snap_m=None if snap_m is None else round(snap_m), message=msg)


def build_parent(store: Store, h3_id: str, w: dict[str, float]) -> ScoreResponse:
    lat, lon = h3.cell_to_latlng(h3_id)
    kids = [r for r in (store.row(c) for c in h3.cell_to_children(h3_id, store.res)) if r is not None]
    if not kids:
        return outside(h3_id, None)
    p = store.parent(h3_id)
    rows = np.array(kids) if p is None else store.children(np.array([p]))[0]
    i = int(rows[meters(lat, lon, store.lat[rows], store.lon[rows]).argmin()])
    center = Location(lat=lat, lon=lon)
    base = dict(h3_id=h3_id, resolution=AGG_RES, in_coverage=True, center=center, geometry=cell_polygon(h3_id), **where(store, center, i))
    if p is None:
        base.pop("neighbourhood")
        return ScoreResponse(**base, is_residential=False, message="Bu hexagon yaşayış ərazisi kimi işarələnməyib, bal verilmir")
    S = store.agg["S"][p]
    wv = np.array([0.0 if math.isnan(s) else w[k] for k, s in zip(COMPONENTS, S)])
    eff = wv / wv.sum() * 100 if wv.sum() else wv
    means = [store.breakdown(store.S[r], w)[0] for r in rows]
    _, _, weak = store.breakdown(S, w)
    level = store.agg["level"][p]
    return ScoreResponse(**base, **scored(store, i, S, eff, w, float(np.mean(means)), float(store.parent_scores(np.array([p]), w)[0]), weak, level),
                         is_estimate=LEVELS[level] in store.cfg["final"]["reliability"]["estimate_levels"], aggregated_from=len(rows),
                         message=f"{len(rows)} kiçik yaşayış hexagonunun ortalamasıdır; izahlar mərkəzə ən yaxın olana aiddir")


def score_at(store: Store, lat: float, lon: float, w: dict[str, float]) -> ScoreResponse:
    h3_id, snap = store.pick(lat, lon)
    return build_score(store, h3_id, w, Location(lat=lat, lon=lon), snap)


def parse_point(s: str, name: str) -> tuple[float, float]:
    try:
        lat, lon = (float(x) for x in s.split(","))
    except ValueError:
        raise HTTPException(422, f"`{name}` formatı: lat,lon")
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HTTPException(422, f"`{name}` koordinatları yanlışdır")
    return lat, lon


def weight_profiles(store: Store) -> list[dict]:
    out = []
    for p in store.cfg["final"].get("profiles", []):
        w = p["weights"]
        weights = dict(store.default_weights) if w == "default" else {k: float(w[k]) for k in store.default_weights}
        out.append({"id": p["id"], "label": p["label"], "description": p.get("description", ""), "weights": weights})
    return out


def scoring_config(store: Store) -> ScoringConfig:
    c, sc = store.cfg, store.cfg["scores"]
    wk = c["final"].get("weakest", {"enabled": False, "n": 0, "share": 0.0})
    return ScoringConfig(
        weights={"default": store.default_weights, "min": WEIGHT_MIN, "max": WEIGHT_MAX},
        profiles=weight_profiles(store),
        weakest={"enabled": bool(wk.get("enabled")), "n": int(wk.get("n", 0)), "share": float(wk.get("share", 0.0))},
        bus_factor=sc["transport"]["bus_factor"], decay_tau_min=sc["decay_tau_min"],
        count_window_min=sc["count"]["window_min"], count_k=sc["count"]["k"], mix=sc["mix"],
        noise_sources={k: {"tag": v["tag"], "values": v["values"], "tau_m": v["tau_m"]} for k, v in sc["noise"]["sources"].items()},
        methods=store.methods, park_min_area_ha=c["park"]["min_area_ha"], reliability=c["final"]["reliability"], targets=c["final"].get("targets", {}),
    )


@app.get("/health", response_model=Health)
def health(store: Store = Depends(get_store)):
    return Health(status="ok", version=API_VERSION, commit=git_commit(), hexagons=len(store.ids),
                  residential=int(store.residential.sum()), computed_at=store.computed_at,
                  resolution=store.res, reverse_index=len(store.rv_ids) > 0, reverse_rows=store.rv_total,
                  data_files=[DataFile(**f) for f in store.files])


@app.get("/", response_model=Info)
def info(store: Store = Depends(get_store)):
    return Info(name="Məhəllə Balı API", hexagons=len(store.ids), residential=int(store.residential.sum()),
                default_weights=store.default_weights, config=scoring_config(store), sources=store.sources, computed_at=store.computed_at, resolution=store.res,
                attribution=ATTRIBUTION)


@app.get("/score", response_model=ScoreResponse, response_model_exclude_none=True)
def score(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180),
          w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    return score_at(store, lat, lon, w)


@app.get("/hex/{h3_id}", response_model=ScoreResponse, response_model_exclude_none=True)
def hex_score(h3_id: str = Path(...), w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    if not h3.is_valid_cell(h3_id) or h3.get_resolution(h3_id) not in (AGG_RES, AGG_RES + 1):
        raise HTTPException(422, "Yanlış H3 ID (resolution 9 və ya 10 gözlənilir)")
    res = h3.get_resolution(h3_id)
    if res < store.res:
        return build_parent(store, h3_id, w)
    return build_score(store, h3.cell_to_parent(h3_id, store.res) if res > store.res else h3_id, w)


@app.get("/compare", response_model=CompareResponse, response_model_exclude_none=True)
def compare(a: str = Query(..., examples=["40.4028,49.8706"]), b: str = Query(..., examples=["40.4719,49.7552"]),
            w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    la, lo = parse_point(a, "a")
    lb, mb = parse_point(b, "b")
    ra = score_at(store, la, lo, w)
    rb = score_at(store, lb, mb, w)
    diff = None
    if ra.is_residential and rb.is_residential:
        diff = {"final_score": round(ra.final_score - rb.final_score, 1)}
        for ca, cb in zip(ra.components, rb.components):
            diff[ca.key] = None if ca.score is None or cb.score is None else round(ca.score - cb.score, 1)
    return CompareResponse(a=ra, b=rb, diff_a_minus_b=diff)


def feature_json(h: int, f: float, level: int, best: str | None, worst: str | None) -> str:
    ring = [f"[{lon:.5f},{lat:.5f}]" for lat, lon in h3n.cell_to_boundary(h)]
    ring.append(ring[0])
    q = [f'"{v}"' if v else "null" for v in (best, worst)]
    return (f'{{"type":"Feature","geometry":{{"type":"Polygon","coordinates":[[{",".join(ring)}]]}},"properties":{{"h3_id":"{int(h):x}",'
            f'"final_score":{f:.1f},"reliability":"{LEVELS[level]}","best":{q[0]},"worst":{q[1]}}}}}')


@app.get("/hexes", response_model=FeatureCollection)
def hexes(request: Request, bbox: str = Query(..., examples=["49.80,40.36,49.90,40.42"], description="minlon,minlat,maxlon,maxlat"),
          zoom: float | None = Query(None, ge=0, le=24, description="Xəritə zoom-u: <13 və ya verilməyib → res 9 aqreqatı, ≥13 → ən dəqiq resolution (yalnız görünən ərazi)"),
          w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    try:
        minlon, minlat, maxlon, maxlat = (float(x) for x in bbox.split(","))
    except ValueError:
        raise HTTPException(422, "`bbox` formatı: minlon,minlat,maxlon,maxlat")
    if minlon >= maxlon or minlat >= maxlat:
        raise HTTPException(422, "`bbox` min dəyərləri max-dan kiçik olmalıdır")
    with store.heavy:
        d = store.hex_layer((minlon, minlat, maxlon, maxlat), w, zoom, MAX_FEATURES)
        if d["count"] > MAX_FEATURES:
            raise HTTPException(413, f"Bbox çox böyükdür: {d['count']} hexagon (limit {MAX_FEATURES})")
        feats = ",".join(map(feature_json, d["ids"], d["final"], d["level"], d["best"], d["worst"]))
        body = (f'{{"type":"FeatureCollection","resolution":{d["resolution"]},"count":{d["count"]},'
                f'"weights":{json.dumps(weights_pct(w))},"features":[{feats}]}}').encode()
        del feats, d
        headers = {"Vary": "Accept-Encoding"}
        if "gzip" in request.headers.get("accept-encoding", "").lower():
            body = gzip.compress(body, 5)
            headers["Content-Encoding"] = "gzip"
    return Response(body, media_type="application/json", headers=headers)


@app.get("/search", response_model=SearchResponse, response_model_exclude_none=True)
def search(q: str = Query(..., min_length=2, max_length=100), limit: int = Query(10, ge=1, le=50),
           w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    hits = store.search(q, limit)
    out = []
    for h in hits:
        cell, _ = store.pick(h["lat"], h["lon"])
        i = store.row(cell)
        res = i is not None and bool(store.residential[i])
        loc = store.locate(h["lat"], h["lon"], h["raion"], h["region"])
        hood = loc["neighbourhood"] if loc["neighbourhood"] != h["label"] else None
        out.append(SearchResult(
            label=h["label"], matched=h["alt"], kind=h["kind"], subtype=h["subtype"],
            lat=h["lat"], lon=h["lon"], h3_id=cell, region=loc["region"], raion=loc["raion"],
            near_place=h["near_place"], neighbourhood=hood, match_score=round(h["match_score"], 1),
            is_residential=res, final_score=round(float(store.final_scores(np.array([i]), w)[0][0]), 1) if res else None))
    return SearchResponse(query=q, results=out)
