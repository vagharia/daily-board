"""Regression checks: the Gulf of Oman is not the Strait of Hormuz (vessel.area, area_fits), a smuggled-fuel seizure is
not the tankers hit (vessel.same_statement), America's words about Iran's sea drone are no Iranian statement
(vessel.iran_claim), and an alert of a story newly red takes the headline of the new report (alerts._fresh_head).
Run: python3 tests/test_sea_area.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import alerts, vessel  # noqa: E402
from engine.classify import classify  # noqa: E402
from engine.cluster import Clusterer  # noqa: E402

AREA = [
    ("hormuz", "en", "Tanker hit by projectile in Strait of Hormuz, UKMTO reports crew safe"),
    ("hormuz", "en", "Vessel on fire 8 nautical miles north of Khasab"),
    ("oman", "en", "Iran seizes tanker in Gulf of Oman"),
    ("oman", "en", "Tanker struck near Fujairah"),
    ("oman", "en", "Ship attacked off Jask"),
    ("off_oman", "en", "Two tankers hit off Oman"),
    ("off_oman", "en", "Tanker hit in Gulf of Oman near Strait of Hormuz"),
    ("gulf", "en", "Tanker attacked off Iraq"),
    ("redsea", "en", "Ship attacked in Red Sea"),
    ("arabian", "en", "Ship hijacked in Arabian Sea"),
    ("hormuz", "fa", "آتش‌سوزی یک نفتکش متخلف در شرق تنگه هرمز"),
    ("oman", "fa", "توقیف ۲ شناور خارجی حامل ۶۰ هزار لیتر سوخت قاچاق در دریای عمان"),
    ("oman", "fa", "حمله به یک کشتی در نزدیکی فجیره"),
    ("off_oman", "fa", "نفتکشی در سواحل عمان هدف پرتابه قرار گرفت"),
    ("gulf", "fa", "انفجار کشتی در آب‌های عراق"),
    (None, "fa", "کشتی حامل سنگ معدن غرق شد"),
]
FITS = [("hormuz", "oman", False), ("hormuz", "off_oman", True), ("oman", "off_oman", True), ("gulf", "off_oman", False),
        ("hormuz", "hormuz", True), (None, "hormuz", False)]
CLAIM = [
    (False, "fa", "دو نفتکش در تنگه هرمز هدف پرتابه قرار گرفتند و آمریکا از انهدام پهپاد دریایی ایران خبر داد"),
    (True, "fa", "سپاه از توقیف نفتکش آمریکایی در تنگه هرمز خبر داد"),
    (True, "fa", "نیروی دریایی سپاه: دو نفتکش متخلف در تنگه هرمز منفجر شدند، ارتش اعلام کرد"),
    (True, "en", "IRGC says two tankers hit mines in Strait of Hormuz"),
    (False, "en", "US says Iran reported tanker attack in Hormuz"),
]
T = 1798500000
n = bad = 0


def rep(s, lang, ti, t, en=None, su="", **kw):
    m = {"k": f"{s}{t}", "s": s, "sn": s, "sn_fa": s, "t": t, "lang": lang, "ti": ti, "su": su, "rel": 0.9, **kw}
    if en:
        m["en_ti"] = en
    elif lang == "en":
        m["en_ti"] = ti
    return classify(m)


def check(ok, what):
    global n, bad
    n += 1
    if not ok:
        bad += 1
        print("FAIL", what)


for want, lang, ti in AREA:
    got = vessel.area({"lang": lang, "ti": ti, "t": T}, head=True)
    check(got == want, ("area", got, want, ti))
for a, b, want in FITS:
    check(vessel.area_fits(a, b) == want, ("fits", a, b))
for want, lang, ti in CLAIM:
    check(vessel.iran_claim({"lang": lang, "ti": ti, "t": T}) == want, ("claim", want, ti))

# the story of 29 December: tankers hit in Hormuz at 06:13, smuggled fuel caught in the Gulf of Oman at 11:26
cl = Clusterer([])
a, _ = cl.add(rep("iranintl", "fa", CLAIM[0][2], T, "Two oil tankers were hit by projectiles in the Strait of Hormuz, and "
                  "America announced the destruction of Iran's sea drone"))
b, _ = cl.add(rep("mehr", "fa", AREA[11][2], T + 5 * 3600, "Seizure of 2 foreign vessels carrying 60,000 liters of smuggled fuel "
                  "in the Sea of Oman"))
check(a is not b, "smuggled fuel joined the tankers hit")
x = [vessel.signature({"lang": "fa", "ti": t, "s": "irna", "t": T}) for t in
     ("توقیف ۲ شناور حامل سوخت قاچاق", "سپاه: ۲ نفتکش هنگام قاچاق نفت از تنگه هرمز منفجر شدند", "انفجار دو نفتکش متخلف در شرق و غرب تنگه هرمز")]
check(x[0]["smug"] and not x[1]["smug"], "smug")
check(vessel.same_statement(x[1], x[2]) and not vessel.same_statement(x[0], x[2]), "same statement")

# the headline of an alert: the report that made the story red, when the story's own headline is hours older
old = rep("reuters", "en", "Iran warns ships in Hormuz", T)
new = rep("mehr", "fa", "یک نفتکش در تنگه هرمز هدف حمله قرار گرفت", T + 5 * 3600, "A tanker was attacked in the Strait of Hormuz")
new_en = rep("bbc", "en", "Tanker hit by missile in Strait of Hormuz", T + 5 * 3600)
c = {"id": "c1", "m": [old, new], "en_from": old["k"], "fa_from": None, "fa": {"ti": "ایران به کشتی‌ها هشدار داد"}, "en": {}}
check((alerts._fresh_head(c) or {}).get("ti") == new["ti"], "fresh Persian headline")
check(new["ti"] in alerts._story(c), "alert text")
c["m"] = [old, new_en]
check(alerts._fresh_head(c) is None, "no translator: the story's own headline")
check((alerts._fresh_head(c, lambda xs: {x: "نفتکشی هدف موشک قرار گرفت" for x in xs}) or {}).get("ti", "").startswith("نفتکشی"), "translated")
c["m"], c["en_from"] = [rep("ap", "en", "Tanker on fire in Strait of Hormuz", T + 4.5 * 3600), new_en], f"ap{T + 4.5 * 3600}"
check(alerts._fresh_head(c, lambda xs: {}) is None, "headline recent enough: kept")
print(f"{n - bad}/{n} ok")
sys.exit(1 if bad else 0)
