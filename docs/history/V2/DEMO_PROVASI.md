# Hoca görüşmesi için gösterim · V2

Çalışan uygulama, VS Code'da proje klasörü ve rapor/diyagramlar hazır olsun. Giriş parolalarını kendi bilgisayarındaki hesap dosyasından kullan; ekran görüntüsünde veya raporda paylaşma.

1. **Amaç:** “Talepleri, gereksinimleri, manuel test sonuçlarını ve hata kayıtlarını tek akışta ilişkilendiriyorum.” Stajındaki süreçlerin ayrı yerlerde izlenmesi örneğiyle ihtiyacı açıkla.
2. **Roller:** Analist ile giriş yap; talep sahibi, analist/test sorumlusu, geliştirici ve yöneticinin görevlerini kısaca anlat.
3. **Talep ve analiz:** E-posta zorunluluğu örneğini aç. Açıklama, amaç/kapsam, iş kuralları, varsayımlar, bağımlılıklar ve risk/önlemleri göster. Eski veriden aktardıysan yeni alanları prova sırasında kendin doldur; değişiklik sonrası eski sonuçlar yeniden test gerektirebilir.
4. **Gereksinim ve senaryo:** Kabul kriteri, ön koşullar, adımlar, beklenen ve gerçekleşen sonucu göster. Örnek kayıtların kurgusal olduğunu söyle. Testi insanın hedef uygulamada yaptığını ve bu sistemin kayıt/iş akışını yönettiğini açıkla.
5. **Tamamlama engeli:** Başarısız test veya açık hata varken Tamamlandı düğmesine bas; sistemin reddetmesini göster.
6. **Hata ve düzeltme:** Kaynak başarısız sonuca bağlı hatayı aç. Geliştirici hesabıyla düzeltme bildir; analist hesabıyla hata üzerinden yeniden test yap. Örnek başarılı yeniden test hatayı kapatsın. Diğer koşullar da sağlanıyorsa talebi tamamla.
7. **Yorum:** Talep sahibi hesabıyla açıklama ekle; analist hesabında yorumun yazarını/zamanını göster. Yorumun iş kuralını değiştirmediğini açıkla.
8. **İzlenebilirlik:** Talepteki raporu aç. Gereksinim → senaryo → sonuç → hata → kapatan yeniden test bağlantılarını göster. CSV indir. Senaryosuz gereksinim ekleyerek raporda eksik kapsamın görünmesini göster. “Yüzde yüz senaryo kapsamı bütün testler geçti demek değildir.”
9. **Değişiklik etkisi:** Bir analiz iş kuralını veya testin beklenen sonucunu değiştir. Talebin yeniden Testte olduğunu, güncel sonucun yeniden test istediğini ve eski kayıttaki içeriğin korunduğunu göster.
10. **Teknik kapanış:** Python/Django, SQLite, ilişkisel veri modeli, rol kontrolleri, transaction, sürüm ve içerik kopyası yaklaşımını kısa cümlelerle açıkla. KONTROL dosyasının kendi bilgisayarında çıkan gerçek sonucunu göster.

Provada değiştirdiğin kayıtların durumlarını görüşmeden önce kontrol et. Açık hatayı daha önce kapattıysan aynı başlangıç durumunda olduğunu varsayma; yeni bir kurgusal talep hazırlayabilir veya mevcut kaydın durumuna göre gösterimi uyarlayabilirsin. Prova, hocanın istediği canlı gösterimin yerine geçmez.

## Dil seçimini gösterme

Üst çubuktan English seçip Apply'a bas. Menüleri, analiz formunu ve Traceability report ekranını göster. Talep açıklamasının veya yorumların kendiliğinden çevrilmediğini açıkla; bunlar kullanıcı verisidir. Ardından Türkçe'ye dön. Türkçe ve İngilizce arayüz aynı kayıtlar ve aynı yetki kurallarıyla çalışır.
