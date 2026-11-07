# SmartFinance

Gelir, gider, taksit ve faturalarını tek yerden takip eden, ay sonunu önceden gösteren kişisel finans uygulaması.
Türkçe arayüz, telefona kurulabilir (PWA), yapay zekâ asistanı ve fiş okuma içerir.

**Canlı:** https://smart-finance-app-kohl.vercel.app

## Özellikler

- **Ay sonu tahmini:** şimdiye kadarki gelir/gider + gelecek maaş, kira, fatura, taksit + günlük harcama hızı → ay sonu sonucu ve günlük güvenli harcama
- **Tekrarlayan gelir/gider:** maaş, kira, fatura, abonelik ve taksitler her ay işlemlere otomatik eklenir (taksitte son taksit küsuratı kapatır)
- **Yapay zekâ asistanı:** kendi verilerine bakarak soruları cevaplar (Google Gemini)
- **Fiş tarama:** fişin fotoğrafından tutar, tarih, kategori ve para birimi okunur
- **Çoklu para birimi:** TL, USD, EUR, GBP, PLN; kurlar canlı alınır
- **Para akışı grafiği:** gelir kaynaklarından kategori ya da bankaya giden harcamalara aylık akış diyagramı
- **Banka / kart alanı:** işlem, taksit ve tekrarlayanlara banka yazılır; bankaya göre harcama ve taksit özeti
- **Ek gelir:** maaşın yanında düzenli ek gelir (serbest iş, kira geliri...) eklenir
- **Şifre sıfırlama:** e-postayla bağlantı gönderilir, şifre değişince tüm cihazlardaki oturumlar kapanır
- **Bütçe limitleri, birikim hedefleri, CSV dışa aktarma, hesabı silme**
- **PWA:** ana ekrana eklenir, çevrimdışı açılır (yalnızca uygulama kabuğu; veriler cihazda saklanmaz)

## Teknoloji

| Katman | Teknoloji |
|---|---|
| Ön yüz | Nuxt 3 (tarayıcıda çalışan uygulama), Vue 3, Tailwind CSS, PrimeVue, Chart.js, `@vite-pwa/nuxt` |
| Arka yüz | Django, Django REST Framework, Djoser, SimpleJWT, WhiteNoise, Gunicorn |
| Veritabanı | PostgreSQL (üretim, Neon) / SQLite (yerel) |
| Yapay zekâ | Google Gemini (`google-genai`) |

## Yerelde çalıştırma

Gerekenler: Python 3.12, Node 22.

```bash
# 1) Arka yüz
cd backend
cp .env.example .env          # GEMINI_API_KEY değerini yaz (yapay zekâ için); gerisi yerel için hazır
python -m venv venv && venv\Scripts\activate    # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver     # http://localhost:8000

# 2) Ön yüz (başka bir terminalde)
cd frontend
npm install
npm run dev                    # http://localhost:3000
```

Docker ile: `backend/.env` dosyasını hazırla, sonra `docker-compose up --build`.

Testler: `cd backend && DJANGO_DEBUG=True python manage.py test finance`

## Ortam değişkenleri

Hepsi `backend/.env.example` dosyasında açıklanmıştır. Üretimde **şunlar zorunludur**:

| Değişken | Açıklama |
|---|---|
| `DJANGO_SECRET_KEY` | Uzun, rastgele. Yoksa sunucu başlamaz. |
| `DATABASE_URL` | PostgreSQL adresi. Yoksa SQLite kullanılır ve **her yeniden başlatmada veriler silinir**. |
| `GEMINI_API_KEY` | Yapay zekâ ve fiş tarama için. |

Ön yüz: `NUXT_PUBLIC_API_BASE` (arka yüz adresi, `/api` olmadan), isteğe bağlı `NUXT_PUBLIC_CONTACT_EMAIL` ve
`NUXT_PUBLIC_OPERATOR_NAME` (Gizlilik Politikası sayfasında gösterilir).

## Canlıya alma kontrol listesi

**Render (arka yüz)**
- Root Directory: `backend`
- Build Command: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
- Start Command: `gunicorn config.wsgi:application --workers 1 --threads 2 --timeout 120`
- Environment: `DJANGO_SECRET_KEY`, `DATABASE_URL`, `GEMINI_API_KEY`
- İlk istek, ücretsiz planda sunucu uyuduysa 30–60 sn sürebilir.

**Vercel (ön yüz)**
- Root Directory: `frontend`; ek ayar gerekmez (adres koddan gelir).

**Yayından önce**
- Gizlilik Politikası'ndaki bilgileri kendine göre tamamla (`NUXT_PUBLIC_OPERATOR_NAME`, `NUXT_PUBLIC_CONTACT_EMAIL`).
- Gemini ücretsiz kullanımında Google, gönderilen içeriği ürünlerini geliştirmek için kullanabilir. Finansal veri gönderdiğin için
  gerçek kullanıcılar gelmeden **ücretli (faturalandırmalı) Gemini planına** geçmeyi veya politikadaki ifadeyi buna göre güncellemeyi düşün.
- `npm audit` hâlâ 7 uyarı gösterir; hepsi Nuxt 4'e geçişle kapanır (geliştirme araçlarındadır, canlı uygulamayı etkilemez).

## Güvenlik testi

`backend/tools/security_probe.py` canlı sunucuya benzer şekilde (yerelde) başlattığın arka yüze saldırgan gibi 72 deneme yapar
(sahte token, başka kullanıcının verisi, CORS, enjeksiyon, büyük dosya, şifre tahmini...). Her yayından önce çalıştır; kullanımı dosyanın başında yazar.
`cd backend && python manage.py test finance` ise 92 birim testini çalıştırır.

## Güvenlik özeti

- Kısa ömürlü (30 dk) erişim anahtarı + dönen yenileme anahtarı; çıkışta sunucuda geçersiz kılınır
- Girişte kullanıcı adı başına deneme sınırı; yapay zekâ uç noktalarında kullanıcı başına ve günlük toplam sınır
- Yapay zekâya yalnızca isteyen kullanıcının kendi verisi gönderilir; talimat sızdırma ve "önceki talimatları unut" saldırılarına karşı kurallar var
- API yanıtları önbelleğe alınmaz; 7 MB'tan büyük istekler en başta reddedilir; yönetim paneli adresi `DJANGO_ADMIN_URL` ile gizlenebilir
- Her kullanıcı yalnızca kendi verisine erişir; hesap silme tüm verileri siler
- HTTPS zorunlu (HSTS), CORS yalnızca kendi ön yüz adresine açık
- Ön yüzde güvenlik başlıkları (CSP, X-Frame-Options, nosniff, Permissions-Policy)
- Gizli anahtarlar yalnızca ortam değişkenlerinde; `.env` dosyaları git'e girmez

## Şifre sıfırlama için e-posta ayarı

Şifremi unuttum özelliği e-posta gönderir. Üretimde şu ortam değişkenleri **girilmezse özellik kapalı kalır** (kullanıcıya "şu an kullanılamıyor" denir):

| Değişken | Açıklama |
|---|---|
| `EMAIL_HOST` | SMTP sunucusu, örn. `smtp-relay.brevo.com` |
| `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | SMTP kullanıcı adı ve anahtarı |
| `DEFAULT_FROM_EMAIL` | Gönderen, örn. `SmartFinance <adresin@alanadin.com>` |
| `FRONTEND_URL` | İsteğe bağlı; sıfırlama bağlantısındaki ön yüz adresi (varsayılan Vercel adresi) |

Yerelde (`DJANGO_DEBUG=True`) e-posta gönderilmez, sunucu penceresine yazdırılır.
