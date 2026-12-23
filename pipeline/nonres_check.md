## Qayda

- **Qeyri-yaşayış**: OSM-dəki sənaye, ticarət, nəqliyyat, hərbi, təhsil, xəstəxana, park, su, qəbiristanlıq, tarla və s. sahələr hexagonun ən azı yarısını tutur və yaşayış sübutu yoxdur. Yalnız bu qrup gizlədilir.
- **Yaşayış**: yaşayış növlü bina, obyektdən kənarda 4+ mərtəbəli bina və ya kənarda növü yazılmayan binalar var.
- **Qeyri-müəyyən**: şübhəli hallar. Bal alır, gizlədilmir.

Qeyri-yaşayış şərtini ödəyən hexagon bu hallarda qeyri-müəyyən olur:

1. Obyektin adında bağ, bağları, qəsəbə, kənd, massiv və ya yaşayış var (bütün növlər).
2. Ən yaxın yerin adında bu sözlər var və obyekt park, istirahət yeri və ya tarladır. Zavod, bazar, hərbi hissə kimi növlərə tətbiq olunmur: orada yerin adı qonşu qəsəbədən gəlir.
3. Tarlada 25–600 m², parkda və istirahət yerində 25 m²-dən böyük, növü yazılmayan bina var.
4. Hexagonun qalan hissəsində `landuse=residential` var: park, istirahət yeri və tarlada ən azı 5%, başqa növlərdə 20%.
5. Əl ilə düzəliş faylında belə yazılıb.

## Zağulba bağları niyə qeyri-yaşayış idi

OSM-də `way/271432344` "Zağulba Hökümət bağları" `leisure=park` kimi çəkilib. Köhnə qayda parkı qeyri-yaşayış sayırdı, içindəki binaların isə növü yazılmayıb. Peykdə orada villalar görünür. Yeni qaydada ada görə qeyri-müəyyəndir və balı qalır.

## Peyk yoxlaması

Baxış Esri şəkli ilədir və şəxsi qiymətdir. Yoxlama hazırkı yekun qaydadan əvvəl başlayıb, tapılan səhvlər qaydanı dəyişib.

| Nə yoxlanıb | Baxılan | Ev və ya villa görünən | Nə edilib |
|---|---:|---:|---|
| Park və tarla, təsadüfi | 40 | 4 | 3 və 4-cü qaydalar əlavə edildi |
| Qalan növlər, təsadüfi | 30 | 2 (Bilgəhdə villalar, Zəfəranda yaşayış ola biləcək bloklar) | istirahət yerləri riskli növlərə qatıldı |
| Park və tarlada binası olan bütün hexagonlar | 127 | təxminən 25 | böyük villalar üçün parkda bina ölçüsünün yuxarı həddi götürüldü |
| Yeni qaydadan sonra qalan bütün park, tarla və istirahət yeri hexagonları | 246 | 29 | əl ilə qeyri-müəyyənə keçirildi |
| Yeni qaydadan sonra qalan növlər, təsadüfi | 64 | 1 (məktəbin yanında ev) | əl ilə qeyri-müəyyənə keçirildi |

Park, tarla və istirahət yerlərində qalan hexagonların hamısına baxılıb. Başqa növlərə (sənaye, ticarət, məktəb və s.) isə yalnız təsadüfi nümunə ilə baxılıb, orada tək-tək səhv qala bilər.
