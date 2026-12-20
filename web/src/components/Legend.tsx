import { VIRIDIS_CSS } from "@/lib/colors";

export default function Legend() {
  return (
    <div className="rounded-xl bg-white/95 p-3 text-xs text-gray-800 shadow-md backdrop-blur" data-testid="legend">
      <div className="mb-1 font-semibold">Məhəllə Balı</div>
      <div className="h-3 w-48 rounded" style={{ background: VIRIDIS_CSS }} />
      <div className="mt-0.5 flex w-48 justify-between tabular-nums text-gray-600">
        <span>0</span>
        <span>25</span>
        <span>50</span>
        <span>75</span>
        <span>100</span>
      </div>
      <div className="mt-2 flex items-center gap-2">
        <span className="inline-block h-3 w-5 rounded-sm border border-gray-400 bg-[repeating-linear-gradient(45deg,#374151_0_1.5px,transparent_1.5px_5px)]" />
        <span>təxmini (az data)</span>
      </div>
      <div className="mt-1 text-gray-500">Yalnız yaşayış əraziləri rənglənir</div>
    </div>
  );
}
