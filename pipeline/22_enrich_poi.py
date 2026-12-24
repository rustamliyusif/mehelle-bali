import importlib.util
import json
import re
import sys
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
import yaml
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
from gridlib import UTM, cells_at, load_grid  # noqa: E402

RAW = ROOT / "data" / "raw"
SRC = RAW / "enrich"
OFF = SRC / "official"
CFG = yaml.safe_load((ROOT / "pipeline" / "config.yaml").read_text())
EC = yaml.safe_load((ROOT / "pipeline" / "enrich.yaml").read_text())
PC = EC["poi"]


def load(name: str, alias: str):
    spec = importlib.util.spec_from_file_location(alias, ROOT / "pipeline" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


ov = load("01b_overture", "ov")
CATS = list(CFG["overture"]["categories"])
CITY = load("01_fetch_osm", "fetch").with_sumqayit()
CITIES = ("Bakı", "Sumqayıt")
NUMBER = re.compile(r"\b(\d{1,3})\b")
HOUSE = re.compile(r"(\d{1,4}\s?[a-zəçğıöşü]?(?:\s?/\s?\d+)?)\s*$", re.I)
SETTLEMENT = re.compile(r"([\w'-]+(?:\s[\w'-]+)?)\s*(?:qəsəbəsi|qəsəbə|qəs|qesebesi|qes|kəndi|kənd|kend|ş\.?q)\b", re.I)
NOISE = re.compile(r"\baz\s?-?\d{4}\b|\bbakı\b|\bbaki\b|\bşəhəri\b|\bşəhər\b|\bşəh\b|\brayonu\b|\brayon\b|\bray\b|\babşeron\b|\bsumqay[ıi]t\b", re.I)
STREET_WORDS = re.compile(r"\b(kucesi|kuce|kuc|kus|prospekti|prospekt|pr|dongesi|ev|bina|mehelle|massivi|str|street|avenue|ave)\b")


def number_of(name) -> str | None:
    m = NUMBER.findall(name) if isinstance(name, str) else []
    return str(int(m[0])) if len(m) == 1 else None


def street_key(s: str) -> str:
    t = re.sub(r"[^\w\s]", " ", ov.fold(s))
    return " ".join(w for w in STREET_WORDS.sub(" ", t).split() if len(w) > 1 or w.isdigit())


def house_key(s: str) -> str:
    return re.sub(r"\s+", "", ov.fold(s))


def first_index() -> pd.DataFrame:
    search = load("07_search_index", "search_index")
    meta = json.loads((RAW / "meta.json").read_text())
    streets, addrs, *_ = search.collect(RAW / "pbf" / meta["source"]["url"].rsplit("/", 1)[1])
    g = gpd.GeoDataFrame(addrs + search.cluster_streets(streets), geometry="geometry", crs=4326)
    g = g[g.within(load("01_fetch_osm", "fetch").sumqayit().geometry["label"])]
    return pd.DataFrame({"kind": g["kind"], "label": g["label"], "lat": g.geometry.y, "lon": g.geometry.x, "length_m": g["length_m"], "region": "Sumqayıt", "raion": None})


class Geocoder:
    def __init__(self):
        d = pd.read_parquet(ROOT / "data" / "processed" / "search_index.parquet")
        if CITY and not d["region"].eq("Sumqayıt").any():
            d = pd.concat([d, first_index()], ignore_index=True)
        d["city"] = d["region"].eq("Sumqayıt")
        a = d[d["kind"] == "address"].copy()
        cut = a["label"].str.extract(r"^(.*?)[\s,]+(\d+\s?\w?(?:\s?/\s?\d+\w?)?)$")
        a["street"], a["house"] = cut[0].fillna("").map(street_key), cut[1].fillna("").map(house_key)
        self.houses = a[a["house"] != ""]
        s = d[d["kind"] == "street"].copy()
        s["street"] = s["label"].map(street_key)
        self.streets = s[s["street"] != ""]
        p = d[d["kind"] == "place"]
        self.places = {ov.fold(x): (la, lo) for x, la, lo in zip(p["label"], p["lat"], p["lon"])}

    def find(self, address: str, raion: str | None, city: bool = False) -> dict | None:
        text = NOISE.sub(" ", address)
        place = None
        for m in SETTLEMENT.finditer(text):
            for w in (m.group(1), m.group(1).split()[-1]):
                k = ov.fold(w)
                if k in self.places:
                    place = self.places[k]
        text = SETTLEMENT.sub(" ", text)
        if raion:
            text = re.sub(rf"\b{re.escape(raion)}\b", " ", text, flags=re.I)
        text = re.sub(r"[\s,.;]+$", "", text)
        m = HOUSE.search(text)
        house = house_key(m.group(1)) if m else ""
        street = street_key(text[: m.start()] if m else text)
        if len(street) < 4:
            return None
        best = None
        for level, table in (("house", self.houses), ("street", self.streets)):
            if level == "house" and not house:
                continue
            t = table[table["city"] == city]
            if raion:
                t = t[t["raion"].fillna("").str.startswith(raion) | t["raion"].isna()]
            if place:
                t = t[np.hypot((t["lat"] - place[0]) * 111, (t["lon"] - place[1]) * 85) < PC["settlement_km"]]
            if level == "house":
                t = t[t["house"] == house]
            if not len(t):
                continue
            hits = process.extract(street, t["street"].tolist(), scorer=fuzz.token_sort_ratio, score_cutoff=PC["street_score"], limit=20)
            if not hits:
                continue
            top = t.iloc[[h[2] for h in hits if h[1] >= hits[0][1] - 0.01]]
            spread = 1000 * np.hypot((top["lat"].max() - top["lat"].min()) * 111, (top["lon"].max() - top["lon"].min()) * 85)
            if level == "house" and spread <= 150:
                return {"precision": "house", "error_m": 30, "lat": top["lat"].mean(), "lon": top["lon"].mean(), "matched": top["label"].iloc[0]}
            if level == "street":
                size = float(np.nanmax([spread, top["length_m"].max()]))
                best = {"precision": "street" if size <= PC["street_max_m"] else "street_long", "error_m": round(size / 2),
                        "lat": top["lat"].mean(), "lon": top["lon"].mean(), "matched": top["label"].iloc[0]}
        if best is None and place:
            best = {"precision": "place", "error_m": 1500, "lat": place[0], "lon": place[1], "matched": "məntəqə"}
        return best


def raion_name(v) -> str | None:
    s = str(v or "").strip()
    return s if s and s not in ("Bakı", "Abşeron") else None


def official_lists() -> pd.DataFrame:
    rows = []

    def add(slug, i, cat, name, address=None, raion=None, keep=None, region=None):
        d = pd.read_csv(OFF / f"{slug}__{i}.csv", dtype=str).fillna("")
        if keep is not None:
            d = d[keep(d)]
        for _, r in d.iterrows():
            rows.append({"dataset": slug, "cat": cat, "name": r[name].strip(), "address": r[address].strip() if address else "", "raion": raion_name(r[raion]) if raion else None,
                         "region": region or ("Abşeron" if "Abşeron" in " ".join(r) else "Bakı")})

    ours = lambda c: lambda d: d[c].str.contains("Bakı Şəhəri|Abşeron", regex=True) & ~d["Rayon"].isin(["Sumqayıt", "Xızı"])
    add("mektebeqeder-dovlet-tehsil-muessiseleri", 0, "kindergarten", "Müəssisənin adı", "Ünvan", "Rayon", ours("Tabeçilik"))
    raions = ["Binəqədi", "Yasamal", "Xətai", "Nəsimi", "Nərimanov", "Nizami", "Səbail", "Sabunçu", "Suraxanı", "Xəzər", "Qaradağ", "Pirallahı", "Abşeron"]
    add("mektebeqeder-ozel-tm", 0, "kindergarten", "Müəssisənin adı", "Ünvan", "Rayon", lambda d: d["Rayon"].isin(raions))
    add("reqemsal-mekteb-layihesine-qosulan-mekteb-siyahisi", 0, "school", "Məktəbin adı", None, "Rayon", ours("Əsas tabeçilik"))
    add("baki-seheri-uzre-fealiyyet-gosteren-internat-mektebleri", 0, "school", "Ad", "Ünvan")
    city = lambda c: lambda d: d[c].str.contains(r"Bakı|Abşeron|Xırdalan", regex=True)
    add("tebib-tabeli-tibb-muessiseleri", 0, "clinic", "Tibb Müəsisəsi", "Ünvan", None, city("Ünvan"))
    add("itsda-ile-muqavile-olan-ozel-tibb-muessiseleri", 0, "clinic", "Müqaviləli tibb müəsisəsi", "Ünvan", None, city("Ünvan"))
    if CITY:
        ours = lambda c: lambda d: d[c].str.contains("Sumqayıt")
        add("mektebeqeder-dovlet-tehsil-muessiseleri", 0, "kindergarten", "Müəssisənin adı", "Ünvan", None, ours("Rayon"), "Sumqayıt")
        add("mektebeqeder-ozel-tm", 0, "kindergarten", "Müəssisənin adı", "Ünvan", None, ours("Rayon"), "Sumqayıt")
        add("reqemsal-mekteb-layihesine-qosulan-mekteb-siyahisi", 0, "school", "Məktəbin adı", None, None, ours("Rayon"), "Sumqayıt")
        add("tebib-tabeli-tibb-muessiseleri", 0, "clinic", "Tibb Müəsisəsi", "Ünvan", None, ours("Ünvan"), "Sumqayıt")
        add("itsda-ile-muqavile-olan-ozel-tibb-muessiseleri", 0, "clinic", "Müqaviləli tibb müəsisəsi", "Ünvan", None, ours("Ünvan"), "Sumqayıt")
    net = pd.read_csv(OFF / "azerbaycan-tehsil-sebekesine-qosulan-tehsil-muessiselerinin-siyahisi__0.csv", dtype=str).fillna("")
    net = net[net["Region"].isin(["Bakı", "Abşeron", *(["Sumqayıt"] if CITY else [])])]
    for n, r in zip(net["Təhsil müəssisəsi"], net["Region"]):
        cat = "kindergarten" if re.search("bağça|baxça", n) else "school" if re.search("məktəb|lisey|gimnaziya", n) else None
        if cat:
            rows.append({"dataset": "azerbaycan-tehsil-sebekesine-qosulan-tehsil-muessiselerinin-siyahisi", "cat": cat, "name": n, "address": "", "raion": None, "region": r})
    d = pd.DataFrame(rows)
    d["raion"] = d["raion"].astype(object).where(d["raion"].notna(), None)
    d["number"] = d["name"].str.replace(r"\d+-c[iıuü]\b", "", regex=True).map(number_of)
    return d


def eco_points(clip) -> gpd.GeoDataFrame:
    g = gpd.read_file(SRC / "opendata" / "azerbaycanda-obyektler-ve-mekanlar__0.geojson")
    g = g[g.geometry.notna() & g.within(clip)]
    az = g["NAME_AZ"].fillna("").str.strip()
    name = az.where(az != "", g["NAME"].fillna("").str.strip())
    out = gpd.GeoDataFrame({"cat": g["TYPE"].map(PC["eco_types"]), "name": name.to_numpy(), "id": "eco/" + g["OBJECTID"].astype(str)}, geometry=g.geometry, crs=4326)
    return out[out["cat"].notna()].reset_index(drop=True)


def overture_points(clip) -> gpd.GeoDataFrame:
    m = pd.DataFrame([(c, v) for c, vals in CFG["overture"]["categories"].items() for v in vals], columns=["cat", "value"])
    con = duckdb.connect()
    con.register("m", m)
    df = con.execute("""select t.id, t.names.primary as name, t.confidence, coalesce(t.taxonomy.primary, t.basic_category) as category, t.sources[1].dataset as dataset, m.cat,
        ST_AsWKB(t.geometry) as wkb from read_parquet(?) t left join m on m.value = coalesce(t.taxonomy.primary, t.basic_category)
        where t.confidence >= ? and coalesce(t.operating_status, 'open') not in (select unnest(?)) order by t.confidence desc, t.id""",
        [str(SRC / "overture_places.parquet"), PC["low_confidence"], CFG["overture"]["exclude_status"]]).df()
    g = gpd.GeoDataFrame(df.drop(columns="wkb"), geometry=shapely.from_wkb(df["wkb"].map(bytes).to_numpy()), crs=4326)
    g = g[g.within(clip)].copy()
    hi = CFG["overture"]["min_confidence"]
    g["source"] = np.where(g["confidence"] >= hi, "overture_name", "overture_low")
    fold = g["name"].map(lambda x: ov.fold(x) if isinstance(x, str) else "")
    lost = g["cat"].isna()
    for c, rx in PC["name_rules"].items():
        g.loc[lost & g["cat"].isna() & fold.str.contains(rx, regex=True), "cat"] = c
    g = g[g["cat"].notna() & (lost | (g["confidence"] < hi))]
    g["recovered"] = lost.reindex(g.index)
    ok = [ov.name_ok(c, n) for c, n in zip(g["cat"], g["name"])]
    g["name_ok"] = ok
    return g.reset_index(drop=True)


def atp_points(clip) -> gpd.GeoDataFrame:
    rows, src = [], SRC / "atp.geojsonl"
    if not src.exists():
        return gpd.GeoDataFrame({k: [] for k in ("cat", "name", "id", "amenity", "shop", "spider")}, geometry=[], crs=4326)
    for line in src.read_text().splitlines():
        f = json.loads(line)
        p = f["properties"]
        if p.get("end_date") or not f.get("geometry"):
            continue
        tag = {k: p.get(k) for k in ("amenity", "shop", "healthcare")}
        cat = "market" if tag["shop"] in ("supermarket", "convenience", "greengrocer", "grocery") else "pharmacy" if tag["amenity"] == "pharmacy" else \
            "clinic" if tag["amenity"] in ("clinic", "hospital", "doctors") else None
        rows.append({"cat": cat, "name": p.get("name") or p.get("brand"), "id": f"atp/{f['id']}", "amenity": tag["amenity"], "shop": tag["shop"], "spider": p.get("@spider"), "geometry": shapely.geometry.shape(f["geometry"]).representative_point()})
    g = gpd.GeoDataFrame(rows, geometry="geometry", crs=4326)
    return g[g.within(clip)].reset_index(drop=True)


def medical_key(name) -> tuple[str, str] | None:
    n, t = number_of(name), ov.fold(name) if isinstance(name, str) else ""
    if not n or re.search(PC["medical_exclude"], t):
        return None
    kind = "maternity" if re.search("maternity|dogum|doqum", t) else "poly" if re.search("poliklini|polikilini|polyclin|ployclin", t) else "hosp" if re.search("hestehana|hospital|bolnits", t) else None
    if kind in ("poly", "hosp") and re.search("usag|child|pediatr|detsk", t):
        kind = f"child_{kind}"
    return (kind, n) if kind else None


def key_of(cat: str, name):
    return medical_key(name) if cat == "clinic" else number_of(name) if cat in PC["numbered"] else None


MEDICAL_AZ = {"maternity": "doğum evi", "poly": "şəhər poliklinikası", "child_poly": "uşaq poliklinikası", "hosp": "şəhər xəstəxanası", "child_hosp": "uşaq xəstəxanası"}


def canonical(cat: str, name: str) -> str:
    k = key_of(cat, name)
    if not k:
        return name
    return f"{k[1]} nömrəli {MEDICAL_AZ[k[0]]}" if cat == "clinic" else f"{k} nömrəli {'məktəb' if cat == 'school' else 'uşaq bağçası'}"


def strict_ok(cat: str, name) -> bool:
    f, t = PC["strict"].get(cat, {}), " " + re.sub(r"[^\w№]+", " ", ov.fold(name) if isinstance(name, str) else "") + " "
    return not (f.get("exclude") and re.search(f["exclude"], t)) and (not f.get("require") or bool(re.search(f["require"], t)))


class Merged:
    def __init__(self, cat: str, regions):
        self.cat, self.region_of = cat, regions
        self.base = gpd.read_parquet(RAW / "poi" / f"{cat}.parquet")
        self.base = self.base[self.base["element"].ne("enriched")].reset_index(drop=True)
        dd = CFG["overture"]["dedup"]
        self.r = dd["radius_m_by_category"].get(cat, dd["radius_m"])
        self.geoms = list(self.base.to_crs(UTM).geometry)
        self.raw = list(self.base["name"]) if "name" in self.base else [None] * len(self.base)
        self.names = [ov.norm_name(x) for x in self.raw]
        self.src = list(self.base["source"])
        self.tree = shapely.STRtree(self.geoms)
        self.n0 = len(self.geoms)
        self.added = []
        self.numbers = {}
        if cat in PC["numbered"] or cat == "clinic":
            pts = self.base.geometry.representative_point()
            for i, reg in enumerate(self.region_of(pts.y, pts.x)):
                n = key_of(cat, self.raw[i])
                if n and reg in CITIES:
                    self.numbers.setdefault((reg, n), []).append(i)

    def match(self, p, name) -> int | None:
        nn = ov.norm_name(name)
        for j in list(self.tree.query(p, predicate="dwithin", distance=self.r)) + list(range(self.n0, len(self.geoms))):
            if self.geoms[j].distance(p) <= self.r and ov.same_name(nn, self.names[j]):
                return int(j)
        return None

    def same_number(self, p, name, region) -> tuple[int, float] | None:
        n = key_of(self.cat, name)
        if region not in CITIES or not n or (region, n) not in self.numbers:
            return None
        j = min(self.numbers[region, n], key=lambda k: self.geoms[k].distance(p))
        return j, self.geoms[j].distance(p)

    def offer(self, p, name, region, row: dict) -> str:
        if self.match(p, name) is not None:
            return "duplicate"
        if self.same_number(p, name, region) is not None:
            return "same_number"
        self.geoms.append(p)
        self.names.append(ov.norm_name(name))
        self.raw.append(name)
        self.src.append(row["source"])
        n = key_of(self.cat, name)
        if n and region in CITIES:
            self.numbers.setdefault((region, n), []).append(len(self.geoms) - 1)
        self.added.append({**row, "name": name, "geometry": p})
        return "added"

    def save(self, dest: Path) -> gpd.GeoDataFrame:
        g = self.base
        if self.added:
            a = gpd.GeoDataFrame(self.added, geometry="geometry", crs=UTM).to_crs(4326)
            a = a[[c for c in ["id", "name", "source", "precision", "geometry"] if c in a]].assign(element="enriched")
            g = gpd.GeoDataFrame(pd.concat([self.base, a], ignore_index=True), geometry="geometry", crs=4326)
        g["id"] = g["id"].astype(str)
        g.to_parquet(dest / f"{self.cat}.parquet")
        return g


def medical_numbers(where: str) -> set:
    d = pd.read_csv(OFF / "tibb-muessiseleri-ve-alt-muessiseler__0.csv", dtype=str).fillna("")
    d = d[d.iloc[:, 1].str.contains(where)]
    return {k for k in d.iloc[:, 0].map(medical_key) if k}


def confirmed(cat: str, name: str, region: str, numbers: dict) -> bool:
    n = number_of(name)
    return bool(n) and n in numbers.get((cat, region), set())


def main():
    clip = gpd.read_file(RAW / "coverage.gpkg").to_crs(4326).union_all()
    shapely.prepare(clip)
    grid = load_grid()
    reg = dict(zip(grid["h3_id"], grid["region"]))
    region_of = lambda lat, lon: [reg.get(c) for c in cells_at(lat, lon)]
    dest = SRC / "rich" / "poi"
    dest.mkdir(parents=True, exist_ok=True)
    m = {c: Merged(c, region_of) for c in CATS}
    log, stats = [], {"base": {c: m[c].n0 for c in CATS}}

    lists = official_lists()
    numbers = {k: set(v) for k, v in lists.dropna(subset=["number"]).groupby(["cat", "region"])["number"]}
    refs = {}
    for c in PC["numbered"]:
        have = {n for g, n in m[c].numbers if g == "Bakı"}
        want = numbers[(c, "Bakı")]
        refs[c] = {"official_numbers": len(want), "in_base": len(want & have), "missing_before": sorted(want - have, key=int)}

    def run(source, g, extra=None):
        pts = g.to_crs(UTM).geometry
        regions = region_of(g.geometry.y, g.geometry.x)
        for (i, r), p, rg in zip(g.iterrows(), pts, regions):
            why = extra(r, rg) if extra else None
            res = why or m[r["cat"]].offer(p, r["name"], rg, {"id": r["id"], "source": r.get("source") or source, "precision": r.get("precision") or "point"})
            log.append({"source": r.get("source") or source, "cat": r["cat"], "id": r["id"], "name": r["name"], "result": res, "region": rg,
                        "lat": round(r.geometry.y, 6), "lon": round(r.geometry.x, 6), "precision": r.get("precision") or "point", "confidence": r.get("confidence"), "category": r.get("category")})

    eco = eco_points(clip)
    eco["name"] = [canonical(c, n) if c in PC["eco_use"] and key_of(c, n) else n for c, n in zip(eco["cat"], eco["name"])]
    fresh = {}
    for c in eco["cat"].unique():
        e = eco[eco["cat"] == c]
        o = gpd.GeoSeries(m[c].geoms[: m[c].n0], crs=UTM)
        d = o.sindex.nearest(e.to_crs(UTM).geometry, return_distance=True, return_all=False)[1]
        fresh[c] = {"n": len(e), "within_50m": round(float((d <= 50).mean()), 3), "within_100m": round(float((d <= 100).mean()), 3), "median_m": round(float(np.median(d)))}
    stats["eco_freshness"] = fresh

    raion = dict(zip(grid["h3_id"], grid["raion"]))
    where = {(r["cat"], r["number"]): r["raion"] for _, r in lists.iterrows() if r["number"] and r["raion"] and r["region"] == "Bakı"}
    medical = {"Bakı": medical_numbers("Bakı|Sabunçu|Binəqədi|Nərimanov|Xəzər|Suraxanı|Qaradağ"), "Sumqayıt": medical_numbers("Sumqayıt")}

    def eco_rule(r, rg):
        if r["cat"] not in PC["eco_use"]:
            return "stale_category"
        if not ov.name_ok(r["cat"], r["name"]):
            return "name_filtered"
        if m[r["cat"]].match(gpd.GeoSeries([r.geometry], crs=4326).to_crs(UTM).iloc[0], r["name"]) is not None:
            return "duplicate"
        if r["cat"] == "clinic":
            return None if medical_key(r["name"]) in medical.get(rg, set()) else "unconfirmed"
        if not confirmed(r["cat"], r["name"], rg, numbers):
            return "unconfirmed"
        want, have = where.get((r["cat"], number_of(r["name"]))), raion.get(cells_at([r.geometry.y], [r.geometry.x])[0])
        return "raion_mismatch" if rg == "Bakı" and isinstance(want, str) and isinstance(have, str) and not have.startswith(want) else None

    run("eco_ministry", eco, eco_rule)

    geo = Geocoder()
    todo = lists[lists["address"].str.len() > 3].reset_index(drop=True)
    found = [geo.find(a, r if isinstance(r, str) else None, g == "Sumqayıt") for a, r, g in zip(todo["address"], todo["raion"], todo["region"])]
    todo["precision"] = [f["precision"] if f else "none" for f in found]
    todo["matched"] = [f["matched"] if f else None for f in found]
    todo["id"] = [f"official/{s}/{i}" for i, s in enumerate(todo["dataset"])]
    todo["source"] = todo["dataset"].map(PC["official_source"])
    stats["geocode"] = {k: v.to_dict() for k, v in todo.groupby("source")["precision"].value_counts().unstack(fill_value=0).iterrows()}
    placed = gpd.GeoDataFrame(todo, geometry=[shapely.Point(f["lon"], f["lat"]) if f else None for f in found], crs=4326)
    placed = placed[placed.geometry.notna()]
    placed = placed[placed.within(clip)].copy()
    errs = []
    for (_, r), p in zip(placed.iterrows(), placed.to_crs(UTM).geometry):
        if r["cat"] in PC["numbered"]:
            s = m[r["cat"]].same_number(p, r["name"], r["region"])
            if s and m[r["cat"]].src[s[0]] in ("osm", "eco_ministry"):
                errs.append({"precision": r["precision"], "error_m": round(s[1]), "name": r["name"], "address": r["address"], "matched": r["matched"]})
    errs = pd.DataFrame(errs)
    stats["geocode_error"] = {k: {"n": len(v), "median_m": round(v["error_m"].median()), "p75_m": round(v["error_m"].quantile(0.75)), "within_200m": round(float((v["error_m"] <= 200).mean()), 3)} for k, v in errs.groupby("precision")}
    errs.to_csv(SRC / "geocode_errors.csv", index=False)
    run("official", placed, lambda r, rg: None if r["precision"] in PC["use_precision"] else "imprecise" if ov.name_ok(r["cat"], r["name"]) else "name_filtered")

    atp = atp_points(clip)
    allov = duckdb.connect().execute("select names.primary as name, ST_AsWKB(geometry) as wkb from read_parquet(?)", [str(SRC / "overture_places.parquet")]).df()
    ot = gpd.GeoSeries(shapely.from_wkb(allov["wkb"].map(bytes).to_numpy()), crs=4326).to_crs(UTM)
    names = [ov.norm_name(x) for x in allov["name"]]
    tree, known = shapely.STRtree(ot.to_numpy()), []
    for p, n in zip(atp.to_crs(UTM).geometry, atp["name"]):
        known.append(any(ov.same_name(ov.norm_name(n), names[j]) for j in tree.query(p, predicate="dwithin", distance=100)))
    atp["in_overture"] = known
    kinds = atp["amenity"].fillna(atp["shop"]).fillna("digər")
    stats["atp"] = {"rows": len(atp), "useful": int(atp["cat"].notna().sum()), "not_in_overture": int((~atp["in_overture"]).sum()), "kinds_not_in_overture": kinds[~atp["in_overture"]].value_counts().head(12).to_dict()}
    run("alltheplaces", atp[atp["cat"].notna()])

    o = overture_points(clip)
    run("overture", o, lambda r, rg: "name_filtered" if not r["name_ok"] else None if strict_ok(r["cat"], r["name"]) else "strict_filtered")

    for c in PC["numbered"]:
        have = {n for g, n in m[c].numbers if g == "Bakı"}
        want = numbers[(c, "Bakı")]
        refs[c] |= {"in_enriched": len(want & have), "missing_after": sorted(want - have, key=int)}
    stats["official_coverage"] = refs
    if CITY:
        mine = lists[lists["region"].eq("Sumqayıt")]
        stats["sumqayit"] = {c: {"official": int(mine["cat"].eq(c).sum()), "official_numbers": len(want := numbers.get((c, "Sumqayıt"), set())),
                                 "in_enriched": len(want & {n for g, n in m[c].numbers if g == "Sumqayıt"}),
                                 "missing": sorted(want - {n for g, n in m[c].numbers if g == "Sumqayıt"}, key=int) if c in PC["numbered"] else []} for c in ("school", "kindergarten", "clinic")}
    match = []
    for r in log:
        if r["result"] in ("added", "duplicate", "same_number", "raion_mismatch") and r["cat"] in PC["numbered"] and r["region"] == "Bakı":
            want, have = where.get((r["cat"], number_of(r["name"]))), raion.get(cells_at([r["lat"]], [r["lon"]])[0])
            if isinstance(want, str) and isinstance(have, str):
                match.append((r["source"], r["result"], have.startswith(want)))
    stats["raion_check"] = {f"{s}/{k}": {"n": len(v), "match": round(float(v["ok"].mean()), 3)} for (s, k), v in pd.DataFrame(match, columns=["source", "result", "ok"]).groupby(["source", "result"])}
    for c in CATS:
        m[c].save(dest)
    log = pd.DataFrame(log)
    log.to_parquet(SRC / "poi_log.parquet", index=False)
    stats["results"] = {s: {c: v["result"].value_counts().to_dict() for c, v in g.groupby("cat")} for s, g in log.groupby("source")}
    stats["added"] = {c: pd.Series([a["source"] for a in m[c].added]).value_counts().to_dict() if m[c].added else {} for c in CATS}
    routes = gpd.read_parquet(OFF / "avtobuslarin-hereket-trayektoriyasi__0.parquet")
    routes[routes.intersects(clip)].rename(columns={"name": "route"})[["route", "geometry"]].to_parquet(SRC / "bus_routes.parquet")
    (SRC / "poi_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in stats.items() if k != "official_coverage"}, ensure_ascii=False, indent=1))
    print({c: {k: v if isinstance(v, int) else len(v) for k, v in r.items()} for c, r in refs.items()})


if __name__ == "__main__":
    main()
