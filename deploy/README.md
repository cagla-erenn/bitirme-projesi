# Sunucu, HTTPS ve CI/CD

## İlk kurulum

Docker/Compose v2 kurulu bir sunucuda kaynakları ayrı dizine al. `python scripts/create_env.py --domain kendi.alanadiniz.example` ile özel `.env` üret; mevcut dosya değiştirilmez. DNS'i sunucuya yönlendir; TCP 80/443, isteğe bağlı UDP 443 erişimi sağla. DB 5432 ve backend 8000 dışarı açılmaz.

`docker compose up -d --build` önce PostgreSQL'i, tek migration servisini, iki backend'i ve frontend'i açar. `docker compose exec backend1 python manage.py createsuperuser` ile yönetici oluştur; kullanıcı ekranından kişileri/rolleri ekle. Üretimde demo veri otomatik eklenmez. `https://alanadiniz` üzerinden doğrula. Loglar: `docker compose logs --tail=100 frontend backend1 backend2`.

`localhost` Caddy dahili CA kullanır; tarayıcıda CA güveni ayrıca gerekir. Doğrulama istemcisi yerel CA'yı açıkça güvenilir yükleyerek TLS ve hostname kontrolü yapar. Public HTTPS için gerçek alan adı ve erişilebilir sunucu gereklidir. Kendi alan adına canlı yayın yapılmış değildir.

## Yapılandırma ve başka sunucu

Compose: `DJANGO_DEBUG=0`, PostgreSQL `DATABASE_URL`, ortak `DJANGO_SECRET_KEY`, izinli hostlar, HTTPS origin'i, `TRUST_PROXY=1`. Proxy güveni yalnızca backend'e doğrudan dış erişim engelliyken açılmalıdır. İki backend aynı DB/anahtarı kullanır; oturumlar DB'dedir, sticky session gerekmez. `INSTANCE_ID` hangi örneğin yanıtladığını gösterir.

Başka sunucuda aynı kodu/bağımlılıkları kur; `.env` dosyasını özel kanalla taşı; DB'yi doğrulanmış yedekten geri yükle; host/origin/DNS'i ayarla. Migration'ı trafik açılmadan bir defa uygula. Çok host kullanımında `db` ve `backend1/backend2` adlarını özel ağ adresleriyle değiştir. Compose tek host örneğidir; otomatik çok host küme yöneticisi değildir.

## Yedek ve geri yükleme

```bash
docker compose exec -T db pg_dump -U talep --no-owner talep > private-backup.sql
# Yeni, bos hedef DB'de ve trafik kapaliyken:
docker compose exec -T db psql -U talep -d talep -v ON_ERROR_STOP=1 < private-backup.sql
```

SQL yedeği şema içerir; boş ayrı hedef DB'ye yüklenir. Sonra migration ve sayılar kontrol edilir. SQLite → PostgreSQL için kök README'deki `export_bundle`/`import_bundle` kullanılır. Veriler/parola hashleri ve `.env` özel saklanır; Git'e/teslim paketine eklenmez. `docker compose down -v` veriyi siler; betikler bu komutu kullanmaz.

## CI

`.github/workflows/ci.yml`: push/PR/manuel tetiklemeyle PostgreSQL'de backend testleri, migration kontrolü, npm lock kurulumu, istemci testleri, TypeScript/build, Chromium uçtan uca akış ve Compose yapılandırma kontrolü çalışır. Tarayıcı kanıtları artifact olur. Geçici CI DB parolası üretim parolası değildir.

YAML'ın pakette olması GitHub'da başarılı run demek değildir. Depoya yükledikten sonra Actions'ta çalıştır; danışmana gerçek run bağlantısını göster.

## CD

`.github/workflows/cd.yml` manuel tetiklenir; aynı commit için başarılı CI ister. Kendi deponda `production` environment'ını ve istediğin onay kuralını kur. Aşağıdaki ayarları tanımla:

| Tür | Ad | Değer |
| --- | --- | --- |
| Secret | `DEPLOY_HOST` | Sunucu hostname/IP |
| Secret | `DEPLOY_USER` | Docker kullanabilen dağıtım hesabı |
| Secret | `DEPLOY_SSH_KEY` | Bu sunucu için SSH anahtarı |
| Secret | `DEPLOY_KNOWN_HOSTS` | Güvenilir kanaldan doğrulanmış host anahtarı |
| Environment variable | `DEPLOY_PATH` | Sunucudaki mutlak Git checkout yolu |

Sunucu aynı depoya `origin` ile bağlı olmalı; fetch erişimi önceden kurulmalıdır. `.env` sunucuda kalır. `deploy.sh` önce mevcut DB'yi özel yedekler, image üretir, migration uygular ve sağlık kontrolüyle servisleri açar. Bu süreç kısa kesinti yaşayabilir; sıfır kesinti iddiası yoktur. GitHub/sunucu ayarları bu oturumda yapılmadı.

Geri dönüşte kod/migration uyumluluğunu kontrol et; yalnızca image'ı düşürmek DB şemasını geri almaz. Gerekirse bakım penceresinde yedekten ayrı DB'ye dön.

## Resmi kaynaklar

- https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-for-update
- https://www.django-rest-framework.org/api-guide/authentication/#sessionauthentication
- https://caddyserver.com/docs/automatic-https
- https://docs.docker.com/compose/
- https://docs.github.com/en/actions
