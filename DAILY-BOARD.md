# daily-board (بولتن روزانه) — project map for Claude sessions

Persian news dashboard on Iran–US–Israel tensions and the Strait of Hormuz. The engine runs on GitHub Actions and
publishes JSON to data branches; the app (`docs/`, GitHub Pages) reads them. Repo: `vagharia/daily-board`.
The owner writes in Persian and wants answers in Persian. Often he asks for analysis first ("فقط بررسی کن بدون
تغییر", "نظرت رو بگو"): then change nothing until he says so.

## Standing rules (never break)
- Never send, print or store the bot token. It lives only in the GitHub secret `TELEGRAM_BOT_TOKEN`; chat ids are sealed.
- Never take anything from Iranian messengers (Eitaa, Bale, Rubika or any other) and never access them.
- Anonymity: never put the owner's email anywhere. Commits are authored as `Claude <noreply@anthropic.com>`; data
  commits as `board-bot`.
- No update popup for changes without a new feature: bump the build silently (see Procedures). A popup only when he asks.
- Telegram-alert rules and bulletin rules are separate. Changing one must never change the other unless he asks.
- Telegram channels keep their own rules: one channel alone reporting a strike = red + "unconfirmed" in the bulletin.
- Leave as they are unless asked: the Vance-denial linking, the Fars prefix/teasers. Exclude Russia–Ukraine content.
- Sistan insurgent attacks (`classify.py` → `_domestic_attack`): the attack orange, never red; a casualty report or funeral yellow, unless 5+ killed.
- Store nothing from the owner's own X account; screenshots of X are not stored, nor anything about whose they were.
- Before a manual Telegram message to subscribers, the text is agreed with the owner.

## Where things are (engine/)
Map only: what and where, plus the intent that must not drift. Thresholds, windows and word lists live in the code
(comments, docstrings); read them there and don't copy them here.

| Feature | File → place |
|---|---|
| Main loop, order of steps, migrations (`misc[...]`), lite files, story map for the panel | `run_news.py` → `main`, `news_round`, `lite` |
| Collecting feeds, Telegram pages, replies/admin comments; foreign (Arabic/French…) headlines dropped | `collect.py` → `collect_all`, `_tg_parse`, `follow_up_comment`, `not_english` |
| Severity / tiers (red ≥70, orange ≥45), yellow caps (`*_CAP`), Persian rules | `classify.py` (caps block in `classify()`), `classify_fa.py` → `score_fa` |
| Toned down to yellow: multi-item headlines (first item only), past, no-deadline, "on the table" | `classify.py` → `multi_parts`, `PAST`, `_NO_DEADLINE_*`, `_TABLE_*` |
| Side fronts (Saudi, Gulf, Yemen, Lebanon, Red Sea): red only for a big turn, orange only for attacks on Saudi soil, the rest yellow; Gaza: yellow (others' words about Gaza too: condemnations, statements, not threats), orange (never red) only for a senior Hamas/PIJ leader or commander killed or the war resumed/ground offensive; «فلسطین اشغالی» = Israel (main front) | `fronts.py` (`israel_gaza`); `classify.py` (`side_front`, `_local_region`); `cluster.py` (`MINOR_CAP`); `index.py` → `SIDE_W` |
| Controlled detonations → yellow; advance notices → `scheduled`, off the main front | `classify_fa.py` → `CONTROLLED`; `classify.py` → `CONTROLLED_TR`; `scheduled.py` → `notice`; `flash.py` → `drop_never_events` |
| Admin opinion/what-if on channels | `classify.py` → `aside` |
| Yellow: executions/verdicts (a spy orange only with his part in the war), protests abroad, pro-government rallies; a crowd's call for revenge scores nothing | `classify.py` → `_judicial`, `_protest`, `_supporters_rally`, `crowd_revenge`; `classify_fa.py` → `_CROWD_REVENGE` |
| Yellow: schools/education at home (not an attack on a school) | `classify.py` → `_school`, `SCHOOL_CAP` |
| Yellow: human-interest, "first days of the war" told later, a home quarrel naming the Leader | `classify.py` → `_HUMAN_EN`, `early_war_past`, `_QUARREL_EN`; `classify_fa.py` → `_EARLY_WAR` |
| Yellow: past-year attacks, "escalation" alone, de-escalation talk, experts, "attacking X is a crime" | `classify.py` → `past_year`, `_PREVENT_ESC`, `EXPERTS`, `_JUDGED_EN`; `classify_fa.py` → `JUDGED` |
| Yellow: a running toll of the whole war ("25 seafarers killed since the war began", «از آغاز جنگ … کشته»); a headline telling an attack is left | `classify.py` → `war_tally`, `WAR_TALLY_CAP` |
| An attack told with the verb: actor of the war → struck/hit/bombed… → a place or target ("US strikes Iran's Qeshm Island", «حمله اسرائیل به جنوب لبنان», «… را هدف قرار داد», «هدف حمله … قرار گرفت»); never the noun ("Iran strikes unlikely"), a modal/plan/threat, sanctions or words, a judgement, a side clause ("… as Houthis target Riyadh") | `attack_verb.py` → `actor_strikes_en`, `actor_strikes_fa`, `NOUN_NEXT`, `NOUN_BEFORE`, `SOFT_EN`, `NOT_BEFORE_FA`, `JUDGED_FA`; `classify.py` → `score_en` (`VERB_ATTACK`); `classify_fa.py` → `score_fa`; first run: old red stories marked sent (`run_news.py`, `misc["verb_attack"]`) |
| "Strike/struck/hit" not of the war (an earthquake/storm strikes, labour strikes, strike a deal, struck down a law, prices hit a record; Persian heart/animal «حمله») rewritten before scoring; never when a weapon, armed force or an actor striking is in the same clause | `strike_sense.py` → `calm_en`, `calm_fa`, `WAR_NEAR`; used in `classify.py` → `score_en`, `classify_fa.py` → `score_fa`, `mishap.py`, `cluster.py` → `tokens` |
| English report scored only from its text | `classify.py` → `score_en` (`_MAIN_EN`) |
| Road traffic (also "killed in UAE crash" with no aircraft/ship/war word) and far-away disasters dropped; other accidents/nature yellow, not military; flights stopped by an earthquake/weather: no airspace flag or lamp; across the border only "near Iran border" | `mishap.py` → `road`, `far_nature`, `mishap`, `air_nature`, `border_only`, `border_drop`; `relevance.py` → `is_relevant`; `classify.py` (`MISHAP_CAP`, `BORDER_CAP`) |
| Trump's own words: on the future of the war → red, on the conflict otherwise → at least orange. Bulletin display only (`c["trump"]`): severity, index and Telegram alerts unchanged | `classify.py` → `trump_level`, `_trump_speaks` (market reports left out: `_market_report`) and the `_MATTER_*`… lists; `classify_fa.py` → `FUTURE_ACT`; `cluster.py` (`refresh`); `alerts.py` (skips `trump`); `run_news.py` → `shown_sev` |
| All flights stopped across America or Israel (FAA nationwide ground stop), from a news outlet → red in the bulletin and a Telegram alert (owner's request), one story; severity, index and lamps unchanged (`c["ground"]`, `shown_sev`); one airport, a stop lifted, a threat: not it | `classify.py` → `grounded`, `_GROUND_*`; `cluster.py` (`refresh`, `same_story`: `GROUND_SPAN`); `run_news.py` → `shown_sev` |
| Dates in translations: a solar date («۲۲ آبان») converted to the right Gregorian one in English and the other way round, never the day kept with the other calendar's month; stored stories too | `translate.py` → `fix_dates` (in `fix_terms`); `run_news.py` (source-dependent corrections loop); `tests/test_dates.py` |
| Mediators visiting Tehran → orange | `classify.py` → `_mediator_visit` |
| Cyber attacks/hacks: never a strike, orange at most (at least orange in the war itself); red only Iran vs Israel/US against something military or vital, told as done | `classify.py` → `cyber`, `CYBER_*`; `cluster.py` (`refresh`: `cyber_war`) |
| US military at sea on the main front (CENTCOM) → orange, no event flag (alerts and panel unchanged) | `classify.py` → `us_sea_op`, `US_SEA_SEV` |
| Clustering, same-story rules (synonyms `SYN`/`SAME`; a channel post with no headline: `LONG_POST`), story-level caps, channel rules | `cluster.py` → `tokens`, `features`, `same_story`, `Clusterer`, scoring block after `ch_strike` |
| Same strike in other words | `cluster.py` → `strike_key` (`_passive`: "Iran's Sirik attacked" names the side struck), `same_strike` |
| One attack on one city of Iran, one story (main front): reports of the same city close together, a province-only report with its one story, a channel post with the news (never another channel's); kept apart: another city, another kind of target or street, "another/again" told as it happens, a channel or "moments ago" after a quiet spell; Tehran left out, big cities a shorter window | `city_strike.py` → `mark`, `same`, `PROVINCES`, `BIG`; `cluster.py` → `iran_mark`, `iran_when`, `IR_*`, `_iran_matches`, `_iran_conflict`, `_iran_apart`, `_iran_pair`; headline from a report naming the city and the attack as done: `_told_done`, `_pick` |
| Arab front stories: one attack on one city, named targets (city given when missing), aftermath reports, the Houthis' statements of operations, sirens | `fronts.py` → `gulf_mark`, `_TARGETS` (oil and gas sites; long pipelines with no one city: `_ROUTES`), `gulf_targets`, `_AFTER_*`, `gulf_claim` (the Houthis' own forces are no target: `_OWN_FORCES_*`); `cluster.py` → `gulf_key`, `same_gulf`, `_gulf_matches`, `gulf_when`, `gulf_fit`, `gulf_apart`, `_run_start`, `GULF_*`, `TARGET_KEEP`, `AFTER_SPAN`, `CLAIM_SPAN` |
| Iran's attacks abroad (an Arab country, America's bases), one attack one story: same place = same target (a named base, "a US base" there, a named site) or same city; Bahrain (Qatar, Kuwait) is one place, a base in it a target of its own, a country-only report joins only when one story of it fits; time decides by the story's time label (a time told joins up to two days later), a report told as it happens after a quiet spell or "another" as it happens is a new attack, a later account joins only the latest attack, "still being told" counts only reports of the moment; two countries' attacks never one story (Gulf front too; a roundup of several countries lends none); one alert per story, 🔄 once for people hurt and once for Iran named after an alert naming no one | `abroad_strike.py` → `mark`, `same`, `iran_named`; `us_bases.py` → `BASES` (also feeds `front_places.ABROAD`); `cluster.py` → `abroad_when`, `AB_*`, `_ab_live`, `_abroad_matches`, `_abroad_conflict`, `_abroad_apart`, `_abroad_pair`, `_land_conflict`, `_land_apart`; `alerts.py` → `_abroad_later`; `tests/test_abroad.py` |
| Attack on a third country (Cuba, Venezuela, Afghanistan…): not of this war; orange at most, no lamp, panel line, alert or index | `third.py` → `calm_en`, `calm_fa`, `own_event`; `classify.py` (`_THIRD_WAR`, flag `third`); `tests/test_third.py` |
| A ship hit, on fire, exploding, in every form of sentence (red); an unmanned boat destroyed, either side's (red, no panel line) | `ship_event.py` → `told`, `sea_drone`, `car_ship_fa` («خودروبر» a ship only at sea), `near_port` (Fujairah and other ports of the Gulf of Oman place it; used in `relevance.py`); `classify.py` → `SHIP_EVENT`, `SEA_DRONE`; `tests/test_ship_event.py` |
| An attack or explosion at a port of the Gulf of Oman or Oman's coast (Fujairah, Sohar, Duqm, Jask…) told by the port's name alone gets in; severity, stories and alerts stay with the Gulf Arab front's rules | `port_attack.py` → `told`; used in `relevance.py`; `tests/test_port_attack.py` |
| Gulf of Oman apart from the Strait of Hormuz ("off Oman" fits both) | `vessel.py` → areas `oman`, `off_oman`, `area_fits`; `tests/test_sea_area.py` |
| Alert headline from the fresh report that turned an older story red | `alerts.py` → `_fresh_head`, `HEAD_OLD`; `run_news.py` (`fa_head` for the panel) |
| One incident at sea, one story in any wording: an unmanned boat, a killed sailor (by country), one ship and a projectile, one "offending" tanker; kept apart: another sea area, the other side's boat, crew safe/hurt/dead | `sea_story.py` → `mark`, `fits`, `in_time`; `cluster.py` → `_sea_matches`, `_sea_conflict`, `_sea_pair`, `_sea_apart`; `tests/test_sea_stories.py` |
| America weighing a return to war (orange in every wording); a far country's naval mission to Hormuz and Iran's words on it: one story each | `topic_story.py` → `renew`, `mark`; `cluster.py` → `_topic_matches`, `_topic_conflict` |
| Headlines that name an attack but tell something else (smuggled fuel, oil price, verdict, complaint, protest over attacks, chips in drones, old siege, new weapon, street crime, a drone's wreck, a count of incidents, a profile): never an event | `not_event.py` → `which`, `CAP`; flag `side_note`; `tests/test_not_event.py` |
| A report first seen many hours after it was published never makes a story red | `run_news.py` → `LATE_RED` (`m["late"]`); `cluster.py` → `refresh` |
| "Talks" (index, green tag) only when Iran and America or Israel are the two who talk, not when others talk about Iran | `deesc.py` → `_parties`, `_ABOUT_*`, `_MEET_THE`; `tests/test_talks.py` |
| War terms in translations (sea mine, projectile, drone, "desperate for") and ships attacked told as attackers | `translate.py` → `EN_PRE` (`SHIP_PASSIVE`), `fix_terms`, `stale`; `tests/test_translate_terms.py` |
| Telegram posts joining a news story (never another channel's) | `cluster.py` → `_chan_win`, `_chan_late`, `_chan_near`, `CHAN_*` |
| When it happened: time label per event story (`c["ev"]`), parts of the day in Tehran time, joining by told time | `cluster.py` → `EV_ON`, `_ev_report`, `_PART`, `_part_of_day`, `_first_hand`, `Clusterer._ev_add`, `_ev_fits`, `_ev_late`, `_ev_back`, `_facts` |
| An earlier day named as the day of the event → told time, joins the target's story, no Telegram alert | `vessel.py` → `past_day`; `cluster.py` → `_ev_report`, `_ev_back`; `alerts.py` → `_dated`; `flash.py` → `told_later` |
| Qeshm, Kish, Abu Musa: places of their own, Hormuz area, Iran's soil in the index | `lexicon.py` → `PLACES`; `cluster.py` → `REGION`; `index.py` → `IR_LAND` |
| "Source not stated" vs relayed outlet | `citation.py` → `outlet_named`, `OTHER` |
| Ships/tankers: marks, sea areas, time, kind, flag, owner, name, counts, Iranian statements | `vessel.py` (`REFS`, `AREAS`, `mark`, `area`, `when`, `kinds`, `flag`, `owner`, `name`, `ship_id`, `counts`, `statement`, `signature`) |
| Same ship/incident in the bulletin | `cluster.py` → `same_story` (sid), `_ship_misfit`, `_own_matches` |
| Telegram alerts: red stories, late-report rule; at sea one alert per incident (updates only for sinking/casualties/who/seizure); Arab front one per attack (people hurt → 🔄 update; held stories in `state.arab`) | `alerts.py` → `run`, `_late`, `_sea_pick`, `_claim_told`, `_fresh`, `_later`, `SEA_NEWS`, `_arab_print`, `_arab_same`, `_arab_pick`, `ARAB_*` |
| Deployments; evacuation orders (one story per order). The evacuation lamp lights only for an order to leave a country told in a headline (`tf` + `evac.mark`: who orders, which country); people taken off a ship, a platform, out of a fire or flood (a rescue) are never `evac`; forces taken out never | `deploy.py`; `evac.py` → `mark`, `rescue`; `index.py` → `compute_lights`; `classify.py` (pullback block); `pullback.py` (`_SIDE_EN`: a pullback only in an "after …" clause is not the news); `tests/test_evac.py` |
| Strike, Hormuz and airspace lamps: a lamp lights only from a report whose own headline tells what it is for. Strike: an attack in the war itself told as done (actor strikes / fires at / downs a drone; an Iranian city, Tehran too, hit or explosions / air defence there, one outlet enough; never a gas cylinder, fire or other announced cause), Iran against the US or Israel or striking a Gulf state; never statements naming attacks, prevention, market/trade stories, side fronts, ships or mines. Hormuz: a ship hit, a mine, a fire, a seizure (also a kinetic-only report naming a ship), or the strait closed told as done; never a threat, a condition, a promise, words about a blockade, a market report. Airspace: never a reopening alone. Persian mine hits («با مین برخورد کرد»، «بر اثر برخورد با مین») are red events; Persian orders to leave («… را ترک کنند») and deadlines in words («دو روز مهلت داد») are read. Telegram: one message per lamp in 12 h | `lamps.py` → `strike`, `sea`, `air`; `index.py` → `_gate`, `compute_lights`, `_ev_cluster`; `classify_fa.py` → `_MINE_HIT`, `STRONG`; `alerts.py` → `LIGHT_QUIET` (`state.light_at`); `tests/test_lamps.py` |
| Deployment lamp («اعزام ناو و هواپیماهای نظامی»): only a headline telling, in one clause, that forces of the war's sides (warships, bombers, fighters, military planes, air defence, troops) are sent / on their way / arrived toward the Middle East or Iran; never a plan, denial, rumour, purchase, test, forces leaving, or another country's forces (Russia, China, Syria, Egypt, Gulf states…). The lamp alone decides this; the bulletin's `deploy` flag (`classify_fa.py` deploy rules) reads «ناو»/«تاد» only as whole words («فناوری», «استاد» never) | `deploy.py` → `lamp`, `_lamp_text`, `_ASSET_*`, `_MOVE_*`, `_DEST_*`, `_NOT_*`, `_OWNER_*`; `index.py` → `compute_lights` (`DEPLOY_*_SEV`), `_ev_cluster`; `tests/test_deploy.py` |
| Forces/base/people taken out of a place: forces out of the Middle East → red, no lamp (`pullback_me`; counts in the index like an evacuation); elsewhere (Europe…) never an evacuation, no lamp: orange, red only when the headline names a threat from Iran. Sent to the Middle East (or on a mission) = a deployment, untouched; moved on elsewhere (UK → Europe) = still a pullback. A base counts only as the place left. One story per event whatever the verb (label: whose, country, base, round); one alert per event within 12 h | `pullback.py` → `read`, `place`, `mark`, `fits`; `classify.py` → `PULL_*`; `cluster.py` → `_pull_matches`, `PULL_KEEP`; `alerts.py` → `_told_event`, `SAME_EVENT` |
| Main-front panel + instant Telegram alerts (flash), "not confirmed", not of the moment (statements, relayed, past, videos, retelling); "strikes from Israel towards Iran" (or back) only for an attack told as done | `flash.py` → `events`, `process`, `_news_ok`, `told_later`, `mark_denied`, `_done` |
| Pressing/urging/lobbying another side to join or carry out an attack ("Netanyahu presses US to join … campaign of airstrikes on Iran: NYT", «… برای پیوستن به حملات … فشار می‌آورد») = a plan: orange at most, no event; a plan relayed with the outlet at the end («…: NYT») ≤56 | `classify.py` → `HYPO`, `MEDIA_TAIL`; `classify_fa.py` → `HYPO`, `MEDIA_TAIL`; `tests/test_plans.py` |
| Announced cause of a blast (film shoot, fireworks, drill, controlled detonation, mine, accident): bulletin yellow (`controlled`, not for accidents); panel lines of that place within a few hours labelled «علت اعلامی» instead of confirmed, and one ℹ️ Telegram update per announced incident | `cause.py` → `which`, `find`, `NAMES`; `classify.py` (after `CONTROLLED_TR`); `flash.py` → `explain`, `WHY_SPAN`; app: `fr-why` |
| Main-front places beyond Iran's cities (panel and its alerts only; the bulletin doesn't read them) | `front_places.py` → `IRAN`, `ABROAD`; `flash.py` → `_IRAN`, `_places` |
| Tension index, direct strikes (one strike counted once), lights (deployment/ultimatum only from a headline, `tf`) | `index.py` → `index_value`, `direct_strikes`, `distinct`, `_live`, `_sea_war`, `pressure`, `compute_lights`; `classify.py` sets `item["tf"]` |
| Citizen reports (witness): `places_in` reads front_places too, `cities_in` (bulletin) only witness.CITIES | `witness.py` → `parse`, `places_in`, `place_name` |
| X posts (manual screenshots in `engine/xmanual/posts.json`) | `xposts.py` |
| Airspace card: EASA bulletins (last list kept when blocked) + FAA bans/advisories (ban 1, EASA 2, advisory 3); Israel (`tlv`) from Ben Gurion's flight board (data.gov.il, share cancelled): in the index only at level ≤2 and never lowering it, never the airspace lamp | `aviation.py` → `parse_easa`, `parse_faa`, `combine`, `tlv_entry`, `run`; `index.py` → `aviation_score`; `tests/test_aviation.py` |
| Data branch: a failed fetch is never read as "no branch" (that wiped all state and the bot's subscribers on 2026-11-26); the round is skipped, and a round that started without the branch never overwrites it | `store.py` → `_fetch_sure`, `_branch_absent`, `publish` |

Workflows: `live.yml` (news engine; push on `engine/**` restarts it), `ticker.yml`, `news.yml`,
`assets.yml`. Files at the repo root and in `docs/` don't trigger the engine.

## App (docs/)
`app.js` sections (search the banner comments `// ---- name`): strings (fa/en dicts), stories, story tray,
main front (flash), sheet, map, X, Economist, refresh loop, what's new.
The live flight-map buttons (`avMaps`) show even when no airspace data came. Styles in `app.css`. Version: `APP_REL`, `APP_BUILD`
in `app.js`; `?v=N` in `index.html`; `SHELL` in `sw.js`; `docs/release.json` (`v` = popup, `build` = silent).

## Procedures
- **Silent build bump:** APP_BUILD +1, every `?v=` and `shell-vN` +1, release.json `build` +1; keep `v`.
- **Popup release:** also `v` +1 and `APP_REL` +1, with fa/en items in release.json.
- **Hand edit of data:** cancel live runs; `git archive origin/data` to a scratch folder; edit
  `state/clusters.json` (markers: `manual`, `ongoing`, `fixed`, `merged`; add ids to `state/alerts.json` `sent` so
  no alert goes); commit the tree as board-bot with a separate `GIT_INDEX_FILE`; push with
  `--force-with-lease=refs/heads/data:<tip>`; `gh workflow run live.yml --ref main`.
- **Check a change went live:** note the push time, wait for the first run of the new commit (`headSha`), then the
  first data publish after it, and check only the stories concerned in `origin/data:state/clusters.json`. Don't
  wait for a run to finish: live runs loop for a long time.
- **One-off Telegram notice:** restore `tools/notice.py`, `tools/notice.txt`, `.github/workflows/notice.yml` from
  commit 838fcd3, run with input `to` (owner/others/all), then delete them again.
- The shell can't reach outside sites; probe them with a temporary workflow and push results to a scratch branch.
  `gh` can't use GraphQL or delete branches here.
- Mirror copy: changed files are also copied to `/home/claude/daily-board` when that folder exists.
