import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ov", ROOT / "pipeline" / "01b_overture.py")
ov = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ov)


def test_fold_cyrillic_and_azerbaijani():
    assert ov.fold("Аптека") == "apteka"
    assert ov.fold("Gənclik") == ov.fold("Genclik")
    assert ov.fold("Şüvəlan") == "suvelan"


def test_generic_words_removed():
    assert ov.norm_name("Nizami Gəncəvi Metrostansiyası")[0] == ov.norm_name("Nizami")[0] + " gencevi"
    assert ov.norm_name("Aptek")[0] == ""


def test_same_name():
    assert ov.same_name(ov.norm_name("Nizami Gəncəvi Metrostansiyası"), ov.norm_name("Nizami Gəncəvi"))
    assert ov.same_name(ov.norm_name("Зеглам аптека"), ov.norm_name("Zeqlam"))
    assert ov.same_name(ov.norm_name("Aptek"), ov.norm_name("Pharmacy"))
    assert not ov.same_name(ov.norm_name("132 nömrəli məktəb"), ov.norm_name("School 245"))
    assert ov.same_name(ov.norm_name("132 nömrəli tam orta məktəb"), ov.norm_name("Məktəb №132"))
    assert not ov.same_name(ov.norm_name("Bravo"), ov.norm_name("Araz Supermarket"))


def test_category_mapping_unique():
    seen = {}
    for cat, vals in ov.OC["categories"].items():
        for v in vals:
            assert v not in seen, f"{v} in {seen.get(v)} and {cat}"
            seen[v] = cat


def test_name_filters():
    assert ov.name_ok("school", "132 nömrəli tam orta məktəb")
    assert ov.name_ok("school", "Smart School")
    assert not ov.name_ok("school", "Kainat Tədris Mərkəzi")
    assert ov.name_ok("kindergarten", "BUTA bagca")
    assert not ov.name_ok("kindergarten", "Kaspi Təhsil Mərkəzi")
    assert not ov.name_ok("market", "Up College")
    assert ov.name_ok("clinic", "Medical Plaza")
