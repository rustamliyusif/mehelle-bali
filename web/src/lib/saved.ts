"use client";

import { useCallback, useEffect, useState } from "react";
import type { LatLon } from "./api";
import { readJson, STORAGE, writeJson } from "./storage";

export interface SavedPlace {
  id: string;
  name: string;
  subtitle?: string;
  point: LatLon;
  score: number | null;
  h3_id?: string;
  heat_est?: number;
  savedAt: string;
}

export const SAVED_LIMIT = 50;
const EVENT = "mehelle-bali:saved-change";

function same(a: LatLon, b: LatLon) {
  return Math.abs(a.lat - b.lat) < 1e-5 && Math.abs(a.lon - b.lon) < 1e-5;
}

export function useSaved() {
  const [items, setItems] = useState<SavedPlace[]>(() => readJson<SavedPlace[]>(STORAGE.saved, []));
  useEffect(() => {
    const sync = () => setItems(readJson<SavedPlace[]>(STORAGE.saved, []));
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);
  const commit = useCallback((next: SavedPlace[]) => {
    writeJson(STORAGE.saved, next);
    setItems(next);
    window.dispatchEvent(new Event(EVENT));
  }, []);
  const find = useCallback((p: LatLon | null | undefined, h3?: string) => (p ? items.find((x) => (h3 && x.h3_id === h3) || same(x.point, p)) : undefined), [items]);
  const add = useCallback(
    (place: Omit<SavedPlace, "id" | "savedAt">) => {
      const item: SavedPlace = { ...place, id: `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, savedAt: new Date().toISOString() };
      commit([item, ...items.filter((x) => !same(x.point, place.point))].slice(0, SAVED_LIMIT));
      return item;
    },
    [items, commit],
  );
  const rename = useCallback((id: string, name: string) => commit(items.map((x) => (x.id === id ? { ...x, name } : x))), [items, commit]);
  const remove = useCallback((id: string) => commit(items.filter((x) => x.id !== id)), [items, commit]);
  return { items, find, add, rename, remove };
}
