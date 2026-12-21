"""Ochiq kanallarning https://t.me/s/<kanal> veb-ko'rinishidan postlarni o'qiydi (bot kerak emas)."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

UA = "Mozilla/5.0 (compatible; MajolisBot/1.0)"


@dataclass
class SourcePost:
    channel: str          # username, masalan NajmiddinTURON
    channel_title: str    # kanal nomi (muallif sifatida ko'rsatiladi)
    post_id: str          # "NajmiddinTURON/123"
    url: str
    text: str
    date: str             # ISO, UTC
    photo: str = ""       # manba postdagi rasm havolasi (bo'lsa)
    video: str = ""       # manba postdagi video havolasi (bo'lsa)
    has_video: bool = False  # video bor (havolasi topilmasa ham, masalan juda katta video)

    def to_dict(self):
        return asdict(self)


def _text_of(node) -> str:
    for br in node.find_all("br"):
        br.replace_with("\n")
    text = node.get_text()
    text = text.replace("\xa0", " ")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_channel_html(html: str, channel: str) -> list[SourcePost]:
    soup = BeautifulSoup(html, "html.parser")
    title_el = soup.select_one(".tgme_channel_info_header_title")
    title = title_el.get_text(strip=True) if title_el else channel
    posts = []
    for msg in soup.select(".tgme_widget_message[data-post]"):
        if msg.select_one(".tgme_widget_message_forwarded_from"):
            continue  # boshqa kanaldan forward qilingan postlarni olmaymiz
        text_el = msg.select_one(".tgme_widget_message_text")
        vid_el = msg.select_one("video[src]")
        video = vid_el["src"] if vid_el else ""
        has_video = bool(video or msg.select_one(".tgme_widget_message_video_player, .tgme_widget_message_roundvideo_player"))
        time_el = msg.select_one(".tgme_widget_message_date time[datetime]")
        if not text_el or not time_el:
            continue
        data_post = msg["data-post"]
        photo = ""
        ph = msg.select_one(".tgme_widget_message_photo_wrap[style]")
        if ph:
            m = re.search(r"url\(['\"]?([^'\")]+)", ph["style"])
            photo = m.group(1) if m else ""
        posts.append(SourcePost(
            channel=channel,
            channel_title=title,
            post_id=data_post,
            url=f"https://t.me/{data_post}",
            text=_text_of(text_el),
            date=time_el["datetime"],
            photo=photo if not has_video else "",
            video=video,
            has_video=has_video,
        ))
    return posts


def download(url: str) -> bytes | None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=120)
        r.raise_for_status()
        return r.content
    except Exception as e:
        print(f"[ogohlantirish] manba rasmini yuklab bo'lmadi: {e}")
        return None


def fetch_channel(channel: str, session: requests.Session | None = None) -> list[SourcePost]:
    s = session or requests.Session()
    r = s.get(f"https://t.me/s/{channel}", headers={"User-Agent": UA}, timeout=30)
    r.raise_for_status()
    return parse_channel_html(r.text, channel)


def fetch_all(channels: list[str]) -> list[SourcePost]:
    out, s = [], requests.Session()
    for ch in channels:
        try:
            out.extend(fetch_channel(ch, s))
        except Exception as e:  # bitta kanal ishlamasa, qolganlari davom etadi
            print(f"[ogohlantirish] {ch}: {e}")
        time.sleep(1)
    return out


LINK_RE = re.compile(r"https?://|t\.me/|@\w{4,}")
AD_WORDS = ("reklama", "obuna bo'ling", "obuna boling", "konkurs", "chegirma", "narxi", "sotiladi", "aksiya")


def looks_like_poem(text: str) -> bool:
    """Oddiy evristika: qisqa satrlardan iborat, kamida 4 satr, reklamasiz."""
    lines = [l for l in text.splitlines() if l.strip()]
    if len(lines) < 4 or not (80 <= len(text) <= 3500):
        return False
    avg = sum(len(l) for l in lines) / len(lines)
    if avg > 70:
        return False
    low = text.lower()
    if any(w in low for w in AD_WORDS):
        return False
    if len(LINK_RE.findall(text)) > 2:
        return False
    return True


def age_days(post: SourcePost, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    d = datetime.fromisoformat(post.date)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return (now - d).total_seconds() / 86400
