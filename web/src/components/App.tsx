"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import Footer from "./Footer";
import BasemapSwitch from "./BasemapSwitch";
import { initialBasemap, satelliteAvailable, storeBasemap, type Basemap } from "@/lib/basemap";
import {
  fetchHealth,
  isAbort,
  fetchInfo,
  fetchPlace,
  fetchScore,
  fetchSearch,
  type Info,
  type HexFeatureCollection,
  type LatLon,
  type ScoreResponse,
  type SearchResult,
  warmUp,
} from "@/lib/api";
import { DATA_MODE } from "@/lib/dataMode";
import { ConfigContext } from "@/lib/config";
import {
  weightsFromParams,
  weightsSum,
  weightsToParams,
  COMPONENT_LABELS,
  type ComponentKey,
  type Weights,
} from "@/lib/weights";
import dynamic from "next/dynamic";
import type { FlyTarget, MapMarker, Tint } from "./MapView";
import { FINDER, findPlaces } from "@/lib/finder/client";
import type { Area } from "@/lib/finder/engine";
import type { FinderReply } from "@/lib/finder/host";
import { hasRules, NO_RULES, rulesFromParams, rulesToParams, type Rules } from "@/lib/finder/rules";
import { getHexes } from "@/lib/hexCache";
import { layerFromParams, LAYERS, type LayerKey } from "@/lib/layers";
import { staticLayer } from "@/lib/static/client";
import SearchBox, { type SearchBoxHandle } from "./SearchBox";
import ScoreCard from "./ScoreCard";

import WeightPanel from "./WeightPanel";
import Legend from "./Legend";
import ThemeSwitcher from "./ThemeSwitcher";

import Panel from "./Panel";
import { MOBILE_QUERY, useMedia } from "@/lib/useMedia";
import { fmtCoord, formatCompare, parseCompare, parsePoint, shareOrCopy, shareUrl } from "@/lib/share";
import { CMP_TAGS, CMP_TONES, MAX_COMPARE } from "@/lib/compare";

const MapView = dynamic(() => import("./MapView"), { ssr: false, loading: () => <MapSkeleton /> });
const CompareCard = dynamic(() => import("./CompareCard"), { ssr: false, loading: () => <ScoreCardSkeleton /> });
const ShortcutsDialog = dynamic(() => import("./ShortcutsDialog"), { ssr: false });
const Onboarding = dynamic(() => import("./Onboarding"), { ssr: false });
const FinderPanel = dynamic(() => import("./FinderPanel"), { ssr: false });
const SavedPanel = dynamic(() => import("./SavedPanel"), { ssr: false });
import { locationTitle, num, placeKey, round } from "@/lib/format";
import { summarize } from "@/lib/summary";
import { startMapAfterDialog } from "@/lib/mapWarmup";
import { useTheme } from "@/lib/theme";
import { useToast } from "@/lib/toast";
import WakeScreen from "./WakeScreen";
import AppShell from "./AppShell";

import SampleSearches from "./SampleSearches";
import { readFlag, STORAGE, writeFlag } from "@/lib/storage";
import StateMessage, { networkMessage } from "./StateMessage";
import MapBoundary from "./MapBoundary";
import MapFallback, { type MapFailure } from "./MapFallback";
import { MapLayerSkeleton, MapSkeleton, ScoreCardSkeleton } from "./Skeleton";

const HEX_STORAGE_KEY = "mehelle-bali:hexes";

function initialHexVisible(params: URLSearchParams): boolean {
  const q = params.get("hex");
  if (q === "0") return false;
  if (q === "1") return true;
  try {
    return window.localStorage.getItem(HEX_STORAGE_KEY) !== "0";
  } catch {
    return true;
  }
}

function isTypingTarget(t: EventTarget | null): boolean {
  if (!(t instanceof HTMLElement)) return false;
  return t.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName);
}

function useDebounced<T>(value: T, ms: number): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setV(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return v;
}

function onboardingOpenInitial(): boolean {
  return readFlag(STORAGE.onboarded) !== "1";
}

function samePoint(a?: LatLon | null, b?: LatLon | null): boolean {
  return !!a && !!b && Math.abs(a.lat - b.lat) < 1e-6 && Math.abs(a.lon - b.lon) < 1e-6;
}

function slugify(s: string): string {
  return (
    s
      .toLocaleLowerCase("az")
      .replace(/[əä]/g, "e")
      .replace(/ı/g, "i")
      .replace(/ş/g, "s")
      .replace(/ç/g, "c")
      .replace(/ö/g, "o")
      .replace(/ü/g, "u")
      .replace(/ğ/g, "g")
      .normalize("NFKD")
      .replace(/[^a-z0-9]+/g, "-")
      .replace(/^-|-$/g, "") || "yer"
  );
}

type LeftPanel = "weights" | "saved" | "finder";

const WAKE_AFTER_MS = 2500;
const WAKE_GIVE_UP_MS = 150000;

function sleep(ms: number, signal: AbortSignal) {
  return new Promise<void>((resolve) => {
    const t = setTimeout(resolve, ms);
    signal.addEventListener("abort", () => {
      clearTimeout(t);
      resolve();
    });
  });
}

export default function App() {
  const [info, setInfo] = useState<Info | null>(null);
  const [failed, setFailed] = useState<unknown>(null);
  const [attempt, setAttempt] = useState(0);
  const [waking, setWaking] = useState(false);
  const toast = useToast();

  useEffect(() => {
    const ctrl = new AbortController();
    if (DATA_MODE === "static") {
      const q = new URLSearchParams(window.location.search);
      const p = parsePoint(q.get("lat"), q.get("lon"));
      warmUp([...parseCompare(q.get("cmp")), ...(p ? [p] : [])], !onboardingOpenInitial());
      fetchInfo(ctrl.signal)
        .then(setInfo)
        .catch((e) => {
          if (!ctrl.signal.aborted) setFailed(e);
        });
      return () => ctrl.abort();
    }
    const start = Date.now();
    const slow = setTimeout(() => setWaking(true), WAKE_AFTER_MS);
    (async () => {
      let wasSlow = false;
      for (;;) {
        try {
          await fetchHealth(ctrl.signal);
          break;
        } catch (e) {
          if (ctrl.signal.aborted) return;
          if (Date.now() - start > WAKE_GIVE_UP_MS) {
            setFailed(e);
            return;
          }
          setWaking(true);
          wasSlow = true;
          await sleep(3000, ctrl.signal);
          if (ctrl.signal.aborted) return;
        }
      }
      wasSlow = wasSlow || Date.now() - start > WAKE_AFTER_MS;
      try {
        const r = await fetchInfo(ctrl.signal);
        setInfo(r);
        if (wasSlow) toast({ text: "Server hazırdır", kind: "success" });
      } catch (e) {
        if (!ctrl.signal.aborted) setFailed(e);
      }
    })().finally(() => clearTimeout(slow));
    return () => {
      clearTimeout(slow);
      ctrl.abort();
    };
  }, [attempt, toast]);

  if (!info) {
    if (failed) {
      const m = networkMessage(failed);
      return (
        <div className="flex h-dvh w-full items-center justify-center bg-bg p-6" data-testid="config-loading">
          <div className="w-full max-w-sm">
            <StateMessage
              kind={m.kind}
              title={m.title}
              body={m.body}
              onRetry={() => {
                setFailed(null);
                setWaking(false);
                setAttempt((a) => a + 1);
              }}
            />
          </div>
        </div>
      );
    }
    return waking ? <WakeScreen key={attempt} waking /> : <AppShell />;
  }
  return (
    <ConfigContext.Provider value={info.config}>
      <MapApp info={info} />
    </ConfigContext.Provider>
  );
}

function MapApp({ info }: { info: Info }) {
  const defaults = info.config.weights.default;
  const { resolved: theme } = useTheme();
  const mobile = useMedia(MOBILE_QUERY);
  const searchParams = useSearchParams();
  const [weights, setWeights] = useState<Weights>(() =>
    weightsFromParams(new URLSearchParams(searchParams.toString()), info.config.weights),
  );
  const [hexVisible, setHexVisible] = useState<boolean>(() => initialHexVisible(new URLSearchParams(searchParams.toString())));
  const [basemap, setBasemapState] = useState<Basemap>(() => initialBasemap(new URLSearchParams(searchParams.toString())));
  const [layer, setLayer] = useState<LayerKey | null>(() => layerFromParams(new URLSearchParams(searchParams.toString())));
  const [tint, setTint] = useState<Tint | null>(null);
  const setBasemap = useCallback((b: Basemap) => {
    setBasemapState(b);
    storeBasemap(b);
  }, []);
  const effWeights = useDebounced(weights, 200);
  const validWeights = weightsSum(effWeights) > 0;

  const [view, setView] = useState<{ bbox: [number, number, number, number]; zoom: number } | null>(null);
  const debView = useDebounced(view, 300);
  const onBoundsChange = useCallback((bbox: [number, number, number, number], zoom: number) => setView({ bbox, zoom }), []);
  const [hexes, setHexes] = useState<HexFeatureCollection | null>(null);
  const [hexLoadedKey, setHexLoadedKey] = useState<string | null>(null);
  const [hexRetry, setHexRetry] = useState(0);
  const toast = useToast();

  const [scoreError, setScoreError] = useState<unknown>(null);
  const [retry, setRetry] = useState(0);
  const [initialCmp] = useState(() => parseCompare(searchParams.get("cmp")));
  const [compareMode, setCompareMode] = useState(initialCmp.length > 0);
  const [cmpPoints, setCmpPoints] = useState<LatLon[]>(initialCmp);
  const [cmpData, setCmpData] = useState<(ScoreResponse | null)[]>([]);
  const [initialPoint] = useState(() => parsePoint(searchParams.get("lat"), searchParams.get("lon")));
  const [point, setPoint] = useState<LatLon | null>(initialPoint);
  const [names, setNames] = useState<Record<string, string>>(() => {
    const ad = searchParams.get("ad")?.trim();
    return initialPoint && ad ? { [placeKey(initialPoint)]: ad.slice(0, 120) } : {};
  });
  const pointName = point ? (names[placeKey(point)] ?? null) : null;
  const cmpNames = useMemo(() => cmpPoints.map((p) => names[placeKey(p)] ?? null), [cmpPoints, names]);
  const [score, setScore] = useState<ScoreResponse | null>(null);
  const [loadedKey, setLoadedKey] = useState<string | null>(null);
  const [panelOpen, setPanelOpen] = useState(initialPoint !== null || initialCmp.length > 0);
  const [rules, setRules] = useState<Rules>(() => rulesFromParams(new URLSearchParams(searchParams.toString()), FINDER));
  const [left, setLeft] = useState<LeftPanel | null>(() =>
    hasRules(rules) && !((initialPoint || initialCmp.length) && window.matchMedia(MOBILE_QUERY).matches) ? "finder" : null,
  );
  const toggleLeft = useCallback((p: LeftPanel) => setLeft((o) => (o === p ? null : p)), []);
  const closeLeft = useCallback(() => setLeft(null), []);
  const finderOpen = left === "finder";
  const filtering = hasRules(rules);
  const [finder, setFinder] = useState<{ key: string; reply: FinderReply } | null>(null);
  const [finderFailed, setFinderFailed] = useState<string | null>(null);
  const [finderRetry, setFinderRetry] = useState(0);
  const [halfSeq, setHalfSeq] = useState(0);
  const [flyTo, setFlyTo] = useState<FlyTarget | null>(() => {
    const p = initialCmp[0] ?? initialPoint;
    return p ? { point: p, seq: 1 } : null;
  });
  const flySeq = useRef(1);
  const [downloading, setDownloading] = useState(false);
  const searchRef = useRef<SearchBoxHandle>(null);
  const [locating, setLocating] = useState(false);
  const [onboardingOpen, setOnboardingOpen] = useState(() => readFlag(STORAGE.onboarded) !== "1");
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const [mapEnabled, setMapEnabled] = useState(() => !onboardingOpenInitial());
  const [mapFailure, setMapFailure] = useState<MapFailure | null>(() => ("WebGL2RenderingContext" in window ? null : "webgl"));
  const onOnboardingShown = useCallback(() => startMapAfterDialog(theme, () => setMapEnabled(true)), [theme]);
  const onMapUnsupported = useCallback(() => setMapFailure("webgl"), []);
  const onMapCrash = useCallback(() => setMapFailure("load"), []);
  const [sampleBusy, setSampleBusy] = useState<string | null>(null);

  const requestKey = useMemo(() => {
    if (!validWeights) return null;
    if (compareMode) return cmpPoints.length ? JSON.stringify(["c", cmpPoints, effWeights, retry]) : null;
    return point ? JSON.stringify(["s", point, effWeights, retry]) : null;
  }, [compareMode, point, cmpPoints, effWeights, validWeights, retry]);
  const loading = requestKey !== null && requestKey !== loadedKey;
  const hexKey = JSON.stringify([debView, effWeights, hexRetry]);
  const hexLoading = hexVisible && validWeights && debView !== null && hexKey !== hexLoadedKey;

  useEffect(() => {
    if (!layer) return;
    let live = true;
    staticLayer(layer)
      .then((values) => {
        if (live) setTint({ key: layer, values });
      })
      .catch((e) => {
        if (!live) return;
        setLayer(null);
        toast({ kind: "error", text: `${networkMessage(e).title}: «${LAYERS[layer].label}» qatı yüklənmədi`, action: { label: "Yenidən cəhd et", onClick: () => setLayer(layer) } });
      });
    return () => {
      live = false;
    };
  }, [layer, toast]);
  const activeTint = layer && tint?.key === layer ? tint : null;

  const effRules = useDebounced(rules, 60);
  const finderKey = validWeights && (finderOpen || filtering) ? JSON.stringify([effRules, effWeights, finderRetry]) : null;
  useEffect(() => {
    if (finderKey === null) return;
    let live = true;
    findPlaces(effRules, effWeights)
      .then((reply) => {
        if (!live) return;
        setFinder({ key: finderKey, reply });
        setFinderFailed(null);
      })
      .catch(() => {
        if (live) setFinderFailed(finderKey);
      });
    return () => {
      live = false;
    };
  }, [finderKey, effRules, effWeights]);
  const highlight = useMemo(() => (filtering && finder ? new Set(finder.reply.keys) : null), [filtering, finder]);

  useEffect(() => {
    const p = weightsToParams(effWeights, defaults, new URLSearchParams(window.location.search));
    rulesToParams(rules, p);
    if (hexVisible) p.delete("hex");
    else p.set("hex", "0");
    if (basemap === "sat") p.set("base", "sat");
    else p.delete("base");
    if (layer) p.set("qat", layer);
    else p.delete("qat");
    p.delete("lat");
    p.delete("lon");
    p.delete("cmp");
    if (compareMode && cmpPoints.length) p.set("cmp", formatCompare(cmpPoints));
    else if (!compareMode && point) {
      p.set("lat", fmtCoord(point.lat));
      p.set("lon", fmtCoord(point.lon));
    }
    if (!compareMode && point && pointName) p.set("ad", pointName);
    else p.delete("ad");
    const qs = p.toString();
    const url = `${window.location.pathname}${qs ? `?${qs}` : ""}${window.location.hash}`;
    if (url !== `${window.location.pathname}${window.location.search}${window.location.hash}`) {
      window.history.replaceState(null, "", url);
    }
  }, [effWeights, defaults, rules, hexVisible, basemap, layer, point, pointName, compareMode, cmpPoints]);

  useEffect(() => {
    try {
      window.localStorage.setItem(HEX_STORAGE_KEY, hexVisible ? "1" : "0");
    } catch {}
  }, [hexVisible]);

  const toggleHexes = useCallback(() => {
    if (hexVisible) setHexes(null);
    setHexVisible(!hexVisible);
  }, [hexVisible]);

  const keyActions = useRef<Record<string, () => void>>({});
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey || isTypingTarget(e.target)) return;
      if (document.querySelector("dialog[open]")) return;
      if (e.key === "?") {
        e.preventDefault();
        setShortcutsOpen(true);
        return;
      }
      const map: Record<string, string> = { KeyH: "hex", KeyW: "weights", KeyF: "finder", KeyC: "compare", KeyL: "locate", KeyS: "saved", KeyB: "basemap" };
      const action = keyActions.current[map[e.code] ?? ""];
      if (action) {
        e.preventDefault();
        action();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  useEffect(() => {
    if (!hexVisible || !debView || !validWeights) return;
    const ctrl = new AbortController();
    const key = hexKey;
    getHexes(debView.bbox, debView.zoom, effWeights, ctrl.signal)
      .then(({ data }) => {
        setHexes(data);
        setHexLoadedKey(key);
      })
      .catch((e) => {
        if (isAbort(e)) return;
        setHexLoadedKey(key);
        toast({
          kind: "error",
          text: networkMessage(e).title + ": hexagon qatı yüklənmədi",
          action: { label: "Yenidən cəhd et", onClick: () => setHexRetry((n) => n + 1) },
        });
      });
    return () => ctrl.abort();
  }, [debView, effWeights, validWeights, hexVisible, hexRetry, hexKey, toast]);

  useEffect(() => {
    if (compareMode || !point || !validWeights) return;
    const ctrl = new AbortController();
    const key = requestKey;
    fetchScore(point, effWeights, ctrl.signal)
      .then((r) => {
        setScore(r);
        setScoreError(null);
        setLoadedKey(key);
        return r.place_pending ? fetchPlace(r, ctrl.signal, pointName).then(setScore) : undefined;
      })
      .catch((e) => {
        if (isAbort(e)) return;
        setScoreError(e);
        setLoadedKey(key);
      });
    return () => ctrl.abort();
  }, [point, pointName, effWeights, compareMode, validWeights, requestKey, retry]);

  useEffect(() => {
    if (!compareMode || !cmpPoints.length || !validWeights) return;
    const ctrl = new AbortController();
    const key = requestKey;
    Promise.all(cmpPoints.map((p) => fetchScore(p, effWeights, ctrl.signal)))
      .then((r) => {
        setCmpData(r);
        setScoreError(null);
        setLoadedKey(key);
        return Promise.all(
          r.map((x, i) => (x.place_pending ? fetchPlace(x, ctrl.signal, cmpNames[i]).then((named) => setCmpData((ds) => ds.map((d, j) => (j === i && d === x ? named : d)))) : undefined)),
        );
      })
      .catch((e) => {
        if (isAbort(e)) return;
        setScoreError(e);
        setLoadedKey(key);
      });
    return () => ctrl.abort();
  }, [cmpPoints, cmpNames, effWeights, compareMode, validWeights, requestKey, retry]);

  const pick = useCallback(
    (p: LatLon) => {
      setPanelOpen(true);
      if (window.matchMedia("(max-width: 767px)").matches) {
        closeLeft();
      }
      if (!compareMode) {
        setPoint(p);
        return;
      }
      if (cmpPoints.length >= MAX_COMPARE) {
        toast({ kind: "info", text: `Ən çox ${MAX_COMPARE} yer müqayisə olunur. Yeni yer üçün birini silin.` });
        return;
      }
      setCmpPoints([...cmpPoints, p]);
    },
    [compareMode, cmpPoints, closeLeft, toast],
  );

  const onSearchSelect = useCallback(
    (r: SearchResult) => {
      const p = { lat: r.lat, lon: r.lon };
      setNames((n) => ({ ...n, [placeKey(p)]: r.label }));
      flySeq.current += 1;
      setFlyTo({ point: p, seq: flySeq.current });
      pick(p);
    },
    [pick],
  );

  const locate = useCallback(() => {
    if (!("geolocation" in navigator)) {
      toast({ kind: "error", text: "Brauzeriniz məkanı təyin etməyi dəstəkləmir. Ünvanı axtarışla tapın." });
      return;
    }
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        const p = { lat: pos.coords.latitude, lon: pos.coords.longitude };
        flySeq.current += 1;
        setFlyTo({ point: p, seq: flySeq.current });
        pick(p);
      },
      (err) => {
        setLocating(false);
        const text =
          err.code === err.PERMISSION_DENIED
            ? "Məkan icazəsi verilmədi. Ünvan sətrindəki kilid ikonundan bu sayt üçün «Məkan» icazəsini açın və ya ünvanı axtarın."
            : err.code === err.TIMEOUT
              ? "Məkanı təyin etmək çox çəkdi. Yenidən cəhd edin və ya ünvanı axtarın."
              : "Məkanı təyin etmək alınmadı. GPS və ya Wi-Fi-ı yoxlayın, ya da ünvanı axtarın.";
        toast({ kind: "error", text, duration: 10000 });
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
    );
  }, [pick, toast]);

  const flyAndPick = useCallback(
    (p: LatLon) => {
      flySeq.current += 1;
      setFlyTo({ point: p, seq: flySeq.current });
      pick(p);
    },
    [pick],
  );

  const onShare = useCallback(async () => {
    if (!point) return;
    const url = shareUrl({ point, name: pointName, weights: effWeights, defaults });
    const title = score ? `${locationTitle(score, pointName)}: Məhəllə Balı ${round(score.final_score)}` : "Məhəllə Balı";
    const r = await shareOrCopy(url, title, `${title}. Nəqliyyat, təhsil, yaşıllıq və s. üzrə şəffaf bal.`).catch(() => null);
    if (r === "copied") toast({ kind: "success", text: "Link kopyalandı" });
    else if (r === null) toast({ kind: "error", text: "Linki kopyalamaq alınmadı" });
  }, [point, pointName, effWeights, defaults, score, toast]);

  const onDownload = useCallback(async () => {
    if (!point) return;
    setDownloading(true);
    try {
      const q = weightsToParams(effWeights, defaults, new URLSearchParams());
      q.set("lat", fmtCoord(point.lat));
      q.set("lon", fmtCoord(point.lon));
      if (pointName) q.set("ad", pointName);
      const res = await fetch(`/api/card?${q}`);
      if (!res.ok) throw new Error(String(res.status));
      const blob = await res.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = `mehelle-bali-${slugify(score ? locationTitle(score, pointName) : "yer")}.png`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      toast({ kind: "success", text: "Şəkil yükləndi" });
    } catch {
      toast({ kind: "error", text: "Şəkli yaratmaq alınmadı. Yenidən cəhd edin." });
    } finally {
      setDownloading(false);
    }
  }, [point, pointName, effWeights, defaults, score, toast]);

  const closeOnboarding = useCallback(() => {
    writeFlag(STORAGE.onboarded, "1");
    setOnboardingOpen(false);
    setMapEnabled(true);
  }, []);

  const runSample = useCallback(
    (q: string) => {
      setSampleBusy(q);
      fetchSearch(q)
        .then((r) => {
          if (r.results[0]) {
            searchRef.current?.setText(r.results[0].label);
            onSearchSelect(r.results[0]);
          }
          else toast({ kind: "error", text: `«${q}» tapılmadı` });
        })
        .catch((e) => toast({ kind: "error", text: `${networkMessage(e).title}. Düyməni yenidən sınayın.` }))
        .finally(() => setSampleBusy(null));
    },
    [onSearchSelect, toast],
  );

  const toggleCompare = () => {
    const next = !compareMode;
    setCompareMode(next);
    if (next) {
      setCmpPoints(point ? [point] : []);
      setCmpData(point && score ? [score] : []);
    } else if (cmpPoints.length) {
      setPoint(cmpPoints[cmpPoints.length - 1]);
    }
    setPanelOpen(next || point !== null || cmpPoints.length > 0);
  };

  const openArea = (a: Area) => {
    flySeq.current += 1;
    setHalfSeq((n) => n + 1);
    setFlyTo({ point: a.best, seq: flySeq.current, bounds: a.bounds, leftOpen: true });
  };

  const compareArea = (a: Area) => {
    const now = compareMode ? cmpPoints : [];
    if (now.some((p) => samePoint(p, a.best))) {
      toast({ kind: "info", text: `${a.name} artıq müqayisədədir` });
      return;
    }
    if (now.length >= MAX_COMPARE) {
      toast({ kind: "info", text: `Ən çox ${MAX_COMPARE} yer müqayisə olunur. Yeni yer üçün birini silin.` });
      return;
    }
    setCompareMode(true);
    setCmpPoints([...now, a.best]);
    if (!compareMode) setCmpData([]);
    setPanelOpen(true);
    toast({ kind: "success", text: `${a.name} müqayisəyə əlavə edildi (${now.length + 1}/${MAX_COMPARE})` });
  };

  const onShareFinder = async () => {
    const q = weightsToParams(effWeights, defaults, new URLSearchParams());
    rulesToParams(rules, q);
    const r = await shareOrCopy(`${window.location.origin}/?${q}`, "Məhəllə Balı: mənə uyğun yer", "Bu şərtlərə uyğun ərazilər").catch(() => null);
    if (r === "copied") toast({ kind: "success", text: "Şərtlərin linki kopyalandı" });
    else if (r === null) toast({ kind: "error", text: "Linki kopyalamaq alınmadı" });
  };

  const removeCmp = (i: number) => {
    setCmpPoints((ps) => ps.filter((_, j) => j !== i));
    setCmpData((ds) => ds.filter((_, j) => j !== i));
  };

  const onShareCompare = async () => {
    if (!cmpPoints.length) return;
    const url = shareUrl({ compare: cmpPoints, weights: effWeights, defaults });
    const titles = cmpData.map((d, i) => (d ? locationTitle(d, cmpNames[i]) : null)).filter(Boolean).join(" / ");
    const r = await shareOrCopy(url, "Məhəllə Balı: müqayisə", titles || "Müqayisə").catch(() => null);
    if (r === "copied") toast({ kind: "success", text: "Müqayisə linki kopyalandı" });
    else if (r === null) toast({ kind: "error", text: "Linki kopyalamaq alınmadı" });
  };

  useEffect(() => {
    keyActions.current = {
      hex: toggleHexes,
      weights: () => toggleLeft("weights"),
      saved: () => toggleLeft("saved"),
      finder: () => toggleLeft("finder"),
      compare: toggleCompare,
      locate,
      ...(satelliteAvailable ? { basemap: () => setBasemap(basemap === "sat" ? "map" : "sat") } : {}),
    };
  });

  const markers = useMemo<MapMarker[]>(() => {
    if (compareMode) return cmpPoints.map((p, i) => ({ id: CMP_TAGS[i], label: CMP_TAGS[i], point: p, tone: CMP_TONES[i] }));
    return point ? [{ id: "P", label: "•", point }] : [];
  }, [compareMode, point, cmpPoints]);

  const cardData = loading && score && !samePoint(score.query, point) ? null : score;

  const announce = useMemo(() => {
    if (loading) return "Bal yüklənir";
    if (compareMode) {
      if (cmpData.some((d, i) => d?.place_pending && !cmpNames[i])) return "";
      const ready = cmpData.flatMap((d, i) => (d ? [[d, cmpNames[i] ?? null] as [ScoreResponse, string | null]] : []));
      return ready.length ? `Müqayisə: ${ready.map(([d, n]) => `${locationTitle(d, n)} ${d.is_residential ? round(d.final_score) : "bal yoxdur"}`).join(", ")}` : "";
    }
    if (!score || (score.place_pending && !pointName)) return "";
    if (!score.is_residential) return `${locationTitle(score, pointName)}: ${score.message ?? "bal yoxdur"}`;
    const parts = (score.components ?? []).map((c) => `${COMPONENT_LABELS[c.key]} ${c.available ? `${round(c.score)}${c.estimated ? " (təxmini)" : ""}` : "data yoxdur"}`);
    return `${locationTitle(score, pointName)}: Məhəllə Balı ${round(score.final_score)} / 100. ${summarize(score.components, score.weights)} ${parts.join(", ")}.`;
  }, [loading, compareMode, cmpData, cmpNames, score, pointName]);

  const selectedGeom = compareMode ? null : score?.geometry ?? null;

  const setWeight = (k: ComponentKey, v: number) => setWeights((w) => ({ ...w, [k]: v }));


  return (
    <main className="relative h-dvh w-full overflow-hidden bg-bg">
      {mapFailure ? (
        <MapFallback
          reason={mapFailure}
          onLocate={locate}
          locating={locating}
          leftOpen={left !== null}
          right={!panelOpen ? "none" : compareMode ? "compare" : "card"}
        />
      ) : mapEnabled ? (
      <MapBoundary onError={onMapCrash}>
      <MapView
        theme={theme}
        basemap={basemap}
        hexes={hexes}
        showHexes={hexVisible}
        selected={selectedGeom}
        markers={markers}
        highlight={highlight}
        tint={activeTint}
        flyTo={flyTo}
        onBoundsChange={onBoundsChange}
        onMapClick={pick}
        onLocate={locate}
        onUnsupported={onMapUnsupported}
        locating={locating}
      />
      </MapBoundary>
      ) : (
        <MapSkeleton />
      )}

      <a href="#search-input" className="skip-link btn btn-primary" data-testid="skip-link">
        Axtarışa keç
      </a>
      <div className="sr-only" aria-live="polite" aria-atomic="true" data-testid="sr-announce">
        {announce}
      </div>
      <header data-app-header className="safe-top absolute inset-x-0 top-0 z-(--z-header) flex flex-col gap-2 p-3 md:flex-row md:items-start md:p-4">
        <div className="flex items-center gap-2 md:min-w-0 md:max-w-[38rem] md:flex-1">
          <Link
            href="/haqqinda"
            className="hidden h-11 shrink-0 items-center gap-2 rounded-xl bg-surface px-3 text-sm font-bold text-fg shadow-md hover:bg-surface-2 sm:flex"
            title="Haqqında və metodologiya"
          >
            <svg viewBox="0 0 24 24" className="h-4 w-4 text-accent" aria-hidden="true">
              <path d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z" fill="currentColor" />
            </svg>
            <span className="md:max-xl:sr-only">Məhəllə Balı</span>
          </Link>
          <SearchBox ref={searchRef} onSelect={onSearchSelect} />
          <button
            type="button"
            onClick={() => toggleLeft("finder")}
            aria-pressed={finderOpen}
            aria-keyshortcuts="f"
            title="Mənə uyğun yer tap (F)"
            className="tool relative shrink-0"
            data-testid="toggle-finder"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M3 5h18l-7 8v6l-4 2v-8z" />
            </svg>
            <span className="max-xl:sr-only">Uyğun yer</span>
            {filtering && <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-current" aria-hidden="true" />}
          </button>
        </div>
        <nav className="flex shrink-0 items-center gap-2" aria-label="Xəritə alətləri">
          <button
            type="button"
            onClick={() => toggleLeft("weights")}
            aria-pressed={left === "weights"}
            aria-keyshortcuts="w"
            title="Çəkilər (W)"
            className="tool"
            data-testid="toggle-weights"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
              <path d="M4 7h9M17 7h3M4 17h3M11 17h9M15 5v4M9 15v4" />
            </svg>
            <span className="max-xl:sr-only">Çəkilər</span>
          </button>
          <button
            type="button"
            onClick={toggleHexes}
            disabled={!!mapFailure}
            aria-pressed={hexVisible}
            aria-keyshortcuts="h"
            title={hexVisible ? "Hexagon qatını gizlət (H)" : "Hexagon qatını göstər (H)"}
            className="tool"
            data-testid="toggle-hexes"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" aria-hidden="true">
              <path
                d="M12 2.5 20.2 7.25v9.5L12 21.5l-8.2-4.75v-9.5z"
                fill={hexVisible ? "currentColor" : "none"}
                stroke="currentColor"
                strokeWidth="2"
                strokeLinejoin="round"
              />
            </svg>
            <span className="max-xl:sr-only">Hexagonlar</span>
          </button>
          <button
            type="button"
            onClick={toggleCompare}
            aria-pressed={compareMode}
            aria-keyshortcuts="c"
            title="Müqayisə (C)"
            className="tool"
            data-testid="toggle-compare"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M4 4h6v16H4zM14 4h6v16h-6z" />
            </svg>
            <span className="max-xl:sr-only">Müqayisə</span>
          </button>
          <button
            type="button"
            onClick={() => toggleLeft("saved")}
            aria-pressed={left === "saved"}
            aria-keyshortcuts="s"
            title="Saxlanılanlar (S)"
            className="tool"
            data-testid="toggle-saved"
          >
            <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" aria-hidden="true">
              <path d="M6 3h12v18l-6-4-6 4z" />
            </svg>
            <span className="max-xl:sr-only">Saxlanılanlar</span>
          </button>
          <button
            type="button"
            onClick={() => setShortcutsOpen(true)}
            aria-keyshortcuts="?"
            aria-label="Klaviatura qısayolları"
            title="Klaviatura qısayolları (?)"
            className="tool max-md:hidden"
            data-testid="open-shortcuts"
          >
            <span aria-hidden="true" className="text-base leading-none">?</span>
          </button>
          <ThemeSwitcher className="ml-auto md:ml-0" />
        </nav>
      </header>

      {hexVisible && hexLoading && <MapLayerSkeleton />}

      {satelliteAvailable && mapEnabled && !mapFailure && (
        <BasemapSwitch
          value={basemap}
          onChange={setBasemap}
          className="absolute z-(--z-overlay) max-md:top-[7.5rem] max-md:right-3 md:bottom-8 md:left-4"
        />
      )}

      {!point && !cmpPoints.length && !panelOpen && left === null && (
        <div className={`absolute top-32 left-3 z-(--z-overlay) md:top-20 md:left-4 md:w-[26rem] ${satelliteAvailable ? "max-md:right-16" : "max-md:right-3"}`}>
          <SampleSearches onPick={runSample} busy={sampleBusy} hasMap={!mapFailure} />
          <Footer compact className="mt-2 w-fit md:hidden" />
        </div>
      )}

      {!panelOpen && left === null && (
        <Footer compact className="absolute bottom-8 left-1/2 z-(--z-overlay) -translate-x-1/2 max-md:hidden" />
      )}

      {shortcutsOpen && <ShortcutsDialog open={shortcutsOpen} onClose={() => setShortcutsOpen(false)} />}

      {onboardingOpen && <Onboarding open={onboardingOpen} onClose={closeOnboarding} onShown={onOnboardingShown} />}

      {left === "weights" && (
        <Panel label="Çəkilər" closeLabel="Çəkiləri bağla" onClose={closeLeft} desktopClassName="top-20 left-4 w-80" testId="weights-panel">
          <WeightPanel weights={weights} onChange={setWeight} onSet={setWeights} />
        </Panel>
      )}

      {finderOpen && (
        <Panel label="Mənə uyğun yer tap" closeLabel="Süzgəci bağla" onClose={closeLeft} desktopClassName="top-20 left-4 w-80" testId="finder-panel" halfSeq={halfSeq}>
          <FinderPanel
            rules={rules}
            onChange={setRules}
            reply={finder?.reply ?? null}
            pending={finderKey !== null && finder?.key !== finderKey}
            failed={finderFailed !== null && finderFailed === finderKey}
            onRetry={() => setFinderRetry((n) => n + 1)}
            onArea={openArea}
            onScore={(a) => flyAndPick(a.best)}
            onCompare={compareArea}
            onShare={onShareFinder}
          />
        </Panel>
      )}

      {left === "saved" && (
        <Panel label="Saxlanılanlar" closeLabel="Saxlanılanları bağla" onClose={closeLeft} desktopClassName="top-20 left-4 w-80" testId="saved-sheet">
          <SavedPanel
            onOpen={(p) => {
              if (mobile) closeLeft();
              flyAndPick(p);
            }}
          />
        </Panel>
      )}

      {panelOpen && !(mobile && left !== null) && (
        <Panel
          label={compareMode ? "Müqayisə" : "Bal kartı"}
          closeLabel={compareMode ? "Müqayisəni bağla" : "Bal kartını bağla"}
          onClose={() => setPanelOpen(false)}
          desktopClassName={`top-20 right-4 ${compareMode ? "w-[34rem]" : "w-96"}`}
          testId="card-panel"
        >
          {compareMode ? (
            <CompareCard
              points={cmpPoints}
              data={cmpData}
              loading={loading}
              error={!loading ? scoreError : null}
              onRetry={() => setRetry((n) => n + 1)}
              onRemove={removeCmp}
              onShare={onShareCompare}
              names={cmpNames}
              max={MAX_COMPARE}
              hasMap={!mapFailure}
            />
          ) : (
            <ScoreCard
              data={cardData}
              name={pointName}
              loading={loading}
              error={!loading ? scoreError : null}
              onRetry={() => setRetry((n) => n + 1)}
              actions={{ onShare, onDownload, downloading }}
            />
          )}
        </Panel>
      )}

      {hexVisible && !mapFailure && (
        <div className={`absolute bottom-14 left-3 z-(--z-overlay) md:left-4 ${satelliteAvailable ? "md:bottom-[5.25rem]" : "md:bottom-8"} ${panelOpen || left !== null ? "hidden md:block" : ""}`}>
          {filtering && finder && (
            <div className="mb-2 flex w-fit items-center gap-2 rounded-xl bg-surface/95 py-1 pr-1 pl-3 text-xs text-fg shadow-md" data-testid="finder-chip">
              <span className="tnum">Süzgəc: {num(finder.reply.cells)} hexagon</span>
              <button type="button" className="btn btn-ghost btn-sm min-h-11" onClick={() => setRules(NO_RULES)}>
                Təmizlə
              </button>
            </div>
          )}
          <Legend layer={layer} loading={layer !== null && !activeTint} onLayer={setLayer} date={info.computed_at} />
        </div>
      )}
    </main>
  );
}
