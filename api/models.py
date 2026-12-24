from typing import Any, Literal

from pydantic import BaseModel, Field


class Component(BaseModel):
    key: str
    label: str
    score: float | None = Field(None, description="0–100; null: data yoxdur")
    weight_pct: float = Field(description="Bu hexagonda faktiki istifadə olunan çəki, %")
    available: bool
    estimated: bool | None = Field(None, description="true: rəsmi məhsulda boşluq var, dəyər təxmin edilib")


class Location(BaseModel):
    lat: float
    lon: float


class PlaceInfo(BaseModel):
    title: str = Field(description="Klik nöqtəsinin adı: bina/POI, ünvan, küçə, məhəllə və ya rayon")
    subtitle: str | None = Field(None, description="məhəllə/qəsəbə · rayon · region")
    kind: Literal["metro", "poi", "building", "complex", "address", "street", "place", "raion"]
    distance_m: int | None = Field(None, description="Obyektə məsafə, m (sahə obyektlərində kənarına qədər)")


class ScoreResponse(BaseModel):
    h3_id: str | None = None
    in_coverage: bool
    is_residential: bool
    nonres: bool | None = Field(None, description="Qeyri-yaşayış obyekti (vağzal, sənaye, park və s.): bal yoxdur, yalnız məsafələr qaytarılır")
    query: Location | None = None
    center: Location | None = None
    geometry: dict[str, Any] | None = Field(None, description="Hexagonun GeoJSON Polygon konturu")
    region: str | None = None
    raion: str | None = None
    near_place: str | None = Field(None, description="Hexagona ən yaxın OSM yaşayış məntəqəsi (məsafə həddi yoxdur)")
    neighbourhood: str | None = Field(None, description="Hexagon mərkəzinin məhəlləsi/qəsəbəsi (tip üzrə radiusla)")
    place: PlaceInfo | None = None
    final_score: float | None = None
    weighted_mean: float | None = Field(None, description="Ən zəif komponent əlavəsindən əvvəlki çəkili ortalama")
    weakest_penalty: float | None = Field(None, description="Ən zəif komponentlərə görə itirilən bal: weighted_mean − final_score (≥ 0)")
    weakest_components: list[str] | None = Field(None, description="Ən zəif komponentlərin açarları")
    is_estimate: bool | None = None
    reliability: Literal["high", "medium", "low"] | None = None
    components: list[Component] | None = None
    missing_components: list[str] | None = None
    explanations: list[str] | None = None
    weights: dict[str, float] | None = None
    sources: str | None = None
    computed_at: str | None = None
    message: str | None = None
    resolution: int | None = Field(None, description="Qaytarılan hexagonun H3 resolution-u")
    aggregated_from: int | None = Field(None, description="Res 9 ID sorğusunda ortalaması alınan res 10 yaşayış hexagonlarının sayı")
    snap_m: int | None = Field(None, description="Nöqtənin öz hexagonu yaşayış deyilsə, balı götürülən ən yaxın yaşayış hexagonunun mərkəzinə məsafə, m")


class CompareResponse(BaseModel):
    a: ScoreResponse
    b: ScoreResponse
    diff_a_minus_b: dict[str, float | None] | None = None


class HexProperties(BaseModel):
    h3_id: str
    final_score: float | None
    reliability: str
    best: str | None = None
    worst: str | None = None


class Feature(BaseModel):
    type: Literal["Feature"] = "Feature"
    geometry: dict[str, Any]
    properties: HexProperties


class FeatureCollection(BaseModel):
    type: Literal["FeatureCollection"] = "FeatureCollection"
    features: list[Feature]
    weights: dict[str, float]
    count: int
    resolution: int = Field(description="Hexagonların H3 resolution-u")


class SearchResult(BaseModel):
    label: str
    matched: str
    kind: Literal["place", "metro", "street", "poi", "address"]
    subtype: str | None = None
    lat: float
    lon: float
    h3_id: str
    region: str | None = None
    raion: str | None = None
    near_place: str | None = None
    neighbourhood: str | None = None
    match_score: float
    is_residential: bool
    final_score: float | None = None


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]


class WeakestConfig(BaseModel):
    enabled: bool
    n: int = Field(description="Neçə ən zəif komponent götürülür")
    share: float = Field(description="Ən zəif komponentlərin yekun baldakı payı, 0–1")


class WeightsConfig(BaseModel):
    default: dict[str, float]
    min: float
    max: float


class NoiseSource(BaseModel):
    tag: str
    values: list[str]
    tau_m: float


class WeightProfile(BaseModel):
    id: str
    label: str
    description: str
    weights: dict[str, float]


class ScoringConfig(BaseModel):
    weights: WeightsConfig
    profiles: list[WeightProfile] = []
    weakest: WeakestConfig
    bus_factor: float
    decay_tau_min: dict[str, float]
    count_window_min: int
    count_k: dict[str, float]
    mix: dict[str, float]
    noise_sources: dict[str, NoiseSource]
    park_min_area_ha: float
    methods: list[str] = []
    reliability: dict[str, Any]
    targets: dict[str, Any]


class Info(BaseModel):
    name: str
    hexagons: int
    residential: int
    default_weights: dict[str, float]
    config: ScoringConfig
    sources: str
    computed_at: str
    attribution: str
    resolution: int


class DataFile(BaseModel):
    name: str
    exists: bool
    size: int | None = None
    sha256: str | None = None


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    commit: str | None = None
    hexagons: int
    residential: int
    computed_at: str
    resolution: int
    reverse_index: bool
    reverse_rows: int
    data_files: list[DataFile]
