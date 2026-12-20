"use client";

import { useEffect, useRef } from "react";
import * as maplibregl from "maplibre-gl";
import type { GeoJSONSource, Map as MLMap, MapMouseEvent } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import type { HexFeatureCollection, LatLon } from "@/lib/api";
import { scoreColor } from "@/lib/colors";
import { cssNumber, cssVar, MAP_STYLES, parseHex } from "@/styles/tokens";
import type { ResolvedTheme } from "@/lib/theme";

export const BAKU_CENTER: [number, number] = [49.8671, 40.4093];
if (typeof window !== "undefined") maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
const EMPTY: HexFeatureCollection = { type: "FeatureCollection", features: [], count: 0 };

export interface MapMarker {
  id: string;
  label: string;
  point: LatLon;
}

const HEX_LAYERS = ["hex-fill", "hex-hatch", "hex-outline"] as const;

interface Props {
  theme: ResolvedTheme;
  hexes: HexFeatureCollection | null;
  showHexes: boolean;
  selected: GeoJSON.Polygon | null;
  markers: MapMarker[];
  flyTo: { point: LatLon; seq: number } | null;
  onBoundsChange: (bbox: [number, number, number, number]) => void;
  onMapClick: (p: LatLon) => void;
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

function withColors(fc: HexFeatureCollection | null): GeoJSON.FeatureCollection {
  const src = fc ?? EMPTY;
  return {
    type: "FeatureCollection",
    features: src.features.map((f) => ({
      ...f,
      properties: { ...f.properties, color: scoreColor(f.properties.final_score) },
    })),
  };
}

function selectedData(g: GeoJSON.Polygon | null): GeoJSON.FeatureCollection {
  return { type: "FeatureCollection", features: g ? [{ type: "Feature", geometry: g, properties: {} }] : [] };
}

function localizeLabels(map: MLMap) {
  for (const layer of map.getStyle().layers ?? []) {
    if (layer.type !== "symbol") continue;
    const tf = map.getLayoutProperty(layer.id, "text-field");
    if (tf === undefined || !JSON.stringify(tf).includes("name")) continue;
    map.setLayoutProperty(layer.id, "text-field", LOCAL_NAME);
  }
}

function installLayers(map: MLMap, hexes: HexFeatureCollection | null, selected: GeoJSON.Polygon | null, show: boolean) {
  localizeLabels(map);
  if (!map.hasImage("hatch")) map.addImage("hatch", hatchImage());
  map.addSource("hexes", { type: "geojson", data: withColors(hexes) });
  map.addSource("selected", { type: "geojson", data: selectedData(selected) });
  const before = (map.getStyle().layers ?? []).find((l) => l.type === "symbol")?.id;
  const fillOpacity = cssNumber("--map-hex-opacity", 0.62);
  const lowOpacity = cssNumber("--map-hex-low-opacity", 0.25);
  map.addLayer(
    {
      id: "hex-fill",
      type: "fill",
      source: "hexes",
      paint: {
        "fill-color": ["get", "color"],
        "fill-opacity": ["case", ["==", ["get", "reliability"], "low"], lowOpacity, fillOpacity],
      },
    },
    before,
  );
  map.addLayer(
    {
      id: "hex-hatch",
      type: "fill",
      source: "hexes",
      filter: ["==", ["get", "reliability"], "low"],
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
        "line-color": cssVar("--c-hex-line"),
        "line-opacity": cssNumber("--map-hex-outline-opacity", 0.12),
        "line-width": ["interpolate", ["linear"], ["zoom"], 12, 0.3, 16, 1],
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
      paint: { "line-color": cssVar("--c-hex-halo"), "line-width": 6, "line-opacity": 0.9 },
    },
    before,
  );
  map.addLayer(
    {
      id: "hex-selected",
      type: "line",
      source: "selected",
      paint: { "line-color": cssVar("--c-hex-line"), "line-width": 3 },
    },
    before,
  );
}

export default function MapView({ theme, hexes, showHexes, selected, markers, flyTo, onBoundsChange, onMapClick }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MLMap | null>(null);
  const readyRef = useRef(false);
  const markerObjs = useRef<Map<string, maplibregl.Marker>>(new Map());
  const cbRef = useRef({ onBoundsChange, onMapClick });
  const hexRef = useRef(hexes);
  const selRef = useRef(selected);
  const showRef = useRef(showHexes);
  const themeRef = useRef(theme);

  useEffect(() => {
    cbRef.current = { onBoundsChange, onMapClick };
  }, [onBoundsChange, onMapClick]);

  useEffect(() => {
    if (!containerRef.current) return;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: MAP_STYLES[themeRef.current],
      center: BAKU_CENTER,
      zoom: 12,
      minZoom: 9,
      maxZoom: 17,
      attributionControl: false,
    });
    mapRef.current = map;
    map.addControl(
      new maplibregl.AttributionControl({
        compact: false,
        customAttribution: [
          '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>',
          '<a href="https://openfreemap.org" target="_blank" rel="noopener">© OpenFreeMap</a>',
        ],
      }),
      "bottom-right",
    );
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");

    const emitBounds = () => {
      const b = map.getBounds();
      cbRef.current.onBoundsChange([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]);
    };

    map.on("style.load", () => {
      installLayers(map, hexRef.current, selRef.current, showRef.current);
      containerRef.current?.setAttribute("data-hex-visibility", String(map.getLayoutProperty("hex-fill", "visibility")));
      containerRef.current?.setAttribute("data-theme", themeRef.current);
      if (!readyRef.current) {
        readyRef.current = true;
        emitBounds();
      }
    });

    map.on("moveend", emitBounds);
    map.on("movestart", () => containerRef.current?.setAttribute("data-idle", "0"));
    map.on("idle", () => containerRef.current?.setAttribute("data-idle", "1"));
    map.on("click", (e: MapMouseEvent) => cbRef.current.onMapClick({ lat: e.lngLat.lat, lon: e.lngLat.lng }));
    map.on("mouseenter", "hex-fill", () => (map.getCanvas().style.cursor = "pointer"));
    map.on("mouseleave", "hex-fill", () => (map.getCanvas().style.cursor = ""));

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
    if (themeRef.current === theme) return;
    themeRef.current = theme;
    const map = mapRef.current;
    if (!map) return;
    containerRef.current?.setAttribute("data-theme-loading", "1");
    map.setStyle(MAP_STYLES[theme], { diff: false });
    map.once("style.load", () => containerRef.current?.removeAttribute("data-theme-loading"));
  }, [theme]);

  useEffect(() => {
    hexRef.current = hexes;
    const map = mapRef.current;
    if (!map || !readyRef.current) return;
    (map.getSource("hexes") as GeoJSONSource | undefined)?.setData(withColors(hexes));
  }, [hexes]);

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
        const el = cur.getElement().firstElementChild;
        if (el) el.textContent = mk.label;
        continue;
      }
      const wrap = document.createElement("div");
      wrap.style.pointerEvents = "none";
      const el = document.createElement("div");
      el.className =
        "flex h-8 w-8 items-center justify-center rounded-full border-2 border-surface bg-fg text-sm font-bold text-bg shadow-lg";
      el.textContent = mk.label;
      wrap.appendChild(el);
      existing.set(mk.id, new maplibregl.Marker({ element: wrap }).setLngLat(lngLat).addTo(map));
    }
  }, [markers]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !flyTo) return;
    const mobile = window.matchMedia("(max-width: 767px)").matches;
    const h = map.getContainer().clientHeight;
    map.flyTo({
      center: [flyTo.point.lon, flyTo.point.lat],
      zoom: Math.max(map.getZoom(), mobile ? 14 : 15),
      speed: 1.4,
      padding: mobile ? { top: 110, bottom: Math.round(h * 0.55), left: 0, right: 0 } : { top: 0, bottom: 0, left: 0, right: 0 },
    });
  }, [flyTo]);

  return (
    <div className="absolute inset-0">
      <div ref={containerRef} className="h-full w-full" data-testid="map" data-hexes={showHexes ? "1" : "0"} />
    </div>
  );
}
