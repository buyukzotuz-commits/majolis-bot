"""She'r muallifini aniqlash (Bekzod qoidasi, 2026-12-21).

She'r kanal egasiniki hisoblanadi, agar:
  - she'r ostida (yoki ustida) muallif imzosi yo'q bo'lsa, YOKI
  - imzodagi ism-familiya/tahallus kanal nomidagi shoir ismi bilan mos kelsa.
Imzo boshqa shoirniki bo'lsa, she'r na postga, na tahlilga olinadi.
"""
from __future__ import annotations

import re

from .translit import to_new_alphabet

# Kanal nomida uchraydigan, lekin ism bo'lmagan so'zlar
TITLE_STOP = {
    "ijodi", "ijod", "shoir", "şoir", "shoira", "şoira", "sheriyat", "şeriyat", "sherlari", "şerlari",
    "rasmiy", "kanali", "kanal", "blog", "official", "sahifasi", "she", "şe", "rlari", "dunyosi",
    "bilan", "va", "uz", "ijodkor", "adib", "yozuvchi",
}
END_PUNCT = ",.!?;:…"


def _tokens(text: str) -> list[str]:
    t = to_new_alphabet(text).lower()
    t = re.sub(r"[ʼ'`’‘]", "", t)
    return [w for w in re.findall(r"[^\W\d_]+", t) if len(w) >= 3]


def name_tokens(channel_title: str, channel_username: str = "") -> set[str]:
    toks = {w for w in _tokens(channel_title) if w not in TITLE_STOP}
    # Username ham ism bo'lishi mumkin: NajmiddinTURON, jontemir_t, bek_ali_ijodi
    uname = re.sub(r"([a-z])([A-Z])", r"\1 \2", channel_username).replace("_", " ")
    toks |= {w for w in _tokens(uname) if w not in TITLE_STOP}
    return toks


def _clean(line: str) -> str:
    line = re.sub(r"https?://\S+|t\.me/\S+|@\w+|#\S+", "", line)
    return line.strip(" \t-—–©*_~\"«»()[]|")


def looks_like_signature(line: str) -> bool:
    raw = line.strip()
    if not raw:
        return False
    if re.match(r"^(©|—|–|-{1,2}\s|muallif|муаллиф)", raw, re.I):
        return bool(_clean(re.sub(r"^(muallif|муаллиф)\s*:?", "", raw, flags=re.I)))
    c = _clean(raw)
    words = c.split()
    if not (1 <= len(words) <= 4) or c[-1:] in END_PUNCT:
        return False
    # Har bir so'z bosh harf bilan (ism-familiya shakli)
    return all(w[:1].isupper() for w in words if w[:1].isalpha()) and len(words) >= 2 or (
        len(words) == 1 and c.isupper() and len(c) >= 4)


def find_signature(text: str) -> str:
    """She'rning oxirgi (yoki birinchi) satridan imzoni topadi. Topilmasa bo'sh satr."""
    lines = [l for l in text.splitlines() if _clean(l)]
    if len(lines) < 3:
        return ""
    # Faqat oxirgi satr: birinchi satr ko'pincha she'r sarlavhasi bo'ladi.
    # She'r boshidagi boshqa shoir imzosini Gemini topadi (llm_signature).
    for line in (lines[-1],):
        if looks_like_signature(line):
            return _clean(re.sub(r"^(muallif|муаллиф)\s*:?", "", line.strip(), flags=re.I))
    return ""


def names_match(signature: str, owner: set[str]) -> bool:
    sig = [w for w in _tokens(signature) if w not in TITLE_STOP]
    if not sig:
        return True
    for a in sig:
        for b in owner:
            n = min(len(a), len(b), 5)
            if n >= 3 and a[:n] == b[:n]:
                return True
    return False


def is_owner_poem(text: str, channel_title: str, channel_username: str, llm_signature: str = "") -> tuple[bool, str]:
    """(kanal egasiniki-mi, topilgan imzo). LLM topgan imzo faqat matnda haqiqatan bo'lsa hisobga olinadi."""
    owner = name_tokens(channel_title, channel_username)
    sigs = []
    if llm_signature and _tokens(llm_signature) and \
            " ".join(_tokens(llm_signature)) in " ".join(_tokens(text)):
        sigs.append(llm_signature)
    h = find_signature(text)
    if h:
        sigs.append(h)
    for s in sigs:
        if not names_match(s, owner):
            return False, s
    return True, (sigs[0] if sigs else "")
