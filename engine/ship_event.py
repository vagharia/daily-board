"""An incident at sea told as done, in any form of sentence: a ship on fire, hit, exploding, sinking or seized
(`told`), and an unmanned boat destroyed (`sea_drone`).

The patterns of classify.py / classify_fa.py read the common forms only ("tanker hit", «نفتکش … آتش گرفت»). Here:

English (a ship: tanker, vessel, ship, freighter, LNG/bulk/cargo carrier, tugboat, dhow…)
  1. ship … catches/caught fire, on fire, ablaze, in flames, bursts into flames, explodes, sinks, hit, struck,
     attacked, targeted, seized, comes under attack, hits a mine;
  2. fire/blaze/explosion on/aboard/engulfs … a ship;
  3. a projectile/missile/drone/mine hits/strikes/explodes near … a ship;
  4. "reports (another) tanker attack/strike", "tanker strike off Oman leaves two missing", "injured in tanker strike";
  5. "tanker reports (an) attack / explosion".
Persian (نفتکش، کشتی، شناور، لنج، یدک‌کش، ناوچه)
  1. «… نفتکش … دچار آتش‌سوزی / حریق / انفجار شد»، «گرفتار / طعمهٔ آتش شد»، «آتش گرفت»، «شعله‌ور شد»، «منفجر شد»، «غرق شد»،
     «هدف (حمله / پرتابه) قرار گرفت»، «مورد حمله قرار گرفت»، «توقیف شد»؛
  2. «آتش‌سوزی / حریق / انفجار / آتش گرفتن / هدف قرار گرفتن … نفتکش»؛
  3. «به نفتکش … حمله شد».

Never: a condition, a threat or a possibility; a count over weeks ("16 vessels hit since Dec 1", «از آغاز جنگ»); a market
or insurance report; words about attacks (condemning, protests, talks, blame); a question. The place must be in the
region (Hormuz, the Gulf, Oman, Iran, Iraq, Saudi Arabia, the Red Sea…), in the headline or the start of the text.
«کشتی» is wrestling too («تیم ملی کشتی»، «کشتی فرنگی»): left out. «تانکر» is mostly a road tanker: left out.
"""
import re

from .util import fa_norm, first_sentences

I = re.I
_NEAR_EN = re.compile(r"\b(hormuz|persian gulf|gulf|oman\w*|iran\w*|irgc|tehran|iraq\w*|basra\w*|saudi\w*|jubail|emirat\w*|uae"
                      r"|fujairah|qatar\w*|kuwait\w*|bahrain\w*|red sea|bab[- ]el|bab[- ]al|houthis?|yemen\w*|ukmto|centcom"
                      r"|jask|sirik|qeshm|bandar abbas|kharg|israel\w*|middle east)\b", I)
_L = "\u0621-\u06FF"


def _fa(*ws):
    return "(?:" + "|".join(fa_norm(w).replace(" ", r"\s*") for w in ws) + ")"


_NEAR_FA = re.compile(_fa("هرمز", "خلیج فارس", "عمان", "ایران", "سپاه", "عراق", "بصره", "عربستان", "امارات", "فجیره", "قطر", "کویت",
                          "بحرین", "دریای سرخ", "باب المندب", "حوثی", "یمن", "سنتکام", "تجارت دریایی", "جاسک", "سیریک", "قشم",
                          "بندرعباس", "خارک", "ارتش", "متخلف", "اسرائیل", "یو کی ام تی او"))

# ports and shores of the Gulf of Oman and Musandam: in a headline about a ship attacked they place it in the region by
# themselves ("Tanker hit by projectile off Fujairah"), with no other name of the Middle East (relevance.py)
_PORT_EN = re.compile(r"\b(?:fujairah|khor ?fakkan|kalba|dibba|sohar|shinas|khasab|musandam|kumzar|jask|chabahar|ras al[- ]khaimah)\b", I)
_PORT_FA = re.compile(r"(?<![" + _L + r"])" + _fa("فجیره", "الفجیره", "خورفکان", "خور فکان", "کلبا", "دبا", "صحار", "شناص", "شیناس", "خصب", "مسندم",
                                                    "کمزار", "جاسک", "چابهار", "راس الخیمه") + r"(?![" + _L + r"])")
_HARM_EN = re.compile(r"\b(?:hit|hits|struck|strikes?|attack(?:s|ed)?|projectiles?|missiles?|drones?|mines?|explosions?|explod\w+|blasts?"
                      r"|on fire|fires? (?:on|aboard|breaks? out)|catch(?:es)? fire|caught fire|ablaze|seiz\w+|boarded|hijack\w+|sinks?|sank|sunk"
                      r"|damaged|distress|targeted|under fire)\b", I)
_HARM_FA = re.compile(r"(?<![" + _L + r"])" + _fa("حمله", "حملات", "اصابت", "پرتابه", "پرتابه ای", "موشک", "پهپاد", "پهپادی", "مین", "انفجار", "منفجر",
                                                    "آتش", "آتش سوزی", "حریق", "توقیف", "ربوده", "غرق", "هدف قرار", "آسیب دید", "آسیب دیدن", "سانحه")
                      + r"(?![" + _L + r"])")


# ------------------------------------------------------------------ English
_SHIP = (r"(?:(?:super)?tankers?|vlccs?|vessels?|ships?|freighters?|bulkers?|tug ?boats?|dhows?|barges?"
         r"|(?:lng|lpg|gas|oil|crude|bulk|cargo|container|(?:car|vehicle)(?: and truck)?) carriers?(?! (?:trucks?|trailers?|lorr))|warships?)")
_END = r"\b(?!['’-])"
# words between the ship and what happened to it: never a new clause
_W = r"(?:(?!(?:as|after|while|amid|and|but|says?|said|attacks?|strikes?|if|when|since|that)\b)[\w'’,-]+\s+)"
_DONE = (r"(?:catch(?:es)? (?:on )?fire|caught fire|on fire|ablaze|in flames|burst(?:s|ing)? into flames|up in flames"
         r"|set (?:on fire|ablaze|alight)|engulfed in|explod(?:es?|ed)|blown up|sinks?|sank|sunk|(?:was |were |been |is |are )?"
         r"(?:hit|struck|attacked|targeted|damaged|seized|boarded|hijacked)|(?:comes?|came) under (?:fire|attack)"
         r"|hits? (?:an? |the )?[‘'\"“]?(?:\w+ )?mines?|str(?:ikes?|uck) (?:an? )?(?:\w+ )?mines?)\b")
_EN = [
    re.compile(r"\b" + _SHIP + _END + r"\s+" + _W + r"{0,8}?[‘'\"“]?" + _DONE, I),
    re.compile(r"\b(?:fires?|blazes?|explosions?|blasts?)\s+(?:\w+\s+){0,2}?(?:on|aboard|on board|engulfs?|engulfed|rips? through"
               r"|ripped through|rocks?|rocked|hits?|damages?)\s+(?:(?!deck\b)[\w-]+\s+){0,4}?" + _SHIP + _END, I),
    re.compile(r"\b(?:projectiles?|missiles?|drones?|rockets?|mines?|blasts?|explosions?)\s+(?:\w+\s+){0,2}?(?:hits?|strikes?|struck"
               r"|explod(?:es?|ed)|lands?|landed|falls?|fell|detonat\w+|damages?|damaged)\s+(?:(?:near|close to|beside|next to"
               r"|alongside)\s+)?(?:[\w-]+\s+){0,4}?" + _SHIP + _END, I),
    re.compile(r"\breports?\s+(?:\w+\s+){0,2}?(?:tanker|vessel|ship)\s+(?:attack|strike|fire|explosion|hit)\b(?!s)", I),
    re.compile(r"\b(?:tanker|vessel|ship)\s+(?:attack|strike|fire|explosion|incident)\s+(?:[\w-]+\s+){0,5}?(?:leaves?|left|kills?"
               r"|killed|injures?|injured|wounds?|causes?|caused|sparks?)\b", I),
    re.compile(r"\b(?:killed|dead|injured|wounded|missing)\s+(?:in|after|by)\s+(?:[\w-]+\s+){0,3}?(?:tanker|vessel|ship)\s+"
               r"(?:attack|strike|fire|explosion|incident)\b(?!s)", I),
    re.compile(r"\b" + _SHIP + _END + r"\s+reports?\s+(?:an?\s+|another\s+|being\s+)?(?:\w+\s+)?(?:attack|attacked|explosion|hit|fire"
               r"|struck)\b", I),
    re.compile(r"\breports?\s+(?:fires?|explosions?|blasts?)\s+(?:on|aboard)\s+(?:[\w-]+\s+){0,4}?" + _SHIP + _END, I),
    re.compile(r"\breports?\s+(?:\w+\s+){0,1}?(?:tanker|vessel|ship)\s+fires\b", I),
]
_NOT_EN = re.compile(
    r"\b(?:over|more than|nearly|almost|some)\s+\d+|\b\d{2,}\s+(?:\w+\s+){0,2}(?:vessels|ships|tankers)\b"
    r"|\b(?:could|may|might|would|will|if|unless|should|threat(?:en\w*|s)?|vow\w*|plans?|planning|ready to|prepar\w*|fears?|feared|risks?"
    r"|avoid\w*|avert\w*|prevent\w*|protect\w*|deter\w*|stop\w*|prices?|futures|brent|bourses?|stocks?|markets?|profits?"
    r"|insur\w*|premiums?|freight rates?|exports?|supply concerns?|condemn\w*|denounc\w*|slams?|reaction|protest\w*"
    r"|delegation|committees?|talks|blam\w+|accus\w*|suspected of|investigat\w*|probe|lawsuit|court|since|record|worst|total"
    r"|tally|so far|incidents|this (?:month|year)|last (?:month|year)|in \w+ (?:weeks|months)|why|how|what|analysis|explainer"
    r"|opinion|drill|exercise|simulat\w*|film|refuse\w*|rescued|anniversary|years? ago)\b|\?", I)

# ------------------------------------------------------------------ an unmanned boat destroyed
_USV = (r"(?:(?:sea|naval|surface|maritime|explosive|suicide|kamikaze|unmanned|uncrewed|mine-?laying)[ -](?:[\w-]+\s+){0,2}?"
        r"(?:drones?|boats?|vessels?|craft|ships?)|drone (?:boats?|vessels?|ships?)|usvs?)\b")
_USV_EN = re.compile(
    r"\b(?:destroy(?:s|ed|ing)?|destruction of|blows? up|blew up|takes? out|took out|taking out|sinks?|sank|str(?:ikes?|uck)|hits?"
    r"|attacks?|attacked|targets?|targeted|disables?|disabled|neutrali[sz]\w+|eliminat\w+|shoots?|shot|fires? on|fired on)\s+"
    r"(?:(?!as\b|after\b|while\b|with\b|by\b)[\w'’-]+\s+){0,5}?" + _USV + r"|\b" + _USV + r"\s+(?:(?!as\b|after\b|while\b)[\w'’-]+\s+){0,4}?"
    r"(?:destroyed|sunk|blown up|taken out|disabled|neutrali[sz]ed)\b", I)
_USV_NOT_EN = re.compile(r"\b(?:could|may|might|would|will|if|plans?|threat(?:en\w*|s)?|unveil\w*|test\w*|drill|exercise|swarms?|ukrain\w*"
                         r"|russia\w*|black sea|how|why|what|analysis)\b|\?", I)
_USV_NAME_FA = _fa("پهپاد دریایی", "پهپادهای دریایی", "پهپاد های دریایی", "قایق بدون سرنشین", "قایق های بدون سرنشین", "قایق پهپادی",
                   "شناور بدون سرنشین", "شناورهای بدون سرنشین", "شناور های بدون سرنشین", "شناور سطحی بدون سرنشین",
                   "کشتی بدون سرنشین", "شمپاد")
_USV_ACT_FA = _fa("انهدام", "منهدم", "نابود", "نابودی", "هدف قرار", "غرق", "شکار", "از کار انداخت", "منفجر", "حمله به", "سرنگون")
_G = r"(?:(?![.؛!؟?:])\S+\s+)"
_USV_FA = re.compile(_USV_ACT_FA + r"\s*" + _G + r"{0,5}?" + _USV_NAME_FA + "|" + _USV_NAME_FA + r"\s*" + _G + r"{0,16}?" + _USV_ACT_FA)
_USV_NOT_FA = re.compile(r"^\W*" + _fa("تصاویر", "تصاویری", "فیلم", "ویدیو", "ویدئو", "ببینید") + "|" + _fa("اگر", "در صورت", "ممکن", "احتمال", "رونمایی", "آزمایش", "رزمایش", "اوکراین", "روسیه", "دریای سیاه", "خواهد",
                             "خواهند", "تهدید") + "|[؟?]")

# ------------------------------------------------------------------ Persian
# «کشتی» the ship, not the sport
_SHIP_FA = (r"(?<![" + _L + r"])(?:" + _fa("ابرنفتکش", "ابر نفتکش", "نفتکش", "نفت کش", "شناور", "لنج", "یدک کش", "ناوچه", "گازبر")
            + r"|(?<!تیم )(?<!ملی )(?<!فدراسیون )(?<!مسابقات )(?<!جام )" + fa_norm("کشتی")
            + r"(?!\s*(?:" + fa_norm("آزاد|فرنگی|گیر|کج|ساحلی|پهلوانی|ایران|جهان|المپیک") + r")))(?:\s*(?:ها|های|هایی|ی))?(?![" + _L + r"])")
# «خودروبر» is a ship at sea and a trailer on the road: a ship only where the headline speaks of the sea and of no road
_CAR_FA = re.compile(r"(?<![" + _L + r"])(?<!" + fa_norm("کشتی") + r" )(?<!" + fa_norm("شناور") + r" )" + fa_norm("خودروبر")
                     + r"(?=(?:\s*(?:ها|های|هایی|ی))?(?![" + _L + r"]))")
_CAR_SEA_FA = re.compile(r"(?<![" + _L + r"])" + _fa("هرمز", "دریای", "دریا", "خلیج فارس", "خلیج عدن", "باب المندب", "فجیره", "خورفکان", "مایل دریایی",
                                                       "مایلی", "سواحل", "آب های", "دریانوردی", "تجارت دریایی", "یو کی ام تی او", "خدمه", "ملوان")
                         + r"(?![" + _L + r"])")
_CAR_ROAD_FA = re.compile(r"(?<![" + _L + r"])" + _fa("تریلی", "تریلر", "کامیون", "جاده", "محور", "آزادراه", "بزرگراه", "اتوبان", "تصادف", "واژگونی",
                                                        "واژگون", "راننده", "پلیس راه", "گردنه", "کیلومتر"))


def car_ship_fa(t):
    """«خودروبر» at sea told as «کشتی خودروبر»; on the road left as it is (t: normalised with fa_norm)."""
    if "خودروبر" in t and _CAR_SEA_FA.search(t) and not _CAR_ROAD_FA.search(t):
        return _CAR_FA.sub(fa_norm("کشتی") + " " + fa_norm("خودروبر"), t)
    return t


_GS = r"(?:(?![.؛!؟?:/])\S+\s+)"
_DONE_FA = ("(?:" + _fa("دچار", "گرفتار", "طعمه", "در") + r"\s*(?:\S+\s+){0,1}?" + _fa("آتش سوزی", "آتش", "حریق", "انفجار")
            + r"(?:\s*(?:مهیب|گسترده|شدید))?\s*" + _fa("شده اند", "شده است", "شدند", "شد", "سوخت", "می سوزد") + "|"
            + _fa("آتش گرفته اند", "آتش گرفته است", "آتش گرفتند", "آتش گرفت", "به آتش کشیده شد", "شعله ور شدند", "شعله ور شد",
                  "منفجر شدند", "منفجر شد", "غرق شدند", "غرق شد", "آسیب دیدند", "آسیب دید", "توقیف شدند", "توقیف شد",
                  "مین خوردند", "مین خورد") + "|"
            + r"(?:هدف|مورد)\s*(?:" + _fa("حمله", "حملات", "اصابت", "هدف", "پرتابه ای", "پرتابه", "موشک", "پهپاد") + r"\s*)?(?:\S+\s+){0,2}?"
            + r"قرار\s*(?:گرفتند|گرفته|گرفت))(?![" + _L + r"])")
_FA_RX = [
    re.compile(_SHIP_FA + r"\s+" + _GS + r"{0,12}?" + _DONE_FA),
    re.compile(r"(?<![" + _L + r"])" + _fa("آتش سوزی", "حریق", "انفجار", "آتش گرفتن", "شعله ور شدن", "هدف قرار گرفتن", "غرق شدن",
                                             "منفجر شدن", "مورد حمله قرار گرفتن")
               + r"\s+(?:" + _fa("در", "یک", "دو", "سه", "چهار", "پنج", "شش", "چند", "سومین", "دومین", "چهارمین", "پنجمین")
               + r"\s+|\d+\s+(?:فروند\s+)?){0,2}" + _SHIP_FA),
    re.compile(r"(?<![" + _L + r"])به\s+(?:(?:یک|دو|سه)\s+)?" + _SHIP_FA + r"\s+" + _GS + r"{0,6}?حمله\s*(?:شد|کردند|کرد)(?![" + _L + r"])"),
]
_NOT_FA = re.compile(r"(?<![" + _L + r"])" + _fa(
    "اگر", "در صورت", "چنانچه", "ممکن", "احتمال", "احتمالا", "تهدید", "هشدار", "خواهد", "خواهند", "نخواهد", "نباید", "قصد", "طرح",
    "جلوگیری", "قیمت", "بازار", "بورس", "بیمه", "صادرات", "محکوم", "محکومیت", "واکنش", "انتقاد", "تجمع", "اعتراض", "هیئت", "تحلیل",
    "چرا", "آیا", "چگونه", "سالگرد", "سال گذشته", "رزمایش", "تمرین", "از آغاز جنگ", "از ابتدای", "از زمان", "در کمتر از", "در فاصله",
    "طی یک ماه", "رکورد", "مجموع", "روز در", "روایت", "مستند", "ساخت", "نقش", "پس از", "پیش از") + r"|[؟?]|(?<!\d)\d{2,}\s*(?:فروند\s*)?" + _fa("کشتی", "نفتکش", "شناور")
                     + r"|^\W*" + _fa("تصاویر", "تصاویری", "فیلم", "ویدیو", "ویدئو", "ببینید")
                     # border police catching fuel smugglers: no incident of the war
                     + r"|" + _fa("سوخت قاچاق", "قاچاق سوخت", "کالای قاچاق") + r".{0,60}" + _fa("توقیف"))
# a reply shown with the post it answers: only the reply's own words
_REPLY = re.compile(r"\s*\((?:" + fa_norm("در ادامهٔ") + r"|following):.*$")


def near_port(lang, title):
    """A headline about a ship attacked, on fire or seized that names a port or shore of the Gulf of Oman: news of the
    region even when nothing else in it says where (relevance.py). How serious it is, classify.py decides."""
    if lang == "fa":
        t = car_ship_fa(_REPLY.sub("", fa_norm(title or "")))
        return bool(_PORT_FA.search(t) and re.search(_SHIP_FA, t) and _HARM_FA.search(t))
    t = _REPLY.sub("", title or "")
    return bool(_PORT_EN.search(t) and re.search(r"\b" + _SHIP + r"\b", t, I) and _HARM_EN.search(t))


def told(lang, title, summary=""):
    """Whether a headline tells an incident at sea in the region as done (see the module doc)."""
    if lang == "fa":
        t = car_ship_fa(_REPLY.sub("", fa_norm(title or "")))
        if not re.search(_SHIP_FA, t) or _NOT_FA.search(t) \
                or not (_NEAR_FA.search(t + " " + fa_norm(first_sentences(summary or "", 220))) or _PORT_FA.search(t)):
            return False
        return any(rx.search(t) for rx in _FA_RX)
    t = _REPLY.sub("", title or "")
    if not re.search(r"\b" + _SHIP + r"\b", t, I) or _NOT_EN.search(t) \
            or not (_NEAR_EN.search(t + " " + first_sentences(summary or "", 220)) or _PORT_EN.search(t)):
        return False
    return any(rx.search(t) for rx in _EN)


def sea_drone(lang, title, summary=""):
    """Whether a headline tells an unmanned boat destroyed or struck, as done, in the region."""
    if lang == "fa":
        t = _REPLY.sub("", fa_norm(title or ""))
        return bool(_USV_FA.search(t) and not _USV_NOT_FA.search(t)
                    and _NEAR_FA.search(t + " " + fa_norm(first_sentences(summary or "", 220))))
    t = _REPLY.sub("", title or "")
    return bool(_USV_EN.search(t) and not _USV_NOT_EN.search(t)
                and _NEAR_EN.search(t + " " + first_sentences(summary or "", 220)))
