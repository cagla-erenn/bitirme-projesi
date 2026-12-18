# V3 doğrulama — 18 Aralık 2026

Bu belge V3 kaynaklarına aittir. V2'nin Windows'taki 91 test sonucu veya eski kapsam yüzdeleri V3 sonucu olarak kullanılmamıştır.

## Çalıştırılan kontroller

| Kontrol | Ortam | Sonuç |
| --- | --- | --- |
| Django sistem ve migration kontrolü | Python 3.13.5, Django 5.2.18, Linux | Sorun yok; `No changes detected` |
| Backend testleri | Gerçek PostgreSQL 16.2, UTF-8 | **104/104 geçti**, 26.146 saniye; atlanan test yok |
| Yerel geliştirme testleri | SQLite, aynı Python/Django | 104 test bulundu; 102 geçti, yalnızca PostgreSQL satır kilidi gerektiren 2 test açıkça atlandı |
| Frontend | Node 24.24.0; lock dosyası | TypeScript kontrolü ve Vite build başarılı; 4 istemci testi geçti |
| Gerçek tarayıcı | Playwright 1.62.0, Chromium 151.0.7922.34 | Talep/senaryo/sonuç gezintisi; geliştirici düzeltmesi; bağlı başarılı yeniden test; tamamlama; sürüm değişiminde stale/açılma; tamamlama reddi; dinamik kayıt/üstlenme; mobil görünüm; JS hatası yok |
| İki ayrı uygulama süreci | Gunicorn 27.0.1, ortak PostgreSQL, Caddy 2.11.9 | Her iki süreçten ortak oturum; eş zamanlı claim ve edit için **200 + 409**; aynı idempotency anahtarı tek kayıt |
| HTTPS | Caddy yerel CA, gerçek TLS bağlantısı | Test istemcisi CA'yı açıkça güvenilir yükledi; sertifika ve hostname doğrulaması açık. Public alan adı sertifikası değildir |
| SQLite → PostgreSQL veri taşıma | Ayrı geçici veritabanları | 43 kayıt, 9 model; mantıksal SHA-256 aynı; dolu hedefe ikinci yükleme reddedildi |
| V2 → V3 yükseltme | Doğrulanmış V2 ZIP'inden ayrı geçici demo | Bütün önceki kayıt sayıları korundu; kaynak DB özeti değişmedi; iki eski kaydın analiz/test sahipleri migration ile dolduruldu |
| Dağıtım tanımları | YAML parse; gerçek Caddy validate | YAML dosyaları okunuyor; Caddy yapılandırması geçerli |

## Kanıtlar

- `verification/backend-postgres.txt`: gerçek test komutu çıktısı ve ek aktarım/iki süreç sonuçları.
- `verification/backend-sqlite.txt`: geliştirme modu test çıktısı.
- `verification/browser/result.json` ve dört PNG: kurgusal verili gerçek tarayıcı akışı.
- `verification/instances/result.json`: iki backend, doğrulanan TLS, ortak oturum ve eş zamanlılık HTTP sonuçları.
- `verification/data-move/result.json`: her modelin kayıt sayısı ve taşımada aynı veri özeti.
- `verification/v2-upgrade/result.json`: V2 kaynağı değiştirilmeden kopyalama, migration, sayılar ve sahiplik doldurma sonucu.
- `verification/build.txt`: frontend kilit kurulumu/test/build çıktısı.
- `verification/release-manifest.json`: paket kaynak/derleme dosyalarının boyut ve SHA-256 bilgileri.

## Yeniden çalıştırma

Windows: ana `KONTROL.bat`. PostgreSQL testleri için `DATABASE_URL` ile backend sanal ortamında `python manage.py test --noinput`. Bu komut yeni test DB oluşturur; DB hesabının test DB oluşturma izni gerekir.

Geçici PostgreSQL kümesi kurup tamamını çalıştırmak:

```bash
python scripts/verify_postgres.py --pg-bin /postgresql/bin
```

`CADDY_BIN` tam Caddy binary yoluysa aynı komut veri taşıma yanında gerçek HTTPS/iki backend kontrolünü de çalıştırır. DB ve test hesapları geçicidir. PostgreSQL initdb root kullanıcısıyla çalıştırılmaz. Tarayıcı doğrulaması: `python scripts/browser_check.py`; Playwright/Chromium kurulumu gerekir. Hazır paket kullanıcı DB'si veya parolalar içermez.

## Henüz çalıştırılmayan dış işlemler

- Docker Engine bu ortamda yoktu; image build ve Compose servislerinin tamamı Docker içinde ayağa kaldırılmadı. API, PostgreSQL, iki ayrı Gunicorn süreci, gerçek Caddy TLS ve frontend aynı bileşenlerle yerel süreçlerde doğrulandı. Docker kurulumunda ilk çalıştırma hedef makinede kontrol edilmelidir.
- GitHub deposu ve deployment secret'ları bu oturumda tanımlanmadı. CI/CD YAML'ları hazır; GitHub üzerinde başarılı run veya sunucuya dağıtım yapıldığı iddiası yoktur.
- Kullanıcıya ait public DNS/sunucu sağlanmadığından public HTTPS sertifikası ve canlı yayın tamamlanmadı. Yerel CA ile doğrulanan TLS bunun yerine kamuya yayın sonucu sayılmaz.
- V3 için yeni kapsam yüzdesi veya kullanıcı çalışması sonucu üretilmedi. Manuel test kayıtları hedef uygulamanın bağımsız doğruluğunu kanıtlamaz. Tez güncellenmedi.

Yerel Windows kurulum betikleri hazırlanmıştır; bu oturum Linux'tadır. Kullanıcının kendi Windows kurulumunda `KONTROL.bat` sonucunu ayrıca görmesi gerekir.


## V3.1 ana ekran eki — 18 Aralık 2026

| Kontrol | Ortam | Sonuç |
| --- | --- | --- |
| Backend testleri | SQLite, Python 3.13, Django 5.2.18 | 107 test; 105 geçti, PostgreSQL gerektiren 2 test atlandı (3 yeni analitik testi dahil) |
| Frontend | Node 22, TypeScript kontrolü + Vite build | Başarılı; 4 istemci testi geçti |
| Gerçek tarayıcı | Chrome 158 (Playwright 1.62), masaüstü 1440px ve mobil 390px | Yeni ana ekran açıldı; JS hatası yok |
| Uçtan uca tarayıcı akışı | `scripts/browser_check.py`, Chrome 158 | **Geçti**; `browser/01-04` PNG ve `result.json` bu çalıştırmayla yenilendi |

`browser/05-dashboard-v3-1.png` ve `06-dashboard-v3-1-mobile.png` geçici demo veritabanında alındı; trend grafiğinin görünmesi için demo kayıtlarının tarihleri yalnızca bu geçici veritabanında geriye kaydırıldı. Teslim paketindeki `seed_demo` değişmedi. V3.1 değişikliği PostgreSQL ile ayrıca çalıştırılmadı; GitHub Actions CI bunu PostgreSQL 16 servisiyle çalıştırır. CD tanımındaki `rg` komutu GitHub sunucularında bulunmadığı için `grep -qx true` ile değiştirildi.

## GitHub Actions CI — 18 Aralık 2026

İlk CI çalışması **başarılı**: https://github.com/cagla-erenn/bitirme-projesi/actions/runs/50384199446

- PostgreSQL 16 servisiyle **107/107 backend testi geçti** (atlanan yok; satır kilidi testleri dahil).
- Frontend testleri ve Vite build geçti.
- Uçtan uca tarayıcı testi (Playwright/Chromium) geçti; ekran görüntüleri `browser-verification` artifact'inde.
- `docker compose config` doğrulaması geçti.

CD (sunucuya otomatik dağıtım) tanımı hazırdır; sunucu ve SSH secret'ları tanımlanmadığı için çalıştırılmadı. Public alan adında HTTPS yayını yapılmadı.
