"""Gemini uchun ko'rsatmalar (o'zbek tilida)."""

SELECT = """Sen o'zbek adabiyoti bo'yicha tajribali muharrirsan. Quyida turli shoirlarning Telegram kanallaridan olingan she'rlar bor.
Har birini 1 dan 10 gacha baholab chiq (badiiy qiymat, obraz, vazn/qofiya yoki erkin she'r ohangi, til sofligi).
She'r bo'lmagan matnlarni (e'lon, tabrik, reklama, nasr) "is_poem": false deb belgila.
Faqat JSON qaytar:
{{"items": [{{"id": "<id>", "is_poem": true, "score": 7, "reason": "qisqa izoh"}}]}}

She'rlar:
{items}
"""

PROOFREAD = """Sen o'zbek lotin yozuvi bo'yicha musahhihsan. Quyidagi she'rni muallif uslubiga TEGMASDAN tekshir.
Qoidalar:
- Faqat aniq imlo xatolarini tuzat (masalan, o' / g' belgilari, tutuq belgisi, qo'shib/ajratib yozish, tasodifiy harf xatolari).
- So'zlarni almashtirma, satrlarni o'zgartirma, tinish belgilarini faqat aniq xato bo'lsa tuzat. Satr bo'linishini saqla.
- Shoirona erkinlik va sheva so'zlariga tegma.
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

ARTICLE = """Sen o'zbek adabiyotshunosisan. Bugun MAJOLIS UN-NAFOIS kanali uchun bugungi she'rlar orasidan tanlangan
ENG YAXSHI va ENG ZAIF she'r haqida jiddiy, xolis va hurmatli tahliliy maqola yoz.

Talablar:
- Til: adabiy o'zbek tili, lotin yozuvi, imlo xatosiz.
- Hajm: 2500-3300 belgi (Telegram xabari sig'ishi uchun).
- Tuzilma: sarlavha; qisqa kirish; "Eng yaxshi she'r" bo'limi; "Ko'proq mehnat talab qiladigan she'r" bo'limi; xulosa.
- Har bir fikrni she'rdan aniq iqtibos bilan asosla (iqtiboslarni « » ichida, aynan matndan ol, o'zgartirma).
- Vazn (barmoq/aruz yoki erkin), qofiya, obraz, badiiy san'atlar (tashbeh, istiora, tazod va h.k.), kompozitsiya, til sofligini tahlil qil.
- Zaif she'r muallifiga hurmat bilan, konstruktiv yoz: kamchilik va uni qanday yaxshilash mumkinligini ko'rsat. Kamsitma.
- Nazariy manbaga tayansang, faqat aniq bilganingni keltir (masalan, muallif va asar nomi). Manba yoki iqtibos O'YLAB TOPMA.
- Oxirida "Manbalar:" qatori bo'lsin va ikkala she'rning havolasi va muallifi yozilsin.
- Markdown ishlatma, oddiy matn yoz. Sarlavhalarni alohida qatorda yoz.

ENG YAXSHI SHE'R — muallif: {best_author}, havola: {best_url}
{best_text}

ENG ZAIF SHE'R — muallif: {worst_author}, havola: {worst_url}
{worst_text}
"""
