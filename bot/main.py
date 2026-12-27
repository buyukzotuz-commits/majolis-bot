"""MAJOLIS UN-NAFOIS avtomatik postlari.

Buyruqlar:
  python -m bot.main post       — bitta she'r tanlab, rasm bilan kanalga chiqaradi
  python -m bot.main article    — kunlik eng yaxshi/eng zaif she'r maqolasini Bekzodga tasdiqlashga yuboradi
  python -m bot.main approvals  — "Tasdiqlash" tugmasi bosilganini tekshirib, maqolani chiqaradi
"""
from __future__ import annotations

import html
import re
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config, gemini, prompts
from .scraper import SourcePost, age_days, download, fetch_all, looks_like_poem
from .translit import to_new_alphabet
from .author import is_owner_poem
from .telegram_api import CAPTION_LIMIT, Telegram, split_text

TASHKENT = ZoneInfo(config.TZ)


# ---------------- holat (state.json) ----------------
def load_state() -> dict:
    try:
        with open(config.STATE_PATH, encoding="utf-8") as f:
            st = json.load(f)
    except FileNotFoundError:
        st = {}
    st.setdefault("posted", [])          # chiqarilgan yoki rad etilgan manba post ID lari
    st.setdefault("post_log", [])        # [{post_id, channel, at}]
    st.setdefault("scores", {})          # post_id -> {score, is_poem, reason}
    st.setdefault("articles", {})        # sana -> {status, text, dm_message_id}
    st.setdefault("update_offset", 0)
    return st


def save_state(st: dict):
    st["posted"] = st["posted"][-3000:]
    st["post_log"] = st["post_log"][-500:]
    if len(st["scores"]) > 4000:
        st["scores"] = dict(list(st["scores"].items())[-3000:])
    os.makedirs(os.path.dirname(config.STATE_PATH), exist_ok=True)
    with open(config.STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def today_tashkent() -> str:
    return datetime.now(TASHKENT).strftime("%Y-%m-%d")


# ---------------- yig'ish va baholash ----------------
def collect(max_age_days: float) -> list[SourcePost]:
    posts = fetch_all(config.SOURCE_CHANNELS)
    poems = [p for p in posts if looks_like_poem(p.text) and age_days(p) <= max_age_days]
    print(f"Jami {len(posts)} post, she'rga o'xshagani: {len(poems)}")
    return poems


def _int(v) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def score_posts(st: dict, posts: list[SourcePost]):
    # "signature" maydoni yo'q eski baholar qayta baholanadi (muallif tekshiruvi uchun)
    todo = [p for p in posts if "worthy" not in st["scores"].get(p.post_id, {})]
    for i in range(0, len(todo), 30):
        batch = todo[i:i + 30]
        items = "\n\n".join(f"### id: {p.post_id}\n{p.text[:1500]}" for p in batch)
        try:
            res = gemini.text(prompts.SELECT.format(items=items), as_json=True, temperature=0.2)
        except Exception as e:
            print(f"[ogohlantirish] baholashda xato: {e}")
            continue
        for it in res.get("items", []):
            if it.get("id") in {p.post_id for p in batch}:
                st["scores"][it["id"]] = {"score": _int(it.get("score")),
                                          "is_poem": bool(it.get("is_poem", True)),
                                          "signature": str(it.get("signature") or "")[:100],
                                          "complete": bool(it.get("complete", True)),
                                          "worthy": bool(it.get("analysis_worthy", True)),
                                          "reason": str(it.get("reason", ""))[:200]}


def is_complete(st: dict, p: SourcePost) -> bool:
    sc = st["scores"].get(p.post_id, {})
    if not sc.get("complete", True):
        print(f"To'liq emas (parcha) — {p.url} tahlilga olinmaydi")
        return False
    if not sc.get("worthy", True):
        print(f"Mazmuni tahlilga arzimaydi — {p.url}")
        return False
    lines = [l for l in p.text.splitlines() if l.strip()]
    # Bekzod (2026-12-22): juda kichik she'rlar tahlilga olinmaydi
    if len(lines) < config.MIN_ANALYSIS_LINES or len(p.text) < config.MIN_ANALYSIS_CHARS:
        print(f"Juda qisqa ({len(lines)} satr) — {p.url} tahlilga olinmaydi")
        return False
    if p.has_video and len(lines) < 8:  # videoli postdagi qisqa matn odatda parcha bo'ladi
        print(f"Videoli parcha — {p.url} tahlilga olinmaydi")
        return False
    return True


def ranked(st: dict, posts: list[SourcePost]) -> list[tuple[int, SourcePost]]:
    out = []
    for p in posts:
        s = st["scores"].get(p.post_id)
        if not (s and s["is_poem"]):
            continue
        if config.OWNER_ONLY:
            ok, sig = is_owner_poem(p.text, p.channel_title, p.channel, s.get("signature", ""))
            if not ok:
                print(f"Boshqa muallif ({sig}) — {p.url} o'tkazib yuborildi")
                continue
        out.append((s["score"], p))
    out.sort(key=lambda x: (-x[0], age_days(x[1])))
    return out


# ---------------- post yozish ----------------
def alpha(text: str) -> str:
    return to_new_alphabet(text) if config.NEW_ALPHABET else text


def credit_block(p: SourcePost) -> str:
    sign = f"\n\n{config.TARGET_CHANNEL}" if config.TARGET_CHANNEL.startswith("@") else ""
    return (f"\n\n✍️ <b>{html.escape(alpha(p.channel_title))}</b>\n"
            f"🔗 <a href=\"{html.escape(p.url)}\">Manba</a>{sign}")


def publish_poem(tg: Telegram, p: SourcePost, text: str):
    body = html.escape(alpha(text), quote=False) + credit_block(p)
    media, kind = None, None
    # Bekzod qoidasi (2026-12-21): she'r bilan birga qo'yilgan video ham kanalga joylanadi
    if p.video:
        media = download(p.video)
        kind = "video" if media else None
        if media and len(media) > 49 * 1024 * 1024:  # Bot API yuklash chegarasi 50 MB
            media, kind = None, None
    if media is None and p.has_video:
        body += f"\n🎬 <a href=\"{html.escape(p.url)}\">" + alpha("She'rni videoda tinglang") + "</a>"
    if media is None and config.COPY_SOURCE_PHOTO and p.photo:
        media = download(p.photo)
        kind = "photo" if media else None
    if media is None and config.IMAGES_ENABLED:
        try:
            media, kind = gemini.image(prompts.IMAGE.format(poem=text[:1500])), "photo"
        except Exception as e:
            print(f"[ogohlantirish] rasm yaratilmadi, post rasmsiz chiqadi: {e}")
    send = tg.send_video if kind == "video" else tg.send_photo
    if media and len(body) <= CAPTION_LIMIT:
        send(config.TARGET_CHANNEL, media, caption=body)
    elif media:
        send(config.TARGET_CHANNEL, media)
        tg.send_message(config.TARGET_CHANNEL, body)
    else:
        tg.send_message(config.TARGET_CHANNEL, body)


POST_HOURS = [8, 10, 12, 14, 16, 18]   # Toshkent vaqti
ARTICLE_DRAFT_HOUR = 9                  # qoralamalar shu soatdan keyin yuboriladi


def current_slot(now: datetime | None = None) -> str | None:
    now = now or datetime.now(TASHKENT)
    hours = [h for h in POST_HOURS if h <= now.hour]
    if not hours or now.hour - hours[-1] >= 2:  # 2 soatdan kechikkan slot o'tkazib yuboriladi
        return None
    return f"{now:%Y-%m-%d}T{hours[-1]:02d}:00"


def slot_done(st: dict, slot: str) -> bool:
    return any(x["at"][:16] >= slot for x in st["post_log"])


def cmd_tick(st: dict, tg: Telegram):
    """Har 30 daqiqada ishga tushadi: tasdiqlar, maqola qoralamalari va navbatdagi she'r."""
    now = datetime.now(TASHKENT)
    if now.hour >= ARTICLE_DRAFT_HOUR:
        try:
            cmd_article(st, tg)
        except Exception as e:
            print(f"[XATO] maqola bosqichi: {e}")
    slot = current_slot(now)
    if slot and not slot_done(st, slot):
        print(f"Slot {slot}: she'r chiqariladi")
        cmd_post(st, tg)
    else:
        print(f"Hozir chiqariladigan she'r yo'q (slot: {slot})")


def cmd_post(st: dict, tg: Telegram):
    poems = [p for p in collect(config.MAX_POST_AGE_DAYS) if p.post_id not in st["posted"]]
    score_posts(st, poems)
    cands = [(s, p) for s, p in ranked(st, poems) if s >= config.MIN_QUALITY]
    if not cands:
        print("Mos she'r topilmadi, bu safar post chiqmaydi.")
        return
    # Bir kunda bitta muallifdan ikki marta chiqmasin (iloji bo'lsa)
    today = today_tashkent()
    used = {x["channel"] for x in st["post_log"] if x["at"].startswith(today)}
    cands.sort(key=lambda sp: sp[1].channel in used)  # barqaror saralash: yangi mualliflar oldinda

    for score, p in cands[:3]:
        text = p.text
        if config.FIX_TYPOS:
            try:
                pr = gemini.text(prompts.PROOFREAD.format(poem=p.text), as_json=True, temperature=0)
                if not pr.get("ok_to_publish", True):
                    print(f"{p.post_id} o'tkazib yuborildi: {pr.get('problem')}")
                    st["posted"].append(p.post_id)
                    continue
                text = pr.get("text") or p.text
                if pr.get("fixes"):
                    print(f"Imlo tuzatishlari ({p.post_id}): {pr['fixes']}")
            except Exception as e:
                print(f"[ogohlantirish] imlo tekshiruvi ishlamadi, asl matn qoldi: {e}")
        publish_poem(tg, p, text)
        st["posted"].append(p.post_id)
        st["post_log"].append({"post_id": p.post_id, "channel": p.channel,
                               "at": datetime.now(TASHKENT).isoformat(timespec="minutes")})
        print(f"Chiqarildi: {p.url} (baho {score})")
        return
    print("Nomzodlar tekshiruvdan o'tmadi.")


# ---------------- kunlik maqolalar ----------------
# Bekzod (2026-12-20): kuniga 2 maqola — 12:00 da eng yaxshi, 18:00 da eng zaif she'r tahlili.
ARTICLE_SLOTS = {"best": "12:00", "worst": "18:00"}
ARTICLE_LABEL = {"best": "Eng yaxshi she'r tahlili", "worst": "Ishlov talab qiladigan she'r tahlili"}

_QUOTE_RE = re.compile(r"«([^»]{3,400})»")


def _norm(t: str) -> str:
    t = to_new_alphabet(t).lower()
    return re.sub(r"[^\w]+", " ", t).strip()


def missing_quotes(article: str, poem: str) -> list[str]:
    """Maqoladagi « » iqtiboslardan asl she'rda yo'qlarini qaytaradi ("a / b" ko'rinishidagi har bo'lak alohida tekshiriladi)."""
    src = _norm(poem)
    bad = []
    for q in _QUOTE_RE.findall(article):
        pieces = [_norm(x) for x in q.split("/")]
        if any(x and x not in src for x in pieces):
            bad.append(q)
    return bad


_VOWELS = set("aeiouöAEIOUÖ")


def syllable_table(poem: str) -> str:
    """Barmoq vazni uchun har satrdagi hijo (unli) sonini hisoblaydi."""
    rows = []
    for line in to_new_alphabet(poem).splitlines():
        if line.strip():
            rows.append(f"{sum(ch in _VOWELS for ch in line)} hijo | {line.strip()}")
        else:
            rows.append("")
    return "\n".join(rows)


def write_article(kind: str, p: SourcePost) -> tuple[str, list[str]]:
    tmpl = prompts.ARTICLE_BEST if kind == "best" else prompts.ARTICLE_WORST
    draft = gemini.text(tmpl.format(author=p.channel_title, url=p.url, text=p.text,
                                    syllables=syllable_table(p.text)), temperature=0.6)
    edited = gemini.text(prompts.EDIT.format(poem=p.text, article=draft), temperature=0.2) or draft
    if len(edited) > 5000:
        edited = gemini.text("Quyidagi maqolani uslubi va mazmunini saqlab, 4300 belgigacha qisqartir. Faqat matnni qaytar.\n\n"
                             + edited, temperature=0.2) or edited
    return edited, missing_quotes(edited, p.text)


def _send_draft(st: dict, tg: Telegram, aid: str) -> bool:
    """Qoralamani Bekzodga tugmalar bilan yuboradi. Muvaffaqiyatli bo'lsa True."""
    art = st["articles"][aid]
    kind = aid.rsplit("-", 1)[1]
    warn = ""
    if art.get("bad_quotes"):
        warn = ("\n⚠️ Asl she'rda topilmagan iqtiboslar (tekshirib ko'ring):\n"
                + "\n".join("• " + html.escape(alpha(q), quote=False) for q in art["bad_quotes"]) + "\n")
    head = (f"📝 <b>{ARTICLE_LABEL[kind]}</b>\n"
            f"Chiqish vaqti: {art['publish_at'].replace('T', ' ')} (tasdiqlasangiz; vaqti o'tgan bo'lsa, tasdiqdan keyin 30–60 daqiqa ichida)\n"
            f"She'r: {html.escape(art['source'])}, {len(art['text'])} belgi\n{warn}\n")
    fh, ff = article_frame(art)
    chunks = split_text(head + fh + html.escape(art["text"], quote=False) + ff, 3900)
    n = art.setdefault("nonce", os.urandom(3).hex())  # eski tugmalar yangi qoralamaga ta'sir qilmasin
    kb = {"inline_keyboard": [[{"text": "✅ Tasdiqlash", "callback_data": f"approve:{aid}:{n}"},
                               {"text": "❌ Rad etish", "callback_data": f"reject:{aid}:{n}"}]]}
    try:
        for i, c in enumerate(chunks):
            tg.send_message(config.ADMIN_CHAT_ID, c, reply_markup=kb if i == len(chunks) - 1 else None)
    except RuntimeError as e:
        print(f"[XATO] {aid} qoralamasini Bekzodga yuborib bo'lmadi: {e}. "
              "Bekzod botga /start yozganmi va ADMIN_CHAT_ID to'g'rimi? Keyingi ishga tushishda qayta yuboriladi.")
        art["status"] = "undelivered"
        return False
    art["status"] = "pending"
    print(f"{aid} maqolasi Bekzodga yuborildi ({len(art['text'])} belgi).")
    return True


def cmd_article(st: dict, tg: Telegram):
    """Ikkala maqola qoralamasini tayyorlab, Bekzodga tasdiqlashga yuboradi (takror chaqirilsa xavfsiz)."""
    day = today_tashkent()
    if not config.ADMIN_CHAT_ID:
        raise RuntimeError("ADMIN_CHAT_ID o'rnatilmagan: maqolani tasdiqlashga yuborib bo'lmaydi")
    # Avval yozilgan, lekin yetkazilmagan qoralamalarni qayta yuboramiz (qayta yozmasdan)
    for aid, art in list(st["articles"].items()):
        if aid.startswith(day) and art["status"] == "undelivered":
            _send_draft(st, tg, aid)
    todo = [k for k in ARTICLE_SLOTS if f"{day}-{k}" not in st["articles"]]
    if not todo:
        return
    # Oldin tahlil qilingan she'rlar qayta olinmaydi
    analyzed = {a.get("source") for a in st["articles"].values()} | set(st.get("analyzed", []))
    r = []
    # Avval so'nggi 1 kun; yetmasa oyna kengaytiriladi (27-dekabrda 1 kunlik oynada mos she'r qolmagan edi)
    for days in (1.0, 3.0, config.ANALYSIS_MAX_DAYS):
        poems = [p for p in collect(days) if p.url not in analyzed]
        score_posts(st, poems)
        # Bekzod qoidasi (2026-12-21): tahlilga faqat to'liq va mazmuni arzirli she'r olinadi
        r = [(sc, p) for sc, p in ranked(st, poems) if is_complete(st, p)]
        if len(r) >= len(todo):
            break
        print(f"So'nggi {days:g} kunda tahlilga mos she'r yetarli emas ({len(r)} ta), oyna kengaytiriladi")
    if not r:
        print("Tahlil uchun mos she'r topilmadi.")
        return
    picks = {"best": r[0], "worst": r[-1] if len(r) > 1 else None}
    todo = [k for k in todo if picks[k] is not None]
    for kind in todo:
        score, p = picks[kind]
        try:
            text, bad = write_article(kind, p)
        except Exception as e:
            print(f"[ogohlantirish] {kind} maqola yozilmadi: {e}")
            continue
        text = alpha(text)
        aid = f"{day}-{kind}"
        if config.DRY_RUN:
            print(f"===== {aid} =====\n{text}\nShubhali iqtiboslar: {bad}\n=====")
        st["articles"][aid] = {"status": "undelivered", "text": text, "source": p.url, "score": score,
                               "author": p.channel_title, "title": poem_title(p.text),
                               "bad_quotes": bad, "publish_at": f"{day}T{ARTICLE_SLOTS[kind]}"}
        _send_draft(st, tg, aid)
        st.setdefault("analyzed", []).append(p.url)
        st["analyzed"] = st["analyzed"][-500:]


def poem_title(text: str) -> str:
    """She'r nomi: birinchi satr (sarlavha yoki ilk misra)."""
    for line in text.splitlines():
        line = re.sub(r"#\S+|@\w+|https?://\S+", "", line).strip(" \t\"«»*_")
        if line:
            line = line.rstrip(",;:—–- ")
            return line if len(line) <= 70 else line[:67].rstrip() + "..."
    return ""


def _fill_poem_info(art: dict):
    """Eski yozuvlarda muallif/sarlavha bo'lmasa, manba kanaldan topib oladi."""
    if art.get("author") and art.get("title"):
        return
    try:
        ch = art["source"].split("/")[-2]
        from .scraper import fetch_channel
        for p in fetch_channel(ch):
            if p.url == art["source"]:
                art["author"], art["title"] = p.channel_title, poem_title(p.text)
                return
    except Exception as e:
        print(f"[ogohlantirish] she'r ma'lumoti topilmadi: {e}")


def article_frame(art: dict) -> tuple[str, str]:
    """Bekzod qoidasi (2026-12-21): qaysi she'r tahlil qilinayotgani va manbasi aniq ko'rsatilsin."""
    _fill_poem_info(art)
    author = html.escape(alpha(art.get("author", "")), quote=False)
    title = html.escape(alpha(art.get("title", "")), quote=False)
    url = html.escape(art["source"])
    head = "📖 <b>" + alpha("Tahlil qilinayotgan she'r") + ":</b> "
    head += f"«{title}»" if title else alpha("she'r")
    if author:
        head += f" — {author}"
    head += f"\n🔗 <a href=\"{url}\">" + alpha("She'rni to'liq o'qish (manba)") + "</a>\n\n"
    foot = f"\n\n📚 <b>Manba:</b> {author + ', ' if author else ''}<a href=\"{url}\">{url}</a>"
    return head, foot


def publish_due(st: dict, tg: Telegram):
    """Tasdiqlangan va vaqti kelgan maqolalarni kanalga chiqaradi."""
    now = datetime.now(TASHKENT).strftime("%Y-%m-%dT%H:%M")
    for aid, art in sorted(st["articles"].items()):
        if art["status"] != "approved" or art.get("publish_at", "") > now:
            continue
        sign = f"\n\n{config.TARGET_CHANNEL}" if config.TARGET_CHANNEL.startswith("@") else ""
        head, foot = article_frame(art)
        # Yuborilgan bo'laklar sanaladi: uzilishdan keyin qayta ishga tushsa, takror yuborilmaydi
        for i, c in enumerate(split_text(head + html.escape(art["text"], quote=False) + foot + sign)):
            if i < art.get("sent_chunks", 0):
                continue
            tg.send_message(config.TARGET_CHANNEL, c)
            art["sent_chunks"] = i + 1
        art["status"] = "published"
        print(f"{aid} maqolasi kanalga chiqdi.")
        if config.ADMIN_CHAT_ID:
            tg.send_message(config.ADMIN_CHAT_ID, f"📢 Maqola kanalga chiqdi: {aid}")


# ---------------- tasdiqlash ----------------
def cmd_approvals(st: dict, tg: Telegram):
    updates = tg.get_updates(st["update_offset"] + 1 if st["update_offset"] else None)
    print(f"Telegram yangilanishlari: {len(updates)} ta")
    for u in updates:
        cq = u.get("callback_query") or {}
        print(f"  update {u['update_id']}: {'callback ' + cq.get('data', '') if cq else 'message'}")
    for u in updates:
        st["update_offset"] = max(st["update_offset"], u["update_id"])
        msg = u.get("message")
        if msg and msg.get("text", "").startswith("/start") and msg["chat"]["type"] == "private":
            tg.send_message(msg["chat"]["id"], f"Sizning chat ID raqamingiz: <code>{msg['chat']['id']}</code>")
            continue
        cq = u.get("callback_query")
        if not cq:
            continue
        if str(cq["from"]["id"]) != str(config.ADMIN_CHAT_ID):
            tg.answer_callback(cq["id"], "Ruxsat yoʼq")
            continue
        action, _, rest = cq.get("data", "").partition(":")
        aid, _, nonce = rest.partition(":")
        art = st["articles"].get(aid)
        if not art or art["status"] != "pending" or art.get("nonce", "") != nonce:
            tg.answer_callback(cq["id"], "Bu maqola allaqachon koʼrib çiqilgan")
            continue
        chat_id, mid = cq["message"]["chat"]["id"], cq["message"]["message_id"]
        tg.edit_markup(chat_id, mid)
        if action == "approve":
            art["status"] = "approved"
            when = art.get("publish_at", "").replace("T", " ")
            tg.answer_callback(cq["id"], "Tasdiqlandi")
            tg.send_message(chat_id, f"✅ Tasdiqlandi. Maqola {when} da chiqadi "
                                     f"(vaqti oʼtgan boʼlsa, bir soat ichida).")
        elif action == "reject":
            art["status"] = "rejected"
            tg.answer_callback(cq["id"], "Rad etildi")
            tg.send_message(chat_id, f"❌ {aid} maqolasi chiqarilmaydi.")
    publish_due(st, tg)
    # Eski maqola matnlarini saqlamaymiz (repo hajmi uchun)
    for d in sorted(st["articles"])[:-28]:
        st["articles"].pop(d)


def main(argv=None):
    argv = argv or sys.argv[1:]
    cmd = argv[0] if argv else "post"
    st = load_state()
    tg = Telegram()
    try:
        if cmd in ("post", "article", "tick"):
            if not config.TARGET_CHANNEL and config.DRY_RUN:
                config.TARGET_CHANNEL = "@KANAL_SINOV"
            if not config.TARGET_CHANNEL:
                raise RuntimeError("TARGET_CHANNEL o'rnatilmagan")
            cmd_approvals(st, tg)  # har ishga tushganda tasdiqlarni ham tekshiramiz
        if cmd == "publish":  # Bekzod so'zda tasdiqlaganda: python -m bot.main publish 2026-12-21-best
            art = st["articles"][argv[1]]
            if art["status"] in ("pending", "approved"):
                art["status"] = "approved"
                art["publish_at"] = "2000-01-01T00:00"
                publish_due(st, tg)
            return
        if cmd == "sample":  # faqat dry_run=1 bilan: bugungi she'rlar bo'yicha namuna maqolalarni logga chiqaradi
            if not config.DRY_RUN:
                raise RuntimeError("sample faqat dry_run=1 bilan ishlaydi")
            config.TARGET_CHANNEL = config.TARGET_CHANNEL or "@KANAL_SINOV"
            st["articles"] = {}
            cmd_article(st, tg)
            return
        if cmd == "diag":
            me = tg._call("getMe")
            wh = tg._call("getWebhookInfo")
            print("bot:", me.get("username"), "| webhook:", bool(wh.get("url")), "| pending:", wh.get("pending_update_count"),
                  "| last_error:", wh.get("last_error_message"))
            return
        if cmd == "inspect":  # tekshiruv: python -m bot.main inspect kanal
            from .scraper import fetch_channel
            for p in fetch_channel(argv[1])[-8:]:
                print(p.post_id, "video:", p.has_video, p.video[:80], "photo:", p.photo[:60], "|", p.text[:80].replace("\n", " / "))
            return
        {"post": cmd_post, "article": cmd_article, "approvals": cmd_approvals, "tick": cmd_tick}[cmd](st, tg)
    finally:
        save_state(st)


if __name__ == "__main__":
    main()
