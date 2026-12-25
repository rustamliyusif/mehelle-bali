from importlib import import_module

import geopandas as gpd
import pandas as pd

gaps = import_module("42_bus_gaps")
OUT = gaps.ROOT / "data" / "processed"
LINES = "avtobus xətləri: AYNA, «Avtobusların hərəkət trayektoriyası», opendata.az (CC0)"
METHOD = "bakubus_stops"
STOPS = "BakuBus dayanacaqları, opendata.az (yalnız bal hesablamasında, lisenziya dəqiqləşdirilir)"


def with_sources(text: str, stops: bool) -> str:
    parts = [p for p in text.split("; ") if p not in (LINES, STOPS)]
    at = next((i for i, p in enumerate(parts) if p.startswith("sərhəd ")), len(parts))
    return "; ".join(parts[:at] + [LINES] + ([STOPS] if stops else []) + parts[at:])


def with_method(text: str, stops: bool) -> str:
    return ",".join([x for x in text.split(",") if x and x != METHOD] + ([METHOD] if stops else []))


def main():
    stop_file = gaps.RAW / "poi" / "bus_stop.parquet"
    used = bool(gpd.read_parquet(stop_file)["source"].eq("bakubus").any())
    d, g = gaps.measure(gaps.Store(), gaps.route_lines(), stop_file)
    note = g.loc[~g["fast"], ["h3_id"]].sort_values("h3_id").reset_index(drop=True)
    note.to_parquet(OUT / "bus_note.parquet", index=False)
    path = OUT / "06_final.parquet"
    final = pd.read_parquet(path)
    final["sources"] = [with_sources(x, used) for x in final["sources"]]
    final["methods"] = [with_method(x, used) for x in final["methods"]]
    final.to_parquet(path, index=False, compression="zstd")
    print(f"xəttə yaxın {int(d['near'].sum())}, boşluq {len(g)}, magistral {int(g['fast'].sum())}, qeyd {len(note)}")


if __name__ == "__main__":
    main()
