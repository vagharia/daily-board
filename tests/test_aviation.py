"""Regression checks for the airspace card (aviation.py): EASA's active bulletins and the FAA's bans and advisories,
read from saved copies of the two pages (tests/aviation/), and the last EASA list kept when EASA answers with its
anti-bot page. Run: python3 tests/test_aviation.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import aviation  # noqa: E402

HERE = os.path.join(os.path.dirname(__file__), "aviation")
T = 1797584772                      # 2026-12-18


def page(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return f.read()


class _Resp:
    def __init__(self, text):
        self.text = text


def main():
    bad = []
    easa = aviation.parse_easa(page("easa.html"))
    faa = aviation.parse_faa(page("faa.html"))
    if aviation.parse_easa(page("easa_blocked.html")) is not None:
        bad.append("the anti-bot page read as a list")
    refs = {z["ref"] for z in easa}
    for r in ("CZIB-2026-04-R3", "CZIB-2026-07R4", "CZIB-2026-09-R2"):
        if r not in refs:
            bad.append(f"EASA bulletin {r} missing")
    if "ukraine" in faa or any(i["kind"] == "ban" for i in faa.get("gulf", [])):
        bad.append(f"FAA sections read wrong: {sorted(faa)}")
    if any(not i["ref"].startswith(("SFAR", "KICZ")) for items in faa.values() for i in items):
        bad.append("an FAA paper with no SFAR/NOTAM number listed")
    got = {c["id"]: c["level"] for c in aviation.combine(easa, faa, T)}
    want = {"iran": 1, "iraq": 1, "yemen": 1, "syria": 1, "lebanon": 2, "jordan": 2, "saudi-arabia": 2, "gulf": 2}
    if got != want:
        bad.append(f"levels {got} != {want}")
    # a bulletin past its valid-until date is left out
    late = aviation.combine(easa, {}, 1801353600 + 2 * 86400)
    if any(c["id"] == "lebanon" for c in late):
        bad.append("an expired EASA bulletin still listed")
    # Israel from Ben Gurion's flight board: normal now; cancellations raise the level; it never lights the lamp
    import json
    recs = json.loads(page("tlv.json"))["result"]["records"]
    n, c = aviation.tlv_count(recs, T)
    e = aviation.tlv_entry(n, c)
    if (e["level"], e["core"]) != (4, False):
        bad.append(f"Ben Gurion today: level {e['level']} core {e['core']} ({c} of {n} cancelled)")
    for (nn, cc), lv in (((300, 200), 1), ((300, 100), 2), ((300, 40), 3), ((10, 0), 1)):
        if aviation.tlv_entry(nn, cc)["level"] != lv:
            bad.append(f"Ben Gurion {cc} of {nn} cancelled: level {aviation.tlv_entry(nn, cc)['level']}, not {lv}")
    if aviation.tlv_count(recs, T + 5 * 86400) is not None:
        bad.append("a stale flight board read")
    shut = dict(aviation.tlv_entry(300, 250), changed={"t": T, "from": 4, "to": 1})
    if aviation.recent_warnings({"countries": [shut]}, T, 86400):
        bad.append("the flight board lit the airspace lamp")

    # the run loop: EASA blocked on the second try keeps the first list
    class _J(_Resp):
        def json(self):
            return json.loads(self.text)
    answers = iter([page("easa.html"), page("faa.html"), page("tlv.json"), page("easa_blocked.html"), page("tlv.json")])
    aviation._get = lambda url: _J(next(answers))
    aviation.now = lambda: T
    state = {}
    d1 = aviation.run(state)
    aviation.now = lambda: T + aviation.EASA_EVERY + 60
    d2 = aviation.run(state)
    if len(d1["countries"]) != 9 or len(d2["countries"]) != 9 or not d2["errors"]:
        bad.append(f"run: {len(d1['countries'])} then {len(d2['countries'])} airspaces, errors {d2['errors']}")
    for b in bad:
        print("FAIL", b)
    print(f"{'ok' if not bad else 'FAILED'}: airspace sources")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
