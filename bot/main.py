"""MAJOLIS UN-NAFOIS avtomatik postlari.

Buyruqlar:
  python -m bot.main post       — bitta she'r tanlab, rasm bilan kanalga chiqaradi
  python -m bot.main article    — kunlik eng yaxshi/eng zaif she'r maqolasini Bekzodga tasdiqlashga yuboradi
  python -m bot.main approvals  — "Tasdiqlash" tugmasi bosilganini tekshirib, maqolani chiqaradi
"""
from __future__ import annotations

import html
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from . import config, gemini, prompts
from .scraper import SourcePost, age_days, download, fetch_all, looks_like_poem
from .translit import to_new_alphabet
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
    todo = [p for p in posts if p.post_id not in st["scores"]]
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
                                          "reason": str(it.get("reason", ""))[:200]}


def ranked(st: dict, posts: list[SourcePost]) -> list[tuple[int, SourcePost]]:
    out = []
    for p in posts:
        s = st["scores"].get(p.post_id)
        if s and s["is_poem"]:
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
    img = None
    if config.COPY_SOURCE_PHOTO and p.photo:
        img = download(p.photo)
    if img is None and config.IMAGES_ENABLED:
        try:
            img = gemini.image(prompts.IMAGE.format(poem=text[:1500]))
        except Exception as e:
            print(f"[ogohlantirish] rasm yaratilmadi, post rasmsiz chiqadi: {e}")
    if img and len(body) <= CAPTION_LIMIT:
        tg.send_photo(config.TARGET_CHANNEL, img, caption=body)
    elif img:
        tg.send_photo(config.TARGET_CHANNEL, img)
        tg.send_message(config.TARGET_CHANNEL, body)
    else:
        tg.send_message(config.TARGET_CHANNEL, body)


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


# ---------------- kunlik maqola ----------------
def cmd_article(st: dict, tg: Telegram):
    day = today_tashkent()
    if day in st["articles"]:
        print(f"{day} uchun maqola allaqachon tayyorlangan.")
        return
    if not config.ADMIN_CHAT_ID:
        raise RuntimeError("ADMIN_CHAT_ID o'rnatilmagan: maqolani tasdiqlashga yuborib bo'lmaydi")
    poems = collect(1.0)
    score_posts(st, poems)
    r = ranked(st, poems)
    if len(r) < 2:
        print("Bugun tahlil uchun yetarli she'r yo'q.")
        return
    (bs, best), (ws, worst) = r[0], r[-1]
    article = gemini.text(prompts.ARTICLE.format(
        best_author=best.channel_title, best_url=best.url, best_text=best.text,
        worst_author=worst.channel_title, worst_url=worst.url, worst_text=worst.text,
    ), temperature=0.5)
    article = alpha(article)
    st["articles"][day] = {"status": "pending", "text": article, "best": best.url,
                           "worst": worst.url, "dm_message_ids": []}
    head = (f"📝 <b>{day} kunlik maqola — tasdiqlash kutilmoqda</b>\n"
            f"Eng yaxshi: {html.escape(best.url)} (baho {bs})\n"
            f"Eng zaif: {html.escape(worst.url)} (baho {ws})\n\n")
    chunks = split_text(head + html.escape(article, quote=False), 3900)
    kb = {"inline_keyboard": [[{"text": "✅ Tasdiqlash", "callback_data": f"approve:{day}"},
                               {"text": "❌ Rad etish", "callback_data": f"reject:{day}"}]]}
    for i, c in enumerate(chunks):
        res = tg.send_message(config.ADMIN_CHAT_ID, c, reply_markup=kb if i == len(chunks) - 1 else None)
        st["articles"][day]["dm_message_ids"].append(res.get("message_id", 0) if isinstance(res, dict) else 0)
    print(f"Maqola Bekzodga yuborildi ({len(article)} belgi).")


# ---------------- tasdiqlash ----------------
def cmd_approvals(st: dict, tg: Telegram):
    updates = tg.get_updates(st["update_offset"] + 1 if st["update_offset"] else None)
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
            tg.answer_callback(cq["id"], "Ruxsat yo'q")
            continue
        action, _, day = cq.get("data", "").partition(":")
        art = st["articles"].get(day)
        if not art or art["status"] != "pending":
            tg.answer_callback(cq["id"], "Bu maqola allaqachon ko'rib chiqilgan")
            continue
        chat_id, mid = cq["message"]["chat"]["id"], cq["message"]["message_id"]
        if action == "approve":
            for c in split_text(html.escape(art["text"], quote=False) + (
                    f"\n\n{config.TARGET_CHANNEL}" if config.TARGET_CHANNEL.startswith("@") else "")):
                tg.send_message(config.TARGET_CHANNEL, c)
            art["status"] = "approved"
            tg.answer_callback(cq["id"], "Maqola kanalga chiqarildi")
            tg.edit_markup(chat_id, mid)
            tg.send_message(chat_id, f"✅ {day} maqolasi kanalga chiqarildi.")
        elif action == "reject":
            art["status"] = "rejected"
            tg.answer_callback(cq["id"], "Rad etildi")
            tg.edit_markup(chat_id, mid)
            tg.send_message(chat_id, f"❌ {day} maqolasi chiqarilmadi.")
    # Eski maqola matnlarini saqlamaymiz (repo hajmi uchun)
    for d in sorted(st["articles"])[:-14]:
        st["articles"].pop(d)


def main(argv=None):
    argv = argv or sys.argv[1:]
    cmd = argv[0] if argv else "post"
    st = load_state()
    tg = Telegram()
    try:
        if cmd in ("post", "article"):
            if not config.TARGET_CHANNEL and config.DRY_RUN:
                config.TARGET_CHANNEL = "@KANAL_SINOV"
            if not config.TARGET_CHANNEL:
                raise RuntimeError("TARGET_CHANNEL o'rnatilmagan")
            cmd_approvals(st, tg)  # har ishga tushganda tasdiqlarni ham tekshiramiz
        {"post": cmd_post, "article": cmd_article, "approvals": cmd_approvals}[cmd](st, tg)
    finally:
        save_state(st)


if __name__ == "__main__":
    main()
