#!/usr/bin/env python3
"""Тест A1: словарный запас и глаголы.

СЛОВА (схема от 13.12.2026)
1. Входной тест в три стороны: устно исп.→рус., устно рус.→исп., письменно рус.→исп.
   (письменно засчитывается только с артиклем). Верно во всех трёх = сразу в «базе».
2. Остальные слова проверяются парой (в обе стороны за раз).
   3 успешные парные проверки в разные дни в пределах 30 дней → слово в базе.
   Ошибка в любую сторону обнуляет серию.
3. Список пополняется: новые слова добавляются в words.tsv (тема «Мои слова»),
   потом python3 tools/build.py.

ГЛАГОЛЫ: v-<глагол>:presente|perfecto|futuro, все 6 лиц без ошибок;
выучено = 3 разные недели без ошибок, ошибка обнуляет серию.

  python3 tools/test.py next place-es 20    входной тест исп.→рус.
  python3 tools/test.py next place-ru 20    входной тест рус.→исп. устно
  python3 tools/test.py next place-wr 20    входной тест рус.→исп. письменно, с артиклем
  python3 tools/test.py next place-ruwr 20  объединённый: говорит и пишет одновременно (запись: place ru и place wr)
  python3 tools/test.py next pairs 20       парная проверка слов не из базы
  python3 tools/test.py next place-es 10 phrases  то же для фраз (id p-...)
  python3 tools/test.py next verbs 5
  python3 tools/test.py place es|ru|wr DATE --ok W-ID ... --fail W-ID ...
  python3 tools/test.py pair DATE --ok W-ID ... --fail W-ID ...
  python3 tools/test.py verb DATE --ok V-ID:tense ... --fail V-ID:tense ...
  python3 tools/test.py vform DATE --ok v-comer:presente:0 ... --fail ...   отдельная форма (лицо 0-5)
  python3 tools/test.py stats
"""
import datetime as dt, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda f: os.path.join(ROOT, f)
NEED, WINDOW, VNEED = 3, 30, 3
DIRS = ("es", "ru", "wr")


def load(f):
    return json.load(open(P(f), encoding="utf-8"))


def week(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"


def prog():
    try:
        p = load("progress.json")
    except FileNotFoundError:
        p = {}
    p.setdefault("words", {})
    p.setdefault("verbs", {})
    p.setdefault("log", [])
    p.setdefault("vforms", {})
    p["rules"] = {
        "words": "Входной тест в три стороны: устно исп.→рус., устно рус.→исп., письменно рус.→исп. (только с артиклем). Верно во всех трёх = сразу в базе и убирается из повторения. Остальные: 3 успешные проверки во всех трёх видах в разные дни за 30 дней = в базе. Ошибка обнуляет серию.",
        "verbs": "Глагол во времени: все 6 лиц верно в 3 разные недели. Ошибка обнуляет серию.",
    }
    return p


def save(p):
    json.dump(p, open(P("progress.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def words(kind=None):
    """Слова (w-...) и фразы (p-...) живут по одним правилам трёх проверок."""
    items = {}
    if kind in (None, "words"):
        items.update({w["id"]: w for w in load("words.json")["words"]})
    if kind in (None, "phrases"):
        items.update({p["id"]: p for p in load("phrases.json")["phrases"]})
    return items


def wstate(it):
    if not it:
        return "new"
    if it.get("base"):
        return "base"
    pl = it.get("place", {})
    if all(d in pl for d in DIRS):
        return "learning"
    return "placing"


def check_base(it, day):
    pl = it.get("place", {})
    if all(pl.get(d) is True for d in DIRS) and not it.get("base"):
        it["base"], it["via"] = day, "входной тест"
    d0 = dt.date.fromisoformat(day) - dt.timedelta(days=WINDOW)
    it["checks"] = sorted({c for c in it.get("checks", []) if dt.date.fromisoformat(c) > d0})
    if len(it["checks"]) >= NEED and not it.get("base"):
        it["base"], it["via"] = day, "3 проверки за 30 дней"


def new_item():
    return {"place": {}, "checks": [], "base": None}


def check_ids(ids, known, what):
    for i in ids:
        if i.split(":")[0] not in known:
            sys.exit(f"нет {what}: {i}")


def place(direction, day, ok, fail):
    W, p = words(), prog()
    check_ids(ok + fail, W, "слова")
    for wid, val in [(w, True) for w in ok] + [(w, False) for w in fail]:
        it = p["words"].setdefault(wid, new_item())
        it["place"][direction] = val
        check_base(it, day)
    p["log"].append({"date": day, "kind": "place-" + direction, "ok": len(ok), "fail": len(fail)})
    save(p); stats()


def pair(day, ok, fail):
    W, p = words(), prog()
    check_ids(ok + fail, W, "слова")
    for wid in ok:
        it = p["words"].setdefault(wid, new_item())
        if day not in it["checks"]:
            it["checks"].append(day)
        check_base(it, day)
    for wid in fail:
        p["words"].setdefault(wid, new_item())["checks"] = []
    p["log"].append({"date": day, "kind": "pairs", "ok": len(ok), "fail": len(fail)})
    save(p); stats()


def verb(day, ok, fail):
    V = {v["id"] for v in load("verbs.json")["verbs"]}
    p, wk = prog(), week(day)
    check_ids(ok + fail, V, "глагола")
    for u in ok:
        it = p["verbs"].setdefault(u, {"weeks": [], "errors": 0})
        if wk not in it["weeks"]:
            it["weeks"].append(wk)
    for u in fail:
        it = p["verbs"].setdefault(u, {"weeks": [], "errors": 0})
        it["weeks"], it["errors"] = [], it["errors"] + 1
    p["log"].append({"date": day, "kind": "verbs", "ok": len(ok), "fail": len(fail)})
    save(p); stats()


def vform(day, ok, fail):
    """Форма глагола: v-id:tense:лицо. Освоена = верно в 3 разные дня за 30 дней без ошибки после."""
    V = {v["id"] for v in load("verbs.json")["verbs"]}
    for u in ok + fail:
        vid, t, i = u.split(":")
        if vid not in V or t not in ("presente", "perfecto", "futuro") or not 0 <= int(i) <= 5:
            sys.exit(f"неизвестная форма: {u}")
    p = prog()
    for u in ok:
        it = p["vforms"].setdefault(u, {"checks": [], "fails": 0})
        if day not in it["checks"]:
            it["checks"].append(day)
        it["last"] = "ok"
    for u in fail:
        it = p["vforms"].setdefault(u, {"checks": [], "fails": 0})
        it["checks"], it["fails"], it["last"] = [], it["fails"] + 1, "fail"
    p["log"].append({"date": day, "kind": "vforms", "ok": len(ok), "fail": len(fail)})
    save(p)
    print(f"форм отмечено: верно {len(ok)}, ошибок {len(fail)}")


def nxt(kind, n, today, which="words"):
    W, p = words(which), prog()
    if kind == "verbs":
        out = []
        for v in load("verbs.json")["verbs"]:
            for t in ("presente", "perfecto", "futuro"):
                u = f'{v["id"]}:{t}'
                it = p["verbs"].get(u)
                if not it or (len(it["weeks"]) < VNEED and week(today) not in it["weeks"]):
                    out.append(u)
        print("\n".join(out[:n]))
        return
    if kind == "place-ruwr":
        # объединённый тест: рус→исп устно и письменно одновременно
        out = [w for w in W if not {"ru", "wr"} <= set(p["words"].get(w, {}).get("place", {}))]
        for w in out[:n]:
            print(f'{w}\t{W[w]["es"]}\t{W[w]["ru"]}')
        return
    if kind in ("place-es", "place-ru", "place-wr"):
        d = kind[-2:]
        out = [w for w in W if d not in p["words"].get(w, {}).get("place", {})]
    else:
        out = [w for w in W if wstate(p["words"].get(w)) == "learning" and today not in p["words"][w]["checks"]]
    for w in out[:n]:
        print(f'{w}\t{W[w]["es"]}\t{W[w]["ru"]}')


def stats():
    for which in ("words", "phrases"):
        print("ФРАЗЫ" if which == "phrases" else "СЛОВА")
        stats1(which)


def stats1(which):
    W, p = words(which), prog()
    c = {"new": 0, "placing": 0, "learning": 0, "base": 0}
    for w in W:
        c[wstate(p["words"].get(w))] += 1
    print("слова:", c, f'база {c["base"]}/{len(W)} = {round(100*c["base"]/len(W))}%')
    for d, n in (("es", "устно исп→рус"), ("ru", "устно рус→исп"), ("wr", "письменно рус→исп")):
        k = sum(1 for w in W if d in p["words"].get(w, {}).get("place", {}))
        print(f"входной тест {n}: {k}/{len(W)}")
    L = {"green": 0, "yellow": 0, "red": 0, "grey": 0}
    for w in W:
        L[light(p["words"].get(w))] += 1
    print(f'светофор: зелёный {L["green"]}, жёлтый {L["yellow"]}, красный {L["red"]}, не проверено {L["grey"]}')


def light(it):
    """зелёный: верно все 3; жёлтый: верно 1-2; красный: проверено, верных нет."""
    pl = (it or {}).get("place", {})
    if not pl:
        return "grey"
    k = sum(1 for d in DIRS if pl.get(d) is True)
    return "green" if k == 3 else "yellow" if k else "red"


def args(a):
    ok, fail, cur = [], [], None
    for x in a:
        if x in ("--ok", "--fail"):
            cur = ok if x == "--ok" else fail
        else:
            cur.append(x)
    return ok, fail


if __name__ == "__main__":
    a = sys.argv[1:]
    today = dt.date.today().isoformat()
    if a[0] == "next":
        nxt(a[1], int(a[2]) if len(a) > 2 else 20, today, a[3] if len(a) > 3 else "words")
    elif a[0] == "place":
        place(a[1], a[2], *args(a[3:]))
    elif a[0] == "pair":
        pair(a[1], *args(a[2:]))
    elif a[0] == "verb":
        verb(a[1], *args(a[2:]))
    elif a[0] == "vform":
        vform(a[1], *args(a[2:]))
    elif a[0] == "stats":
        stats()
