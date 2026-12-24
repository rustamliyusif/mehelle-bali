export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`skeleton rounded-md ${className}`} aria-hidden="true" />;
}

export function ScoreCardSkeleton() {
  return (
    <div className="space-y-4" data-testid="score-skeleton" role="status" aria-busy="true" aria-label="Bal yüklənir">
      <div className="flex items-start gap-4">
        <Skeleton className="h-24 w-24 rounded-full" />
        <div className="flex-1 space-y-2 pt-2">
          <Skeleton className="h-3 w-20" />
          <Skeleton className="h-5 w-40" />
          <Skeleton className="h-3 w-28" />
        </div>
      </div>
      <Skeleton className="h-4 w-full" />
      {Array.from({ length: 6 }, (_, i) => (
        <div key={i} className="space-y-2">
          <div className="flex justify-between">
            <Skeleton className="h-3 w-24" />
            <Skeleton className="h-3 w-10" />
          </div>
          <Skeleton className="h-2 w-full rounded-full" />
        </div>
      ))}
    </div>
  );
}

export function SearchSkeleton() {
  return (
    <>
      {Array.from({ length: 3 }, (_, i) => (
        <li key={i} className="flex items-center gap-3 px-4 py-2" aria-hidden="true" data-testid="search-skeleton">
          <Skeleton className="h-8 w-8 rounded-lg" />
          <div className="flex-1 space-y-2">
            <Skeleton className="h-3 w-3/5" />
            <Skeleton className="h-3 w-2/5" />
          </div>
          <Skeleton className="h-5 w-8" />
        </li>
      ))}
    </>
  );
}

export function MapLayerSkeleton() {
  return (
    <div className="pointer-events-none absolute inset-x-0 top-0 z-(--z-overlay) h-1 overflow-hidden" data-testid="hex-loading" role="progressbar" aria-label="Hexagon qatı yüklənir">
      <div className="indeterminate h-full w-1/3 rounded-full bg-accent" />
    </div>
  );
}

export function MapSkeleton() {
  return (
    <div className="absolute inset-0 overflow-hidden bg-surface-2" data-testid="map-skeleton" role="status" aria-busy="true" aria-label="Xəritə yüklənir">
      <div className="skeleton absolute inset-0 rounded-none opacity-60" />
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="spinner" aria-hidden="true" />
      </div>
    </div>
  );
}
