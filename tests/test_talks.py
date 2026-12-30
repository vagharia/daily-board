"""Regression checks: talks count only when Iran and America (or Israel) are the two who talk (deesc._parties), and only
when they took place. Run: python3 tests/test_talks.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import deesc  # noqa: E402

n = bad = 0


def g(lang, ti, rel=0.9):
    return deesc.grade(lang, ti, "", rel=rel) or {"stage": 0, "flags": set(), "direct": False, "sev": 0}


def check(want, lang, ti):
    global n, bad
    n += 1
    r = g(lang, ti)
    got = "talks_held" in r["flags"]
    if got != want:
        bad += 1
        print("FAIL", want, r["stage"], r["conf"], r["direct"], r["sev"], "|", ti)


# Iran and the other side really talk
for ti in ("Araghchi met Witkoff in Muscat", "Witkoff held talks with Araghchi in Doha", "Vance speaks with Ghalibaf by phone",
           "Third round of talks between Iran and US concluded, Araghchi says", "Iran, US hold talks in Muscat, White House says",
           "Trump spoke with Pezeshkian", "Iranian and American delegations met in Islamabad, Baghaei says",
           "Iran-US talks held in Geneva, Araghchi says", "Vance meets Iranian foreign minister Araghchi in Islamabad",
           "White House: Witkoff met with Iran's foreign minister in Oman"):
    check(True, "en", ti)
for ti in ("عراقچی و ویتکاف در مسقط دیدار کردند", "عراقچی با ویتکاف در مسقط گفتگو کرد", "دیدار عراقچی با ویتکاف در مسقط برگزار شد",
           "بقائی: دور سوم مذاکرات ایران و آمریکا در مسقط برگزار شد", "قالیباف و ونس در اسلام‌آباد گفت‌وگو کردند",
           "کاخ سفید: ونس با عراقچی دیدار کرد", "بقائی: مذاکرات ایران با آمریکا در ژنو پایان یافت"):
    check(True, "fa", ti)
# others talk about Iran, a feature, or nothing took place yet
for ti in ("Israel national security adviser to meet US VP Vance on Iran: source",
           "'The Iranians fold, Shalom never does': Meet the Jewish architect behind Trump's ballroom",
           "Vance met Israeli national security adviser on Iran war", "Trump and Netanyahu held talks on Iran",
           "Netanyahu speaks with Trump about Iranian threat", "Eisenkot says Trump meet focused on Iranian nukes",
           "Rubio met Qatari prime minister to discuss Iran", "Araghchi met Qatari prime minister", "Vance to meet Araghchi in Islamabad",
           "Trump spoke with Putin after Iran strikes", "Vance meets Israeli security chief as Trump weighs next move in Iran",
           "Meet the envoy: Witkoff, the man who talks to Iran", "Trump met Saudi crown prince over Iran war"):
    check(False, "en", ti)
for ti in ("ونس با مشاور امنیت ملی اسرائیل درباره ایران دیدار کرد", "ترامپ و نتانیاهو درباره ایران گفتگو کردند",
           "نتانیاهو با ترامپ در مورد جنگ با ایران گفت‌وگو کرد", "روبیو با وزیر خارجه قطر درباره ایران دیدار کرد",
           "عراقچی با وزیر خارجه عمان دیدار کرد", "دیدار سه ساعته ونس با مشاور امنیت ملی اسرائیل درباره ادامه جنگ با ایران انجام شد",
           "ونس با عراقچی دیدار خواهد کرد"):
    check(False, "fa", ti)
# a ceasefire or a deal keeps its rules
for lang, ti, fl in (("en", "Iran and US agree to ceasefire, Trump says", "deesc_event"), ("fa", "ترامپ: ایران و آمریکا به توافق آتش‌بس رسیدند", "deesc_event"),
                     ("en", "Trump: ceasefire with Iran takes effect", "ceasefire_on")):
    n += 1
    if fl not in g(lang, ti)["flags"]:
        bad += 1
        print("FAIL", fl, g(lang, ti), ti)
print(f"{n - bad}/{n} ok")
sys.exit(1 if bad else 0)
