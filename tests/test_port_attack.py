"""Regression checks: an attack or explosion at a port of the Gulf of Oman gets into the bulletin by the port's name
alone (port_attack.py), and nothing else that names the port does. Run: python3 tests/test_port_attack.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from engine.classify import classify  # noqa: E402
from engine.fronts import gulf_mark  # noqa: E402
from engine.relevance import is_relevant  # noqa: E402

YES = [
    ("en", "Drone attack hits Fujairah oil terminal"), ("en", "Explosion at Fujairah port"), ("en", "Explosions heard in Fujairah"),
    ("en", "Drones strike Fujairah port, fire breaks out"), ("en", "Fujairah oil storage ablaze after drone attack"),
    ("en", "Missile hits port of Sohar"), ("en", "Drone attack on Sohar port"), ("en", "Drone attack on Duqm port"),
    ("en", "US strikes Jask port"), ("en", "Blast at Chabahar port"), ("en", "Fujairah port attacked by drones"),
    ("en", "Explosion heard in Khor Fakkan"), ("en", "Attack on Fujairah refinery"), ("en", "Fujairah rocked by explosions"),
    ("fa", "انفجار در بندر فجیره"), ("fa", "حمله پهپادی به پایانه نفتی فجیره"), ("fa", "شنیده شدن صدای انفجار در فجیره"),
    ("fa", "صدای انفجار در خورفکان شنیده شد"), ("fa", "حمله موشکی به بندر صحار"), ("fa", "انفجار در بندر جاسک"),
    ("fa", "بندر فجیره هدف حمله قرار گرفت"), ("fa", "حمله به بندر دقم"), ("fa", "بندر صلاله هدف حمله پهپادی قرار گرفت"),
]
LIGHT = [("en", "Missile debris falls in Ras Al Khaimah"), ("fa", "سقوط پهپاد در خورفکان")]     # in, not red
NO = [
    ("en", "Fujairah hotel fire injures two"), ("en", "Gas cylinder explosion in Fujairah restaurant"), ("en", "Fire breaks out at Fujairah port"),
    ("en", "Car hits wall in Fujairah"), ("en", "Explosion of colour at Fujairah festival"), ("en", "Dog attack in Fujairah"),
    ("en", "Fujairah strike deal with Sohar port"), ("en", "Controlled explosion at Fujairah port"), ("en", "Fujairah FC attack beats Kalba"),
    ("en", "Port workers strike at Salalah port"), ("en", "Sohar port hits record volumes"), ("en", "Cyclone hits Salalah port"),
    ("en", "Drone show lights up Ras Al Khaimah"), ("en", "Explosion at Karachi port"),
    ("fa", "انفجار کپسول گاز در رستورانی در فجیره"), ("fa", "آتش‌سوزی هتلی در فجیره"), ("fa", "حمله تیم فوتبال فجیره"),
    ("fa", "کاهش ذخایر نفت فجیره"), ("fa", "انفجار کنترل‌شده در بندر فجیره"), ("fa", "احتمال حمله به بندر فجیره"),
    ("fa", "طوفان به بندر صلاله رسید"), ("fa", "انفجار در بندر کراچی"),
]
# one attack told twice joins one story: the same place, whatever the wording
SAME = [("Explosion heard in Khor Fakkan", "صدای انفجار در خورفکان شنیده شد"), ("Explosion at Fujairah port", "انفجار در بندر فجیره"),
        ("Drone attack on Khasab port", "حمله پهپادی به بندر خصب")]

# a ship off one of the small ports is an incident at sea, never an attack on the town
AT_SEA = [("en", "Tanker struck by unknown projectile off Oman's Khasab, UKMTO says"), ("fa", "انفجار ۳ نفتکش در غرب تنگهٔ هرمز و شمال بندر خصب")]


def main():
    bad = 0
    for want, cases in (("red", YES), ("in", LIGHT), ("out", NO)):
        for lang, t in cases:
            m = {"ti": t, "lang": lang, "s": "test", "su": "", "rel": .9}
            rel, sev = is_relevant(m)[1], classify(dict(m))["sev"]
            if rel != (want != "out") or (want == "red") != (rel and sev >= 70):
                bad += 1
                print("FAIL", want, rel, sev, t)
    for en, fa in SAME:
        a, b = gulf_mark(en, "en"), gulf_mark(fa, "fa")
        if not a or not b or a[1] != b[1] or not a[1]:
            bad += 1
            print("FAIL place", a, b, en)
    for lang, t in AT_SEA:
        if gulf_mark(t, lang):
            bad += 1
            print("FAIL at sea", t)
    n = len(AT_SEA) + len(YES) + len(LIGHT) + len(NO) + len(SAME)
    print(f"{n - bad}/{n} ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
