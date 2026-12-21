# İş Talebi ve Test Süreçleri Yönetim Sistemi · V3

[![CI](https://github.com/cagla-erenn/bitirme-projesi/actions/workflows/ci.yml/badge.svg)](https://github.com/cagla-erenn/bitirme-projesi/actions/workflows/ci.yml)

18 Aralık 2026. Bitirme projesinin API ve kişi bazlı iş akışı sürümü. CENG413/Flask dönem projesinden ayrıdır.

## Windows'ta açma

1. ZIP'i **yeni bir klasöre** ayıkla. Eski projenin üzerine ayıklama.
2. Eski verileri kullanacaksan, **ilk başlatmadan önce** ana klasördeki `ESKI_VERILERI_AKTAR.bat` dosyasını çalıştır. Eski `db.sqlite3` dosyasının bulunduğu `bitirme_projesi_v2` klasörünü seç. Kaynak değiştirilmez; dolu hedefin üzerine yazılmaz.
3. Ana klasördeki **BASLAT.bat** dosyasını çalıştır. Python 3.12 veya 3.13 gerekir; ilk bağımlılık kurulumunda internet gerekir. Sonraki açılışlarda aynı bağımlılıklar yeniden indirilmez.
4. Açılan adres: **http://127.0.0.1:8000/app/**. Bu V3 arayüzüdür. Kök adres de V3 arayüzüne yönlenir; V2 uyumluluk ekranları `/legacy/` altında tutulur.
5. Yeni demo parolaları yalnızca kendi bilgisayarında `backend/DEMO_HESAPLARI.txt` dosyasına yazılır. Aktarılmış kullanıcıların parolaları korunur.
6. Uygulama açıkken komut penceresini açık tut. Durdurmak için Ctrl+C kullan.

**Node.js hazır paketi çalıştırmak için gerekli değildir.** Derlenmiş arayüz `frontend/dist/` içinde bulunur. Node.js 24, arayüz kodunu değiştirip yeniden derlemek içindir. Linux/macOS: `bash BASLAT.sh`.

Yerel tek bilgisayar modu SQLite/HTTP kullanır. PostgreSQL/HTTPS kurulumu aşağıda ve `deploy/README.md` dosyasındadır.

## Canlı yayın

**Canlı adres (HTTPS):** https://bitirme-projesi-eu2v.onrender.com/app/ — ücretsiz planda ilk açılış yaklaşık 1 dakika sürebilir.

Herkese açık HTTPS yayını ve otomatik CD: [`docs/CANLI_YAYIN_RENDER.md`](docs/CANLI_YAYIN_RENDER.md). Kendi sunucuya kurulum: [`deploy/README.md`](deploy/README.md).

## V3.1 ana ekran (18 Aralık 2026)

Danışmanın “ana ekran çok basit” notu için ana ekran analitik panele dönüştürüldü. Bütün değerler `/api/v1/dashboard/` yanıtında canlı hesaplanır (`backend/api/analytics.py`); sabit sayı yoktur.

- Karşılama alanı: tamamlanma halkası, açık talep ve 7 günlük işlem sayısı, hızlı işlemler.
- KPI kartlarında 14 günlük mini grafikler ve önceki haftaya göre değişim.
- Tıklanabilir **iş akışı hattı** (Yeni → Analizde → Geliştirmede → Testte → Tamamlandı).
- **Son 14 gün** grafiği: günlük işlem, yeni talep, geçen/kalan test.
- **Durum dağılımı** halka grafiği, **test sağlığı** göstergesi.
- **Ekip iş yükü**: kişi başına aşama sahipliği ve açık hata.
- **Bekleme süresi**: açık taleplerin yaş dağılımı ve en uzun bekleyen talep; öncelik ve hata önemi dağılımı.
- Grafikler harici kütüphane kullanmaz (SVG); mobil uyumludur. 3 yeni backend testi: `api/tests_analytics.py`.

## V3'te değişenler

- **Ayrı React/TypeScript frontend ve Django REST API.** Yeni arayüz bütün okuma/kayıt işlemlerini `/api/v1/` JSON uçlarıyla yapar. Yerel başlangıçta Django hazır frontend dosyalarını da sunar; sunucu kurulumunda frontend/backend ayrı servislerdir.
- **Dinamik ana ekran:** gerçek talepler, kişiye ait işlem kuyruğu, aşama dağılımı, güncel test sonuçları, açık hatalar ve işlem geçmişi. Görünen sayfa 5 saniyede bir yenilenir; sayaçlar örnek sayılara sabitlenmemiştir.
- **Kişi bazlı sahiplik:** analizi üstlenen kullanıcı, atanmış geliştirici ve atanmış test sorumlusu ayrı tutulur. Aynı roldeki diğer kullanıcılar aşama sahibinin yerine değişiklik yapamaz. Yönetici gerekçeli ve kayıt altına alınan bir devir yapabilir.
- **Zorunlu workflow:** Yeni → Analizde → Geliştirmede → Testte → Tamamlandı. Ön koşullar sunucuda denetlenir. Geliştirici “Çalışmaya başla” işlemini yapar; zamanı ve “Çalışma sürüyor” durumu gösterilir.
- **Eş zamanlılık:** PostgreSQL talep satırı kilidi, revizyon/sürüm kontrolleri, HTTP 409 ve kullanıcıya bağlı idempotency anahtarı. Yanıt kaybolursa arayüz aynı içeriği yeniden gönderirken aynı anahtarı korur.
- **Test/hata döngüsü:** manuel geçti/kaldı/engellendi, değiştirilemez test anı kopyası, belirli geliştiricinin düzeltmesi ve düzeltmeye bağlı yeniden test. Gereksinim/senaryo değişirse eski sonuç güncel başarı sayılmaz; ilgili kapalı hata yeniden açılır.
- **Taşınabilir kurulum:** kilitli Python/npm bağımlılıkları, ortam değişkenleri, PostgreSQL, iki backend, Caddy TLS, Compose, veri aktarım komutları ve CI/CD tanımları.
- TR/EN arayüz, filtreleme, CSV, yazdırılabilir izlenebilirlik, ekip notları, kullanıcı/rol yönetimi ve parola değiştirme.

## İş akışı ve sorumluluk

| İşlem | Kim yapar? | Gerekli koşul |
| --- | --- | --- |
| Talep oluştur | Talep sahibi, analist, yönetici | Başlık, açıklama, geçerli öncelik |
| Analizi üstlen | Analist/yönetici | Yeni talep; eş zamanlı üstlenmede tek kazanan |
| Analiz ve tanımlar | Aşamanın belirli sorumlusu | Gereksinim, kabul kriteri, senaryo bilgileri |
| Geliştirmeye gönder | Analiz/test aşamasının sorumlusu | Gereksinim, amaç, kapsam içi, aktif geliştirici ve test sorumlusu |
| Çalışmaya başla | Yalnızca atanmış geliştirici | Geliştirmede; güncel revizyon |
| Teste gönder | Yalnızca atanmış geliştirici | Çalışma başlatılmış; her gereksinimin senaryosu var |
| Test sonucu / hata | Yalnızca atanmış test sorumlusu | Testte; güncel gereksinim/senaryo sürümü |
| Düzeltme bildir | Yalnızca hataya atanmış geliştirici | Açık hata; zorunlu düzeltme notu |
| Hata kapatma | Test sorumlusunun bağlı yeniden testi | İlgili düzeltmeye ait yeni başarılı sonuç |
| Tamamla | Test aşamasının sorumlusu | Her senaryonun son sonucu güncel sürümde başarılı; açık hata yok |
| Sorumlu devri | Yönetici | Uygun rolde aktif kişi, güncel revizyon ve gerekçe; geçmişe yazılır |

Kaydı görebilen katılımcılar ekip notu ekleyebilir; önceki kayıt üzerine yazılmaz. Dönüşler Testte → Geliştirmede ve Tamamlandı → Testte'dir. Tamamlanan içerik değişirse yeniden doğrulama gerekir. Danışmanın açıkladığı sabit, zorunlu kurallar uygulanmıştır; ayrı bir kullanıcı tanımlı workflow tasarımcısı yoktur.

## Uçtan uca sunum

1. Normal tarayıcıda `analist`, gizli pencerede `gelistirici` hesabını aç.
2. Yeni talep → Analizi üstlen → Talep ve analiz düzenle: amaç, kapsam içi, belirli geliştirici ve test sorumlusu seç.
3. Gereksinim/kabul kriteri ve ona bağlı senaryo/adımlar/beklenen sonucu ekle.
4. Geliştirmeye gönder. Geliştirici hesabında Çalışmaya başla → Testte'ye gönder.
5. Analist senaryoda Test sonucu kaydet → Kaldı → gözlem → bu sonuçtan hata oluştur ve geliştirici ata.
6. Geliştirici hata detayında Düzeltme bildir'i kullanır. Analist aynı hatada **Yeniden test sonucu kaydet** ile Geçti girer. Hata yeni kayda bağlanarak kapanır.
7. Talebi Tamamlandı'ya geçir. Gereksinimi değiştir. İzlenebilirlikte geçmiş sonucun korunduğunu, “Yeniden test gerekli” ve hatanın “Açık” olduğunu göster. Tamamlama yeniden reddedilir.
8. İkinci aynı roldeki kullanıcının kaydı değiştiremediğini; eski revizyonla kaydın HTTP 409 aldığını göster.

Demo müşteri ekranı kurgusaldır. Proje, harici müşteri kayıt uygulaması değil; manuel test kanıtlarını ve ekip iş akışını yönetir. Örnek sonucun kaydı hedef uygulamanın bağımsız doğrulandığı anlamına gelmez.

## Geliştirici kurulumu

```bash
python3.13 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt
cd backend
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Hazır arayüz `/app/` adresinden açılır. Arayüz geliştirmek için ayrı terminal:

```bash
cd frontend
npm ci
npm run dev
```

Vite: `http://127.0.0.1:5173`; `/api` isteklerini backend'e vekiller. Kalıcı derleme: `npm run build`. Varsayılan API aynı origin üzerindeki `/api/v1/` adresidir. Ayrı origin gerekiyorsa backend izinli origin/CSRF listeleri açıkça ayarlanır.

## PostgreSQL, HTTPS ve iki backend

Docker/Compose v2 gerekir. Ayrıntılar `deploy/README.md` dosyasındadır.

```bash
python scripts/create_env.py --domain localhost
docker compose up -d --build
docker compose exec backend1 python manage.py createsuperuser
```

`https://localhost` Caddy dahili CA kullanır; tarayıcı güveni için yerel CA sertifikası ayrıca güvenilir köklere yüklenmelidir. Public sertifika için sahip olduğun gerçek alan adı, DNS ve dışarıdan 80/443 erişimi gerekir. **Bu paket, senin alan adına veya sunucuna yapılmış canlı yayın içermez.**

Backend'ler aynı PostgreSQL ve gizli anahtarı kullanır; oturumlar ortak DB'dedir. Tek host Compose taşınabilir kurulum örneğidir. Farklı hostlarda özel ağ, DB adresi ve proxy upstream adresleri ayrıca ayarlanır.

## Veri taşıma ve yedek

- V2 → V3: ilk başlatmadan önce `ESKI_VERILERI_AKTAR.bat`. Yeni migration eski işlem/test geçmişinden analiz/test sorumlularını doldurur. Sahibi belirlenemeyen eski kayıt yönetici tarafından gerekçeyle devredilir.
- SQLite yedeği: backend sanal ortamında `python manage.py backup_db`.
- SQLite ↔ PostgreSQL / başka sunucu: bakım penceresinde yazmayı durdur; `python manage.py export_bundle /ozel/yedek.data-bundle.json`. Hedefte aynı V3 koduyla migration uygula; **boş** hedefte `python manage.py import_bundle /ozel/yedek.data-bundle.json`. Dolu hedef reddedilir. Özet ve model sayıları kontrol edilir. Oturumlar taşınmaz. Paket parola hashleri ve özel veriler içerir; Git'e/teslim ZIP'ine koyma.
- PostgreSQL `pg_dump` yedeği ve geri yükleme: `deploy/README.md`. `.env` özel saklanır. Dağıtım betikleri DB birimini silmez.

## Doğrulama

Güncel sonuçlar `docs/DOGRULAMA_V3.md` içindedir. `docs/history/V2/` V2 tarihsel kayıtlarıdır; V2 kapsam yüzdeleri V3'e mal edilmez.

```bash
cd backend
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py test --noinput
cd ../frontend
npm ci
npm test
npm run build
```

Gerçek satır kilidi testleri SQLite'ta atlanır. PostgreSQL `DATABASE_URL` ile aynı testleri çalıştır. İzole PostgreSQL/çok süreç/HTTPS kontrolü: `scripts/verify_postgres.py`. Tarayıcı kontrolü: `backend/requirements-e2e.txt`, `playwright install chromium`, `python scripts/browser_check.py`. Kontroller geçici DB kullanır; kullanıcı verisine dokunmaz.

## Dosyalar

| Yol | İçerik |
| --- | --- |
| `frontend/src/`, `frontend/dist/` | TypeScript/React/CSS kaynak ve hazır derleme |
| `backend/api/` | JSON API, CSRF, idempotency, serileştiriciler |
| `backend/workflow/` | Python/Django modelleri, kişi yetkileri, servisler, migration, testler |
| `compose.yaml`, `deploy/` | PostgreSQL, iki backend, frontend, Caddy/HTTPS |
| `.github/workflows/` | CI test/build/tarayıcı ve CI başarılı commit için manuel CD |
| `docs/verification/` | Bu sürümün test çıktıları ve kurgusal verili ekran kanıtları |

Python, TypeScript/JavaScript, HTML/CSS ve SQL kullanılır; Java kullanılmaz. Tez bu kaynak paketinde güncellenmemiştir.

## Other coursework

- [`experimental-design/`](experimental-design/) – Experimental Design Project: time complexity of BFS and Dijkstra (heap vs array) on sparse and dense graphs. Independent of the application above.
