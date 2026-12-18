# Teknik açıklama · V2

## Mimari

Django sunucusu HTML sayfalarını üretir. Formlar ve view fonksiyonları girdiyi alır; `services.py` işlemin yetki ve süreç kurallarını denetleyip kayıtları bir transaction içinde günceller. SQLite tek bilgisayar kurulumu için kullanılır. `IMMEDIATE` transaction modu yazma işlemlerini sıralar; bu tercih yüksek eşzamanlı trafik için performans kanıtı değildir.

## Veri ilişkileri

| Varlık | İlişki / içerik |
| --- | --- |
| WorkRequest | Oluşturan kullanıcı, isteğe bağlı geliştirici, durum, öncelik, amaç/kapsam ve revision |
| Requirement | Tek talebe bağlı; açıklama, kabul kriteri ve version |
| TestCase | Tek gereksinime bağlı; ön koşul, adımlar, beklenen sonuç ve version |
| TestExecution | Tek senaryoya bağlı; sonuç, gerçek sonuç, ortam, test eden, sürümler ve içerik kopyası |
| Defect | Başarısız bir çalıştırmaya bağlı; önem, atanan geliştirici, düzeltme girişimi ve durum |
| ActivityLog | Tek talebe bağlı; kullanıcı, işlem açıklaması ve zaman |

Bir talebin birden fazla gereksinimi; her gereksinimin birden fazla senaryosu; her senaryonun birden fazla çalıştırması olabilir. Başarısız çalıştırmadan hata açılır. Yeniden test, hem yeni çalıştırma olarak senaryoya hem `retested_defect` alanıyla hataya bağlanır. Hatanın `closed_by_run` alanı kapatan başarılı çalıştırmayı gösterir. Foreign key silme davranışı `PROTECT` ile geçmişin ilişkilerinin yanlışlıkla kopması engellenir.

## Sürümleme ve test geçmişi

Test çalıştırmasının `snapshot` alanı gereksinim açıklamasını, kabul kriterlerini ve senaryo içeriğini test anında saklar. Düzenlemeler geçmişi güncellemez. Güncel durum, her senaryonun en yeni çalıştırmasının sürümleriyle karşılaştırılır. Eski bir başarılı sonuçtan sonra yeni başarısız veya engellenmiş sonuç gelmişse güncel durum sonuca göre belirlenir; daha eski başarıya dönülmez.

Talep düzenlemede `revision`, gereksinim/senaryo düzenlemede `version`, sonuç kaydederken gereksinim ve senaryo sürümleri, yeniden testte ek olarak `fix_attempt` karşılaştırılır. Açık bir formdan güncel olmayan içerik gönderildiğinde işlem reddedilir.

## Yetki ve güvenlik kontrolleri

Django authentication ve password validation kullanılır. Roller Django Group kayıtlarıdır. Liste, ayrıntı, CSV ve bağlı nesnelerin erişimi `visible_requests` ile sınırlandırılır. View ve service katmanları işlem rolünü ayrıca denetler. Butonun gizlenmesi tek başına yetkilendirme değildir.

Durum değişimi POST ister; formlarda CSRF token bulunur. Django Templates kullanıcı metnini varsayılan olarak HTML-escape eder. Kullanıcı oluşturma formu superuser/staff gibi yükseltilmiş alanları kabul etmez. Parola değişikliği mevcut parolayı doğrular. CSV'de formül gibi yorumlanabilecek kullanıcı metinlerinin başına tek tırnak eklenir.

Test ve işlem geçmişi uygulama üzerinden düzenlenemez. Admin ekranında süreç modellerine ekleme/değiştirme/silme kapatılmıştır. Doğrudan veritabanı erişimi olan kişi ORM veya SQL ile kayıt değiştirebilir; bu prototip bunu kriptografik olarak önlemez.

## Sınırlı kapsam

Otomatik dış uygulama testi, AI senaryo üretimi, dosya yükleme, e-posta bildirimi, çok ekip/kurum ayrımı ve internet dağıtımı bu sürümün kapsamında yoktur. Demo kullanıcıları ve veri, iş akışının gösterimi içindir. Ölçülmüş yük testi veya saha kullanımı sonucu sunulmaz.

## Resmî teknik başvuru

- Django 5.2: https://docs.djangoproject.com/en/5.2/
- Django transaction işlemleri: https://docs.djangoproject.com/en/5.2/topics/db/transactions/
- Django test araçları: https://docs.djangoproject.com/en/5.2/topics/testing/tools/
- Django authentication: https://docs.djangoproject.com/en/5.2/topics/auth/default/

Bu dosya uygulamanın teknik açıklamasıdır. Üniversite raporlarının yerine geçmez; raporda yapılan işler ve doğrulama sonuçları kendi teslim tarihine göre ayrıca anlatılmalıdır.

## V2 veri ve süreç ekleri

`WorkRequest` üzerinde iş kuralları, varsayımlar, bağımlılıklar ve risk alanları eklenmiştir. Bu alanlar için yazma yetkisi analist/yöneticidedir. İçerik değişikliği bağlı gereksinim sürümlerini artırır ve eski sonuçları güncel olmaktan çıkarır. Yeni sonuçların `snapshot.analysis` alanı test anındaki analiz metinlerini saklar. Eski sonuçlar geriye dönük değiştirilmez.

`RequestComment`, talebe ve yazara `PROTECT` ilişkileriyle bağlıdır. Yorumları yalnızca talebe erişebilen aktif roller ekleyebilir. Formda ve servis katmanında 3000 karakter sınırı denetlenir; boş yorum kabul edilmez. POST ve CSRF kontrolü vardır. Yazar sunucuda oturumdan alınır. Yorum geçmişi uygulamada salt okunurdur. Yeni yorum, gereksinim/senaryo sürümünü değiştirmez.

İzlenebilirlik raporu `traceability_data` ile oluşturulur. Boş gereksinimler dışlanmaz; bir senaryo başına en son çalıştırma kullanılır. Her senaryonun ilişkili tüm hata kayıtları ve varsa kapatan yeniden testi gösterilir. CSV erişimi de aynı talep görünürlük kuralına tabidir. Yüzde yüz senaryo kapsamı başarılı test veya tam sınır durum kapsamı anlamına gelmez.

V2 migration'ı yeni metin alanlarını boş değerlerle ve ayrı yorum tablosunu oluşturarak ekler. V1 tabloları ve geçmiş sonuçlar silinmez. `veri_aktar.py` eski klasörü salt okunur açarak SQLite backup ile yeni klasöre kopyalar. Dolu hedefe yazmayı reddeder. Yardımcı dosyaları da taşıyarak yerel oturum anahtarı ve hesap bilgisini korur.

## Türkçe / İngilizce arayüz

Django LocaleMiddleware oturum middleware'inden sonra çalışır. Dil seçimi CSRF korumalı set_language POST'u ile değiştirilir ve tarayıcı çerezinde hatırlanır. Model/form metinlerinde gettext_lazy, servis/view mesajlarında gettext, şablonlarda translate kullanılır. Makine durum kodları, ilişkiler ve kullanıcı metinleri değiştirilmez. Derlenmiş PO/MO kataloğu pakettedir; Python standart kütüphanesiyle yeniden üretilebilir.
