# Danisman gereksinimleri ve V3

Kaynak: 14 Aralik 2026 notu ve kullanicinin aciklamalari. Sure: yaklasik iki hafta. 4. madde Java degil workflow: sabit zorunlu asamalar ve gecis kurallari.

| Gereksinim | V3 karsiligi | Kanit / kalan adim |
| --- | --- | --- |
| Frontend/backend API | React/TypeScript + Django REST JSON | API ve tarayici testleri |
| Es zamanli veri girisi | PostgreSQL satir kilidi, surum/revizyon, 409, idempotency | Paralel API ve iki ayri uygulama sureci testleri |
| Sunucuya tasima | Ortam ayarlari, kilitli bagimliliklar, veri aktarma | SQLite-PostgreSQL ayni veri ozeti; hedef sunucu kurulumu kullanicida |
| Zorunlu workflow | Analiz, kisi atama, gelistirici baslatma, test ve tamamlama kapilari | Servis/API/tarayici testleri |
| Pass/fail testler | Manuel sonuc, degistirilemez kayit, bagli hata-duzeltme-yeniden test | Gercek tarayici demosu |
| SSL/HTTPS | Caddy TLS (VPS) ve Render yonetimli sertifika; HSTS, guvenli cookie, HTTP->HTTPS | Canli: https://bitirme-projesi-eu2v.onrender.com/app/ (sertifika CD'de dogrulandi) |
| CI/CD | CI: PostgreSQL testleri, build, tarayici, container imajlari. CD: CI basariliysa Render'a otomatik dagitim + canli surum/HTTPS dogrulamasi (VPS icin SSH CD de hazir) | CI ve CD GitHub'da basarili (runs 50506398653, 50506547702) |
| Kisi bazli sahiplik | Analist, gelistirici, test sorumlusu; yonetici gerekceli devir | Ayni roldeki baska kullanici yazamaz |
| Dinamik ana ekran | Gercek sayaclar, is kuyrugu, dagilim, gecmis; 5 saniye yenileme. V3.1: is akisi hatti, 14 gunluk trend, durum halkasi, test sagligi gostergesi, ekip is yuku, bekleme suresi | Tarayici ekrani (05/06 PNG), api/tests_analytics.py |

Guncel sonuc/sinirlar DOGRULAMA_V3.md icinde. Yapilmamis GitHub/public yayin islemleri tamamlandi sayilmaz.
