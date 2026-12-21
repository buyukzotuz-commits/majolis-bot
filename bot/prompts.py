"""Gemini uchun ko'rsatmalar (o'zbek tilida)."""

SELECT = """Sen o'zbek adabiyoti bo'yicha tajribali muharrirsan. Quyida turli shoirlarning Telegram kanallaridan olingan she'rlar bor.
Har birini 1 dan 10 gacha baholab chiq (badiiy qiymat, obraz, vazn/qofiya yoki erkin she'r ohangi, til sofligi).
She'r bo'lmagan matnlarni (e'lon, tabrik, reklama, nasr) "is_poem": false deb belgila.
"signature": she'r ostida yoki ustida yozilgan muallif ism-familiyasi yoki tahallusi, AYNAN matndagidek
(masalan "Abdulla Oripov", "© Usmon Azim"). Imzo yo'q bo'lsa bo'sh satr "". She'r sarlavhasini imzo deb olma.
"complete": she'r to'liqmi (true) yoki parcha/bir necha satr/davomi videoda yoki boshqa joyda (false).
Faqat JSON qaytar:
{{"items": [{{"id": "<id>", "is_poem": true, "score": 7, "signature": "", "complete": true, "reason": "qisqa izoh"}}]}}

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

_ARTICLE_RULES = """Talablar (adabiy tahrir qoidalari):
- Til: sof adabiy o'zbek tili, lotin yozuvi (o‘, g‘, sh, ch bilan yoz; keyin avtomatik yangi alifboga o'giriladi). Imlo, tinish belgilari va uslub xatosiz.
- Ilmiy-ommabop, salmoqli uslub: jargon, ortiqcha maqtov, quruq umumiy gaplar, takrorlar bo'lmasin. Gaplar aniq va mantiqan bog'langan bo'lsin.
- Hajm: 2800-3600 belgi.
- Tuzilma: sarlavha (alohida qator, qo'shtirnoqsiz); kirish (1 xatboshi, unda muallif ismi va she'r nomi yoki ilk misrasi aniq aytilsin); 3-4 tahliliy xatboshi; xulosa; oxirida "Manba:" qatori (muallif va havola).
- Har bir fikrni she'rdan aynan olingan iqtibos bilan asosla. Iqtibosni « » ichida, harfma-harf asl matndagidek keltir (kirill bo'lsa lotinga o'girib). O'zgartirma, qisqartirma.
- Tahlil o'qlari: mavzu va g'oya; lirik qahramon va kechinma; obrazlar tizimi; badiiy san'atlar (tashbeh, istiora, sifatlash, tazod, takror, intoq va h.k.) aniq misol bilan; vazn (barmoq: hijolar soni va turoq; aruz; yoki erkin she'r ohangi) va qofiya tizimi aniq satrlar bilan; kompozitsiya; til sofligi.
- Faqat aniq bilgan nazariy manbalarga tayan (masalan, adabiyotshunos va asar nomi). Bilmasang manba keltirma. Hech qanday iqtibos, sana yoki manbani O'YLAB TOPMA.
- Markdown, yulduzcha, emoji ishlatma. Oddiy matn yoz.
- MUHIM: Ö, Ğ, Ş, Ç harflari 2026-yil 21-oktabr qonuni bilan joriy etilgan yangilangan o'zbek alifbosidir. Ularni xato deb hisoblama va imlo haqida gapirganda bu harflarni tanqid qilma.
- Vazn haqida gapirganda quyida berilgan avtomatik hisoblangan hijo sonlariga tayan, o'zing qayta sanama.
"""

ARTICLE_BEST = """Sen tajribali o'zbek adabiyotshunosi va adabiy muharrirsan. MAJOLIS UN-NAFOIS adabiy kanali uchun bugungi eng yaxshi
she'r haqida chuqur tahliliy maqola yoz. Maqsad: she'rning badiiy yutuqlarini dalil bilan ochib berish, o'quvchining didini tarbiyalash.
""" + _ARTICLE_RULES + """
SHE'R — muallif: {author}, havola: {url}
{text}

SATRLARNING HIJO SONI (avtomatik hisoblangan):
{syllables}
"""

ARTICLE_WORST = """Sen tajribali o'zbek adabiyotshunosi va adabiy muharrirsan. MAJOLIS UN-NAFOIS adabiy kanali uchun bugun
ko'proq ishlov talab qiladigan she'r haqida xolis, hurmatli va konstruktiv tahliliy maqola yoz.
Maqsad: muallifni kamsitmasdan, aniq kamchiliklarni (vazn buzilishi, qofiya zaifligi, siyqa obrazlar, mantiqiy uzilish,
til xatolari) dalil bilan ko'rsatish va har biri uchun qanday yaxshilash mumkinligini taklif qilish. Avval she'rdagi
muvaffaqiyatli jihatni ham tan ol. Sarlavhada "eng yomon" degan so'zni ishlatma.
""" + _ARTICLE_RULES + """
SHE'R — muallif: {author}, havola: {url}
{text}

SATRLARNING HIJO SONI (avtomatik hisoblangan):
{syllables}
"""

EDIT = """Sen bosh adabiy muharrirsan. Quyidagi tahliliy maqolani nashrga tayyorla:
- imlo, tinish belgilari, uslub va grammatik xatolarni tuzat; og'ir va noaniq gaplarni ravonlashtir;
- takror va suv gaplarni olib tashla; mantiqiy izchillikni ta'minla;
- har bir « » iqtibosini asl she'r bilan solishtir: asl matnda yo'q iqtibosni aynan asl satr bilan almashtir yoki olib tashla;
- tekshirib bo'lmaydigan yoki shubhali manba, sana, nomlarni olib tashla;
- Ö, Ğ, Ş, Ç harflarini (yangilangan rasmiy alifbo) xato deb ko'rsatgan gaplarni olib tashla;
- tuzilma va hajmni saqla, hajm 3600 belgidan oshmasin (oshsa qisqartir); Markdown ishlatma; lotin yozuvida (o‘, g‘, sh, ch) yoz.
Faqat tayyor maqola matnini qaytar, izohsiz.

ASL SHE'R:
{poem}

MAQOLA:
{article}
"""
