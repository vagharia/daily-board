"""Headlines that name an attack without telling one: the news is something else (`which` → a name and a severity cap).
Read from the headline only, in its own language, with exact words; never one that also tells an attack of its own.

  smuggled   smuggled fuel seized from vessels («توقیف ۲ شناور حامل ۶۰ هزار لیتر سوخت قاچاق»): border guards' work. A
             tanker, a warning shot, a hit or a fire: not here
  market     the price of oil, gold, shares moved by an attack («قیمت نفت در پی حمله به نفتکش‌ها … افزایش یافت»)
  verdict    a court sentencing, jailing, charging someone for an attack
  complaint  a legal case, a lawsuit, a letter to the Security Council, a complaint to ICAO, the ICJ over attacks
  protest    a protest over attacks, wherever it is held
  parts      what a weapon was made of ("contained Nvidia chips"، «تراشه‌های … در پهپادهای ایران»)
  documents  what documents show of someone killed before ("Assassinated Iranian chemist worked on…")
  history    the Iranian embassy siege of 1980 and the SAS
  inspect    inspecting, or a protocol for, sites bombed before ("bombed nuclear sites inspection")
  weapon     a new weapon, system or technology deployed, unveiled, bought to destroy drones or missiles
  crime      a street crime ("attacked with tear gas", a taxi driver, a knife)
  wreck      a drone shot down before, its wreck found («کشف پهپاد سرنگون‌شده»)
  recap      a count of incidents over weeks ("… Past 250 Incidents")
  profile    "Meet the … architect": a feature about someone
  blame      one side accused of an assassination told before ("Iran accuses Israel of assassinating scientist killed in
             truck explosion"): an accusation, not the attack. Told with the time of the moment ("today", «امروز»,
             «دقایقی پیش») it is still the attack; accused of a strike ("Qatar accuses Iran of attacking a tanker"): not here
  retold     an assassination the report itself dates two days ago or more (`retold`: "… killed in car explosion on Dec. 20"
             in a report of December 30, in the headline or the first sentence of the summary)

Such a report has no event flag, and carries `side_note`: no lamp, no line in the main-front panel, nothing in the index
(classify.py; index.SKIP_FLAGS, lamps._NOT, flash._NOT_NOW)."""
import datetime as dt
import re

from . import vessel
from .scheduled import gregorian, jalali
from .util import fa_norm, to_latin_digits

I = re.I
_L = "ء-ۿ"


def _w(*ws):
    """Whole Persian words or phrases (normalised; a space may be missing)."""
    return r"(?<![" + _L + r"])(?:" + "|".join(fa_norm(x).replace(" ", r"\s*") for x in ws) + r")(?![" + _L + r"])"


def _en(p):
    return re.compile(p, I)


def _fa(p):
    return re.compile(p)


CAP = {"smuggled": 50.0, "market": 52.0, "verdict": 40.0, "complaint": 54.0, "protest": 40.0, "parts": 52.0, "documents": 44.0,
       "history": 22.0, "inspect": 56.0, "weapon": 52.0, "crime": 30.0, "wreck": 56.0, "recap": 56.0, "profile": 22.0,
       "blame": 56.0, "retold": 56.0}

# ------------------------------------------------------------------ words shared by several kinds
_ATTACK_EN = r"(?:attacks?|attacking|strikes?|bombings?|bombing|aggression|shelling|killings?|war crimes?|assault)"
_ATTACK_FA = _w("حمله", "حملات", "حمله به", "تجاوز", "بمباران", "ترور", "جنایت", "جنایات")
_HIT_EN = re.compile(r"\b(?:hit|struck|explod\w+|explosions?|blasts?|blown up|ablaze|on fire|sank|sunk|killed|warning shots?|fired|mines?)\b", I)
_HIT_FA = re.compile(_w("منفجر", "انفجار", "آتش", "آتش گرفت", "اصابت", "هدف قرار", "شلیک", "غرق", "مین", "کشته", "نفتکش", "نفت کش", "سوپرنفتکش"))

# someone killed, of the kind that is assassinated
_WHO_EN = r"(?:scientists?|chemists?|physicists?|engineers?|professors?|experts?|commanders?|generals?|officers?|officials?|leaders?)"
_WHO_FA = _w("دانشمند", "دانشمندان", "شیمیدان", "شیمی دان", "فیزیکدان", "مهندس", "استاد", "استاد دانشگاه", "متخصص", "فرمانده", "فرماندهان", "سردار",
             "مقام", "رهبر")
# the accusation is of an attack told as it happens
_NOW_EN = re.compile(r"\b(?:today|tonight|this (?:morning|evening|afternoon)|moments ago|minutes ago|hours? ago|just now|breaking)\b", I)
_NOW_FA = re.compile(_w("امروز", "امشب", "صبح امروز", "دقایقی پیش", "لحظاتی پیش", "ساعتی پیش", "ساعاتی پیش", "هم اکنون", "فوری"))

# ------------------------------------------------------------------ English
_EN = [
    ("blame", _en(r"\b(?:accus(?:es?|ed|ing)|blam(?:es?|ed|ing))\b[^.;]{0,50}\b(?:of|for|over|in)\b[^.;]{0,25}\bassassinat\w+"
                  r"|\b(?:accus(?:es?|ed|ing)|blam(?:es?|ed|ing))\b[^.;]{0,50}\b(?:of|for|over|in)\s+(?:the\s+)?(?:killings?|murder\w*|deaths?)\b"
                  r"[^.;]{0,40}\b" + _WHO_EN + r"\b")),
    ("smuggled", _en(r"\b(?:seiz\w+|confiscat\w+|impound\w*|detain\w*|intercept\w*)\b[^.;]*\b(?:smuggl\w+|contraband)\b"
                     r"|\b(?:smuggl\w+|contraband)\b[^.;]*\b(?:seiz\w+|confiscat\w+|impound\w*|detain\w*)\b")),
    ("market", _en(r"^\W*(?:(?:brent|wti|global|world|us|asian|european|gulf)\s+){0,2}(?:oil|crude|gold|brent|stocks?|shares|markets?|futures|fuel|gas)"
                   r"(?:\s+(?:crude|futures|prices?|markets?|stocks?|shares)){0,2}\s+(?:\w+\s+){0,2}?(?:rises?|rose|jump\w*|climb\w*|surg\w+|soar\w*"
                   r"|gains?|gained|falls?|fell|drops?|dropped|slips?|slipped|slid\w*|ease[sd]?|steady|steadies|edges?|spikes?|spiked"
                   r"|extends?|settles?|tumbles?|higher|lower)\b")),
    ("verdict", _en(r"\bcourts?\b[^.;]{0,40}\b(?:sentenc\w+|convict\w*|jail\w*|charg\w+|orders?|rules?|acquit\w*)\b[^.;]*\b" + _ATTACK_EN + r"\b"
                    r"|\b(?:sentenced|jailed|convicted|indicted|charged)\b[^.;]{0,60}\b(?:for|over|with|in)\b[^.;]{0,40}\b" + _ATTACK_EN + r"\b")),
    ("complaint", _en(r"\b(?:files?|filed|filing|lodg\w+|submit\w*|builds?|building|prepar\w+|brings?|launch\w*|open\w*)\b[^.;]{0,45}"
                      r"\b(?:complaints?|lawsuits?|legal (?:case|action|proceedings)|case against|suit)\b[^.;]*\b" + _ATTACK_EN + r"\b"
                      r"|\b(?:letter|complain\w*|protest note)\b[^.;]{0,30}\b(?:to|at|with)\b[^.;]{0,15}\b(?:un|u\.n\.|security council|icao|icj"
                      r"|un chief|guterres)\b"
                      r"|\b(?:sues?|sued|lawsuits?)\b[^.;]{0,50}\bover\b[^.;]*\b" + _ATTACK_EN + r"\b")),
    ("protest", _en(r"\b(?:to protest|protest(?:s|ed|ers|ing)?|demonstrat\w+|rall(?:y|ies|ied)|march(?:es|ed)?|sit-in)\b[^.;:]{0,60}"
                    r"\b(?:over|against|at|after|condemning)\b[^.;:]{0,40}\b" + _ATTACK_EN + r"\b")),
    ("parts", _en(r"\b(?:drones?|missiles?|weapons?)\b[^.;:]{0,70}\b(?:contain(?:ed|s)?|used|relied on|built with|powered by|packed with|carried|had)\b"
                  r"[^.;:]{0,40}\b(?:chips?|components?|parts|semiconductors?|electronics|engines?|processors?|nvidia)\b"
                  r"|\b(?:chips?|components?|semiconductors?|electronics)\b[^.;:]{0,30}\b(?:found|discovered|inside|used) in\b[^.;:]{0,30}\b(?:drones?|missiles?)\b")),
    ("documents", _en(r"^\W*(?:assassinated|slain|murdered|late|killed)\s+(?:[\w-]+\s+){0,4}?(?:scientist|chemist|engineer|physicist|commander|general"
                      r"|official|expert|professor)\b[^.;]*\b(?:worked|led|ran|headed|helped|was (?:key|behind|involved)|documents?|files?|reveal\w*)\b")),
    ("history", _en(r"\biranian embassy siege\b|\bembassy siege\b|\boperation nimrod\b|\bleader of the sas\b|\bsas (?:team|raid|hero|veteran)\b")),
    ("inspect", _en(r"\b(?:protocol|inspect\w*|access|iaea|visits?)\b[^.;]{0,60}\b(?:bombed|attacked|struck|damaged|targeted)\s+(?:\w+\s+){0,2}"
                    r"(?:sites?|facilit\w+|plants?)\b|\b(?:bombed|attacked|struck|damaged|targeted)\s+(?:\w+\s+){0,2}(?:sites?|facilit\w+|plants?)\b"
                    r"[^.;]{0,30}\b(?:inspect\w*|protocol|access)\b")),
    ("weapon", _en(r"\b(?:deploys?|deployed|unveil\w*|develop\w*|tests?|tested|buys?|orders?|introduc\w+|adopts?|rolls? out|uses?)\b[^.;:]{0,60}"
                   r"\b(?:tech(?:nology)?|systems?|lasers?|software|ai|interceptors?|weapons?|guns?|cars?)\b[^.;:]{0,30}"
                   r"\b(?:to|for|that can|designed to)\s+(?:\w+\s+)?(?:destroy\w*|down(?:ing)?|shoot\w*|intercept\w*|detect\w*|stop\w*|counter\w*|track\w*|kill\w*)\b"
                   r"[^.;:]{0,25}\b(?:drones?|missiles?|uavs?|rockets?)\b")),
    ("crime", _en(r"\b(?:taxi|bus|cab|delivery|truck) driver\b[^.;:]{0,40}\b(?:attacked|assaulted|beaten|stabbed|sprayed)\b"
                  r"|\b(?:attacked|assaulted|sprayed)\b[^.;:]{0,25}\bwith (?:tear gas|pepper spray|a knife|knives|stones|clubs|bats|an? ax)\b")),
    ("wreck", _en(r"\b(?:finds?|found|discover\w*|recover\w*|retriev\w*|wash(?:es|ed) (?:up|ashore))\b[^.;:]{0,40}\b(?:wreck\w*|remains|debris|downed"
                  r"|crashed|shot-down)\b[^.;:]{0,30}\b(?:drones?|uavs?|aircraft|missiles?)\b"
                  r"|\b(?:wreck\w*|debris|remains) of\b[^.;:]{0,30}\b(?:drones?|uavs?)\b[^.;:]{0,25}\b(?:found|discovered|recovered|washe[sd])\b")),
    ("recap", _en(r"\b(?:past|passes|passed|tops?|topped|reach(?:es|ed)?|total(?:s|led)?|surpass\w*|exceed\w*|over|more than)\s+(?:\w+\s+)?\d{2,}\s+"
                  r"(?:\w+\s+)?(?:incidents|attacks|cases)\b")),
    ("profile", _en(r"(?:^|[:;—–|]\s*)\W*meet\s+(?:the|an?)\s+(?!(?:conditions?|demands?|deadline|terms|need|goal|target|criteria)\b)(?:[\w'’-]+\s+){0,3}?"
                    r"(?:architect|man|woman|men|women|couple|family|designer|artist|chef|billionaire|heiress|lawyer|adviser|advisor|aide|general"
                    r"|founder|tycoon|influencer)\b")),
]

# ------------------------------------------------------------------ Persian
_SEIZE_FA = _w("توقیف", "توقیف شد", "توقیف کرد", "کشف", "ضبط", "کشف و ضبط")
_MARKET_FA = _w("قیمت نفت", "بهای نفت", "نفت برنت", "نفت خام", "قیمت طلا", "بهای طلا", "بازار نفت", "بازارهای جهانی", "بورس", "شاخص بورس", "سهام",
                "قیمت بنزین", "قیمت گاز")
_MOVE_FA = _w("افزایش یافت", "افزایش پیدا کرد", "کاهش یافت", "بالا رفت", "بالا رفتند", "پایین آمد", "جهش کرد", "جهش", "جهش یافت", "صعود کرد", "سقوط کرد",
              "رشد کرد", "افت کرد", "گران شد", "ارزان شد", "رسید", "عبور کرد", "ثابت ماند", "صعودی شد", "نزولی شد", "افزایش داد", "بالا برد")
_FA = [
    ("blame", _fa(r"(?=.*" + _w("متهم کرد", "متهم می کند", "متهم کردند", "متهم کرده", "متهم شد", "مقصر دانست", "مقصر می داند", "مسئول دانست",
                                "مسئول می داند", "مقصر خواند")
                  + r"|.*" + _w("مسئول", "مقصر", "عامل") + r"[^.؛]{0,60}" + _w("دانست", "می داند", "دانستند", "خواند", "معرفی کرد")
                  + r")(?=.*(?:" + _w("ترور") + r"|" + _w("قتل", "کشتن", "کشته شدن") + r"\s*(?:\S+\s+){0,2}?"
                  + _WHO_FA + r"))")),
    ("smuggled", _fa(r"(?=.*" + _SEIZE_FA + r")(?=.*" + _w("قاچاق", "سوخت قاچاق", "قاچاق سوخت") + r")")),
    ("market", _fa(r"^\W*(?:\S+\s+){0,2}?" + _MARKET_FA + r"(?=.*" + _MOVE_FA + r")")),
    ("verdict", _fa(r"(?=.*" + _w("دادگاه", "دادگاهی", "دادستان", "دادستانی", "قاضی") + r")(?=.*" + _w("محکوم", "محکوم کرد", "محکوم شد", "محکوم شدند", "حبس",
                                                                                              "زندان", "حکم", "کیفرخواست", "تبرئه") + r")")),
    ("complaint", _fa(r"(?=.*" + _w("شکایت", "شکایت کرد", "پرونده حقوقی", "پیگیری حقوقی", "اقامه دعوا", "دادخواست", "دادخواهی", "نامه به شورای امنیت",
                                    "نامه به دبیرکل", "نامه به سازمان ملل", "نامه اعتراضی", "یادداشت اعتراض") + r")(?=.*" + _ATTACK_FA + r")")),
    ("protest", _fa(_w("تجمع", "تجمع اعتراضی", "تظاهرات", "راهپیمایی", "اعتراض", "اعتراضات", "معترضان") + r"[^.؛:]{0,60}" + _ATTACK_FA)),
    ("parts", _fa(r"(?=.*" + _w("تراشه", "تراشه ها", "تراشه های", "ریزتراشه", "نیمه رسانا", "قطعات", "انویدیا") + r")(?=.*"
                  + _w("پهپاد", "پهپادها", "پهپادهای", "موشک", "موشک ها", "موشک های") + r")")),
    ("documents", _fa(r"^\W*(?:\S+\s+){0,2}?" + _w("دانشمند", "شیمیدان", "شیمی دان", "مهندس", "فیزیکدان", "فرمانده") + r"\s*(?:\S+\s+){0,3}?"
                      + _w("ترورشده", "ترور شده", "کشته شده") + r"(?=.*" + _w("اسناد", "سند", "مدارک", "کار می کرد", "نقش داشت", "همکاری داشت") + r")")),
    ("history", _fa(_w("محاصره سفارت ایران", "گروگان گیری سفارت ایران", "اشغال سفارت ایران در لندن"))),
    ("inspect", _fa(r"(?=.*" + _w("بازرسی", "پروتکل", "بازدید", "دسترسی", "بازرسان") + r")(?=.*(?:" + _w("سایت", "سایت ها", "سایت های", "تاسیسات", "مراکز",
                    "مکان های", "اماکن") + r")\s*(?:\S+\s+){0,2}?" + _w("بمباران شده", "آسیب دیده", "هدف قرار گرفته", "مورد حمله قرار گرفته", "مورد حمله") + r")")),
    ("weapon", _fa(r"(?=.*" + _w("رونمایی", "رونمایی کرد", "توسعه داد", "آزمایش کرد", "به کار گرفت", "به کارگیری", "مستقر کرد", "خرید") + r")(?=.*"
                   + _w("سامانه", "سامانه ای", "فناوری", "لیزر", "لیزری", "سیستم", "نرم افزار", "هوش مصنوعی") + r"[^.؛:]{0,40}"
                   + _w("نابودی", "نابود کردن", "انهدام", "رهگیری", "شناسایی", "مقابله با", "ضد", "سرنگونی") + r"[^.؛:]{0,20}"
                   + _w("پهپاد", "پهپادها", "پهپادهای", "موشک", "موشک ها", "پهپادی") + r")")),
    ("crime", _fa(r"(?:" + _w("راننده تاکسی", "راننده اتوبوس", "راننده کامیون") + r")[^.؛:]{0,50}" + _w("حمله", "مورد حمله", "کتک", "چاقو", "گاز اشک آور")
                  + r"|" + _w("حمله با", "حمله") + r"[^.؛:]{0,20}" + _w("با گاز اشک آور", "با چاقو", "با سنگ", "با اسپری فلفل", "با قمه"))),
    ("wreck", _fa(_w("کشف", "پیدا شدن", "یافتن", "پیدا شد", "کشف شد", "کشف لاشه", "کشف بقایای") + r"\s*(?:\S+\s+){0,3}?"
                  + _w("پهپاد", "پهپادهای", "هواپیما", "موشک") + r"\s*(?:\S+\s+){0,3}?"
                  + _w("سرنگون شده", "ساقط شده", "سقوط کرده", "سانحه دیده", "منهدم شده")
                  + r"|" + _w("لاشه", "بقایای") + r"\s*(?:\S+\s+){0,3}?" + _w("پهپاد", "پهپادی") + r"[^.؛:]{0,40}" + _w("کشف", "کشف شد", "پیدا شد", "یافت شد"))),
    ("recap", _fa(_w("شمار", "تعداد", "مجموع") + r"[^.؛:]{0,40}" + _w("حوادث دریایی", "حملات دریایی", "حوادث", "رویدادهای دریایی")
                  + r"[^.؛:]{0,25}\d{2,}[^.؛:]{0,15}" + _w("رسید", "گذشت", "عبور کرد"))),
]
# an attack told as it happens in the same headline: another clause ("… ; new strikes hit Tehran") keeps its score
_CLAUSE = re.compile(r"\s*[;؛]\s*|\s+/\s+|\.\s+")
_VIOLENT_EN = re.compile(r"\b(?:storm\w*|torch\w*|set (?:fire|ablaze)|burn(?:ed|t)?|clash\w*|killed|shot|wounded|injured|ransack\w*)\b", I)
_VIOLENT_FA = re.compile(_w("کشته", "زخمی", "درگیری", "به آتش", "آتش زدند", "هجوم", "یورش", "تیراندازی", "اشغال"))
# these kinds need the words of a hit, a fire or a tanker absent
_NO_HIT = {"smuggled"}


def which(lang, title):
    """(name, cap) of a headline that names an attack but tells something else, or None."""
    fa = lang == "fa"
    t = to_latin_digits(fa_norm(title or "")) if fa else re.sub(r"[‘’“”\"]", "", title or "")
    parts = [p for p in _CLAUSE.split(t.strip()) if p]
    if not parts:
        return None
    t = parts[0]
    for name, rx in (_FA if fa else _EN):
        if not rx.search(t):
            continue
        if name == "protest" and (_VIOLENT_FA if fa else _VIOLENT_EN).search(t):
            continue                                 # a protest turned violent is an event of its own
        if name == "blame" and (_NOW_FA if fa else _NOW_EN).search(t):
            continue                                 # accused on the spot: the first word of the attack itself
        if name in _NO_HIT and ((_HIT_FA if fa else _HIT_EN).search(t) or re.search(r"\btankers?\b", t, I)):
            continue
        return name, CAP[name]
    return None



# ------------------------------------------------------------------ an assassination of an earlier day
RETOLD_DAYS = 2                                      # by the date alone, so never yesterday's (time zones)
_MURDER_EN = _en(r"\bassassinat\w+|\bcar bomb\w*|\bkill\w*\b[^.;]{0,40}\b" + _WHO_EN + r"\b|\b" + _WHO_EN + r"\b[^.;]{0,30}\bkilled\b")
_MURDER_FA = _fa(_w("ترور") + r"|" + _w("قتل", "کشتن", "کشته شدن") + r"\s*(?:\S+\s+){0,2}?" + _WHO_FA)
_MON = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_MON_EN = (r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?"
           r"|dec(?:ember)?)")
_DAY_EN = re.compile(r"\b" + _MON_EN + r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b|\b(\d{1,2})(?:st|nd|rd|th)?\s+" + _MON_EN + r"\b", I)
_AGAIN_EN = re.compile(r"\b(?:new|another|fresh|again|latest)\b", I)
_AGAIN_FA = re.compile(_w("جدید", "تازه", "دوباره", "دیگر", "بار دیگر"))

# the date of what the one killed had done ("commander who helped abduct troops on October 7"), or of 7 October itself
_WHO_DID_EN = re.compile(r"\b(?:who|whose|which|that)\b(?!\s+(?:was|were|had been|died)\b)[^,.;]*$", I)
_OCT7 = re.compile(r"\boct(?:ober)?\.?\s+7(?!\d)|(?<!\d)7(?:th)?\s+(?:october|" + fa_norm("اکتبر") + r")", I)


def _day(fa, x, now):
    """The latest day not after `now` that a date match names, or None."""
    try:
        if not fa:
            mon = _MON.index((x.group(1) or x.group(4))[:3].lower()) + 1
            d = dt.date(now.year, mon, int(x.group(2) or x.group(3)))
        elif x.group("mon") in vessel._SOLAR_FA:
            jy, mon = jalali(now)[0], vessel._SOLAR_FA[x.group("mon")]
            d = gregorian(jy, mon, int(x.group("d")))
            return d if d <= now else gregorian(jy - 1, mon, int(x.group("d")))
        else:
            d = dt.date(now.year, vessel._DATED_MONTHS_FA[x.group("mon")], int(x.group("d")))
        return d if d <= now else d.replace(year=d.year - 1)
    except (ValueError, KeyError):
        return None


def retold(m):
    """("retold", cap) of a report of an assassination that dates it RETOLD_DAYS ago or more, or None. The date of something
    recalled ("days after the December 20 killing") doesn't count, nor any date beside a word of a new attack."""
    fa = m.get("lang") == "fa"
    if fa:
        ti, su = (to_latin_digits(fa_norm(m.get(k) or "")) for k in ("ti", "su"))
    else:
        ti, su = m.get("en_ti") or m.get("ti") or "", m.get("en_su") or m.get("su") or ""
        su = re.sub(r"\b" + _MON_EN + r"\.(?=\s+\d)", r"\1", su, flags=I)       # "Dec. 20" ends no sentence
    if not m.get("t") or not (_MURDER_FA if fa else _MURDER_EN).search(ti):
        return None
    texts = [ti, vessel._first_sentence(su)]
    if any((_NOW_FA if fa else _NOW_EN).search(x) or (_AGAIN_FA if fa else _AGAIN_EN).search(x) for x in texts):
        return None
    now = dt.datetime.fromtimestamp(m["t"] + vessel.TEHRAN, dt.timezone.utc).date()
    days = []
    for t in texts:
        for x in (vessel._DATED_FA if fa else _DAY_EN).finditer(t):
            if (vessel._DATED_CTX_FA if fa else vessel._DATED_CTX_EN).search(t[:x.start()][-30:]) or _OCT7.search(x.group(0)) \
                    or not fa and _WHO_DID_EN.search(t[:x.start()]):
                return None
            days.append(_day(fa, x, now))
    if days and all(d and (now - d).days >= RETOLD_DAYS for d in days):
        return "retold", CAP["retold"]
    return None
