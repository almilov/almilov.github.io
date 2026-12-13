#!/usr/bin/env python3
"""Тест A1: выбор следующей порции и запись результатов.

Единицы теста:
  w-<слово>:es        испанский → русский
  w-<слово>:ru        русский → испанский
  v-<глагол>:presente / :perfecto / :futuro   все 6 лиц без ошибок

Правило «выучено»: ответ без ошибок в 3 разные недели (ISO-неделя).
Одна проверка в неделю засчитывается один раз. Ошибка обнуляет серию.

  python3 tools/test.py next words-es 20     следующие 20 слов исп.→рус.
  python3 tools/test.py next words-ru 20     следующие 20 слов рус.→исп.
  python3 tools/test.py next verbs 5         следующие 5 глаголо-времён
  python3 tools/test.py record 2026-12-12 --ok ID ... --fail ID ...
  python3 tools/test.py stats
"""
import datetime as dt, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda f: os.path.join(ROOT, f)
NEED = 3


def load(f):
    return json.load(open(P(f), encoding="utf-8"))


def week(d):
    y, w, _ = dt.date.fromisoformat(d).isocalendar()
    return f"{y}-W{w:02d}"


def units():
    words = load("words.json")["words"]
    verbs = load("verbs.json")["verbs"]
    u = {}
    for w in words:
        u[w["id"] + ":es"] = ("words-es", w["es"], w["ru"])
        u[w["id"] + ":ru"] = ("words-ru", w["ru"], w["es"])
    for v in verbs:
        for t in ("presente", "perfecto", "futuro"):
            u[f'{v["id"]}:{t}'] = ("verbs", f'{v["inf"]} ({v["ru"]}), {t}', " · ".join(v[t]))
    return u


def prog():
    try:
        return load("progress.json")
    except FileNotFoundError:
        return {"rule": "выучено = без ошибок в 3 разные недели; ошибка обнуляет серию", "items": {}, "log": []}


def save(p):
    json.dump(p, open(P("progress.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def nxt(kind, n, today):
    u, p = units(), prog()
    wk = week(today)
    started, new = [], []
    for uid, (k, q, a) in u.items():
        if k != kind:
            continue
        it = p["items"].get(uid)
        if it is None:
            new.append(uid)
        elif len(it["weeks"]) < NEED and wk not in it["weeks"]:
            started.append(uid)
    for uid in (started + new)[:n]:
        print(f"{uid}\t{u[uid][1]}\t=> {u[uid][2]}")


def record(day, ok, fail):
    u, p = units(), prog()
    wk = week(day)
    for uid in ok + fail:
        if uid not in u:
            sys.exit(f"нет такой единицы: {uid}")
    for uid in ok:
        it = p["items"].setdefault(uid, {"weeks": [], "errors": 0, "last": day})
        if wk not in it["weeks"]:
            it["weeks"].append(wk)
        it["last"] = day
    for uid in fail:
        it = p["items"].setdefault(uid, {"weeks": [], "errors": 0, "last": day})
        it["weeks"], it["errors"], it["last"] = [], it["errors"] + 1, day
    p["log"].append({"date": day, "ok": len(ok), "fail": len(fail)})
    save(p)
    stats()


def stats():
    u, p = units(), prog()
    out = {}
    for uid, (k, *_) in u.items():
        it = p["items"].get(uid)
        s = "new" if it is None else "learned" if len(it["weeks"]) >= NEED else "progress" if it["weeks"] else "error"
        out.setdefault(k, {"new": 0, "error": 0, "progress": 0, "learned": 0})[s] += 1
    for k, v in out.items():
        print(k, v)


if __name__ == "__main__":
    a = sys.argv[1:]
    today = dt.date.today().isoformat()
    if a[0] == "next":
        nxt(a[1], int(a[2]) if len(a) > 2 else 20, today)
    elif a[0] == "record":
        day, ok, fail, cur = a[1], [], [], None
        for x in a[2:]:
            if x in ("--ok", "--fail"):
                cur = ok if x == "--ok" else fail
            else:
                cur.append(x)
        record(day, ok, fail)
    elif a[0] == "stats":
        stats()
