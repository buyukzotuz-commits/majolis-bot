"""Gemini uchun ko'rsatmalar (o'zbek tilida)."""

SELECT = """Sen o'zbek adabiyoti bo'yicha tajribali muharrirsan. Quyida turli shoirlarning Telegram kanallaridan olingan she'rlar bor.
Har birini 1 dan 10 gacha baholab chiq (badiiy qiymat, obraz, vazn/qofiya yoki erkin she'r ohangi, til sofligi).
She'r bo'lmagan matnlarni (e'lon, tabrik, reklama, nasr) "is_poem": false deb belgila.
"signature": she'r ostida yoki ustida yozilgan muallif ism-familiyasi yoki tahallusi, AYNAN matndagidek
(masalan "Abdulla Oripov", "© Usmon Azim"). Imzo yo'q bo'lsa bo'sh satr "". She'r sarlavhasini imzo deb olma.
"analysis_worthy": she'rning mazmuni jiddiy adabiy tahlilga arziydimi (fikr, ma'no qatlami, obraz yoki ijtimoiy-falsafiy
yuki bormi) — true/false. Hajmga emas, mazmunga qara: 8 satrli teran she'r arziydi, uzun lekin sayoz she'r arzimaydi.
"complete": she'r to'liqmi (true) yoki parcha/bir necha satr/davomi videoda yoki boshqa joyda (false).
Faqat JSON qaytar:
{{"items": [{{"id": "<id>", "is_poem": true, "score": 7, "signature": "", "complete": true, "analysis_worthy": true, "reason": "qisqa izoh"}}]}}

She'rlar:
{items}
"""

PROOFREAD = """Sen o'zbek lotin yozuvi bo'yicha musahhihsan. Quyidagi she'rni muallif uslubiga TEGMASDAN tekshir.
Qoidalar:
- Faqat aniq imlo xatolarini tuzat (masalan, o' / g' belgilari, tutuq belgisi, qo'shib/ajratib yozish, tasodifiy harf xatolari).
- So'zlarni almashtirma, satrlarni o'zgartirma, tinish belgilarini faqat aniq xato bo'lsa tuzat. Satr bo'linishini saqla.
- Shoirona erkinlik va sheva so'zlariga tegma.
- Ö, Ğ, Ş, Ç harflari yangilangan rasmiy alifbo, ularni xato hisoblama.
- Agar matn kirill yozuvida bo'lsa, uni lotin yozuviga aniq o'gir (o‘, g‘, sh, ch bilan); so'zlarni o'zgartirma.
Faqat JSON qaytar:
{{"text": "<tuzatilgan to'liq matn>", "fixes": ["eski -> yangi", ...], "ok_to_publish": true, "problem": ""}}
Agar matnda haqoratli, siyosiy tashviqot yoki reklama bo'lsa "ok_to_publish": false va sababini "problem"ga yoz.

She'r:
{poem}
"""

IMAGE = """Create a painterly, atmospheric illustration inspired by the mood and imagery of this Uzbek poem.
Style: elegant, literary, soft light, subtle Central Asian motifs where fitting, suitable for a poetry channel.
Absolutely NO text, letters, words or calligraphy in the image. No real people's faces.
Poem (Uzbek):
{poem}
"""

import os as _os
_STYLE_SAMPLE = open(_os.path.join(_os.path.dirname(__file__), "style", "namuna.txt"), encoding="utf-8").read()

# Bekzod Ibragimov maqolalaridan (2026-12-22 yuborilgan 6 ta maqola) olingan uslub qoidalari
_ARTICLE_RULES = """MUALLIF USLUBI (qat'iy amal qil). Maqola Bekzod Ibragimov — adabiyotshunos, mustaqil tadqiqotchi uslubida yozilsin:
1. SARLAVHA — o'quvchini o'ylatadigan: savol ("... kim yozgan?"), aforistik ibora yoki ikki qismli "... yoxud ..." shaklida.
   Kerak bo'lsa, ikkinchi qatorda kichik izohli sarlavhacha.
2. KIRISH — mavzuga to'g'ridan-to'g'ri emas, kengroq adabiy yoki hayotiy kontekstdan kirib kel (bugungi kun, adabiyot tarixi,
   umumiy kuzatuv), keyin shu she'rga torayib kel. Kirishning oxirida asosiy fikr (tezis) aniq aytilsin.
3. BO'LIMLAR — 2–4 ta qisqa sarlavhali bo'lim; bo'lim sarlavhalari KATTA HARFLARDA, ko'pincha savol yoki ibora
   (masalan: "LIRIK QAHRAMON KIM?", "BIR SATRDAGI BUTUN DUNYO").
4. IQTIBOS — she'rdan butun bandni yoki 2–4 satrni alohida qatorlarda, asl satr bo'linishini saqlab keltir; har iqtibosdan keyin
   uni sharhla: nima deyilgan, ortida qanday ma'no, kayfiyat, ijtimoiy yoki falsafiy qatlam bor. Iqtibos uchun « » shart emas,
   lekin satrlar harfma-harf asl matndagidek bo'lsin.
5. TAHLIL OHANGI — nazariy terminlarni ko'paytirma; asosiy e'tibor ma'no, lirik qahramon kechinmasi, obraz va ramzlarning
   ichki mantiqi, she'rning bugungi jamiyat va inson dardiga aloqasiga qaratilsin. Vazn/qofiya haqida faqat zarur bo'lsa, qisqa.
   O'rni bilan mumtoz va jadid adabiyoti (Navoiy, Cho'lpon, Fitrat, Elbek va b.) bilan qiyos qil — faqat aniq bilganingni.
6. MULOQOT — o'quvchiga murojaat qil: "E'tibor qilyapsizmi,", "Keling,", "O'qiganlar biladi,", ritorik savollar, "...".
   "Biz" (mualliflik ko'plik) shaklida yoz; o'rni bilan "nazarimda" kabi shaxsiy baho.
7. XOLISLIK — "Xolis bo'lish uchun aytish kerakki," ruhida yutuq va kamchilikni birga ko'rsat. Tanqid — saralamoq, ayovsiz
   savalamoq emas: muallifga hurmat bilan, aniq misol va yaxshilash yo'li bilan.
8. XULOSA — "Bir so'z bilan aytganda," / "Xulosa qilib aytganda," / "Demak," bilan boshlanib, asosiy fikrni umumlashtirsin va
   oldinga qaragan fikr (umid, vazifa, savol) bilan tugasin.
9. TIL — sof adabiy o'zbek tili, lotin yozuvida (o‘, g‘, sh, ch bilan; keyin avtomatik yangi alifboga o'giriladi). Ravon, obrazli,
   lekin quruq ilmiy emas. Markdown, yulduzcha, emoji yo'q. Imzo qo'yma.
10. HAJM — 3000–4500 belgi.
11. HALOLLIK — manba, kitob, sana, iqtibosni O'YLAB TOPMA. She'rdan tashqari iqtibos keltirsang, faqat aniq bilganingni.
12. Ö, Ğ, Ş, Ç harflari 2026-yil 21-oktabr qonuni bilan joriy etilgan rasmiy alifbo — ularni xato deb ko'rsatma.

Quyida shu muallifning o'z maqolalaridan parchalar (kirill yozuvida) — uslubi, jumla qurilishi, ohangi va tuzilishini o'rgan,
lekin mazmunini ko'chirma:
""" + _STYLE_SAMPLE + """
=== NAMUNALAR TUGADI ===
"""

ARTICLE_BEST = """Sen yuqorida uslubi berilgan adabiyotshunossan. MAJOLIS UN-NAFOIS adabiy kanali uchun quyidagi she'r haqida
tahliliy maqola yoz. Maqsad: she'rning badiiy va ma'naviy qimmatini dalil bilan ochib berish, o'quvchini o'ylatish.
""" + _ARTICLE_RULES + """
SHE'R — muallif: {author}, havola: {url}
{text}

(Ma'lumot uchun, satrlarning hijo soni avtomatik hisoblangan:)
{syllables}
"""

ARTICLE_WORST = """Sen yuqorida uslubi berilgan adabiyotshunossan. MAJOLIS UN-NAFOIS adabiy kanali uchun quyidagi, ko'proq ishlov
talab qiladigan she'r haqida xolis, hurmatli va konstruktiv tahliliy maqola yoz. Avval she'rdagi qimmatli jihatni tan ol,
so'ng aniq kamchiliklarni (fikrdagi uzilish, siyqa obraz, ortiqcha so'z, ohang buzilishi, til xatosi) misol bilan ko'rsat va
qanday yaxshilash mumkinligini ayt. Sarlavhada "eng yomon", "zaif" kabi kamsituvchi so'z bo'lmasin.
""" + _ARTICLE_RULES + """
SHE'R — muallif: {author}, havola: {url}
{text}

(Ma'lumot uchun, satrlarning hijo soni avtomatik hisoblangan:)
{syllables}
"""

EDIT = """Sen bosh adabiy muharrirsan. Quyidagi tahliliy maqolani nashrga tayyorla:
- imlo, tinish belgilari, uslub va grammatik xatolarni tuzat; og'ir va noaniq gaplarni ravonlashtir;
- takror va suv gaplarni olib tashla; mantiqiy izchillikni ta'minla;
- har bir « » iqtibosini asl she'r bilan solishtir: asl matnda yo'q iqtibosni aynan asl satr bilan almashtir yoki olib tashla;
- tekshirib bo'lmaydigan yoki shubhali manba, sana, nomlarni olib tashla;
- Ö, Ğ, Ş, Ç harflarini (yangilangan rasmiy alifbo) xato deb ko'rsatgan gaplarni olib tashla;
- muallif uslubini (kengroq kontekstdan kirish, KATTA HARFLI bo'lim sarlavhalari, o'quvchiga murojaat, iqtibosdan keyin sharh,
  xolis baho, umumlashtiruvchi xulosa) saqla, uni "silliqlab" quruq ilmiy matnga aylantirma;
- hajm 4800 belgidan oshmasin (oshsa qisqartir); Markdown ishlatma; lotin yozuvida (o‘, g‘, sh, ch) yoz.
Faqat tayyor maqola matnini qaytar, izohsiz.

ASL SHE'R:
{poem}

MAQOLA:
{article}
"""
