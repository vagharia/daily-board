"""Regression checks: an incident at sea told as done is read in every form of sentence (ship_event.py), Persian and
English: red with its event flags and the Hormuz lamp; counts, markets, threats and talk about attacks are not one.
Run: python3 tests/test_ship_event.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import lamps  # noqa: E402
from engine.relevance import is_relevant  # noqa: E402
from engine.classify import classify  # noqa: E402
from engine.flash import events  # noqa: E402
from engine.ship_event import sea_drone, told  # noqa: E402

YES = [
    ("fa", "سه نفتکش متخلف دیگر در شرق تنگه هرمز دچار آتش‌سوزی شدند"),
    ("fa", "ارتش: سه نفتکش متخلف در شرق تنگه هرمز دچار آتش‌سوزی شدند"),
    ("fa", "آتش‌سوزی ۳ نفتکش متخلف دیگر در شرق تنگه هرمز"),
    ("fa", "آتش‌سوزی یک نفتکش متخلف در شرق تنگه هرمز"),
    ("fa", "ارتش از آتش‌گرفتن ۳ نفتکش دیگر در آب‌های شرق تنگه هرمز خبر داد"),
    ("fa", "یک کشتی گازبر متخلف در شرق تنگه هرمز دچار آتش سوزی شد"),
    ("fa", "سپاه: چهارمین نفتکش متخلف گرفتار آتش شد"),
    ("fa", "نفتکش در تنگه هرمز طعمه حریق شد"),
    ("fa", "قطر: به نفتکش ما در تنگه هرمز حمله شد"),
    ("fa", "یک نفتکش در سواحل عمان هدف پرتابه‌ای ناشناس قرار گرفت"),
    ("fa", "هدف قرار گرفتن دو نفتکش در آب‌های سرزمینی عراق"),
    ("fa", "دود انفجار نفتکش متخلف، آسمان کریدور جعلی جنوب تنگه هرمز را سیاه کرد؛ چهارمین نفتکش گرفتار آتش شد"),
    ("fa", "انهدام چهارمین شناور بدون سرنشین آمریکایی در تنگه هرمز"),
    ("en", "2 tankers caught fire in Strait of Hormuz"),
    ("en", "Projectile hits vehicle carrier in Gulf of Oman, UKMTO says"),
    ("en", "Vehicle carrier hit by projectile off Fujairah"),
    ("en", "Fire on car and truck carrier in Strait of Hormuz after attack"),
    ("fa", "اصابت پرتابه به یک کشتی حمل خودرو در دریای عمان"),
    ("fa", "اصابت پرتابه به یک خودروبر در دریای عمان"),
    ("fa", "خودروبر در نزدیکی فجیره هدف پرتابه قرار گرفت"),
    ("fa", "یک خودروبر در تنگه هرمز با مین برخورد کرد"),
    ("en", "Tanker catches fire in Strait of Hormuz"),
    ("en", "Three oil tankers catch fire in Strait of Hormuz, Iran's army says"),
    ("en", "Iran’s Revolutionary Guard Navy says 2 tankers caught fire in Strait of Hormuz"),
    ("en", "Iranian Navy: Two Oil Tankers on Fire in Strait of Hormuz"),
    ("en", "Shafaq News..Iran reports fires on two oil tankers near Hormuz"),
    ("en", "UKMTO reports second tanker strike off Oman in a day"),
    ("en", "Tanker reports attack off Oman during Strait of Hormuz transit"),
    ("en", "Tanker Strike Off Oman Leaves Two Indian Crew Missing"),
    ("en", "Projectile explodes near tanker in the Persian Gulf off Iraq’s coast, UKMTO says"),
    ("en", "UKMTO: Projectile strikes tugboat near Oman’s Shinas coast"),
    ("en", "Tanker hit by 'unknown projectile' in Hormuz: UKMTO"),
    ("en", "CENTCOM Reports Destruction of Iranian Naval Drone in Strait of Hormuz"),
    ("en", "American aircraft blows up Iranian drone boat in Hormuz"),
    ("en", "Iran destroys US unmanned boat in Strait of Hormuz — IRGC"),
    ("en", "US forces take out Iranian sea drone suspected of attempting to plant mines in Hormuz"),
]
NO = [
    ("fa", "۳۵ کشتی در ۲۲ روز در آب‌های خلیج فارس و دریای عمان هدف قرار گرفتند"),
    ("fa", "اگر نفتکشی در تنگه هرمز آتش بگیرد قیمت نفت چه می‌شود؟"),
    ("fa", "تیم ملی کشتی ایران هدف انتقاد قرار گرفت"),
    ("fa", "هشدار درباره آتش‌سوزی نفتکش‌ها در تنگه هرمز"),
    ("fa", "وقتی هرمز به شکارگاه تبدیل می‌شود (در ادامهٔ: ۳ نفتکش متخلف دیگر در شرق تنگهٔ هرمز دچار آتش‌سوزی شدند)"),
    ("fa", "رزمایش ایران با انهدام شناور بدون سرنشین در خلیج فارس؛ تمرین احتمال حمله"),
    ("fa", "واژگونی تریلی خودروبر در جاده بندرعباس"),
    ("fa", "خودروبر در محور بندرعباس آتش گرفت"),
    ("fa", "خودروبر در بندرعباس آتش گرفت"),
    ("en", "Vehicle carrier truck hit by lorry in UAE"),
    ("en", "Car carrier truck catches fire on Dubai highway"),
    ("en", "Oil prices rise as Hormuz tanker attacks revive supply concern"),
    ("en", "Strait of Hormuz threat remains 'severe' as 16 vessels hit since Dec 1; maritime incidents total 251"),
    ("en", "Iranian Navy: Over 110 Vessels Damaged in Strait of Hormuz After Violating Tehran's Regulations"),
    ("en", "Iraq sends top delegation to Iran over tanker attacks"),
    ("en", "Iran could set tankers ablaze in Hormuz if attacked"),
    ("en", "India condemns tanker attack off Oman; two Indian sailors missing"),
    ("en", "Iran unveils new sea drone in Persian Gulf drill"),
]
# the border police catching fuel smugglers is left to the older rules, never raised here
SMUGGLERS = ("fa", "۲ شناور خارجی حامل سوخت قاچاق در دریای عمان توقیف شد")


PORT_YES = [
    ("en", "Tanker hit by projectile off Fujairah"), ("en", "Vehicle carrier struck near Khor Fakkan"),
    ("en", "Cargo ship on fire off Sohar"), ("en", "Vessel seized near Jask"), ("en", "Drone strikes tanker near Khasab"),
    ("fa", "نفتکش در نزدیکی فجیره هدف پرتابه قرار گرفت"), ("fa", "اصابت پرتابه به یک کشتی در نزدیکی خورفکان"),
    ("fa", "سازمان دریانوردی انگلیس: یک کشتی در بندر فجیره هدف قرار گرفت"), ("fa", "نفتکش در نزدیکی صحار آتش گرفت"),
]
PORT_NO = [
    ("en", "Fujairah port handles record number of ships"), ("en", "Fujairah hotel fire injures two"), ("en", "Cruise ship arrives in Khasab"),
    ("en", "Tanker hit by lorry in Karachi"), ("en", "Sohar port signs shipping deal"),
    ("fa", "رکورد پهلوگیری کشتی در بندر فجیره"), ("fa", "تیم ملی کشتی در فجیره اردو زد"), ("fa", "آتش‌سوزی هتلی در فجیره"),
    ("fa", "تصادف تریلی خودروبر در جاده فجیره"),
]


def main():
    bad = 0
    for want, cases in ((True, PORT_YES), (False, PORT_NO)):
        for lang, t in cases:
            m = {"ti": t, "lang": lang, "s": "test", "su": "", "rel": .9}
            rel = is_relevant(m)[1]
            sev = classify(dict(m))["sev"]
            if rel != want or (want and sev < 70):
                bad += 1
                print("FAIL port", want, rel, sev, t)
    for want, cases in ((True, YES), (False, NO + [SMUGGLERS])):
        for lang, t in cases:
            m = classify({"ti": t, "lang": lang, "s": "test", "su": "", "rel": .9})
            m.update(t=1, k="x")
            red = m["sev"] >= 70
            if red != want or (want and not (lamps.sea(m) and not lamps.strike(m))):
                bad += 1
                print("FAIL", want, m["sev"], m["flags"], lamps.sea(m), t)
    for f, lang, t in ((told, "fa", "انفجار تانکر سوخت در جاده کرمان"),
                       (sea_drone, "en", "Ukrainian sea drones hit Russian tanker in Black Sea")):
        if f(lang, t):
            bad += 1
            print("FAIL not ours", t)
    m = classify({"ti": "CENTCOM: Forces destroyed an Iranian sea drone suspected of attempting to lay mines in the "
                        "Strait of Hormuz", "lang": "en", "s": "test", "su": "", "rel": .9})
    m.update(t=1, k="x")
    if events(m) or "hormuz_closure" in m["flags"]:
        bad += 1
        print("FAIL sea drone on the panel or read as a closure", m["flags"], events(m))
    n = len(YES) + len(NO) + 4
    print(f"{n - bad}/{n} ok")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
