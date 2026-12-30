"""Regression checks: an attack on a third country (Cuba, Venezuela, Afghanistan…) is no attack of the war (third.py):
never red, no strike or Hormuz lamp, no main-front line; an attack of the war or a threat to Iran in the same headline
stays as it was. Run: python3 tests/test_third.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import lamps  # noqa: E402
from engine.classify import classify  # noqa: E402
from engine.flash import events  # noqa: E402

THIRD = [
    ("en", "Iran says US attack on Cuba aims to conceal its ‘strategic failures’ against Tehran"),
    ("en", "US struck Cuba because it did not achieve quick success in Iran — expert"),
    ("en", "Trump invokes Iran drone precedent to explain attack on Cuba"),
    ("en", "Iran's FM says U.S. attack on Cuba \"illegal, unjustified\""),
    ("en", "Pakistan strikes Afghanistan as Iran and US urge calm"),
    ("en", "US attack on Cuba shows ‘desperation’ to end war on Iran, says Iranian security chief"),
    ("en", "Iran claims 'US defeat on Iran' behind attack on Cuba"),
    ("en", "Iran Urges International Action over US Attacks on Cuba"),
    ("en", "Trump says U.S. struck Cuban military site as Democrats warn of 'illegal war'"),
    ("en", "Two LNG tankers change course away from Florida Straits after US strikes on Cuba, data shows"),
    ("en", "Oil prices edge lower, shaking off US strike on Cuba"),
    ("en", "Havana hit by US air strikes, Iran condemns"),
    ("en", "Cuba strikes put Russia, China and Iran on notice"),
    ("en", "Israel backs US invasion of Venezuela, Iran says"),
    ("fa", "روزنامه پاکستانی: تجاوزگری به کوبا نتیجه استیصال ترامپ از حمله به ایران است"),
    ("fa", "دبیر شورای‌عالی امنیت ملی: آمریکا به کوبا حمله کرد تا اعتبار ازدست‌رفته در جنگ با ایران را برگرداند اما بی‌اعتبارتر شد."),
    ("fa", "ترامپ؛ حمله به کوبا پس از رسوایی حمله به ایران"),
    ("fa", "هانی‌زاده: ترامپ برای جبران شکست در ایران به کوبا حمله کرد"),
    ("fa", "مقام‌های آمریکایی به شبکه سی‌بی‌اس گفته‌اند که چهار انبار در هاوانا، پایتخت کوبا، هدف حمله قرار گرفته‌اند."),
    ("fa", "آمریکا کوبا را بمباران کرد؛ واکنش ایران"),
]
WAR = [  # still an attack of the war (kinetic)
    ("en", "Iran strikes US base in Qatar hours after US attack on Cuba"),
    ("en", "US strikes Iran's Qeshm Island days after strikes on Cuba"),
    ("en", "Explosions heard in Isfahan hours after US attack on Cuba"),
    ("en", "US launches strikes on Iran and Cuba"),
    ("en", "US bombs Cuba and Iran"),
    ("en", "Iran strikes Pakistan with missiles"),
    ("en", "Israel strikes Tehran"),
    ("fa", "حمله آمریکا به ایران و کوبا"),
    ("fa", "حمله هوایی آمریکا به اصفهان چند روز پس از حمله به کوبا"),
    ("fa", "حمله موشکی ایران به پاکستان"),
    ("fa", "سپاه پایگاه آمریکا در قطر را هدف قرار داد؛ دو روز پس از حمله آمریکا به کوبا"),
]
THREAT = [
    ("en", "Trump renews threat to strike Iran’s Pickaxe Mountain after carrying out strikes on Cuba"),
]
KEPT = [  # a ship or a person of a third country is not the country
    ("en", "Pakistan-flagged tanker hit by projectile in Strait of Hormuz"),
    ("en", "US strikes Panama-flagged ship in Strait of Hormuz"),
]


def item(lang, t):
    m = classify({"ti": t, "lang": lang, "s": "test", "su": "", "rel": .9})
    m.update(t=1, k="x")
    return m


def main():
    bad = n = 0
    for lang, t in THIRD:
        m = item(lang, t)
        n += 1
        war = {"kinetic", "maritime_incident", "nuclear_red", "hormuz_closure"} & set(m["flags"])
        if m["sev"] >= 70 or war or lamps.strike(m) or lamps.sea(m) or events(m):
            bad += 1
            print("FAIL third", m["sev"], m["flags"], t)
    for lang, t in WAR + KEPT:
        m = item(lang, t)
        n += 1
        if "third" in m["flags"] or not {"kinetic", "maritime_incident"} & set(m["flags"]):
            bad += 1
            print("FAIL war", m["sev"], m["flags"], t)
    for lang, t in THREAT:
        m = item(lang, t)
        n += 1
        if "third" in m["flags"] or "threat" not in m["flags"]:
            bad += 1
            print("FAIL threat", m["sev"], m["flags"], t)
    print(f"{n - bad}/{n} ok")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
