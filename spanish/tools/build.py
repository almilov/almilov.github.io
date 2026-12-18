#!/usr/bin/env python3
"""Собирает words.json и verbs.json для теста A1 из words.tsv.

words.json: 700 слов (es, ru, тема) с устойчивыми id.
verbs.json: все глаголы из темы «Глаголы» в трёх временах:
presente, pretérito perfecto, futuro simple (6 лиц).
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)

PRON = ["yo", "tú", "él / ella / usted", "nosotros", "vosotros", "ellos / ustedes"]
REFL = ["me", "te", "se", "nos", "os", "se"]
HABER = ["he", "has", "ha", "hemos", "habéis", "han"]
FUT_END = ["é", "ás", "á", "emos", "éis", "án"]

PRES_END = {
    "ar": ["o", "as", "a", "amos", "áis", "an"],
    "er": ["o", "es", "e", "emos", "éis", "en"],
    "ir": ["o", "es", "e", "imos", "ís", "en"],
}

# Полностью неправильные формы настоящего времени
PRES_FULL = {
    "ser": "soy eres es somos sois son",
    "estar": "estoy estás está estamos estáis están",
    "ir": "voy vas va vamos vais van",
    "tener": "tengo tienes tiene tenemos tenéis tienen",
    "venir": "vengo vienes viene venimos venís vienen",
    "decir": "digo dices dice decimos decís dicen",
    "oír": "oigo oyes oye oímos oís oyen",
    "dar": "doy das da damos dais dan",
    "ver": "veo ves ve vemos veis ven",
    "saber": "sé sabes sabe sabemos sabéis saben",
    "jugar": "juego juegas juega jugamos jugáis juegan",
    "elegir": "elijo eliges elige elegimos elegís eligen",
    "seguir": "sigo sigues sigue seguimos seguís siguen",
    "oler": "huelo hueles huele olemos oléis huelen",
    "reír": "río ríes ríe reímos reís ríen",
    "sonreír": "sonrío sonríes sonríe sonreímos sonreís sonríen",
    "actuar": "actúo actúas actúa actuamos actuáis actúan",
    "enviar": "envío envías envía enviamos enviáis envían",
    "construir": "construyo construyes construye construimos construís construyen",
    "incluir": "incluyo incluyes incluye incluimos incluís incluyen",
}
# Неправильная форма «yo» (остальные лица по правилу или со сменой корня)
YO = {
    "hacer": "hago", "poner": "pongo", "salir": "salgo", "traer": "traigo",
    "conocer": "conozco", "conducir": "conduzco", "nacer": "nazco",
    "crecer": "crezco", "dirigir": "dirijo",
}
# Смена корня (не действует для nosotros и vosotros)
STEM = {
    "o>ue": ["poder", "volver", "dormir", "costar", "encontrar", "recordar",
             "acostar", "morir", "mostrar", "doler", "soñar", "contar", "almorzar"],
    "e>ie": ["querer", "empezar", "cerrar", "pensar", "entender", "preferir",
             "despertar", "sentar", "sentir", "perder"],
    "e>i": ["pedir", "repetir", "vestir"],
}
FUT_STEM = {"tener": "tendr", "venir": "vendr", "poner": "pondr", "salir": "saldr",
            "poder": "podr", "saber": "sabr", "querer": "querr", "hacer": "har",
            "decir": "dir", "oír": "oir", "reír": "reir", "sonreír": "sonreir"}
PART = {"hacer": "hecho", "decir": "dicho", "ver": "visto", "escribir": "escrito",
        "poner": "puesto", "volver": "vuelto", "abrir": "abierto", "morir": "muerto",
        "romper": "roto", "leer": "leído", "oír": "oído", "traer": "traído",
        "creer": "creído", "reír": "reído", "sonreír": "sonreído"}
GUSTAR = {"gustar": ("gusta", "gustado", "gustará"),
          "encantar": ("encanta", "encantado", "encantará"),
          "doler": ("duele", "dolido", "dolerá")}
IO = ["me", "te", "le", "nos", "os", "les"]


def stem_change(stem, kind):
    a, b = kind.split(">")
    i = stem.rfind(a)
    return stem[:i] + b + stem[i + 1:]


def presente(base):
    if base in PRES_FULL:
        return PRES_FULL[base].split()
    stem, kind = base[:-2], base[-2:]
    forms = [stem + e for e in PRES_END[kind]]
    for k, verbs in STEM.items():
        if base in verbs:
            for p in (0, 1, 2, 5):
                forms[p] = stem_change(stem, k) + PRES_END[kind][p]
    if base in YO:
        forms[0] = YO[base]
    if base in ("tener",):
        pass
    return forms


def participio(base):
    if base in PART:
        return PART[base]
    return base[:-2] + ("ado" if base.endswith("ar") else "ido")


def futuro(base):
    s = FUT_STEM.get(base, base)
    return [s + e for e in FUT_END]


def conj(inf):
    if inf in GUSTAR:
        p, pp, f = GUSTAR[inf]
        return {
            "presente": [f"{IO[i]} {p}" for i in range(6)],
            "perfecto": [f"{IO[i]} ha {pp}" for i in range(6)],
            "futuro": [f"{IO[i]} {f}" for i in range(6)],
            "note": "нравится (кому): форма для одного предмета; для нескольких: gustan, han gustado, gustarán",
        }
    refl = inf.endswith("se")
    base = inf[:-2] if refl else inf
    pres = presente(base)
    perf = [f"{HABER[i]} {participio(base)}" for i in range(6)]
    fut = futuro(base)
    if refl:
        pres = [f"{REFL[i]} {x}" for i, x in enumerate(pres)]
        perf = [f"{REFL[i]} {x}" for i, x in enumerate(perf)]
        fut = [f"{REFL[i]} {x}" for i, x in enumerate(fut)]
    return {"presente": pres, "perfecto": perf, "futuro": fut}


def slug(s):
    return re.sub(r"[^\w]+", "-", s.lower()).strip("-")


def main():
    words, verbs, cat = [], [], None
    for line in open(os.path.join(HERE, "words.tsv"), encoding="utf-8"):
        line = line.rstrip("\n")
        if not line:
            continue
        if line.startswith("#"):
            cat = line[1:].strip()
            continue
        es, ru = line.split("\t")
        wid = "w-" + slug(es)
        words.append({"id": wid, "es": es, "ru": ru, "cat": cat})
        if cat == "Глаголы":
            v = {"id": "v-" + slug(es), "inf": es, "ru": ru}
            v.update(conj(es))
            verbs.append(v)
    ids = [w["id"] for w in words]
    assert len(ids) == len(set(ids)), "повтор id"
    json.dump({"persons": PRON, "words": words}, open(os.path.join(OUT, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    ESSENTIAL = ("ser estar tener hacer ir poder querer decir saber venir ver dar poner salir llegar deber llevar "
                 "hablar comer vivir trabajar necesitar gustar conocer pensar empezar volver dormir tomar buscar "
                 "encontrar beber comprar escribir leer abrir entender jugar pagar preferir").split()
    for v in verbs:
        v["essential"] = v["inf"] in ESSENTIAL
    json.dump({"persons": PRON, "tenses": {"presente": "настоящее", "perfecto": "прошедшее (he hecho)", "futuro": "будущее (haré)"}, "verbs": verbs},
              open(os.path.join(OUT, "verbs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    phrases = []
    for line in open(os.path.join(HERE, "phrases.tsv"), encoding="utf-8"):
        line = line.rstrip("\n")
        if line and not line.startswith("#"):
            es, ru = line.split("\t")
            phrases.append({"id": "p-" + slug(es), "es": es, "ru": ru})
    assert len({p["id"] for p in phrases}) == len(phrases), "повтор фразы"
    json.dump({"phrases": phrases}, open(os.path.join(OUT, "phrases.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(words), "слов,", len(verbs), "глаголов,", len(phrases), "фраз")


if __name__ == "__main__":
    main()
