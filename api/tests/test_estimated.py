import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from api.store import Store

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "web"
NODE = shutil.which("node")
UNITS = json.loads((WEB / "server-data" / "mehelle.json").read_text())
MIXED = (40.5897, 49.6686)
needs_node = pytest.mark.skipif(not NODE, reason="node lazımdır")


@pytest.fixture(scope="module")
def store():
    return Store()


def node(code: str):
    run = subprocess.run([NODE, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", code], cwd=WEB, capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr[-2000:]
    return json.loads(run.stdout)


@needs_node
def test_estimated_heat_is_not_a_side():
    got = node("""import { readFileSync } from 'node:fs'; import { sides, noSideText, description } from './src/lib/mehelle/text.ts';
const f = JSON.parse(readFileSync('server-data/mehelle.json', 'utf8'));
const flat = (u) => { const s = sides(u, f); return [...s.strong, ...s.weak].map((x) => x.key); };
console.log(JSON.stringify(f.items.map((u) => [u.slug, flat(u), flat({ ...u, heat_est: 0.5 }), noSideText(u, f, 'yüksək'), description(u, f)])));""")
    mostly = {u["slug"] for u in UNITS["items"] if u.get("heat_est", 0) > 0.5}
    assert {"haci-zeynalabdin", "xirdalan"} <= mostly
    changed = 0
    for slug, now, before, none, text in got:
        if slug in mostly:
            assert "heat" not in now and [k for k in before if k != "heat"] == now
            assert none.startswith("İstilikdən başqa") and "tərəf: istilik" not in text
            changed += now != before
        else:
            assert now == before and none.startswith("Heç bir")
    assert changed


@needs_node
def test_summary_skips_estimated_heat():
    cases = [
        [90, 70, 50, True], [90, 50, 30, True], [90, 50, 50, True], [90, 50, 50, False], [10, 50, 50, True],
    ]
    code = f"""import {{ summarize }} from './src/lib/summary.ts';
const c = (key, score, estimated) => ({{ key, score, available: true, label: key, weight_pct: 1, estimated }});
console.log(JSON.stringify({json.dumps(cases)}.map(([h, a, b, e]) => summarize([c('heat', h, e), c('transport', a), c('green', b)]))));"""
    assert node(code) == [
        "Nəqliyyat güclü.", "Yaşıllıq zəif.", "İstilikdən başqa bütün komponentlər orta səviyyədədir, ən yaxşısı nəqliyyat.",
        "İstilik güclü, qalan komponentlər orta səviyyədədir.", "İstilikdən başqa bütün komponentlər orta səviyyədədir, ən yaxşısı nəqliyyat.",
    ]


@needs_node
def test_near_industry_flag_and_border_source():
    d = pd.read_parquet(ROOT / "data" / "processed" / "06_final.parquet", columns=["h3_id", "lat", "lon", "region", "is_residential", "heat_estimated"])
    d = d.merge(pd.read_parquet(ROOT / "data" / "processed" / "14_layers.parquet", columns=["h3_id", "industrial_m"]), on="h3_id")
    d = d[d["is_residential"]]
    d["near"] = d["heat_estimated"] & d["industrial_m"].lt(250)
    pick = pd.concat([d[d["region"].eq(r) & d["near"].eq(n)].sample(15, random_state=1) for r in ("Bakı", "Abşeron rayonu", "Sumqayıt") for n in (True, False)])
    pts = json.dumps(pick[["lat", "lon"]].to_dict("records"))
    got = node(f"""import {{ dataset }} from './src/lib/server/dataset.ts'; const d = await dataset();
const w = d.manifest.info.config.weights.default; const out = [];
for (const p of {pts}) {{ const s = await d.score(p, w); out.push([!!s.heat_near_industry, s.sources]); }}
console.log(JSON.stringify(out));""")
    assert [x[0] for x in got] == pick["near"].tolist()
    for (_, sources), region in zip(got, pick["region"]):
        assert sources.endswith("sərhəd OpenStreetMap") == (region == "Sumqayıt") and ("geoBoundaries" in sources) == (region != "Sumqayıt")


def test_subtitle_uses_the_contour_around_the_point(store):
    i = store.row(store.cell(*MIXED))
    r = store.reverse(*MIXED, store.raion_of(i), store.region_of(i))
    assert r["neighbourhood"] == r["place"]["title"] == "16-cı Məhəllə" and r["place"]["subtitle"] == "Sumqayıt"


def test_title_and_subtitle_never_name_two_neighbourhoods(store):
    rows = np.random.default_rng(3).choice(np.flatnonzero(store.residential), 4000, replace=False)
    h = store.hoods
    inside = 0
    for i in rows:
        la, lo = float(store.lat[i]), float(store.lon[i])
        r = store.reverse(la, lo, store.raion_of(i), store.region_of(i))
        around = {h.labels[k] for k in h.at(la, lo, r["region"])}
        inside += bool(around)
        assert not around or r["neighbourhood"] in around
        title = r["place"]["title"].removesuffix(" yaxınlığı")
        if r["place"]["kind"] == "complex" and title in h.complexes:
            assert r["neighbourhood"] == title or title in around
    assert inside > 1500
