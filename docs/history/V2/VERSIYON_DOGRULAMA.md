# Sürüm değişikliği gösterimini tekrarlama

Tarihli gerçek tarayıcı kanıtı: 13 Aralık 2026. Kurgusal örnek üzerinde uygulamanın sürüm kuralları sınanır. Kendi önemli verin yerine ayrı demo klasörü kullan; mevcut kayıtları silmek gerekmez. Yeni kayıtlarda numaralar farklı olabilir.

1. BASLAT ile aç, analist olarak İT-1 gereksinim G-1 ve senaryo TS-1'i incele.
2. Geliştirici olarak H-1'e düzeltme bildir. Gerçek uygulama düzeltmesi yapılmadıysa notu açıkça kurgusal demo olarak yaz.
3. Analist olarak **H-1 ayrıntısından Yeniden test et** seç. Kurgusal gösterim için Geçti sonucu ve açıkça demo olan gözlemi kaydet.
4. H-1'in Kapalı, kapatan testin bağlı olduğunu ve talebin Tamamlandı yapılabildiğini doğrula. İzlenebilirlik raporunu aç; önce görüntüsünü kaydet.
5. Gereksinim düzenlemede kabul ölçütüne “E-posta yalnızca boşluk içeriyorsa da kayıt işlemi engellenmelidir.” ekle ve kaydet.
6. Raporu yenile. Aşağıdaki alanları karşılaştır; eski test kaydını ayrıca aç ve test anındaki içeriğin korunduğunu doğrula.
7. Talebi Tamamlandı yapmayı dene. Yeniden test gereği/açık hata nedeniyle reddedilmelidir. Bu gösterim sonrasında kayıt bilinçli olarak Testte bırakılır.

| Alan | Önce | Sonra |
| --- | --- | --- |
| Gereksinim | v1 | v2 |
| Senaryo | v1 | v1 |
| Son testin sürümleri | G v1 / TS v1 | Aynı geçmiş kayıt |
| Güncel sonuç | Geçti | Yeniden test gerekli |
| Hata | Kapalı | Açık; kapatan test bağı temizlendi |
| Talep | Tamamlandı | Testte; tamamlama reddedilir |

Tarihli ekranlar `verification/screenshots/version_before_*.png` ve `version_after_*.png`; alan/assertion kaydı `verification/version_change_2026-12-13.json` içindedir. Kullanıcı yorumunun veya yalnızca öncelik değişikliğinin etkisi içerik değişikliğinden farklıdır; ilgili regresyon testleri korunmuştur.
