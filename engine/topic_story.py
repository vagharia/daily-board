"""Two kinds of news every outlet words its own way, told apart by what they say (`mark`), each one story:

  renew  America (Trump) weighing a return to war on Iran, told as a report of now: "Trump weighs fresh military action
         against Iran", "seriously considering renewing Iran war"، «ترامپ در حال بررسی ازسرگیری عملیات نظامی گسترده علیه ایران».
         An orange story in every wording (RENEW_SEV; classify.py), never an attack.
  navy   a country outside the region approving, extending or sending a naval mission to Hormuz ("act"), and Iran's words
         on it ("react": a warning, a condemnation), two stories: "South Korean parliament approves expanded naval mission
         near Hormuz"، «هشدار ایران به کره جنوبی دربارهٔ حضور در تنگه هرمز».

Used by cluster.py (Clusterer._topic_matches) and classify.py."""
import re

from .util import fa_norm, to_latin_digits

I = re.I
H = 3600
SPAN = {"renew": (18 * H, 10 * H), "navy": (30 * H, 16 * H)}      # after the story's first report, after its latest
RENEW_SEV = 56.0
_L = "ء-ۿ"


def _w(*ws):
    return r"(?<![" + _L + r"])(?:" + "|".join(fa_norm(x).replace(" ", r"\s*") for x in ws) + r")(?![" + _L + r"])"


_US_EN = r"\b(?:trump|white house|washington|us|u\.s\.|america)\b"
_WEIGH_EN = (r"\b(?:(?:seriously |still |actively |reportedly |again |now )*(?:considering|weighing|mulling|contemplating)"
             r"|considers?|weighs?|mulls?|contemplates?|leaning toward)\b")
_AGAIN_EN = r"\b(?:renew(?:ed|ing|al)?|resum(?:e|es|ing|ption)|fresh|return(?:ing)? to|restart(?:ing)?|new|large-scale|major|wider|further)\b"
_WAR_EN = (r"\b(?:wars?|strikes?|attacks?|military (?:action|operations?|campaign|strikes?|options?)|combat operations?|bombing"
           r"|offensive|hostilities)\b")
_RENEW_EN = re.compile(_US_EN + r"[^.;:?]{0,40}?" + _WEIGH_EN + r"(?=[^.;?]{0,90}?" + _AGAIN_EN + r")(?=[^.;?]{0,90}?" + _WAR_EN
                       + r")(?=[^.;?]{0,110}?\biran\b)", I)
_RENEW_NOT_EN = re.compile(r"\b(?:not|no longer|denies|denied|ruled? out|rules out|against (?:renew|resum)\w+|instead of|why|how|should"
                           r"|could|analysis|opinion|meets?|meeting|to meet|talks|vance|cuba|venezuela|sanctions?|tariffs?)\b|\?", I)
_US_FA = _w("ترامپ", "آمریکا", "امریکا", "کاخ سفید", "واشنگتن")
_WEIGH_FA = _w("در حال بررسی", "بررسی می کند", "را بررسی می کند", "بررسی", "در نظر دارد", "سبک و سنگین", "به طور جدی بررسی", "مدنظر دارد")
_AGAIN_FA = _w("ازسرگیری", "از سرگیری", "از سر گیری", "تجدید", "دوباره", "گسترده", "مجدد", "تازه", "جدید")
_WAR_FA = _w("جنگ", "عملیات", "عملیات های", "حملات", "حمله", "اقدام نظامی", "گزینه نظامی", "درگیری ها")
_IRAN_FA = _w("ایران", "جمهوری اسلامی", "تهران")
_RENEW_NOT_FA = re.compile(_w("دیدار", "ونس", "تکذیب", "رد کرد", "منصرف", "کوبا", "ونزوئلا", "تحریم", "تحریم ها", "آیا", "چرا",
                              "نمی کند", "نیست", "تحلیل") + "|[؟?]")

_FAR = {  # country -> (English, Persian)
    "kr": (r"south korea(?:n|['’]s)?|seoul", ("کره جنوبی", "سئول")), "jp": (r"japan(?:ese|['’]s)?|tokyo", ("ژاپن",)),
    "in": (r"india(?:n|['’]s)?", ("هند",)), "au": (r"australia(?:n|['’]s)?", ("استرالیا",)),
    "fr": (r"france|french", ("فرانسه",)), "uk": (r"uk|britain|british", ("انگلیس", "بریتانیا")),
    "de": (r"german(?:y|['’]s)?", ("آلمان",)), "it": (r"ital(?:y|ian)", ("ایتالیا",)), "gr": (r"greece|greek", ("یونان",)),
    "nl": (r"netherlands|dutch", ("هلند",)), "es": (r"spain|spanish", ("اسپانیا",)), "eu": (r"european union|eu", ("اتحادیه اروپا",)),
}
_FAR_EN = [(k, re.compile(r"\b(?:" + v[0] + r")\b", I)) for k, v in _FAR.items()]
_FAR_FA = [(k, re.compile(_w(*v[1]))) for k, v in _FAR.items()]
_NAVY_EN = re.compile(r"\b(?:naval|navy|warships?|destroyers?|frigates?|anti-piracy|maritime (?:mission|force)|cheonghae)\b", I)
_NAVY_FA = re.compile(_w("مأموریت دریایی", "ماموریت دریایی", "مأموریت یگان دریایی", "ماموریت یگان دریایی", "نیروی دریایی", "یگان دریایی",
                         "ناو", "ناوشکن", "عملیات دریایی", "حوزه عملیاتی", "محدوده عملیاتی", "گسترش مأموریت", "گسترش ماموریت"))
_PLACE_EN = re.compile(r"\b(?:hormuz|gulf|mideast|middle east)\b", I)
_PLACE_FA = re.compile(_w("هرمز", "خلیج فارس", "دریای عمان", "آب های جنوب عمان", "عمان"))
_ACT_EN = re.compile(r"\b(?:approv\w+|extend\w*|expan\w+|upgrad\w+|authori[sz]\w+|sends?|sending|deploy\w*|joins?|votes?|pass(?:es|ed))\b", I)
_ACT_FA = re.compile(_w("موافقت کرد", "تصویب کرد", "تصویب", "تمدید", "گسترش", "اعزام", "اعزام کرد", "پیوست"))
_REACT_EN = re.compile(r"\b(?:iran|tehran|irgc|baghaei|baqaei)\b[^.;]{0,40}\b(?:condemn\w*|warn\w*|slams?|denounc\w*|react\w*|criticis\w*"
                       r"|criticiz\w*|threat\w*)\b", I)
_REACT_FA = re.compile(_w("هشدار", "واکنش", "پیامد", "پیامدهای", "عواقب", "محکوم", "محکوم کرد", "مسئول"))


def mark(m):
    """("renew",) or ("navy", country, "act"|"react") of a report's headline, else None."""
    if set(m.get("flags") or []) & {"past", "denial", "opinion"}:
        return None
    fa = to_latin_digits(fa_norm(m.get("ti") or "")) if m.get("lang") == "fa" else ""
    en = m.get("en_ti") or (m.get("ti") if m.get("lang") != "fa" else "") or ""
    lang, t = ("fa", fa) if fa else ("en", en)
    if renew(lang, t):
        return ("renew",)
    navy, place, act, react, far = (_NAVY_FA, _PLACE_FA, _ACT_FA, _REACT_FA, _FAR_FA) if fa else (_NAVY_EN, _PLACE_EN, _ACT_EN, _REACT_EN,
                                                                                              _FAR_EN)
    cc = [k for k, rx in far if rx.search(t)]
    if len(cc) != 1:
        return None
    if react.search(t) and (navy.search(t) or place.search(t) or navy.search(_body(m))):
        return ("navy", cc[0], "react")
    if navy.search(t) and act.search(t) and (place.search(t) or place.search(_body(m))):
        return ("navy", cc[0], "act")
    return None


def _body(m):
    return (to_latin_digits(fa_norm(m.get("su") or "")) if m.get("lang") == "fa" else m.get("en_su") or m.get("su") or "")[:300]


def renew(lang, t):
    """A headline telling that America is weighing a return to war on Iran."""
    if lang == "fa":
        t = fa_norm(t or "")
        if _RENEW_NOT_FA.search(t):
            return False
        return all(re.search(rx, t) for rx in (_US_FA, _WEIGH_FA, _AGAIN_FA, _WAR_FA, _IRAN_FA))
    return bool(_RENEW_EN.search(re.sub(r"[‘’'\"“”]", "", t or ""))) and not _RENEW_NOT_EN.search(t)


def in_time(x, t, first, last):
    span, quiet = SPAN[x[0]]
    return -2 * H <= t - first <= span and t - last <= quiet
