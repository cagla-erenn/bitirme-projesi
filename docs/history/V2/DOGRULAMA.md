# V2 doğrulama kaydı

Güncelleme: **13 Aralık 2026** · Türkçe / English V2

## Tarihli test sonuçları

| Tarih / ortam | Sonuç | Kanıt |
| --- | --- | --- |
| 9 Aralık · Linux, Python 3.13.5, Django 5.2.18 | 91 test, 6.006 sn, OK | Önceki Linux test günlüğü. |
| 12 Aralık · kullanıcının Windows bilgisayarı | **91 test, 14.716 sn, OK; Kontroller basarili.** | `verification/windows_91_tests_2026-12-12.webp`. Ekran Python/Django sürümlerini göstermiyor. |
| 13 Aralık · Linux, Python 3.13.5, Django 5.2.18; coverage.py 7.18.0 | **91 test, 8.930 sn, OK** | `verification/tests_linux_2026-12-13.log`. ResourceWarning hata olarak ele alındı. |
| 13 Aralık · Django sistem kontrolü | Sorun yok. | `verification/system_check_2026-12-13.txt` |
| 13 Aralık · migration tutarlılığı | Değişiklik yok. | `verification/migration_check_2026-12-13.txt` |

Süreler tekil test çalıştırmalarının süreleridir. 13 Aralık çalışması kapsam ölçümü altında yapıldı; süreleri işletim sistemi performans karşılaştırması olarak kullanmıyoruz. Bu revizyonda uygulamanın Python iş akışı kodu değiştirilmedi.

## Kod kapsamı

Komut: `python -W error::ResourceWarning -m coverage run manage.py test`.

| Ölçüm | Pay / payda | Oran |
| --- | --- | --- |
| Çalıştırılabilir ifadeler | 950 / 1065 | **%89,20** |
| Dal hedefleri | 225 / 264 | **%85,23** |
| coverage.py birleşik oranı | (950 + 225) / (1065 + 264) | **%88,41** |

Ölçüm `.coveragerc` dosyasına göre workflow, config ve veri_aktar.py kaynaklarını içerir. Test dosyaları, migration dosyaları ve __init__.py dosyaları dışarıdadır. Toplam 14 kaynak dosyası raporlanır. Ayrıntılı modül sonuçları ve eksik satırlar `verification/coverage_2026-12-13.txt`, ham veri `verification/coverage_2026-12-13.json`, özet `verification/coverage_summary.json` içindedir. backup_db komutu ve WSGI giriş noktası bu test çalışmasında çalıştırılmadı; veri aktarım betiğinin bazı komut satırı yolları da eksik kapsam içindedir. Bu boşluklar toplam oranın dışında gizlenmemiştir.

Uygulama raporundaki senaryo kapsamı, en az bir senaryosu bulunan gereksinim sayısının tüm gereksinimlere oranıdır. Buradaki kod kapsamından ve test başarısı oranından farklıdır.

## Gerçek tarayıcıda sürüm değişikliği

13 Aralık'ta Linux üzerinde Chrome for Testing 151.0.7922.34 ile gerçek Django sunucusuna bağlanıldı. Playwright form ve bağlantılar üzerinden analist/geliştirici işlemlerini yaptı. Ayrı, kurgusal demo veritabanında şu akış gözlendi:

1. H-1 için geliştirici düzeltme bildirdi; durum yeniden test bekliyor oldu.
2. Analist bağlı yeniden testi Geçti olarak kaydetti: TÇ-3, gereksinim v1 / senaryo v1.
3. H-1 kapandı ve talep tamamlandı.
4. Gereksinimin kabul ölçütüne yalnızca boşluk içeren e-postanın da reddedilmesi eklendi.
5. Gereksinim v2 oldu; senaryo v1 kaldı. TÇ-3 ve özgün içerik kopyası korundu.
6. Güncel durum **Yeniden test gerekli**, H-1 **Açık**, talep **Testte** oldu; kapatan test bağlantısı temizlendi.
7. Tamamlandı işlemi tekrar denendi ve eski sonuç/açık hata nedeniyle reddedildi.

Önce/sonra görüntüleri `verification/screenshots/`, alan bazlı kontroller `verification/version_change_2026-12-13.json`, tekrar adımları `VERSIYON_DOGRULAMA.md` içindedir. Görseller gerçek uygulama çıktısıdır. Otomatik tarayıcı gösterimi, katılımcılı kullanılabilirlik deneyi değildir. E-posta örneği kurgusaldır; pakette ayrı bir müşteri kayıt uygulaması yoktur.

## full_clean incelemesi

`workflow/services.py` içindeki create_request, edit_request, add_comment, save_requirement, save_case, record_execution, create_defect, assign_defect ve submit_fix veri giriş yolları, kayıttan önce açıkça `full_clean()` çağırır. Formlar alan türü/uzunluklarını; servisler rol, nesne, durum ve sürüm ilişkilerini de kontrol eder. Django'nun her `save()` çağrısının kendiliğinden full_clean çalıştırdığı iddia edilmez. Durum geçişleri kendi izin/geçiş kurallarından geçer.

## Windows dosya kilidi düzeltmesi

İlk Windows kontrolünde 88 test / 4 hata ve geçici old/db.sqlite3 temizlenirken WinError 32 görüldü. `veri_aktar.py` ve aktarım testlerinde SQLite bağlantıları `contextlib.closing` ile kapatıldı; commit/rollback davranışı korundu. Üç regresyon testi, bağlantıların başarı ve hata yollarında bırakılmasını ve geçici hedefin taşımadan önce kapanmasını kontrol ediyor. Geçici dosya hataları gizlenmedi, test atlanmadı. Düzeltilmiş 91 testin **12 Aralık Windows OK** sonucu artık doğrulanmıştır.

Python bağlam yöneticisi açıklaması: https://docs.python.org/3.13/library/sqlite3.html#how-to-use-the-connection-context-manager

## Test envanteri ve önceki kurulum kontrolleri

- 48 temel test: roller/nesne erişimi, durumlar, sürüm eskimesi, geçmiş, hata/düzeltme/yeniden test, CSV, CSRF, kullanıcı ve parola işlemleri.
- 26 V2 testi: analiz alanları, içerik kopyası, yorumlar, izlenebilirlik ölçümleri, eski kayıt uyumu.
- 10 dil testi: Türkçe/İngilizce sayfa, form, mesaj, dil çerezi ve kullanıcı metninin korunması.
- 7 aktarım testi: hedef/kaynak korumaları, kayıt ve hesap dosyaları, SQLite bağlantı ömrü ve hata temizliği.

7 Aralık'taki ilk V2 doğrulaması Linux/Python 3.12.14 üzerinde kurulum, V1 örnek verisinin aktarımı ve migration, kaynak verinin değişmemesi, parola hash'lerinin/yerel hesap dosyalarının korunması, yedek bütünlüğü ve gerçek HTTP giriş/CSRF/CSV/dil geçişini kapsıyordu. Bunlar o tarihli fixture kontrolleridir; kullanıcının gerçek Windows veritabanının aktarımı değildir. 8–9 Aralık Windows ekranları atama → düzeltme → bağlı yeniden test → kapatma → tamamlama → rapor/CSV akışını gösterdi. Excel'de CSV virgül ayırıcıyla sütunlara ayrıldı.

## Henüz yapılmamış değerlendirmeler

Gerçek Windows veri aktarımı ve hedef bilgisayarda geri yükleme; katılımcılı kullanılabilirlik; eşzamanlı yük; telefon/yazdırma düzeninin sistematik taranması ve üretim güvenlik/yayın değerlendirmesi henüz tamamlanmadı. `KULLANILABILIRLIK.md` içinde 3–5 katılımcı için protokol ve `usability_observations.csv` içinde boş kayıt şeması hazırdır. Henüz katılımcı sonucu veya memnuniyet puanı yoktur.
