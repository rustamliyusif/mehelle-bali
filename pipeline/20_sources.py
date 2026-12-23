import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "enrich"
UA = {"User-Agent": "open-data-audit/1.0"}
CKAN = ["https://admin.opendata.az/api/3/action", "https://opendata.az/api/3/action"]
QUERIES = ["məktəb", "ümumtəhsil", "bağça", "məktəbəqədər", "tibb müəssisələri", "xəstəxana", "poliklinika", "avtobus", "dayanacaq", "marşrut", "aptek", "park", "nəqliyyat", "coğrafi", "universitet"]
PAGES = [
    "https://opendata.az/en/guide", "https://opendata.az/az/terms", "https://opendata.az/robots.txt",
    "https://map.ayna.gov.az/", "https://map.ayna.gov.az/robots.txt", "https://ayna.gov.az/", "https://ayna.gov.az/robots.txt",
    "https://edu.gov.az/", "https://edu.gov.az/robots.txt", "https://sehiyye.gov.az/", "https://sehiyye.gov.az/robots.txt", "https://its.gov.az/",
    "https://globalwindatlas.info/en/about/TermsOfUse", "https://globalwindatlas.info/api/gis/country/AZE/wind-speed/10",
    "https://data.alltheplaces.xyz/runs/latest.json", "https://alltheplaces.xyz/",
    "https://human-settlement.emergency.copernicus.eu/download.php",
    "https://huggingface.co/api/datasets/foursquare/fsq-os-places",
    "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2025_GLOBE_R2023A_4326_3ss/V1-0/tiles/",
    "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_BUILT_H_GLOBE_R2023A/",
]
TERMS = re.compile(r"[^.\n<>]{0,160}(?:licen[cs]e|lisenziya|istifadə şərt|müəllif hüquq|creative commons|CC0|CC BY|copyright|icazə)[^.\n<>]{0,200}", re.I)


def page(url: str) -> dict:
    try:
        with requests.get(url, headers=UA, timeout=40, stream=True) as r:
            kind = r.headers.get("content-type", "")
            body = b"" if "tif" in kind or "octet" in kind else r.raw.read(600_000, decode_content=True)
            text = re.sub(r"<(script|style)[\s\S]*?</\1>", " ", body.decode("utf-8", "ignore"))
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
            return {"url": url, "final": r.url, "status": r.status_code, "type": kind, "length": r.headers.get("content-length"),
                    "terms": [m.strip() for m in TERMS.findall(plain)][:8], "head": plain[:700]}
    except Exception as e:
        return {"url": url, "error": f"{type(e).__name__}: {str(e)[:200]}"}


def ckan() -> dict:
    for base in CKAN:
        found = {}
        try:
            for q in QUERIES:
                r = requests.get(f"{base}/package_search", params={"q": q, "rows": 40}, headers=UA, timeout=60)
                r.raise_for_status()
                for p in r.json()["result"]["results"]:
                    found[p["name"]] = {"title": p.get("title"), "org": (p.get("organization") or {}).get("title"), "license_id": p.get("license_id"),
                                        "license": p.get("license_title"), "license_url": p.get("license_url"), "modified": p.get("metadata_modified"),
                                        "resources": [{"name": x.get("name"), "format": x.get("format"), "url": x.get("url"), "size": x.get("size"), "modified": x.get("last_modified")} for x in p.get("resources", [])]}
            return {"base": base, "datasets": found}
        except Exception as e:
            err = f"{base}: {type(e).__name__}: {str(e)[:200]}"
            print(err, flush=True)
    return {"error": err, "datasets": found}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        cat = ex.submit(ckan)
        pages = list(ex.map(page, PAGES))
    out = {"ckan": cat.result(), "pages": pages}
    (OUT / "probe.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    for p in pages:
        print(json.dumps(p, ensure_ascii=False)[:1800])
    for name, d in out["ckan"]["datasets"].items():
        print(name, "|", d["title"], "|", d["org"], "|", d["license_id"], "|", d["modified"], "|", [(x["format"], x["url"]) for x in d["resources"]][:3])


if __name__ == "__main__":
    sys.exit(main())
