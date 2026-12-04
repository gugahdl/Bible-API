"""Turn a human Bible reference ("Salmos 23:1-6", "John 3:16") into a USFM id.

USFM ids are what the YouVersion API expects: ``PSA.23`` (chapter),
``JHN.3.16`` (verse) or ``PSA.23.1-6`` (verses in one chapter). Book names
are accepted in English and Portuguese, full or abbreviated, with or without
accents. A USFM id typed directly ("JHN.3.16") is accepted as is.
"""
from __future__ import annotations

import re
import unicodedata

# USFM code -> names and abbreviations (English and Portuguese).
_BOOKS: dict[str, tuple[str, ...]] = {
    "GEN": ("genesis", "gen", "gn", "ge"),
    "EXO": ("exodus", "exodo", "exo", "ex"),
    "LEV": ("leviticus", "levitico", "lev", "lv"),
    "NUM": ("numbers", "numeros", "num", "nm", "nu"),
    "DEU": ("deuteronomy", "deuteronomio", "deut", "deu", "dt"),
    "JOS": ("joshua", "josue", "josh", "js"),
    "JDG": ("judges", "juizes", "judg", "jz"),
    "RUT": ("ruth", "rute", "rt"),
    "1SA": ("1samuel", "1sam", "1sm", "1sa"),
    "2SA": ("2samuel", "2sam", "2sm", "2sa"),
    "1KI": ("1kings", "1reis", "1kgs", "1rs", "1ki"),
    "2KI": ("2kings", "2reis", "2kgs", "2rs", "2ki"),
    "1CH": ("1chronicles", "1cronicas", "1chr", "1cr", "1ch"),
    "2CH": ("2chronicles", "2cronicas", "2chr", "2cr", "2ch"),
    "EZR": ("ezra", "esdras", "ezr", "ed"),
    "NEH": ("nehemiah", "neemias", "neh", "ne"),
    "EST": ("esther", "ester", "est", "et"),
    "JOB": ("job", "jb"),
    "PSA": ("psalms", "psalm", "salmos", "salmo", "psa", "ps", "sl"),
    "PRO": ("proverbs", "proverbios", "prov", "pro", "pv", "pr"),
    "ECC": ("ecclesiastes", "eclesiastes", "eccl", "ecc", "ec"),
    "SNG": ("songofsongs", "songofsolomon", "canticos", "canticodoscanticos", "cantares", "song", "ct"),
    "ISA": ("isaiah", "isaias", "isa", "is"),
    "JER": ("jeremiah", "jeremias", "jer", "jr"),
    "LAM": ("lamentations", "lamentacoes", "lam", "lm"),
    "EZK": ("ezekiel", "ezequiel", "ezek", "ezk", "ez"),
    "DAN": ("daniel", "dan", "dn"),
    "HOS": ("hosea", "oseias", "hos", "os"),
    "JOL": ("joel", "jl"),
    "AMO": ("amos", "am"),
    "OBA": ("obadiah", "obadias", "obad", "ob"),
    "JON": ("jonah", "jonas", "jon", "jn"),
    "MIC": ("micah", "miqueias", "mic", "mq"),
    "NAM": ("nahum", "naum", "nah", "na"),
    "HAB": ("habakkuk", "habacuque", "hab", "hc"),
    "ZEP": ("zephaniah", "sofonias", "zeph", "sf"),
    "HAG": ("haggai", "ageu", "hag", "ag"),
    "ZEC": ("zechariah", "zacarias", "zech", "zc"),
    "MAL": ("malachi", "malaquias", "mal", "ml"),
    "MAT": ("matthew", "mateus", "matt", "mat", "mt"),
    "MRK": ("mark", "marcos", "mrk", "mk", "mc"),
    "LUK": ("luke", "lucas", "luk", "lk", "lc"),
    "JHN": ("john", "joao", "jhn", "jn"),
    "ACT": ("acts", "atos", "act", "at"),
    "ROM": ("romans", "romanos", "rom", "rm"),
    "1CO": ("1corinthians", "1corintios", "1cor", "1co"),
    "2CO": ("2corinthians", "2corintios", "2cor", "2co"),
    "GAL": ("galatians", "galatas", "gal", "gl"),
    "EPH": ("ephesians", "efesios", "eph", "ef"),
    "PHP": ("philippians", "filipenses", "phil", "php", "fp"),
    "COL": ("colossians", "colossenses", "col", "cl"),
    "1TH": ("1thessalonians", "1tessalonicenses", "1thess", "1ts", "1th"),
    "2TH": ("2thessalonians", "2tessalonicenses", "2thess", "2ts", "2th"),
    "1TI": ("1timothy", "1timoteo", "1tim", "1tm", "1ti"),
    "2TI": ("2timothy", "2timoteo", "2tim", "2tm", "2ti"),
    "TIT": ("titus", "tito", "tit", "tt"),
    "PHM": ("philemon", "filemom", "phlm", "phm", "fm"),
    "HEB": ("hebrews", "hebreus", "heb", "hb"),
    "JAS": ("james", "tiago", "jas", "tg"),
    "1PE": ("1peter", "1pedro", "1pet", "1pe"),
    "2PE": ("2peter", "2pedro", "2pet", "2pe"),
    "1JN": ("1john", "1joao", "1jn", "1jo"),
    "2JN": ("2john", "2joao", "2jn", "2jo"),
    "3JN": ("3john", "3joao", "3jn", "3jo"),
    "JUD": ("jude", "judas", "jud", "jd"),
    "REV": ("revelation", "apocalipse", "rev", "ap", "re"),
}

# "jn" is ambiguous (Jonah in PT abbreviations, John in EN): John wins.
_LOOKUP: dict[str, str] = {}
for _code, _names in _BOOKS.items():
    for _name in _names:
        _LOOKUP.setdefault(_name, _code)
_LOOKUP["jn"] = "JHN"
_LOOKUP["jo"] = "JHN"  # "Jo 3:16" is far more often John than Job

_USFM_RE = re.compile(r"^[1-3]?[A-Z]{2,3}\.\d+(\.\d+(-\d+(\.\d+)?)?)?$")
_HUMAN_RE = re.compile(
    r"^(?P<book>.+?)\s*(?P<chapter>\d+)"
    r"(?:\s*[:.,]\s*(?P<start>\d+)(?:\s*[-–]\s*(?P<end>\d+))?)?$"
)
# Leading ordinals: "1º", "I", "II", "First", "Primeiro"...
_ORDINALS = {
    "i": "1", "ii": "2", "iii": "3",
    "first": "1", "second": "2", "third": "3",
    "primeiro": "1", "primeira": "1", "segundo": "2", "segunda": "2",
    "terceiro": "3", "terceira": "3",
}


def _normalize_book(raw: str) -> str:
    # Ordinal marks first: NFKD would turn "º" into "o".
    text = raw.lower().replace("º", "").replace("ª", "")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    parts = re.split(r"[\s.]+", text.strip())
    if parts and parts[0] in _ORDINALS:
        parts[0] = _ORDINALS[parts[0]]
    return "".join(parts)


def to_usfm(reference: str) -> str | None:
    """Return the USFM id for ``reference``, or None if it isn't understood."""
    ref = reference.strip()
    if _USFM_RE.match(ref.upper()) and "." in ref:
        return ref.upper()

    match = _HUMAN_RE.match(ref)
    if not match:
        return None
    book = _LOOKUP.get(_normalize_book(match["book"]))
    if not book:
        return None

    usfm = f"{book}.{int(match['chapter'])}"
    if match["start"]:
        usfm += f".{int(match['start'])}"
        if match["end"] and int(match["end"]) > int(match["start"]):
            usfm += f"-{int(match['end'])}"
    return usfm
