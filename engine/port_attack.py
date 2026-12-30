"""An attack or explosion at a port of the Gulf of Oman or its shores, told by the port's name alone.

"Drone attack hits Fujairah oil terminal", «انفجار در بندر فجیره»: nothing else in the headline says where, so
relevance.py used to drop it before it was scored. told() only lets such a report in; how serious it is and which
story it joins stay with the Gulf Arab front's rules (classify.py, fronts.gulf_mark). A ship attacked near one of
these ports is ship_event.near_port.

Let in: a weapon (drone, missile, projectile, air strike) that hit, fell or was shot down there; an attack on the
port, terminal, tanks or refinery; an explosion at one of these, or explosions heard in the city. Left out: a plain
fire, a gas cylinder, a hotel or restaurant, a controlled blast, a plan, threat or condition, reactions, markets, sport,
labour strikes and storms."""
import re

from .strike_sense import calm_en, calm_fa
from .util import fa_norm

I = re.I
_L = "\u0621-\u06FF"


def _fa(*ws):
    return (r"(?<![" + _L + r"])(?:" + "|".join(fa_norm(w).replace(" ", r"\s*") for w in ws) + r")(?![" + _L + r"])")


# ------------------------------------------------------------------ English
_PLACE = (r"(?:fujairah|khor ?fakkan|kalba|dibba|sohar|shinas|duqm|ras markaz|salalah|khasab|musandam|jask|chabahar"
          r"|ras al[- ]khaimah)")
_SITE = (r"(?:ports?|harbou?r|terminals?|jetty|docks?|berths?|oil (?:storage|tanks?|facilit\w+|sites?|hub|zone|depots?|installations?)"
         r"|fuel (?:storage|tanks?|depots?)|storage (?:tanks?|facilit\w+|site)|tank farm|refiner(?:y|ies)|pipeline|naval base|airport)")
_WEAPON = r"(?:drones?|uavs?|(?:ballistic |cruise )?missiles?|rockets?|projectiles?|air ?strikes?|air raids?)"
_W = r"(?:(?!(?:as|after|while|amid|and|but|says?|said|when|since|that)\b)[\w'’,-]+\s+)"      # never a new clause
_EN = [re.compile(x, I) for x in (
    # a weapon and what it did, and the place in the same clause
    r"\b" + _WEAPON + r"\s+" + _W + r"{0,3}?(?:hits?|strikes?|struck|attacks?|attacked|targets?|targeted|falls?|fell|lands?|landed"
    r"|crash(?:es|ed)?|explod\w+|debris|(?:was |were )?(?:intercepted|downed|shot down))\b[^.;:?]{0,60}\b" + _PLACE + r"\b",
    r"\b" + _WEAPON + r"\s+(?:attacks?|strikes?|barrage)\b[^.;:?]{0,60}\b" + _PLACE + r"\b",
    r"\b" + _PLACE + r"\b[^.;:?]{0,50}\b(?:hit|struck|attacked|targeted|damaged|ablaze|on fire)\s+(?:by|in|after)\s+" + _W + r"{0,3}?"
    + _WEAPON + r"\b",
    r"\b(?:intercept(?:s|ed)?|shoots? down|shot down|downs?|downed)\s+" + _W + r"{0,4}?" + _WEAPON + r"\s+(?:over|near|off|above)\s+"
    + _W + r"{0,3}?" + _PLACE + r"\b",
    # an attack on the port or the terminal
    r"\b(?:attacks?|air ?strikes?|strikes?|raids?|sabotage)\s+(?:on|against|targeting)\s+" + _W + r"{0,3}?" + _PLACE
    + r"(?:['’]s)?\s+(?:\w+\s+){0,2}?" + _SITE + r"\b",
    r"\b(?:attacks?|air ?strikes?|strikes?|raids?|sabotage)\s+(?:on|against|targeting)\s+" + _W + r"{0,3}?" + _SITE + r"\s+(?:in|at|of|near)\s+"
    + _PLACE + r"\b",
    r"\b(?:attacks|attacked|strikes|struck|bombs|bombed|hits?|targets|targeted)\s+" + _W + r"{0,2}?" + _PLACE + r"(?:['’]s)?\s+(?:\w+\s+){0,2}?"
    + _SITE + r"\b",
    r"\b" + _PLACE + r"(?:['’]s)?\s+(?:\w+\s+){0,2}?" + _SITE + r"\s+(?:(?:was|were|is|comes?|came|has been)\s+)?(?:attacked|bombed|struck|hit"
    r"|targeted|under attack)\b",
    # an explosion there: at the port or terminal, or heard in the city
    r"\b(?:explosions?|blasts?)\s+" + _W + r"{0,4}?" + _PLACE + r"(?:['’]s)?\s+(?:\w+\s+){0,2}?" + _SITE + r"\b",
    r"\b(?:explosions?|blasts?)\s+" + _W + r"{0,4}?" + _SITE + r"\s+(?:in|at|of|near)\s+" + _PLACE + r"\b",
    r"\b(?:explosions?|blasts?)\s+(?:(?:was|were|are|is)\s+)?(?:heard|reported|rocks?|rocked|shakes?|shook)\s+" + _W + r"{0,4}?" + _PLACE + r"\b",
    r"\b" + _PLACE + r"\b\s+(?:\w+\s+){0,3}?(?:rocked|shaken|hit) by\s+(?:\w+\s+){0,2}?(?:explosions?|blasts?)\b",
)]
_NOT_EN = re.compile(
    r"\b(?:could|may|might|would|will|if|unless|should|threat(?:en\w*|s)?|vow\w*|plans?|planning|warn\w*|fears?|feared|risks?|ready to"
    r"|avoid\w*|avert\w*|prevent\w*|protect\w*|deter\w*|den(?:y|ies|ied)|no (?:attack|explosion|drone|missile)\w*|false|rumou?rs?"
    r"|prices?|futures|stocks?|shares|markets?|profits?|premiums?|insur\w*|condemn\w*|denounc\w*|slams?|solidarity|talks|deal"
    r"|drills?|exercises?|simulat\w*|tests?|tested|unveil\w*|exhibition|show|film|anniversary|years? ago|last (?:month|year)|since|record"
    r"|why|how|what|analysis|explainer|opinion|controlled|planned|scheduled|gas (?:cylinder|canister|leak)\w*|cylinder|fireworks?"
    r"|restaurant|hotel|villa|flat|apartment|kitchen|quarry|vehicle|cars?|workers?|dockers|union|cyclone|storms?|floods?|waves?"
    r"|earthquake|fc|club|football|cricket|cup|match|league|goals?|festival)\b|\?", I)

# ------------------------------------------------------------------ Persian
_P = _fa("فجیره", "الفجیره", "خورفکان", "خور فکان", "کلبا", "دبا", "صحار", "شناص", "شیناس", "دقم", "راس مرکز", "صلاله", "خصب", "مسندم",
         "جاسک", "چابهار", "راس الخیمه")
_S = _fa("بندر", "بندرگاه", "اسکله", "پایانه", "پایانه نفتی", "ترمینال", "مخازن", "مخزن", "انبار نفت", "انبار سوخت", "پالایشگاه", "تاسیسات",
         "تاسیسات نفتی", "خط لوله", "منطقه نفتی", "منطقه صنعتی نفت", "پایگاه دریایی", "فرودگاه")
_ARM = _fa("پهپاد", "پهپادی", "پهپادها", "پهپاد های", "پهپادهای", "موشک", "موشکی", "موشک ها", "موشک های", "پرتابه", "پرتابه ای", "راکت", "راکتی",
           "بمباران", "هوایی")
_G = r"(?:(?![.؛!؟?:])\S+\s+)"
_ATT = _fa("حمله", "حملات", "اصابت", "بمباران")
_BOOM = _fa("انفجار", "انفجارها", "انفجارهایی", "انفجاری", "انفجارهای")
_FA = [re.compile(x) for x in (
    # «حمله پهپادی به … فجیره»، «اصابت موشک به صحار»، «بمباران بندر جاسک»
    _ATT + r"\s+" + _G + r"{0,2}?" + _ARM + r"\s+" + _G + r"{0,6}?" + _P,
    _fa("سقوط", "رهگیری", "انهدام", "سرنگونی") + r"\s+" + _G + r"{0,3}?" + _ARM + r"\s+" + _G + r"{0,5}?" + _P,
    _ARM + r"\s+" + _G + r"{0,8}?" + _P + r"\s+" + _G + r"{0,6}?" + _fa("اصابت کرد", "اصابت کردند", "سقوط کرد", "سقوط کردند", "سرنگون شد",
                                                                    "سرنگون شدند", "رهگیری شد", "رهگیری شدند", "منهدم شد", "منهدم شدند",
                                                                    "هدف قرار داد", "هدف قرار دادند"),
    # «حمله به بندر فجیره»، «بندر صحار هدف حمله قرار گرفت»
    _ATT + r"\s+" + _G + r"{0,3}?" + _S + r"\s+" + _G + r"{0,3}?" + _P,
    _P + r"\s+" + _G + r"{0,4}?" + _fa("هدف", "مورد") + r"\s+" + _G + r"{0,3}?" + r"قرار\s*(?:گرفت|گرفتند|گرفته|داد|دادند)(?![" + _L + r"])",
    # «انفجار در بندر فجیره»، «شنیده شدن صدای انفجار در فجیره»، «صدای انفجار در خورفکان شنیده شد»
    _BOOM + r"\s+" + _G + r"{0,4}?" + _S + r"\s+" + _G + r"{0,3}?" + _P,
    _fa("صدای", "صدا های", "صداهای", "وقوع", "گزارش") + r"\s+" + _G + r"{0,2}?" + _BOOM + r"\s+" + _G + r"{0,4}?" + _P,
    _BOOM + r"\s+" + _G + r"{0,3}?" + _P + r"\s+" + _G + r"{0,3}?" + _fa("شنیده شد", "شنیده شده است", "به گوش رسید", "را لرزاند"),
)]
_NOT_FA = re.compile(_fa(
    "اگر", "در صورت", "چنانچه", "ممکن", "احتمال", "احتمالی", "احتمالا", "تهدید", "هشدار", "خواهد", "خواهند", "نباید", "قصد", "طرح", "جلوگیری",
    "تکذیب", "شایعه", "قیمت", "بازار", "بورس", "سهام", "بیمه", "محکوم", "محکومیت", "واکنش", "انتقاد", "همبستگی", "تحلیل", "چرا", "آیا", "چگونه",
    "سالگرد", "سال گذشته", "ماه گذشته", "از آغاز جنگ", "از زمان", "رزمایش", "تمرین", "آزمایش", "رونمایی", "نمایشگاه", "مستند", "کنترل شده",
    "کنترل شده ای", "برنامه ریزی شده", "کپسول", "گاز شهری", "نشت گاز", "ترقه", "آتش بازی", "رستوران", "رستورانی", "هتل", "هتلی", "منزل",
    "خانه", "معدن", "خودرو", "خودروی", "کارگران", "اعتصاب", "طوفان", "توفان", "سیل", "زلزله", "تیم", "فوتبال", "لیگ", "بازی", "باشگاه", "جشنواره",
    "سوخت قاچاق", "جمعیت", "تقاضا") + r"|[؟?]")


def told(lang, title):
    """Whether a headline tells, as done, an attack or explosion at one of these ports (see the module doc)."""
    if lang == "fa":
        t = calm_fa(fa_norm(title or ""))
        return bool(re.search(_P, t)) and not _NOT_FA.search(t) and any(rx.search(t) for rx in _FA)
    t = title or ""
    if not re.search(r"\b" + _PLACE + r"\b", t, I) or _NOT_EN.search(t):
        return False
    t = calm_en(t)
    return any(rx.search(t) for rx in _EN)
