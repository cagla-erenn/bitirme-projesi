# Danisman gereksinimleri ve V3

Kaynak: 14 Aralik 2026 notu ve kullanicinin aciklamalari. Sure: yaklasik iki hafta. 4. madde Java degil workflow: sabit zorunlu asamalar ve gecis kurallari.

| Gereksinim | V3 karsiligi | Kanit / kalan adim |
| --- | --- | --- |
| Frontend/backend API | React/TypeScript + Django REST JSON | API ve tarayici testleri |
| Es zamanli veri girisi | PostgreSQL satir kilidi, surum/revizyon, 409, idempotency | Paralel API ve iki ayri uygulama sureci testleri |
| Sunucuya tasima | Ortam ayarlari, kilitli bagimliliklar, veri aktarma | SQLite-PostgreSQL ayni veri ozeti; hedef sunucu kurulumu kullanicida |
| Zorunlu workflow | Analiz, kisi atama, gelistirici baslatma, test ve tamamlama kapilari | Servis/API/tarayici testleri |
| Pass/fail testler | Manuel sonuc, degistirilemez kayit, bagli hata-duzeltme-yeniden test | Gercek tarayici demosu |
| SSL/HTTPS | Caddy TLS, guvenli cookie/proxy | Yerel CA ile sertifika/hostname dogrulandi; public DNS/sunucu gerekli |
| CI/CD | PostgreSQL/test/build/tarayici CI, CI basarili commit icin kontrollu SSH CD | CI GitHub'da basarili (run 50384199446); CD icin sunucu/secret gerekli |
| Kisi bazli sahiplik | Analist, gelistirici, test sorumlusu; yonetici gerekceli devir | Ayni roldeki baska kullanici yazamaz |
| Dinamik ana ekran | Gercek sayaclar, is kuyrugu, dagilim, gecmis; 5 saniye yenileme. V3.1: is akisi hatti, 14 gunluk trend, durum halkasi, test sagligi gostergesi, ekip is yuku, bekleme suresi | Tarayici ekrani (05/06 PNG), api/tests_analytics.py |

Guncel sonuc/sinirlar DOGRULAMA_V3.md icinde. Yapilmamis GitHub/public yayin islemleri tamamlandi sayilmaz.
