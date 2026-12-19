# Canlı yayın: Render (HTTPS + CI/CD)

**Canlı adres:** https://bitirme-projesi-eu2v.onrender.com/app/ (Render, Frankfurt, ücretsiz plan)

Danışmanın 6. (web sayfası – SSL) ve 7. (CI/CD pipeline) maddeleri için uygulama Render üzerinde
herkese açık HTTPS adresiyle yayınlanır. Aynı kod iki farklı hedefe çıkarılabilir (3. madde):

| Hedef | Dosyalar | Mimari | TLS |
| --- | --- | --- | --- |
| Kendi sunucu (VPS) | `compose.yaml`, `deploy/`, `cd.yml`, `server-setup.yml` | Caddy + 2 backend + PostgreSQL | Caddy, Let's Encrypt |
| Render (PaaS) | `render.yaml`, `Dockerfile.render`, `deploy/render-start.sh`, `cd-render.yml` | Tek container (Django + derlenmiş React) + Render PostgreSQL | Render yönetimli sertifika (Google Trust Services) |

Ortam farkları yalnızca ortam değişkenleriyle verilir; kod değişmez (`DJANGO_DEBUG`, `DATABASE_URL`,
`DJANGO_SECRET_KEY`, `TRUST_PROXY`, `SERVE_FRONTEND_ASSETS`; Render dış adı `RENDER_EXTERNAL_HOSTNAME`
ile otomatik `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS`'e eklenir).

## Pipeline

```
git push → CI (backend testleri PostgreSQL'de, frontend test+build, uçtan uca tarayıcı,
             container imajları derlenir ve tek container imajı PostgreSQL ile duman testinden geçer)
        → CI başarılıysa cd-render.yml → Render deploy hook (aynı commit, ?ref=SHA)
        → canlı sitede /health/live/ sürümü = commit SHA olana kadar beklenir
        → sertifika (issuer/tarih), HSTS ve CSP başlıkları, HTTP→HTTPS yönlendirmesi doğrulanır
```

CI başarısızsa dağıtım yapılmaz. Render tarafında `autoDeploy: false` olduğu için yayın yalnızca bu hattan gelir.

## Kurulum (bir kez)

1. render.com → GitHub ile giriş → **New → Blueprint** → bu depo. Panelde istenen gizli değerler:
   `DEMO_PASSWORD` (demo hesapların ortak parolası), `ADMIN_USERNAME`, `ADMIN_PASSWORD`.
2. Servis sayfası → **Settings → Deploy Hook** URL'sini kopyala.
3. GitHub → Settings → Secrets and variables → Actions: **Secrets** sekmesine `RENDER_DEPLOY_HOOK_URL`,
   **Variables** sekmesine `SITE_URL` (ör. `https://bitirme-projesi.onrender.com`). `SITE_URL` yokken CD işi atlanır.
4. Actions → **CD - Render** → Run workflow (sonrakiler CI geçince otomatik).

Parolalar loglara veya dosyaya yazılmaz; yönetici parolası `ensure_admin` komutuna stdin ile verilir.

## Sunum demo verisi

`SEED_DEMO=1` iken açılışta `seed_showcase` çalışır: her aşamada toplam 19 kurgusal `[DEMO]` talep
(4 yeni, 3 analizde, 3 geliştirmede, 4 testte, 5 tamamlandı), açık / yeniden test bekleyen / kapanmış
hatalar ve 5 kişilik ekip. Talepler durum alanına doğrudan yazılmaz; servis katmanındaki iş akışı
kurallarıyla ilerletilir. Ana ekran trendi anlamlı olsun diye **yalnızca bu kurgusal kayıtların zaman
damgaları son 14 güne yayılır**. Komut tekrar çalıştığında mevcut kayıtlara dokunmaz.
Ek demo hesapları: `analist2`, `gelistirici2`, `gelistirici3`, `talep_sahibi2` (parola: `DEMO_PASSWORD`).

## Ücretsiz plan sınırları (dürüstçe)

- Servis 15 dk trafik olmayınca uyur; ilk istek yaklaşık 1 dakika sürer. **Sunumdan birkaç dakika önce siteyi aç.**
- Ücretsiz PostgreSQL oluşturulduktan 30 gün sonra sona erer (14 gün ek süre). Sunum tarihine göre
  veritabanını yeniden oluşturmak gerekebilir; kalıcı üretim için ücretli plan ya da kendi sunucu kullanılır.
- Tek instance çalışır; iki backend + yük dengeleme yalnızca Compose/VPS hedefinde vardır.

## Doğrulanan canlı sonuç — 19 Aralık 2026

- CI: https://github.com/cagla-erenn/bitirme-projesi/actions/runs/50506398653 (iki iş de başarılı)
- CD: https://github.com/cagla-erenn/bitirme-projesi/actions/runs/50506547702 — CI geçince otomatik başladı,
  Render'a `310f70769e43` commit'ini dağıttı, canlı `/health/live/` sürümü bu SHA olana kadar bekledi.
- `/health/ready/` → `{"status": "ready", "instance": "render", "database": "postgresql"}`
- Sertifika: `CN=onrender.com`, sağlayıcı `Google Trust Services (WE1)`, geçerlilik 19 Kas 2026 – 17 Şub 2027.
- HSTS ve CSP başlıkları canlı yanıtta mevcut; HTTP istekleri HTTPS'e yönlendiriliyor.
