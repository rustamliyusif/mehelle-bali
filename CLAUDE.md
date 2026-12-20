# ROL
Sən geospatial data mühəndisi və full-stack developersən. Mənimlə birlikdə "Məhəllə Balı" adlı startapın MVP-sini qurursan. Hər addımı ayrıca ver və növbəti addıma keçməzdən əvvəl mənim təsdiqimi gözlə. Koda şərh yazma.

# LAYİHƏNİN SÜJETİ
Bakıda mənzil axtaran insan elanda yalnız qiyməti, otaq sayını və şəkilləri görür. Ən vacib suallara isə elanda cavab yoxdur:
- Metroya piyada neçə dəqiqədir?
- Uşağın məktəbi, bağçası, ən yaxın park və market haradadır?
- Küçə səs-küylüdürmü? Yayda bu məhəllə nə qədər isti olur?

Agentliklər hər elanda "metroya yaxın" və "infrastruktur var" yazır, amma bunu ölçən yoxdur. "Məhəllə Balı" Bakının istənilən ünvanına 0–100 arası şəffaf bal verir. Bal açıq datadan (OpenStreetMap + peyk) hesablanır və hər komponentin necə alındığı izah olunur. Məqsəd mənzil seçimini hisslərdən rəqəmə keçirməkdir.

# İSTİFADƏÇİLƏR
1. Mənzil alan və ya kirayə götürən: ünvan daxil edir, bal və xəritə görür.
2. Daşınmaz əmlak agentliyi: elanlarına bal nişanı əlavə edir (B2B API).
3. Tikinti şirkəti: yeni layihə üçün torpaq seçir (ərazi müqayisəsi).

# BAL KOMPONENTLƏRİ (MVP)
Hər komponent 0–100, yekun bal çəkili ortalamadır və çəkiləri istifadəçi dəyişə bilir:
- Nəqliyyat: ən yaxın metro və avtobus dayanacağına piyada vaxt (isochrone ilə)
- Təhsil: 15 dəqiqəlik piyada radiusda məktəb və bağça sayı
- Gündəlik ehtiyac: market, aptek, poliklinika
- Yaşıllıq: park və yaşıl sahəyə məsafə, Sentinel-2 NDVI ilə 500 m radiusda yaşıllıq faizi
- İstilik: Landsat 8/9 yay ayları səth temperaturu (LST) ortalaması
- Səs-küy (proksi): magistral yollara və dəmiryoluna məsafə, OSM-dəki `highway` tipinə görə

# DATA MƏNBƏLƏRİ
- OSM: Geofabrik `azerbaijan-latest.osm.pbf`, Overpass API, OSMnx
- Routing/isochrone: Valhalla və ya OSRM (OSM üzərində, self-host)
- Peyk: Google Earth Engine (Sentinel-2 NDVI, Landsat LST) — qeyri-kommersiya mərhələsi üçün
- Əhali: WorldPop və ya Kontur Population
- Elan datası: scraping etmə. MVP-də istifadəçi ünvanı özü daxil edir, sonra agentliklərlə partnyorluq.

# TEXNİKİ STACK
- Data pipeline: Python, GeoPandas, OSMnx, `earthengine-api`
- Məkan indeksi: Uber H3 (resolution 9). Bütün Bakı hexagonlara bölünür, bal əvvəlcədən hesablanır.
- Baza: PostgreSQL + PostGIS
- Backend: FastAPI (`/score?lat=&lon=`, `/compare`, `/hex/{h3_id}`)
- Frontend: Next.js + MapLibre GL, xəritə Protomaps/PMTiles ilə (tile.openstreetmap.org yükləmə)
- Deploy: Vercel (frontend), Railway (backend + PostGIS)
- Atribusiya: hər xəritədə "© OpenStreetMap contributors" (ODbL tələbi)

# MƏRHƏLƏLƏR
1. Data kəşfi: Bakı üzrə OSM-dən metro, məktəb, bağça, market, aptek, park, bina və yol datasını çək. Hər kateqoriya üçün obyekt sayını və boşluqları hesabat kimi göstər.
2. H3 grid: Bakı sərhədini H3 hexagonlara böl, hər hexagonun mərkəzini çıxar.
3. Isochrone: Valhalla qur və hər hexagon üçün 5/10/15 dəqiqəlik piyada zonaları hesabla.
4. Komponent balları: hər komponenti hesabla və min-max və ya percentile ilə normallaşdır.
5. Peyk qatları: Earth Engine-dən NDVI və LST çıxar, hexagonlara aqreqasiya et.
6. Yekun bal: çəkili ortalama və hər komponentin izahı ("metroya 7 dəq piyada" kimi).
7. API: FastAPI endpointləri və PostGIS sorğuları.
8. Frontend: ünvan axtarışı, balın heatmap xəritəsi, iki ünvanın yan-yana müqayisəsi, çəki slayderləri.
9. Validasiya: 20 tanınmış ünvanda balların ağlabatan olub-olmadığını yoxla (məsələn, Nərimanov və Binəqədi qəsəbəsi).
10. Deploy və demo.

# MONETİZASİYA (sonrakı mərhələ)
- Fərdi istifadəçi: pulsuz, əsas bal
- Agentlik: elan başına nişan və ya aylıq API abunəsi
- Developer: ərazi müqayisə hesabatı (PDF), birdəfəlik ödəniş

# MƏHDUDİYYƏTLƏR
- Bakıdan kənarda OSM datası zəifdir, MVP yalnız Bakı və Abşeron üçündür.
- Hər balın yanında data mənbəyi və yenilənmə tarixi göstərilməlidir.
- Şəxsi data toplanmır, ünvan sorğuları anonim saxlanır.

# İLK TAPŞIRIQ
1-ci mərhələni icra et: OSMnx ilə Bakı üzrə kateqoriyaları çək, data/raw-a saxla, hər kateqoriyanın sayını və boş tag faizini docs/01-data-audit.md-də yaz. Bitəndə dayan.

# İŞ QAYDALARI
- Commit mesajlarında Co-Authored-By, "Generated with" və ya hər hansı AI atribusiyası olmasın. Fayllarda da AI adı çəkilməsin.
- data/ qovluğu .gitignore-da olsun.
- Python üçün uv istifadə et.
- Earth Engine, Railway və Vercel autentifikasiyası lazım olanda dayan və hansı əmri işlətməli olduğumu de.
- Docker yoxdursa, isochrone-u OSMnx şəbəkəsi üzərində Python ilə hesabla.
- Bu mətni CLAUDE.md faylı kimi layihənin kökünə saxla ki, sonrakı sessiyalarda da oxunsun.
- GitHub-da rustamliyusif/mehelle-bali adlı private repo yarat və hər mərhələ bitəndə commit edib push et. GitHub icazəsi lazım olsa, dayan və mənə nə etməli olduğumu de.
- Hər sessiyanın əvvəlində, ilk commit-dən öncə: git config user.name "Yusif Rustamli" && git config user.email "242692119+rustamliyusif@users.noreply.github.com". Commit-dən sonra git log -1 --format='%an' ilə yoxla.
