import logging
import math
import os
from contextlib import asynccontextmanager

import h3
import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from api.models import (CompareResponse, Component, DataFile, Feature, FeatureCollection, Health, HexProperties, Info, Location,
                        PlaceInfo, ScoreResponse, ScoringConfig, SearchResponse, SearchResult)
from api.store import COMPONENTS, WEIGHT_MAX, WEIGHT_MIN, Store, log

ATTRIBUTION = ("© OpenStreetMap contributors (ODbL); © Overture Maps Foundation (places CDLA-Permissive-2.0, Apache-2.0, CC0-1.0; buildings ODbL: OpenStreetMap, Microsoft); Copernicus Sentinel-2; USGS Landsat; geoBoundaries (CC BY-SA 3.0)")
MAX_FEATURES = 20000
API_VERSION = "0.2.0"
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
             ", ".join(f"{f['name']} {f['sha256']} ({f['size']} B)" for f in store.files), store.df["computed_at"].iloc[0])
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


def clean(v):
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    return v


def cell_polygon(h3_id: str) -> dict:
    ring = [[round(lon, 6), round(lat, 6)] for lat, lon in h3.cell_to_boundary(h3_id)]
    ring.append(ring[0])
    return {"type": "Polygon", "coordinates": [ring]}


def build_score(store: Store, h3_id: str, w: dict[str, float], query: Location | None = None) -> ScoreResponse:
    i = store.row(h3_id)
    if i is None:
        return ScoreResponse(h3_id=h3_id, in_coverage=False, is_residential=False, query=query, geometry=cell_polygon(h3_id),
                             message="Bu nöqtə hazırkı data əhatəsindən kənardadır")
    r = store.df.iloc[i]
    center = Location(lat=float(r["lat"]), lon=float(r["lon"]))
    pt = query or center
    found = store.reverse(pt.lat, pt.lon, clean(r["raion"]), clean(r["region"]))
    place = PlaceInfo(**found["place"]) if found["place"] else None
    region, raion = found["region"], found["raion"]
    if not bool(r["is_residential"]):
        return ScoreResponse(h3_id=h3_id, in_coverage=True, is_residential=False, query=query, center=center,
                             geometry=cell_polygon(h3_id), region=region, raion=raion, place=place,
                             message="Bu hexagon yaşayış ərazisi kimi işarələnməyib, bal verilmir")
    final, eff = store.final_scores(np.array([i]), w)
    comps = []
    for j, (k, (col, label)) in enumerate(COMPONENTS.items()):
        s = clean(r[col])
        comps.append(Component(key=k, label=label, score=None if s is None else round(float(s), 1),
                               weight_pct=round(float(eff[0, j]), 1), available=s is not None))
    total = sum(w.values())
    mean, fin, weak = store.breakdown(i, w)
    return ScoreResponse(
        h3_id=h3_id, in_coverage=True, is_residential=True, query=query, center=center, geometry=cell_polygon(h3_id),
        region=region, raion=raion, near_place=clean(r["place"]),
        neighbourhood=found["neighbourhood"], place=place,
        final_score=round(float(final[0]), 1), weighted_mean=round(mean, 1),
        weakest_penalty=round(max(mean - fin, 0.0), 1), weakest_components=weak, is_estimate=bool(r["is_estimate"]), reliability=r["reliability"],
        components=comps, missing_components=[c.label for c in comps if not c.available],
        explanations=list(r["explanations"]), weights={k: round(v / total * 100, 1) for k, v in w.items()},
        sources=r["sources"], computed_at=r["computed_at"],
    )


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
        park_min_area_ha=c["park"]["min_area_ha"], reliability=c["final"]["reliability"], targets=c["final"].get("targets", {}),
    )


@app.get("/health", response_model=Health)
def health(store: Store = Depends(get_store)):
    return Health(status="ok", version=API_VERSION, commit=git_commit(), hexagons=len(store.df),
                  residential=int(store.residential.sum()), computed_at=store.df["computed_at"].iloc[0],
                  reverse_index=len(store.rv) > 0, reverse_rows=store.rv_total,
                  data_files=[DataFile(**f) for f in store.files])


@app.get("/", response_model=Info)
def info(store: Store = Depends(get_store)):
    r = store.df.iloc[0]
    return Info(name="Məhəllə Balı API", hexagons=len(store.df), residential=int(store.residential.sum()),
                default_weights=store.default_weights, config=scoring_config(store), sources=r["sources"], computed_at=r["computed_at"],
                attribution=ATTRIBUTION)


@app.get("/score", response_model=ScoreResponse, response_model_exclude_none=True)
def score(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180),
          w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    return build_score(store, store.cell(lat, lon), w, Location(lat=lat, lon=lon))


@app.get("/hex/{h3_id}", response_model=ScoreResponse, response_model_exclude_none=True)
def hex_score(h3_id: str = Path(...), w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    if not h3.is_valid_cell(h3_id) or h3.get_resolution(h3_id) != 9:
        raise HTTPException(422, "Yanlış H3 ID (resolution 9 gözlənilir)")
    return build_score(store, h3_id, w)


@app.get("/compare", response_model=CompareResponse, response_model_exclude_none=True)
def compare(a: str = Query(..., examples=["40.4028,49.8706"]), b: str = Query(..., examples=["40.4719,49.7552"]),
            w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    la, lo = parse_point(a, "a")
    lb, mb = parse_point(b, "b")
    ra = build_score(store, store.cell(la, lo), w, Location(lat=la, lon=lo))
    rb = build_score(store, store.cell(lb, mb), w, Location(lat=lb, lon=mb))
    diff = None
    if ra.is_residential and rb.is_residential:
        diff = {"final_score": round(ra.final_score - rb.final_score, 1)}
        for ca, cb in zip(ra.components, rb.components):
            diff[ca.key] = None if ca.score is None or cb.score is None else round(ca.score - cb.score, 1)
    return CompareResponse(a=ra, b=rb, diff_a_minus_b=diff)


@app.get("/hexes", response_model=FeatureCollection)
def hexes(bbox: str = Query(..., examples=["49.80,40.36,49.90,40.42"], description="minlon,minlat,maxlon,maxlat"),
          w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    try:
        minlon, minlat, maxlon, maxlat = (float(x) for x in bbox.split(","))
    except ValueError:
        raise HTTPException(422, "`bbox` formatı: minlon,minlat,maxlon,maxlat")
    if minlon >= maxlon or minlat >= maxlat:
        raise HTTPException(422, "`bbox` min dəyərləri max-dan kiçik olmalıdır")
    rows = store.in_bbox(minlon, minlat, maxlon, maxlat)
    if len(rows) > MAX_FEATURES:
        raise HTTPException(413, f"Bbox çox böyükdür: {len(rows)} hexagon (limit {MAX_FEATURES})")
    final, _ = store.final_scores(rows, w)
    ids = store.df["h3_id"].to_numpy()[rows]
    rel = store.df["reliability"].to_numpy()[rows]
    best, worst = store.extremes(rows, w)
    feats = []
    for h, f, r, bk, wk in zip(ids, final, rel, best, worst):
        feats.append(Feature(geometry=cell_polygon(h),
                             properties=HexProperties(h3_id=h, final_score=round(float(f), 1), reliability=r,
                                                      best=bk, worst=wk)))
    total = sum(w.values())
    return FeatureCollection(features=feats, count=len(feats), weights={k: round(v / total * 100, 1) for k, v in w.items()})


@app.get("/search", response_model=SearchResponse, response_model_exclude_none=True)
def search(q: str = Query(..., min_length=2, max_length=100), limit: int = Query(10, ge=1, le=50),
           w: dict = Depends(weight_params), store: Store = Depends(get_store)):
    hits = store.search(q, limit)
    out = []
    if hits:
        rows = np.array([store.row(h["h3_id"]) for h in hits])
        final, _ = store.final_scores(rows, w)
        for h, f, i in zip(hits, final, rows):
            loc = store.locate(h["lat"], h["lon"], clean(h["raion"]), clean(h["region"]))
            hood = loc["neighbourhood"] if loc["neighbourhood"] != h["label"] else None
            out.append(SearchResult(
                label=h["label"], matched=h["alt"], kind=h["kind"], subtype=clean(h["subtype"]),
                lat=h["lat"], lon=h["lon"], h3_id=h["h3_id"], region=loc["region"], raion=loc["raion"],
                near_place=clean(h["near_place"]), neighbourhood=hood, match_score=round(float(h["match_score"]), 1),
                is_residential=bool(store.residential[i]), final_score=None if np.isnan(f) else round(float(f), 1)))
    return SearchResponse(query=q, results=out)
