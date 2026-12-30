"""An attack on a third country, outside the war of Iran, America and Israel and its region ("US strikes on Cuba",
«حمله آمریکا به کوبا», "Pakistan strikes Afghanistan"): not an attack of the war, whoever talks about it.

`calm_en` / `calm_fa` take only the words of that attack out of a headline, before it is scored: the attack word, its
preposition and the third country together. What is left is scored by the usual rules, so an attack of the war told in
the same headline keeps its grade ("Iran strikes US base after US attack on Cuba") and so does a threat to Iran
("Trump renews threat to strike Pickaxe Mountain after strikes on Cuba"). `own_event` says whether what is left tells
an attack done; else the story gets the flag `third`: orange at most, no lamp, no main-front line, no index.

Taken out (English):
  1. attack noun + on/against/in/of/… + third country: "attack on Cuba", "strikes in Havana", "'aggression' against
     Cuba", "invasion of Venezuela", "explosions near Kabul";
  2. attack verb + third country: "struck Cuba", "bombs Kabul", "struck a Cuban military site";
  3. third country + attack noun: "Cuba strikes", "the Havana attack" (not Cuba attacking someone);
  4. third country + hit/struck/bombed (by …): "Havana hit by US strikes".
Persian: «حمله/حملات/تجاوز/تهاجم/بمباران/یورش/عملیات نظامی … به/علیه/در (خاک) کوبا», «به کوبا حمله کرد», «کوبا را
بمباران کرد / هدف قرار داد», «… هاوانا، پایتخت کوبا، هدف حمله قرار گرفت».

Never taken out:
  - an attack by Iran ("Iran strikes Pakistan", «حمله ایران به پاکستان»): that is Iran's war abroad;
  - "attacks on Iran and Cuba": the war's own country is hit in the same words;
  - ships and people of a third country ("Indian sailor killed", "strikes Panama-flagged ship", «نفتکش پاکستانی»).
The countries of the region (Iraq, Syria, Lebanon, Yemen, Jordan, the Gulf states) and those Iran's war reaches
(Turkey, Cyprus, Azerbaijan) are not third countries: fronts.py and abroad_strike.py deal with them.
"""
import re

from .util import fa_norm

I = re.I
NEUTRAL_EN, NEUTRAL_FA = " events abroad ", " رویداد خارجی "

# ------------------------------------------------------------------ English
_COUNTRY = (r"(?:cuba|havana|santiago de cuba|guantanamo|the caribbean|caribbean|venezuela|caracas|colombia|bogota"
            r"|mexico(?! city talks)|panama|nicaragua|managua|haiti|greenland|nigeria|abuja|somalia|mogadishu|sudan"
            r"|south sudan|khartoum|darfur|el-?fasher|libya|tripoli|benghazi|ethiopia|eritrea|congo|mali|burkina faso"
            r"|afghanistan|kabul|kandahar|jalalabad|khost|paktika|kunar|nangarhar|pakistan|islamabad|lahore|karachi"
            r"|peshawar|waziristan|khyber pakhtunkhwa|kashmir|taiwan|taipei|north korea|south korea|myanmar|thailand"
            r"|cambodia)")
_ADJ = (r"(?:cuban|venezuelan|colombian|mexican|panamanian|nicaraguan|haitian|nigerian|somali|sudanese|libyan"
        r"|ethiopian|afghan|pakistani|taiwanese|north korean|south korean|burmese|thai|cambodian)")
_LAND = (r"(?:military|naval|army|air|missile|drone|port|oil|power|radar|government|defen[cs]e|capital|territory|soil"
         r"|targets?|sites?|bases?|facilit(?:y|ies)|depots?|warehouses?|positions?|cit(?:y|ies)|towns?|villages?|border"
         r"|province|troops|forces|soldiers|airports?|airfields?|ports?|infrastructure|installations?)")
# a ship, its flag or a person of that country: not the country
_NOT_LAND = (r"(?![\s-]*(?:flagged|flag|owned|linked|registered|bound|operated|crewed|born|backed|based)\b)"
             r"(?!['’]s?\s+(?:flag|ship|tanker|vessel|embassy|consulate|ambassador)\b)"
             r"(?!\s+(?:ships?|tankers?|vessels?|boats?|cargo|canal|crew\w*|sailors?|seafarers?|seam[ae]n|nationals?"
             r"|citizens?|workers?|embassy|consulate|ambassador|flag)\b)")
# "attacks on Cuba and Iran", "strikes on Venezuela, Iran…": the war's own countries hit in the same words
_REGION = (r"(?:iran\w*|tehran|israel\w*|tel aviv|iraq\w*|baghdad|syria\w*|leban\w*|beirut|yemen\w*|saudi\w*|qatar\w*"
           r"|bahrain\w*|kuwait\w*|emirat\w*|uae|oman\w*|jordan\w*|gaza|hormuz)")
_ALONE = (r"(?!(?:\s+and\s+|\s*&\s*)(?:on\s+|in\s+|against\s+)?" + _REGION + r"\b)"
          r"(?!\s*,\s*(?:on\s+|in\s+)?" + _REGION + r"\s*(?:,|\band\b|$))")
_THIRD = (r"(?:" + _COUNTRY + r"\b" + _NOT_LAND + _ALONE + r"|" + _ADJ + r"\s+(?:\w+\s+)?" + _LAND + r"\b)")
_NOUN = (r"(?:(?:air|drone|missile|military)\s?)?(?:strikes?|airstrikes?|attacks?|bombings?|bombardments?|invasions?"
         r"|aggressions?|assaults?|raids?|offensives?|military (?:action|operations?|intervention)|operations?|war|wars"
         r"|incursions?|explosions?|blasts?|escalation)")
_Q = r"[\"'“”‘’]*"
_GAP = r"(?:(?!(?:" + _REGION + r"|as|while|after|before|amid|and|but)\b)[\w'’.-]+\s+)"
_VERB = (r"(?:strik(?:es?|ing)|struck|hits?|hitting|bomb(?:s|ed|ing)?|attack(?:s|ed|ing)?|invad(?:es?|ed|ing)"
         r"|pound(?:s|ed|ing)?|raid(?:s|ed|ing)?|target(?:s|ed|ing)?|shell(?:s|ed|ing)?)")
# "attacks" of Iran: its own war, wherever it strikes
_BY_IRAN_BEFORE = re.compile(r"\b(?:iran|iranian|irgc|revolutionary guards?|tehran)(?:['’]s)?\s+(?:(?:missiles?|drones?|air"
                             r"|army|forces|military|reportedly|again|also|cross-border|ballistic)\s+){0,2}"
                             + _Q + r"$", I)
_BY_IRAN_IN = re.compile(r"\b(?:by|from)\s+(?:the\s+)?(?:iran\w*|irgc|tehran)\b", I)
_RX_EN = [
    # 1. noun + preposition + country
    re.compile(r"\b" + _NOUN + _Q + r"\s+" + _GAP + r"{0,2}(?:on|in|inside|against|at|near|over|across|of|targeting"
               r"|hit|hits|rocks?|rocked)\s+" + _Q + r"(?:the\s+|a\s+|its\s+)?" + _GAP + r"{0,2}?" + _THIRD, I),
    # 2. verb + country
    re.compile(r"\b" + _VERB + r"\s+" + _Q + r"(?:inside\s+|the\s+|a\s+|several\s+)?" + _THIRD, I),
    # 3. country + noun, not that country attacking another
    re.compile(r"\b" + _COUNTRY + r"\s+" + _NOUN + r"\b(?!\s+(?:on|against|at|in|into|inside|near)?\s*(?:the\s+)?(?:"
               + _REGION + r"|us|u\.s|america\w*)\b)", I),
    # 4. country + hit / struck / bombed (by …)
    re.compile(r"\b" + _COUNTRY + r"\s+(?:\w+\s+){0,2}?(?:hit|struck|bombed|attacked|invaded|pounded|raided)\b"
               r"(?!\s+(?:back|" + _REGION + r")\b)(?:\s+by\s+(?:(?!" + _REGION + r")\S+\s+){0,3}?" + _NOUN + r"\b)?", I),
]


def calm_en(text):
    """(the text without a third country's attack, whether there was one)."""
    if not text or not re.search(r"(?i)\b(?:" + _COUNTRY + r"|" + _ADJ + r")\b", text):
        return text, False
    hit = [False]

    def sub(m):
        if _BY_IRAN_BEFORE.search(text_now[0][:m.start()]) or _BY_IRAN_IN.search(m.group(0)):
            return m.group(0)
        hit[0] = True
        return NEUTRAL_EN
    text_now = [text]
    for rx in _RX_EN:
        text_now[0] = rx.sub(sub, text_now[0])
    return (re.sub(r"\s+", " ", text_now[0]).strip(), True) if hit[0] else (text, False)


# ------------------------------------------------------------------ Persian
_L = "\u0621-\u06FF"          # letters only: «،» and «؛» end a word


def _fa(*ws):
    return "(?:" + "|".join(fa_norm(w).replace(" ", r"\s*") for w in ws) + ")"


# «کابل» is a cable too («حمله به کابل‌های اینترنت»): the city only when nothing of a cable follows
_C_FA = (r"(?<![" + _L + r"])(?:" + _fa("کوبا", "هاوانا", "کارائیب", "ونزوئلا", "کاراکاس", "کلمبیا", "بوگوتا", "مکزیک", "پاناما",
                                        "نیکاراگوئه", "هائیتی", "گرینلند", "نیجریه", "سومالی", "موگادیشو", "سودان",
                                        "سودان جنوبی", "خارطوم", "دارفور", "لیبی", "بنغازی", "اتیوپی", "اریتره", "کنگو",
                                        "بورکینافاسو", "افغانستان", "قندهار", "جلال آباد", "ننگرهار", "پکتیکا",
                                        "پاکستان", "اسلام آباد", "کراچی", "لاهور", "پیشاور", "وزیرستان", "کشمیر",
                                        "تایوان", "تایپه", "کره شمالی", "کره جنوبی", "میانمار", "تایلند", "کامبوج")
         + r"|" + fa_norm("کابل") + r"(?!\s*(?:" + fa_norm("ها|های|اینترنت|زیر|دریا|فیبر|نوری|برق|ارتباط|مخابرات") + r")))"
         + r"(?![" + _L + r"])")
_A_FA = (r"(?<![" + _L + r"])" + _fa("حمله", "حملات", "حمله ای", "تجاوز", "تجاوزگری", "تجاوزات", "تهاجم", "بمباران", "لشکرکشی",
                                      "یورش", "عملیات نظامی", "اقدام نظامی", "مداخله نظامی", "انفجار", "انفجارها",
                                      "جنگ") + r"(?![" + _L + r"])")
_WAR_FA = _fa("ایران", "تهران", "سپاه", "جمهوری اسلامی", "عراق", "سوریه", "لبنان", "یمن", "عربستان", "قطر", "بحرین", "کویت",
              "امارات", "عمان", "اردن", "غزه")
_TO_FA = r"(?<![" + _L + r"])" + _fa("به", "علیه", "در", "بر", "با", "بر ضد", "نزدیکی") + r"\s+"
_NO_WAR = r"(?:(?!" + _WAR_FA + r"|" + _fa("پس از", "همزمان", "اما", "ولی") + r"|[.؛!؟?:،])\S+\s+)"
_ALONE_FA = r"(?!\s*(?:و|،)\s*(?:" + _fa("به", "علیه") + r"\s+)?(?:" + _WAR_FA + r"|" + _fa("اسرائیل", "اسراییل") + r"))"
_TOLD_FA = _fa("هدف حمله", "هدف حملات", "هدف قرار", "مورد حمله", "بمباران", "آماج")
_RX_FA = [
    # «حمله (نظامی آمریکا) به (خاک) کوبا»
    re.compile(_A_FA + r"\s+" + _NO_WAR + r"{0,4}?" + _TO_FA + _NO_WAR + r"{0,2}?" + _C_FA + _ALONE_FA),
    # «به کوبا حمله کرد»
    re.compile(_TO_FA + _NO_WAR + r"{0,2}?" + _C_FA + r"\s+(?:(?!" + _WAR_FA + r")\S+\s+){0,2}?" + _A_FA
               + r"(?:\s*" + _fa("کرد", "کردند", "کرده", "شد", "شده") + r")?"),
    # «کوبا را بمباران کرد»، «هاوانا، پایتخت کوبا، هدف حمله قرار گرفته‌اند»
    re.compile(_C_FA + r"\s*،?\s*(?:(?!" + _WAR_FA + r"|[.؛!؟?:])\S+\s+){0,4}?" + _TOLD_FA
               + r"(?:\s+" + _fa("قرار") + r")?(?:\s*" + _fa("گرفته اند", "گرفته است", "گرفته", "گرفتند", "گرفت", "دادند", "داد", "کردند", "کرد", "شد") + r")?"),
]
# the one who strikes is Iran: «ایران به پاکستان حمله کرد» (not «شکست در ایران، به کوبا حمله کرد»)
_BY_IRAN_FA = re.compile(r"(?:^|\s)(?:" + _fa("ایران", "سپاه", "سپاه پاسداران", "جمهوری اسلامی") + r")\s*$")
_PREP_IRAN_FA = re.compile(r"(?:^|\s)" + _fa("در", "از", "با", "به", "بر", "علیه", "برابر", "مقابل", "جنگ", "درباره", "شکست")
                           + r"\s*(?:" + _fa("ایران", "سپاه", "جمهوری اسلامی") + r")\s*$")


def calm_fa(text):
    """(the normalised text without a third country's attack, whether there was one)."""
    if not text or not re.search(_C_FA, text):
        return text, False
    hit, now = [False], [text]

    def sub(m):
        before = now[0][:m.start()]
        if _BY_IRAN_FA.search(before) and not _PREP_IRAN_FA.search(before):
            return m.group(0)
        hit[0] = True
        return NEUTRAL_FA
    for rx in _RX_FA:
        now[0] = rx.sub(sub, now[0])
    return (re.sub(r"\s+", " ", now[0]).strip(), True) if hit[0] else (text, False)


# what is left tells an attack of the war as done (the actor's verb is read by attack_verb.py besides): explosions,
# missiles fired, sirens, jets over a place of Iran, Israel or America's
_OWN_EN = re.compile(r"\b(?:explosions?|blasts?|sirens?|air defen[cs]es?)\b[^.;]{0,30}\b(?:heard|reported|rock\w*|activated"
                     r"|sound\w*|hits?|in|near)\b|\b(?:fires?|fired|launch(?:es|ed))\s+(?:\w+\s+){0,3}(?:missiles?|rockets?"
                     r"|drones?)\b|\b(?:shot|shoots?) down\b|\bdown(?:s|ed)\b|\bintercept(?:s|ed)\b", I)
_OWN_FA = re.compile(_fa("صدای انفجار", "شنیده شد", "شلیک کرد", "شلیک شد", "سرنگون کرد", "سرنگون شد", "رهگیری شد",
                         "هدف قرار داد", "هدف حمله قرار گرفت", "پدافند فعال", "منفجر شد", "آتش گرفت"))


def own_event(lang, rest, told):
    """Whether what is left of the headline tells an attack done (`told`: attack_verb read one there)."""
    return bool(told or (_OWN_FA if lang == "fa" else _OWN_EN).search(rest or ""))
