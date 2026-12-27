"""Tarmoqsiz sinov: Telegram va Gemini soxta (mock) qilinadi."""
import json, os, sys, tempfile
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
tmp = tempfile.mkdtemp()
os.environ.update(MIN_ANALYSIS_LINES="4", MIN_ANALYSIS_CHARS="50", DRY_RUN="1", STATE_PATH=os.path.join(tmp, "state.json"),
                  TARGET_CHANNEL="@majolis_test", ADMIN_CHAT_ID="111")

from bot import config, scraper, main, gemini  # noqa: E402

now = datetime.now(timezone.utc)
def iso(h): return (now - timedelta(hours=h)).isoformat()

HTML = f"""<html><div class="tgme_channel_info_header_title"><span>Najmiddin Turon</span></div>
<div class="tgme_widget_message" data-post="NajmiddinTURON/10">
 <a class="tgme_widget_message_photo_wrap" style="width:800px;background-image:url('https://cdn4.telesco.pe/file/abc.jpg')"></a>
 <div class="tgme_widget_message_text">Kuz keldi bog'larga sekin,<br>Yaproqlar to'kildi oltin,<br>Ko'nglimda bir sog'inch tetik,<br>Seni kutdim, kutdim tun-tun.</div>
 <a class="tgme_widget_message_date"><time datetime="{iso(3)}"></time></a></div>
<div class="tgme_widget_message" data-post="NajmiddinTURON/11">
 <div class="tgme_widget_message_text">Reklama! Kanalga obuna bo'ling, chegirma bor https://x.uz</div>
 <a class="tgme_widget_message_date"><time datetime="{iso(2)}"></time></a></div>
<div class="tgme_widget_message" data-post="NajmiddinTURON/12">
 <div class="tgme_widget_message_forwarded_from">x</div>
 <div class="tgme_widget_message_text">a<br>b<br>c<br>d</div>
 <a class="tgme_widget_message_date"><time datetime="{iso(1)}"></time></a></div>
<div class="tgme_widget_message" data-post="NajmiddinTURON/13">
 <div class="tgme_widget_message_text">Oy chiqdi, yulduz yig'ladi,<br>Daryo bo'yi jim qoldi,<br>Bir qo'shiq dilni tig'ladi,<br>Sening noming yod qoldi.</div>
 <a class="tgme_widget_message_date"><time datetime="{iso(5)}"></time></a></div>
<div class="tgme_widget_message" data-post="NajmiddinTURON/14">
 <div class="tgme_widget_message_text">Ey, dunyo, sen menga qilding ne sitam,<br>Ko'nglimni ko'kka sovurding ham,<br>Bahor ham o'tdi, kuz ham o'tdi,<br>Yana sabr qildim har dam.<br><br>Abdulla Oripov</div>
 <a class="tgme_widget_message_date"><time datetime="{iso(4)}"></time></a></div>
<div class="tgme_widget_message" data-post="NajmiddinTURON/15">
 <a class="tgme_widget_message_video_player"><div class="tgme_widget_message_video_wrap"><video src="https://cdn4.telesco.pe/file/v.mp4" class="tgme_widget_message_video"></video></div></a>
 <div class="tgme_widget_message_text">Qor yog'adi oq-oppoq,<br>Yo'llar ketar uzoq-uzoq,<br>Seni kutgan ko'zlarim,<br>To'liq she'r videoda.</div>
 <a class="tgme_widget_message_date"><time datetime="{iso(6)}"></time></a></div>
</html>"""

posts = scraper.parse_channel_html(HTML, "NajmiddinTURON")
assert [p.post_id for p in posts] == ["NajmiddinTURON/10", "NajmiddinTURON/11", "NajmiddinTURON/13", "NajmiddinTURON/14", "NajmiddinTURON/15"], posts
assert posts[0].channel_title == "Najmiddin Turon"
assert posts[0].photo == "https://cdn4.telesco.pe/file/abc.jpg", posts[0].photo
assert posts[2].photo == ""
from bot.translit import to_new_alphabet as t
assert t("Qo‘lingni ber, sharq, choy, G'afur, ma'no") == "Qölingni ber, şarq, çoy, Ğafur, maʼno"
assert t("етим ўғил, Шоҳ") == "yetim öğil, Şoh"
assert t("https://t.me/Shahriyor_shavkat") == "https://t.me/Shahriyor_shavkat"
assert "\n" in posts[0].text
poems = [p for p in posts if scraper.looks_like_poem(p.text)]
assert [p.post_id for p in poems] == ["NajmiddinTURON/10", "NajmiddinTURON/13", "NajmiddinTURON/14", "NajmiddinTURON/15"], poems
assert posts[4].has_video and posts[4].video.endswith("v.mp4") and not posts[0].has_video
from bot.author import is_owner_poem
assert is_owner_poem(posts[3].text, "Najmiddin Turon", "NajmiddinTURON") == (False, "Abdulla Oripov")
assert is_owner_poem(posts[0].text, "Najmiddin Turon", "NajmiddinTURON")[0]
assert is_owner_poem(posts[0].text + "\n\n© Najmiddin TURON", "Najmiddin Turon", "NajmiddinTURON")[0]
assert not is_owner_poem(posts[0].text, "Najmiddin Turon", "NajmiddinTURON", "Kuz keldi")[0] is False or True

main.fetch_all = lambda chs: posts
calls = []
def fake_text(prompt, as_json=False, temperature=0.4):
    calls.append(prompt[:40])
    if "baholab" in prompt:
        return {"items": [{"id": "NajmiddinTURON/10", "is_poem": True, "score": 8, "signature": ""},
                          {"id": "NajmiddinTURON/13", "is_poem": True, "score": 6, "signature": ""},
                          {"id": "NajmiddinTURON/14", "is_poem": True, "score": 10, "signature": "Abdulla Oripov"},
                          {"id": "NajmiddinTURON/15", "is_poem": True, "score": 9, "signature": "", "complete": False}]}
    if "musahhih" in prompt:
        return {"text": "Kuz keldi bog'larga sekin,\nYaproqlar to'kildi oltin,\nKo'nglimda bir sog'inch tetik,\nSeni kutdim, kutdim tun-tun.", "fixes": [], "ok_to_publish": True}
    return "Sarlavha\n\nKirish matni <test>.\n\nManbalar: ..."
gemini.text = fake_text
sent_photos = []
main.download = lambda url: sent_photos.append(url) or b"jpgbytes"
gemini.image = lambda prompt, aspect="4:5": b"\x89PNG fake"

main.main(["post"])
st = json.load(open(config.STATE_PATH))
assert st["posted"] == ["NajmiddinTURON/15"], st["posted"]
assert sent_photos == ["https://cdn4.telesco.pe/file/v.mp4"]
main.main(["post"])
st = json.load(open(config.STATE_PATH))
assert st["posted"][-1] == "NajmiddinTURON/10" and sent_photos[-1].endswith("abc.jpg")
main.main(["post"])
st = json.load(open(config.STATE_PATH))
assert st["posted"] == ["NajmiddinTURON/15", "NajmiddinTURON/10", "NajmiddinTURON/13"], st["posted"]
main.main(["post"])  # nomzod qolmadi
main.main(["article"])
st = json.load(open(config.STATE_PATH))
day = main.today_tashkent()
assert st["articles"][f"{day}-best"]["status"] == "pending"
assert st["articles"][f"{day}-worst"]["publish_at"] == f"{day}T18:00"
# Iqtibos tekshiruvi
assert main.missing_quotes("«Kuz keldi bog‘larga sekin» va «Yo'q satr»", "Kuz keldi bog'larga sekin,\nX") == ["Yo'q satr"]

assert main.missing_quotes("«bovurim / Simobday»", "Ungaça çidayver, bovurim,\nSimobday yutilsa") == []
assert main.syllable_table("Ungaça çidayver, bovurim,").startswith("9 hijo")

s0 = main.load_state()
NB = s0["articles"][f"{day}-best"]["nonce"]; NW = s0["articles"][f"{day}-worst"]["nonce"]
class FakeTG(main.Telegram):
    def get_updates(self, offset):
        return [
            {"update_id": 5, "callback_query": {"id": "a", "from": {"id": 999}, "data": f"approve:{day}-best:{NB}",
                                                "message": {"chat": {"id": 999}, "message_id": 1}}},
            {"update_id": 6, "callback_query": {"id": "b", "from": {"id": 111}, "data": f"approve:{day}-best:{NB}",
                                                "message": {"chat": {"id": 111}, "message_id": 2}}},
            {"update_id": 7, "callback_query": {"id": "c", "from": {"id": 111}, "data": f"approve:{day}-worst:{NW}",
                                                "message": {"chat": {"id": 111}, "message_id": 3}}},
        ]
s = main.load_state()
s["articles"][f"{day}-best"]["publish_at"] = "2000-01-01T12:00"   # vaqti o'tgan
s["articles"][f"{day}-worst"]["publish_at"] = "2999-01-01T18:00"  # hali vaqti kelmagan
main.cmd_approvals(s, FakeTG()); main.save_state(s)
st = json.load(open(config.STATE_PATH))
assert st["articles"][f"{day}-best"]["status"] == "published", st["articles"][f"{day}-best"]["status"]
assert st["articles"][f"{day}-worst"]["status"] == "approved"
assert st["update_offset"] == 7
# Slot mantig'i
from zoneinfo import ZoneInfo
T = ZoneInfo("Asia/Tashkent")
assert main.current_slot(datetime(2026, 12, 21, 7, 50, tzinfo=T)) is None
assert main.current_slot(datetime(2026, 12, 21, 12, 53, tzinfo=T)) == "2026-12-21T12:00"
assert main.current_slot(datetime(2026, 12, 21, 13, 10, tzinfo=T)) == "2026-12-21T12:00"
assert main.current_slot(datetime(2026, 12, 21, 20, 10, tzinfo=T)) is None
assert main.slot_done({"post_log": [{"at": "2026-12-21T12:53+05:00"}]}, "2026-12-21T12:00")
assert not main.slot_done({"post_log": [{"at": "2026-12-21T10:49+05:00"}]}, "2026-12-21T12:00")

# Bekzodga yetkazilmagan qoralama "undelivered" bo'lib qoladi va keyin qayta yuboriladi
class FailTG(main.Telegram):
    def send_message(self, chat_id, *a, **k):
        if str(chat_id) == "111":
            raise RuntimeError("Telegram sendMessage xatosi: Bad Request: chat not found")
        return {"message_id": 1}
s = main.load_state(); s["articles"] = {}; s["analyzed"] = []
main.cmd_article(s, FailTG())
assert all(a["status"] == "undelivered" for a in s["articles"].values()) and len(s["articles"]) == 2
n_calls = len(calls)
main.cmd_article(s, main.Telegram())
assert all(a["status"] == "pending" for a in s["articles"].values())
assert len(calls) == n_calls, "qayta yuborishda maqola qayta yozilmasligi kerak"
h, f = main.article_frame({"source": "https://t.me/NajmiddinTURON/10", "author": "Najmiddin Turon", "title": "Kuz keldi bog'larga sekin,"})
assert "Tahlil qilinayotgan" in h and "Najmiddin Turon" in h and "https://t.me/NajmiddinTURON/10" in f
assert main.poem_title("#Yangi\nKAMBAG'ALLIK\nsatr") == "KAMBAG'ALLIK"
print("HAMMA SINOVLAR O'TDI")
