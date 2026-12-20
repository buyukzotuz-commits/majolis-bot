# MAJOLIS UN-NAFOIS — avtomatik postlar (1-versiya)

## Nima qiladi
- **She'rlar:** har kuni 08:00, 10:00, 12:00, 14:00, 16:00, 18:00 da (Toshkent vaqti) 30 ta manba kanalning ochiq sahifasidan (`t.me/s/...`) so'nggi 4 kundagi she'rlarni yig'adi, Gemini bilan baholaydi, eng yaxshisini tanlaydi, faqat aniq imlo xatolarini tuzatadi, Nano Banana bilan rasm chizadi va kanalga muallif nomi + manba havolasi bilan chiqaradi. Bir kunda bitta muallif iloji boricha ikki marta chiqmaydi. Bir post hech qachon ikki marta chiqmaydi.
- **Kunlik maqola:** 20:00 da so'nggi 24 soatdagi eng yaxshi va eng zaif she'r haqida tahliliy maqola yozib, Bekzodga shaxsiy xabarda **✅ Tasdiqlash / ❌ Rad etish** tugmalari bilan yuboradi. Tugma bosilgach, maqola eng ko'pi 1 soat ichida kanalga chiqadi (bot har soat tekshiradi).
- Holat (`state/state.json`) repozitoriyga avtomatik saqlanadi.

## Sozlash (GitHub Actions)
1. Shu papkani yangi GitHub repozitoriyga joylang.
2. **Settings → Secrets and variables → Actions → Secrets** ga qo'shing:
   - `TELEGRAM_BOT_TOKEN` — @BotFather bergan token (`123456789:AA...` ko'rinishida)
   - `GEMINI_API_KEY` — Google AI Studio kaliti
   - `ADMIN_CHAT_ID` — Bekzodning Telegram ID raqami (botga `/start` yozing; bot bir soat ichida raqamingizni yuboradi yoki @userinfobot dan oling)
3. **Variables** bo'limiga: `TARGET_CHANNEL` = kanal manzili, masalan `@kanal_username`. Rasmni o'chirish uchun `IMAGES_ENABLED` = `0`.
4. **Actions → MAJOLIS UN-NAFOIS postlari → Run workflow**, `dry_run = 1` bilan sinab ko'ring (Telegramga hech narsa yubormaydi, faqat logga yozadi).

## Sinov
`python3 tests/test_offline.py` — tarmoqsiz sinov (Telegram va Gemini soxta).

## Eslatmalar
- GitHub cron ba'zan 5–30 daqiqa kechikadi.
- Rasm modeli bepul emas (taxminan $0.03–0.04 / rasm, oyiga ~$6).
- Model nomlari `GEMINI_TEXT_MODEL`, `GEMINI_IMAGE_MODEL` o'zgaruvchilari orqali almashtiriladi.
