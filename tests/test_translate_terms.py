"""Regression checks: war terms and reversed headlines in the Persian translation (translate.py), with the wrong
translations seen on 28-30 December 2026. Run: python3 tests/test_translate_terms.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine.translate import _pre, fix_terms, stale  # noqa: E402

n = bad = 0


def eq(got, want, what=""):
    global n, bad
    n += 1
    if got != want:
        bad += 1
        print("FAIL", what, "\n  got ", got, "\n  want", want)


for src, out, want in (
    ("Iran’s navy says 'violating' oil tanker struck naval mine while transiting Hormuz",
     "نیروی دریایی ایران می‌گوید نفتکش «متخلف» هنگام عبور از هرمز با مین نیروی دریایی ارتش برخورد کرد",
     "نیروی دریایی ایران می‌گوید نفتکش «متخلف» هنگام عبور از هرمز با مین دریایی برخورد کرد"),
    ("Tanker struck by unknown projectile off Saudi Arabia", "اصابت گلوله ناشناس به نفتکش در نزدیکی عربستان",
     "اصابت پرتابه ناشناس به نفتکش در نزدیکی عربستان"),
    ("Projectile and gunfire hit boat", "گلوله به قایق خورد", "گلوله به قایق خورد"),
    ("Two killed by bullets in Baghdad", "دو نفر با گلوله کشته شدند", "دو نفر با گلوله کشته شدند"),
    ("Drone attack kills Indian seafarer in Strait of Hormuz", "حمله هواپیمای بدون سرنشین یک دریانورد هندی را در تنگه هرمز کشت",
     "حمله پهپادی یک دریانورد هندی را در تنگه هرمز کشت"),
    ("Cuba had received drones from Iran", "کوبا هواپیماهای بدون سرنشین از ایران دریافت کرده است", "کوبا پهپادها از ایران دریافت کرده است"),
    ("US hits Iranian drones", "آمریکا هواپیماهای بدون سرنشین ایرانی را زد", "آمریکا پهپادهای ایرانی را زد"),
    ("Iran war live: Trump says Tehran ‘desperate’ for deal", "ترامپ می‌گوید تهران از توافق «ناامید» است",
     "ترامپ می‌گوید تهران «به‌شدت خواهان» توافق است"),
    ("Trump says Iran ‘desperate’ for war to end", "ترامپ می‌گوید ایران «ناامید» از پایان جنگ است",
     "ترامپ می‌گوید ایران «به‌شدت خواهان» پایان جنگ است"),
    ("US attack on Cuba shows ‘desperation’ to end war on Iran", "حمله آمریکا به کوبا نشان دهنده «یأس» برای پایان دادن به جنگ است",
     "حمله آمریکا به کوبا نشان دهنده «استیصال» برای پایان دادن به جنگ است"),
    ("Qatari Gas Transport company confirms tanker hit in Strait of Hormuz Monday",
     "شرکت حمل و نقل گاز قطر روز دوشنبه سقوط نفتکش در تنگه هرمز را تایید کرد",
     "شرکت حمل و نقل گاز قطر روز دوشنبه اصابت به نفتکش در تنگه هرمز را تایید کرد"),
    ("UK maritime agency: Tanker struck in Persian Gulf, all crew safe after fire extinguished",
     "آژانس دریانوردی انگلیس: نفتکش در خلیج فارس سقوط کرد، همه خدمه سالم هستند",
     "آژانس دریانوردی انگلیس: نفتکش در خلیج فارس هدف قرار گرفت، همه خدمه سالم هستند"),
    ("UKMTO: Tanker struck by 'unknown projectile' in Hormuz", 'UKMTO: نفتکش در هرمز با "پرتابه ناشناخته" اصابت کرد',
     'UKMTO: نفتکش در هرمز هدف "پرتابه ناشناخته" قرار گرفت'),
    ("Oil falls after tanker hit in Hormuz", "سقوط نفت پس از حمله به نفتکش", "سقوط نفت پس از حمله به نفتکش"),
    ("Drone crashes near ship hit in Hormuz", "سقوط کشتی", "سقوط کشتی"),
    ("Families desperate, hope fades", "خانواده‌ها ناامید هستند", "خانواده‌ها ناامید هستند"),
):
    eq(fix_terms(src, out, "fa"), want, src)
    eq(fix_terms(src, fix_terms(src, out, "fa"), "fa"), want, "twice: " + src)

for src, want in (
    ("Tanker attacked off Iraq, another in Hormuz: UKMTO", "UKMTO says: Tanker was attacked off the coast of Iraq, another in Hormuz"),
    ("Two oil tankers struck near Oman", "Two oil tankers were struck near Oman"),
    ("Tanker struck by projectile catches fire", "Tanker struck by projectile catches fire"),
    ("Families of sailors on ship hit in Hormuz speak", "Families of sailors on ship hit in Hormuz speak"),
    ("US ships struck Iranian boats", "US ships struck Iranian boats"),
    ("Tanker hit naval mine in Hormuz", "Tanker hit sea mine in Hormuz"),
    ("Trump says Iran ‘desperate’ for war to end", "Trump says Iran extremely eager for war to end"),
):
    eq(_pre(src, "en"), want, "pre")
eq(stale("Tanker attacked off Iraq, another in Hormuz: UKMTO", "UKMTO می‌گوید: نفتکش به سمت عراق و دیگری در هرمز حمله کرد"), True, "reversed")
eq(stale("Tanker attacked off Iraq, another in Hormuz, UKMTO says", "یک نفتکش در نزدیکی عراق و دیگری در هرمز مورد حمله قرار گرفت"), False, "right")
print(f"{n - bad}/{n} ok")
sys.exit(1 if bad else 0)
