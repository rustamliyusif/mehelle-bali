import { VIRIDIS_CSS } from "@/lib/colors";
import { formatDate } from "@/lib/format";
import { LAYER_KEYS, LAYERS, type LayerKey } from "@/lib/layers";

export default function Legend({ layer, loading, onLayer, date }: { layer: LayerKey | null; loading: boolean; onLayer: (k: LayerKey | null) => void; date: string }) {
  const l = layer && LAYERS[layer];
  return (
    <div className="w-54 rounded-xl bg-surface/95 p-3 text-xs text-fg shadow-md backdrop-blur" data-testid="legend" data-layer={layer ?? "score"} aria-busy={loading}>
      <label htmlFor="map-layer" className="sr-only">
        Xəritənin rəngi
      </label>
      <select
        id="map-layer"
        value={layer ?? ""}
        onChange={(e) => onLayer((e.target.value || null) as LayerKey | null)}
        className="mb-2 h-11 w-full rounded-lg border border-border-strong bg-surface px-2 text-sm font-semibold text-fg md:h-9"
        data-testid="layer-select"
      >
        <option value="">Məhəllə Balı</option>
        {LAYER_KEYS.map((k) => (
          <option key={k} value={k}>
            {LAYERS[k].label}
          </option>
        ))}
      </select>
      {l ? (
        <>
          <p className="font-semibold">{loading ? "Qat yüklənir…" : l.title}</p>
          <ul className="tnum mt-1 space-y-0.5" data-testid="layer-bins">
            {l.bins.map((b) => (
              <li key={b.label} className="flex items-center gap-2">
                <span className="inline-block h-3 w-5 rounded-sm border border-border-strong" style={{ background: b.color }} />
                {b.label}
              </li>
            ))}
          </ul>
          <p className="mt-2 text-fg-muted">{l.note}. Bala daxil deyil.</p>
          <p className="tnum mt-1 text-fg-muted" data-testid="layer-source">
            {l.source}, hesablanıb {formatDate(date)}
          </p>
        </>
      ) : (
        <>
          <div className="h-3 w-full rounded" style={{ background: VIRIDIS_CSS }} />
          <div className="mt-1 flex w-full justify-between tnum text-fg-muted">
            <span>0</span>
            <span>25</span>
            <span>50</span>
            <span>75</span>
            <span>100</span>
          </div>
          <div className="mt-2 flex items-center gap-2">
            <span className="inline-block h-3 w-5 rounded-sm border border-border-strong pattern-hatch" />
            <span>təxmini (az data)</span>
          </div>
          <div className="mt-1 text-fg-subtle">Yalnız yaşayış əraziləri rənglənir</div>
        </>
      )}
    </div>
  );
}
