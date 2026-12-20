"""Matnni yangilangan o'zbek lotin alifbosiga o'giradi (2026-yil 21-oktabr qonuni).

O‘→Ö, G‘→Ğ, Sh→Ş, Ch→Ç. Kirill yozuvidagi matn ham shu alifboga o'giriladi.
Tutuq belgisi ʼ (U+02BC) bilan yoziladi. URL va @username lar o'zgartirilmaydi.
"""
from __future__ import annotations

import re

APOS = "'’‘ʻʼ`´"  # eski matnlarda ishlatiladigan barcha apostrof turlari
VOWELS_CYR = "аеёиоуэюяўАЕЁИОУЭЮЯЎ"

CYR = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ж": "j", "з": "z", "и": "i",
    "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r",
    "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ш": "ş", "ч": "ç", "ў": "ö",
    "ғ": "ğ", "қ": "q", "ҳ": "h", "э": "e", "ё": "yo", "ю": "yu", "я": "ya",
    "ъ": "ʼ", "ь": "", "ы": "i", "щ": "ş",
}


def _case(src: str, out: str) -> str:
    if not out:
        return out
    if src.isupper():
        return out.upper() if len(out) == 1 else out[0].upper() + out[1:]
    return out


def cyr_to_latin(text: str) -> str:
    res = []
    for i, ch in enumerate(text):
        low = ch.lower()
        prev = text[i - 1] if i else ""
        if low == "е":
            out = "ye" if (not prev.isalpha() or prev in VOWELS_CYR or prev.lower() in "ъь") else "e"
        elif low == "ц":
            out = "ts" if prev and prev in VOWELS_CYR else "s"
        elif low in CYR:
            out = CYR[low]
        else:
            res.append(ch)
            continue
        # Butun so'z katta harfda bo'lsa (masalan, sarlavha), hammasini katta qilamiz
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if ch.isupper() and (nxt.isupper() or (prev.isupper() and not nxt.isalpha())):
            out = out.upper()
        else:
            out = _case(ch, out)
        res.append(out)
    return "".join(res)


_PROTECT = re.compile(r"(https?://\S+|t\.me/\S+|@\w+)")


def _old_latin_to_new(s: str) -> str:
    a = f"[{APOS}]"
    s = re.sub(rf"O{a}", "Ö", s)
    s = re.sub(rf"o{a}", "ö", s)
    s = re.sub(rf"G{a}", "Ğ", s)
    s = re.sub(rf"g{a}", "ğ", s)
    # s'h / c'h (Is'hoq) — endi oddiy sh/ch bo'lib qoladi, chunki Ş/Ç alohida harf
    s = re.sub(rf"([sScC]){a}([hH])", lambda m: m.group(1) + "\x00" + m.group(2), s)
    s = s.replace("SH", "Ş").replace("Sh", "Ş").replace("sh", "ş").replace("sH", "ş")
    s = s.replace("CH", "Ç").replace("Ch", "Ç").replace("ch", "ç").replace("cH", "ç")
    s = s.replace("\x00", "")
    # Qolgan apostroflar harflar orasida bo'lsa — tutuq belgisi
    s = re.sub(rf"(?<=\w)[{APOS}](?=\w)", "ʼ", s)
    return s


def to_new_alphabet(text: str) -> str:
    if not text:
        return text
    parts = _PROTECT.split(text)
    out = []
    for i, p in enumerate(parts):
        if i % 2 == 1:  # himoyalangan bo'lak (havola, @username)
            out.append(p)
        else:
            out.append(_old_latin_to_new(cyr_to_latin(p)))
    return "".join(out)
