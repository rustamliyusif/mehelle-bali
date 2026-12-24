"use client";

import { useEffect, useRef } from "react";
import * as maplibregl from "maplibre-gl";
import type { GeoJSONSource, Map as MLMap, MapMouseEvent, MapOptions } from "maplibre-gl";
import { AREAS, HAS_SUMQAYIT } from "@/lib/coverage";
import "maplibre-gl/dist/maplibre-gl.css";
import type { HexFeatureCollection, LatLon } from "@/lib/api";
import { scoreColor } from "@/lib/colors";
import { cssNumber, cssVar, ESRI_ATTRIBUTION, MAP_STYLES, OSM_ATTRIBUTION, parseHex } from "@/styles/tokens";
import { cellKey } from "@/lib/finder/cellKey";
import { FINE_ZOOM } from "@/lib/hexCache";
import { imageryTileUrl, type Basemap } from "@/lib/basemap";
import { layerBin, LAYERS, type LayerKey, type LayerValues } from "@/lib/layers";
import type { ResolvedTheme } from "@/lib/theme";
import { COMPONENT_LABELS } from "@/lib/weights";

const MAP_LOCALE = {
  "NavigationControl.ZoomIn": "Yaxınlaşdır",
  "NavigationControl.ZoomOut": "Uzaqlaşdır",
  "NavigationControl.ResetBearing": "Şimala çevir",
  "AttributionControl.ToggleAttribution": "Atribusiyanı göstər",
  "AttributionControl.MapFeedback": "Xəritə haqqında rəy",
  "ScaleControl.Meters": "m",
  "ScaleControl.Kilometers": "km",
  "Map.Title": "Xəritə",
  "Marker.Title": "Seçilmiş nöqtə",
};

const LOCATE_ICON =
  '<svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/><circle cx="12" cy="12" r="8"/></svg>';

class LocateControl implements maplibregl.IControl {
  private el?: HTMLDivElement;
  constructor(private onClick: () => void) {}
  onAdd() {
    const el = document.createElement("div");
    el.className = "maplibregl-ctrl maplibregl-ctrl-group";
    const b = document.createElement("button");
    b.type = "button";
    b.className = "locate-btn";
    b.setAttribute("aria-label", "Mənim yerim");
    b.title = "Mənim yerim";
    b.dataset.testid = "locate";
    b.innerHTML = LOCATE_ICON;
    b.addEventListener("click", this.onClick);
    el.appendChild(b);
    this.el = el;
    return el;
  }
  onRemove() {
    this.el?.remove();
  }
}

function prefersReducedMotion(): boolean {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

function canHover(): boolean {
  return window.matchMedia("(hover: hover) and (pointer: fine)").matches;
}

const START: Pick<MapOptions, "center" | "zoom" | "bounds"> = HAS_SUMQAYIT ? { bounds: [49.58, 40.34, 50.0, 40.64] } : { center: [49.8671, 40.4093], zoom: 12 };
if (typeof window !== "undefined") maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
const EMPTY: HexFeatureCollection = { type: "FeatureCollection", features: [], count: 0 };

export interface MapMarker {
  id: string;
  label: string;
  point: LatLon;
  tone?: string;
}

export interface FlyTarget {
  point: LatLon;
  seq: number;
  bounds?: [number, number, number, number];
  leftOpen?: boolean;
}

const DIM_OPACITY = 0.07;
const HEX_LAYERS = ["hex-fill", "hex-hatch", "hex-outline", "hex-hover"] as const;

export interface Tint {
  key: LayerKey;
  values: LayerValues;
}

interface Props {
  theme: ResolvedTheme;
  basemap: Basemap;
  hexes: HexFeatureCollection | null;
  showHexes: boolean;
  selected: GeoJSON.Polygon | null;
  markers: MapMarker[];
  highlight: Set<number> | null;
  tint: Tint | null;
  flyTo: FlyTarget | null;
  onBoundsChange: (bbox: [number, number, number, number], zoom: number) => void;
  onMapClick: (p: LatLon) => void;
  onLocate: () => void;
  onUnsupported: () => void;
  locating: boolean;
}

function hatchImage(): { width: number; height: number; data: Uint8Array } {
  const size = 8;
  const data = new Uint8Array(size * size * 4);
  const rgb = parseHex(cssVar("--c-fg-muted"));
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const i = (y * size + x) * 4;
      const on = (x + y) % size === 0 || (x + y) % size === 1;
      data[i] = rgb[0];
      data[i + 1] = rgb[1];
      data[i + 2] = rgb[2];
      data[i + 3] = on ? 200 : 0;
    }
  }
  return { width: size, height: size, data };
}

const LOCAL_NAME = ["coalesce", ["get", "name:az"], ["get", "name"]] as unknown as maplibregl.ExpressionSpecification;

function tinted(tint: Tint, id: string): { color: string; layer: string } {
  const v = tint.values.get(id);
  if (v === undefined) return { color: scoreColor(null), layer: "data yoxdur" };
  const bin = layerBin(tint.key, v);
  return { color: bin.color, layer: bin.label };
}

function withColors(fc: HexFeatureCollection | null, highlight: Set<number> | null, tint: Tint | null): GeoJSON.FeatureCollection {
  const src = fc ?? EMPTY;
  return {
    type: "FeatureCollection",
    features: src.features.map((f) => ({
      ...f,
      properties: { ...f.properties, low: !tint && f.properties.reliability === "low", ...(tint ? tinted(tint, f.properties.h3_id) : { color: scoreColor(f.properties.final_score) }), dim: highlight !== null && !highlight.has(cellKey(f.properties.h3_id)) },
    })),
  };
}

function selectedData(g: GeoJSON.Polygon | null): GeoJSON.FeatureCollection {
  return { type: "FeatureCollection", features: g ? [{ type: "Feature", geometry: g, properties: {} }] : [] };
}

function styleUrl(theme: ResolvedTheme, base: Basemap): string {
  return base === "sat" ? MAP_STYLES.dark : MAP_STYLES[theme];
}

function installImagery(map: MLMap) {
  const layers = map.getStyle().layers ?? [];
  for (const l of layers) if (l.type !== "symbol") map.setLayoutProperty(l.id, "visibility", "none");
  map.addSource("esri-imagery", {
    type: "raster",
    tiles: [imageryTileUrl()],
    tileSize: 256,
    maxzoom: 19,
    attribution: ESRI_ATTRIBUTION,
  });
  map.addLayer({ id: "esri-imagery", type: "raster", source: "esri-imagery", paint: { "raster-fade-duration": 150 } }, layers[0]?.id);
}

function localizeLabels(map: MLMap) {
  for (const layer of map.getStyle().layers ?? []) {
    if (layer.type !== "symbol") continue;
    const tf = map.getLayoutProperty(layer.id, "text-field");
    if (tf === undefined || !JSON.stringify(tf).includes("name")) continue;
    map.setLayoutProperty(layer.id, "text-field", LOCAL_NAME);
  }
}

function liftLabels(map: MLMap, sat: boolean): string | undefined {
  const symbols = (map.getStyle().layers ?? []).filter((l) => l.type === "symbol");
  const color = cssVar(sat ? "--map-sat-label" : "--map-label");
  const halo = cssVar(sat ? "--map-sat-label-halo" : "--map-label-halo");
  for (const l of symbols) {
    map.moveLayer(l.id);
    if (map.getLayoutProperty(l.id, "text-field") === undefined || /shield/.test(l.id)) continue;
    map.setLayoutProperty(l.id, "text-transform", "none");
    map.setPaintProperty(l.id, "text-color", color);
    map.setPaintProperty(l.id, "text-halo-color", halo);
    map.setPaintProperty(l.id, "text-halo-width", 1.5);
    map.setPaintProperty(l.id, "text-halo-blur", 0);
  }
  return symbols[0]?.id;
}

function labelsOnTop(map: MLMap): boolean {
  const order = (map.getStyle().layers ?? []).map((l) => [l.id, l.type] as const);
  const lastHex = order.findLastIndex(([id]) => id.startsWith("hex-"));
  const firstLabel = order.findIndex(([, type]) => type === "symbol");
  return firstLabel > lastHex;
}

function installLayers(map: MLMap, hexes: HexFeatureCollection | null, selected: GeoJSON.Polygon | null, show: boolean, base: Basemap, highlight: Set<number> | null, tint: Tint | null) {
  const sat = base === "sat";
  localizeLabels(map);
  if (sat) installImagery(map);
  if (!map.hasImage("hatch")) map.addImage("hatch", hatchImage());
  map.addSource("hexes", { type: "geojson", data: withColors(hexes, highlight, tint), promoteId: "h3_id" });
  map.addSource("selected", { type: "geojson", data: selectedData(selected) });
  const before = liftLabels(map, sat);
  const fillOpacity = sat ? cssNumber("--map-sat-hex-opacity", 0.45) : cssNumber("--map-hex-opacity", 0.62);
  const lowOpacity = sat ? cssNumber("--map-sat-hex-low-opacity", 0.2) : cssNumber("--map-hex-low-opacity", 0.25);
  const hexLine = sat ? cssVar("--map-sat-hex-line") : cssVar("--c-hex-line");
  const selLine = sat ? cssVar("--map-sat-selected-line") : cssVar("--c-hex-line");
  const selHalo = sat ? cssVar("--map-sat-selected-halo") : cssVar("--c-hex-halo");
  map.addLayer(
    {
      id: "hex-fill",
      type: "fill",
      source: "hexes",
      paint: {
        "fill-color": ["get", "color"],
        "fill-opacity": [
          "interpolate",
          ["linear"],
          ["zoom"],
          13,
          ["case", ["get", "dim"], DIM_OPACITY, ["get", "low"], lowOpacity, fillOpacity],
          16,
          ["case", ["get", "dim"], DIM_OPACITY * 0.6, ["get", "low"], lowOpacity * 0.6, fillOpacity * 0.6],
        ],
      },
    },
    before,
  );
  map.addLayer(
    {
      id: "hex-hatch",
      type: "fill",
      source: "hexes",
      filter: ["all", ["get", "low"], ["!", ["get", "dim"]]],
      paint: { "fill-pattern": "hatch", "fill-opacity": cssNumber("--map-hatch-opacity", 0.55) },
    },
    before,
  );
  map.addLayer(
    {
      id: "hex-outline",
      type: "line",
      source: "hexes",
      minzoom: 12,
      paint: {
        "line-color": hexLine,
        "line-opacity": sat ? cssNumber("--map-sat-hex-outline-opacity", 0.35) : cssNumber("--map-hex-outline-opacity", 0.12),
        "line-width": sat ? ["interpolate", ["linear"], ["zoom"], 12, 0.15, 16, 0.5] : ["interpolate", ["linear"], ["zoom"], 12, 0.3, 13, 0.2, 16, 1],
      },
    },
    before,
  );
  map.addLayer(
    {
      id: "hex-hover",
      type: "line",
      source: "hexes",
      paint: {
        "line-color": hexLine,
        "line-width": sat ? 1.5 : 2,
        "line-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 0.9, 0],
      },
    },
    before,
  );
  for (const id of HEX_LAYERS) map.setLayoutProperty(id, "visibility", show ? "visible" : "none");
  map.addLayer(
    {
      id: "hex-selected-halo",
      type: "line",
      source: "selected",
      paint: { "line-color": selHalo, "line-width": sat ? 5 : 6, "line-opacity": sat ? 0.6 : 0.9 },
    },
    before,
  );
  map.addLayer(
    {
      id: "hex-selected",
      type: "line",
      source: "selected",
      paint: { "line-color": selLine, "line-width": sat ? 2.5 : 3 },
    },
    before,
  );
}

export default function MapView({ theme, basemap, hexes, showHexes, selected, markers, highlight, tint, flyTo, onBoundsChange, onMapClick, onLocate, onUnsupported, locating }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const readyRef = useRef(false);
  const markerObjs = useRef<Map<string, maplibregl.Marker>>(new Map());
  const cbRef = useRef({ onBoundsChange, onMapClick, onLocate, onUnsupported });
  const tipRef = useRef<HTMLDivElement>(null);
  const hexRef = useRef(hexes);
  const selRef = useRef(selected);
  const litRef = useRef(highlight);
  const tintRef = useRef(tint);
  const showRef = useRef(showHexes);
  const themeRef = useRef(theme);
  const baseRef = useRef(basemap);

  useEffect(() => {
    cbRef.current = { onBoundsChange, onMapClick, onLocate, onUnsupported };
  }, [onBoundsChange, onMapClick, onLocate, onUnsupported]);

  useEffect(() => {
    const b = containerRef.current?.querySelector<HTMLButtonElement>(".locate-btn");
    if (!b) return;
    b.setAttribute("aria-busy", String(locating));
    b.classList.toggle("is-busy", locating);
  }, [locating]);

  useEffect(() => {
    if (!containerRef.current) return;
    let map: MLMap;
    try {
      map = new maplibregl.Map({
        container: containerRef.current,
        style: styleUrl(themeRef.current, baseRef.current),
        ...START,
        ...(START.bounds && {
          fitBoundsOptions: {
            padding: window.matchMedia("(max-width: 767px)").matches ? { top: 270, bottom: 40, left: 16, right: 16 } : { top: 130, bottom: 50, left: 30, right: 30 },
          },
        }),
        minZoom: 9,
        maxZoom: 17,
        attributionControl: false,
        locale: MAP_LOCALE,
        fadeDuration: prefersReducedMotion() ? 0 : 150,
        pixelRatio: Math.min(window.devicePixelRatio || 1, 2),
        refreshExpiredTiles: false,
        maxTileCacheSize: 200,
      });
    } catch {
      cbRef.current.onUnsupported();
      return;
    }
    mapRef.current = map;
    map.addControl(
      new maplibregl.AttributionControl({
        compact: false,
        customAttribution: [OSM_ATTRIBUTION],
      }),
      "bottom-right",
    );
    map.addControl(new maplibregl.ScaleControl({ unit: "metric", maxWidth: 100 }), "bottom-right");
    map.addControl(new LocateControl(() => cbRef.current.onLocate()), "bottom-right");
    map.addControl(new maplibregl.NavigationControl({ showCompass: true, visualizePitch: true }), "bottom-right");

    const emitBounds = () => {
      const b = map.getBounds();
      cbRef.current.onBoundsChange([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()], map.getZoom());
    };

    map.on("style.load", () => {
      installLayers(map, hexRef.current, selRef.current, showRef.current, baseRef.current, litRef.current, tintRef.current);
      containerRef.current?.setAttribute("data-hex-visibility", String(map.getLayoutProperty("hex-fill", "visibility")));
      containerRef.current?.setAttribute("data-theme", themeRef.current);
      containerRef.current?.setAttribute("data-labels-on-top", labelsOnTop(map) ? "1" : "0");
      containerRef.current?.setAttribute("data-basemap", baseRef.current);
      containerRef.current?.setAttribute("data-hex-opacity", String(map.getLayer("hex-fill") ? cssNumber(baseRef.current === "sat" ? "--map-sat-hex-opacity" : "--map-hex-opacity", 0) : 0));
      if (!readyRef.current) {
        readyRef.current = true;
        emitBounds();
      }
    });

    const canvas = map.getCanvas();
    canvas.setAttribute("aria-label", "Xəritə. Ox düymələri ilə hərəkət edin, + və − ilə yaxınlaşdırın, Enter ilə mərkəzdəki nöqtənin balını açın.");
    canvas.setAttribute("role", "application");
    canvas.addEventListener("keydown", (e) => {
      if (e.key !== "Enter" && e.key !== " ") return;
      e.preventDefault();
      const c = map.getCenter();
      cbRef.current.onMapClick({ lat: c.lat, lon: c.lng });
    });

    map.on("moveend", emitBounds);
    map.on("movestart", () => containerRef.current?.setAttribute("data-idle", "0"));
    map.on("idle", () => containerRef.current?.setAttribute("data-idle", "1"));
    map.on("click", (e: MapMouseEvent) => cbRef.current.onMapClick({ lat: e.lngLat.lat, lon: e.lngLat.lng }));
    let hovered: string | number | undefined;
    const clearHover = () => {
      if (hovered !== undefined && map.getSource("hexes")) map.setFeatureState({ source: "hexes", id: hovered }, { hover: false });
      hovered = undefined;
      const tip = tipRef.current;
      if (tip) tip.hidden = true;
    };
    map.on("mousemove", "hex-fill", (e) => {
      map.getCanvas().style.cursor = "pointer";
      if (!canHover()) return;
      const f = e.features?.[0];
      if (!f) return;
      if (hovered !== f.id) {
        clearHover();
        hovered = f.id;
        if (hovered !== undefined) map.setFeatureState({ source: "hexes", id: hovered }, { hover: true });
      }
      const tip = tipRef.current;
      if (!tip) return;
      const p = f.properties as { final_score?: number; best?: string; worst?: string; reliability?: string; layer?: string };
      const score = typeof p.final_score === "number" ? Math.round(p.final_score) : null;
      const label = (k?: string) => (k && k in COMPONENT_LABELS ? COMPONENT_LABELS[k as keyof typeof COMPONENT_LABELS] : null);
      const best = label(p.best);
      const worst = label(p.worst);
      tip.querySelector("[data-tip=score]")!.textContent = score === null ? "—" : String(score);
      tip.querySelector("[data-tip=best]")!.textContent = best ?? "—";
      tip.querySelector("[data-tip=worst]")!.textContent = worst ?? "—";
      (tip.querySelector("[data-tip=est]") as HTMLElement).hidden = p.reliability !== "low";
      const row = tip.querySelector("[data-tip=layer-row]") as HTMLElement;
      row.hidden = !p.layer || !tintRef.current;
      if (p.layer && tintRef.current) {
        row.querySelector("[data-tip=layer-name]")!.textContent = LAYERS[tintRef.current.key].label;
        row.querySelector("[data-tip=layer]")!.textContent = p.layer;
      }
      tip.hidden = false;
      const w = tip.offsetWidth;
      const h = tip.offsetHeight;
      const cw = map.getContainer().clientWidth;
      const x = Math.min(e.point.x + 14, cw - w - 8);
      const y = e.point.y - h - 14 < 8 ? e.point.y + 18 : e.point.y - h - 14;
      tip.style.transform = `translate(${x}px, ${y}px)`;
    });
    map.on("mouseleave", "hex-fill", () => {
      map.getCanvas().style.cursor = "";
      clearHover();
    });
    map.on("movestart", clearHover);

    const markersMap = markerObjs.current;
    return () => {
      readyRef.current = false;
      markersMap.forEach((m) => m.remove());
      markersMap.clear();
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (themeRef.current === theme && baseRef.current === basemap) return;
    themeRef.current = theme;
    baseRef.current = basemap;
    const map = mapRef.current;
    if (!map) return;
    containerRef.current?.setAttribute("data-theme-loading", "1");
    map.setStyle(styleUrl(theme, basemap), { diff: false });
    map.once("style.load", () => containerRef.current?.removeAttribute("data-theme-loading"));
  }, [theme, basemap]);

  useEffect(() => {
    hexRef.current = hexes;
    litRef.current = highlight;
    tintRef.current = tint;
    containerRef.current?.setAttribute("data-tint", tint?.key ?? "");
    containerRef.current?.setAttribute("data-dimmed", String(highlight ? (hexes?.features ?? []).filter((f) => !highlight.has(cellKey(f.properties.h3_id))).length : 0));
    const map = mapRef.current;
    if (!map || !readyRef.current) return;
    (map.getSource("hexes") as GeoJSONSource | undefined)?.setData(withColors(hexes, highlight, tint));
    if (hexes?.resolution) containerRef.current?.setAttribute("data-hex-res", String(hexes.resolution));
    containerRef.current?.setAttribute("data-hex-count", String(hexes?.count ?? 0));
  }, [hexes, highlight, tint]);

  useEffect(() => {
    selRef.current = selected;
    containerRef.current?.setAttribute("data-selected", selected ? "1" : "0");
    const map = mapRef.current;
    if (!map || !readyRef.current) return;
    (map.getSource("selected") as GeoJSONSource | undefined)?.setData(selectedData(selected));
  }, [selected]);

  useEffect(() => {
    showRef.current = showHexes;
    containerRef.current?.setAttribute("data-hexes", showHexes ? "1" : "0");
    const map = mapRef.current;
    if (!map || !readyRef.current) return;
    for (const id of HEX_LAYERS) {
      if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", showHexes ? "visible" : "none");
    }
    containerRef.current?.setAttribute("data-hex-visibility", String(map.getLayoutProperty("hex-fill", "visibility")));
  }, [showHexes]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const existing = markerObjs.current;
    const wanted = new Set(markers.map((m) => m.id));
    for (const [id, m] of existing) {
      if (!wanted.has(id)) {
        m.remove();
        existing.delete(id);
      }
    }
    for (const mk of markers) {
      const lngLat: [number, number] = [mk.point.lon, mk.point.lat];
      const cur = existing.get(mk.id);
      if (cur) {
        cur.setLngLat(lngLat);
        const el = cur.getElement().firstElementChild as HTMLElement | null;
        if (el) {
          el.textContent = mk.label;
          el.style.background = mk.tone ? `var(--c-${mk.tone})` : "";
        }
        continue;
      }
      const wrap = document.createElement("div");
      wrap.style.pointerEvents = "none";
      const el = document.createElement("div");
      el.className =
        "flex h-8 w-8 items-center justify-center rounded-full border-2 border-surface bg-fg text-sm font-bold text-bg shadow-lg";
      el.textContent = mk.label;
      if (mk.tone) el.style.background = `var(--c-${mk.tone})`;
      wrap.appendChild(el);
      existing.set(mk.id, new maplibregl.Marker({ element: wrap }).setLngLat(lngLat).addTo(map));
    }
  }, [markers]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !flyTo) return;
    const mobile = window.matchMedia("(max-width: 767px)").matches;
    const h = map.getContainer().clientHeight;
    const { bounds } = flyTo;
    if (bounds) {
      const padding = mobile
        ? { top: 130, bottom: Math.round(h * 0.55) + 20, left: 24, right: 24 }
        : { top: 90, bottom: 60, left: flyTo.leftOpen ? 370 : 60, right: 60 };
      const cam = map.cameraForBounds(bounds, { padding, maxZoom: 15 });
      if (cam) {
        const to = { center: cam.center, zoom: Math.max(cam.zoom ?? FINE_ZOOM, FINE_ZOOM), bearing: 0 };
        if (prefersReducedMotion()) map.jumpTo(to);
        else map.flyTo({ ...to, speed: 1.4, curve: 1.42, essential: false });
        return;
      }
    }
    const opts = {
      center: [flyTo.point.lon, flyTo.point.lat] as [number, number],
      zoom: Math.max(map.getZoom(), mobile ? 14 : 15),
      padding: mobile ? { top: 110, bottom: Math.round(h * 0.55), left: 0, right: 0 } : { top: 0, bottom: 0, left: 0, right: 420 },
    };
    if (prefersReducedMotion()) map.jumpTo(opts);
    else map.flyTo({ ...opts, speed: 1.4, curve: 1.42, essential: false });
  }, [flyTo]);

  return (
    <div className="absolute inset-0">
      <div
        ref={containerRef}
        className="h-full w-full"
        data-testid="map"
        data-hexes={showHexes ? "1" : "0"}
        role="region"
        aria-label={`${HAS_SUMQAYIT ? AREAS : "Bakı"} xəritəsi: balı görmək üçün klikləyin. Seçilmiş yerin məlumatı bal kartında oxunur.`}
      />
      <div className="map-crosshair pointer-events-none absolute top-1/2 left-1/2 h-8 w-8 -translate-x-1/2 -translate-y-1/2" aria-hidden="true">
        <svg viewBox="0 0 24 24" className="h-8 w-8 text-fg">
          <path d="M12 2v7M12 15v7M2 12h7M15 12h7" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        </svg>
      </div>
      <div
        ref={tipRef}
        hidden
        className="pointer-events-none absolute top-0 left-0 z-(--z-popover) min-w-44 rounded-lg border border-border bg-surface px-3 py-2 text-xs text-fg shadow-lg"
        data-testid="hex-tooltip"
        aria-hidden="true"
      >
        <div className="flex items-baseline justify-between gap-3">
          <span className="text-fg-muted">Bal</span>
          <span className="tnum text-base font-bold" data-tip="score" />
        </div>
        <div data-tip="layer-row" hidden>
          <span className="text-fg-muted" data-tip="layer-name" />: <span className="tnum font-medium" data-tip="layer" />
        </div>
        <div className="mt-1 flex justify-between gap-3">
          <span className="text-fg-muted">Ən güclü</span>
          <span className="font-medium" data-tip="best" />
        </div>
        <div className="flex justify-between gap-3">
          <span className="text-fg-muted">Ən zəif</span>
          <span className="font-medium" data-tip="worst" />
        </div>
        <div className="mt-1 text-fg-subtle" data-tip="est">
          təxmini (az data)
        </div>
      </div>
    </div>
  );
}
