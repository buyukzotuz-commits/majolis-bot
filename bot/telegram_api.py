"""Telegram Bot API bilan ishlash (faqat requests)."""
from __future__ import annotations

import json

import requests

from . import config

CAPTION_LIMIT = 1024
MESSAGE_LIMIT = 4096


class Telegram:
    def __init__(self, token: str | None = None, dry_run: bool | None = None):
        self.token = token if token is not None else config.BOT_TOKEN
        self.dry_run = config.DRY_RUN if dry_run is None else dry_run
        if not self.token and not self.dry_run:
            raise RuntimeError("TELEGRAM_BOT_TOKEN o'rnatilmagan")

    def _call(self, method: str, data: dict | None = None, files: dict | None = None):
        if self.dry_run and method not in ("getUpdates",):
            print(f"[DRY_RUN] {method}: {json.dumps({k: (str(v)[:300]) for k, v in (data or {}).items()}, ensure_ascii=False)}")
            return {"message_id": 0}
        if self.dry_run:
            return []
        url = f"https://api.telegram.org/bot{self.token}/{method}"
        r = requests.post(url, data=data, files=files, timeout=60)
        body = r.json()
        if not body.get("ok"):
            # Token hech qachon logga chiqmaydi: faqat metod nomi va xato matni
            raise RuntimeError(f"Telegram {method} xatosi: {body.get('description')}")
        return body["result"]

    def send_message(self, chat_id, text, reply_markup=None, reply_to=None):
        data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                "disable_web_page_preview": "true"}
        if reply_markup:
            data["reply_markup"] = json.dumps(reply_markup)
        if reply_to:
            data["reply_to_message_id"] = reply_to
        return self._call("sendMessage", data)

    def send_photo(self, chat_id, photo_bytes: bytes, caption: str | None = None):
        data = {"chat_id": chat_id, "parse_mode": "HTML"}
        if caption:
            data["caption"] = caption
        return self._call("sendPhoto", data, files={"photo": ("image.png", photo_bytes)})

    def send_video(self, chat_id, video_bytes: bytes, caption: str | None = None):
        data = {"chat_id": chat_id, "parse_mode": "HTML", "supports_streaming": "true"}
        if caption:
            data["caption"] = caption
        return self._call("sendVideo", data, files={"video": ("video.mp4", video_bytes)})

    def copy_message(self, chat_id, from_channel: str, message_id: int, caption: str | None = None):
        """Ochiq kanaldagi postni (masalan, katta videoni) yuklab olmasdan nusxalaydi."""
        data = {"chat_id": chat_id, "from_chat_id": "@" + from_channel.lstrip("@"),
                "message_id": message_id, "parse_mode": "HTML"}
        if caption is not None:
            data["caption"] = caption
        return self._call("copyMessage", data)

    def get_updates(self, offset: int | None):
        data = {"timeout": 0, "allowed_updates": json.dumps(["callback_query", "message"])}
        if offset:
            data["offset"] = offset
        return self._call("getUpdates", data)

    def answer_callback(self, cq_id, text):
        try:
            self._call("answerCallbackQuery", {"callback_query_id": cq_id, "text": text})
        except RuntimeError as e:
            print(f"[ogohlantirish] callback javobi kechikdi: {e}")

    def edit_markup(self, chat_id, message_id, reply_markup=None):
        data = {"chat_id": chat_id, "message_id": message_id,
                "reply_markup": json.dumps(reply_markup or {"inline_keyboard": []})}
        try:
            self._call("editMessageReplyMarkup", data)
        except RuntimeError as e:
            print(f"[ogohlantirish] tugmani o'zgartirib bo'lmadi: {e}")


def split_text(text: str, limit: int = MESSAGE_LIMIT) -> list[str]:
    """Matnni xatboshilar bo'yicha bo'laklarga ajratadi."""
    parts, cur = [], ""
    for para in text.split("\n\n"):
        cand = (cur + "\n\n" + para) if cur else para
        if len(cand) <= limit:
            cur = cand
            continue
        if cur:
            parts.append(cur)
        while len(para) > limit:
            parts.append(para[:limit])
            para = para[limit:]
        cur = para
    if cur:
        parts.append(cur)
    return parts
