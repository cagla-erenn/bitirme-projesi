# İş Talebi ve Test Süreçleri Yönetim Sistemi · V2

İş taleplerini, analiz bilgilerini, gereksinimleri, test senaryolarını, manuel test sonuçlarını ve hata kayıtlarını aynı akışta izleyen Django uygulaması.

Çağla Eren · 210212043 · Bilgisayar Mühendisliği bitirme projesi  
Danışman: Dr. Öğr. Üyesi Emel Koç

## V1 ve V2

V1, talep → gereksinim → senaryo → manuel sonuç → hata → bağlı yeniden test akışını, dört rolü ve sürüme bağlı tamamlama kontrollerini içeren ilk yerel sürümdür. V2 bu çekirdeği koruyarak ayrıntılı analiz alanlarını, ekip yorumlarını, Türkçe/İngilizce arayüzü, izlenebilirlik matrisi/CSV çıktısını ve V1 verilerini ayrı klasöre aktarma aracını ekler. Sürüm numaraları bu projenin geliştirme aşamalarını belirtir.

## V2 ile eklenenler

- **Türkçe / English arayüz:** Üst menüde dil seçilip Uygula ile değiştirilir. Menüler, formlar, durum adları, doğrulama/başarı mesajları ve rapor başlıkları seçilen dilde görünür. Dil tercihi tarayıcı çerezinde hatırlanır. Talep, analiz, yorum ve geçmiş kayıt metinleri otomatik çevrilmez.

- **Ayrıntılı analiz:** İş kuralları, varsayımlar, bağımlılıklar ve risk/önlem alanları.
- **Ekip yorumları:** Talebe erişimi olan dört rol yorum ekleyebilir. Yazar ve zaman saklanır; yorum geçmişi uygulamadan düzenlenmez/silinmez. Yorum, gereksinim değişikliği sayılmaz ve testleri geçersiz kılmaz.
- **İzlenebilirlik raporu:** Gereksinim → senaryo → en son sonuç → bağlı hatalar → kapatan yeniden test bağlantıları tek matriste görünür. Senaryosuz gereksinimler de rapora dahildir. Matris CSV olarak indirilebilir; tarayıcıda Ctrl+P ile PDF alınabilir.
- **Analiz geçmişi:** V2'de kaydedilen yeni testler, test anındaki talep ve analiz içeriğinin kopyasını da saklar. V1 test kayıtları özgün halleriyle korunur; geçmişte saklanmayan analiz bilgisi sonradan üretilmez.
- **Veri aktarımı:** `VERILERI_AKTAR.bat` eski veritabanı ve yerel hesap dosyalarını V2 klasörüne kopyalar. Kaynağı değiştirmez; dolu hedef veritabanının üzerine yazmaz.

Senaryo kapsamı, en az bir senaryosu olan gereksinimlerin oranıdır. Test başarısı veya bütün sınır durumlarının kapsandığı anlamına gelmez. Bu ayrım raporda ayrıca açıklanır.

## Mevcut sürümden V2'ye geçiş

V2 ayrı klasöre kurulmalıdır. **Eski proje klasörünün üzerine ayıklama.** Aktarımı V2'yi ilk kez başlatmadan önce yap:

1. Eski uygulamayı çalıştıran pencerede Ctrl+C ile sunucuyu durdur.
2. ZIP'i yeni bir klasöre ayıkla; içindeki `bitirme_projesi_v2` klasörünü aç.
3. Eski projede BASLAT dosyasının bulunduğu klasörün yolunu Dosya Gezgini adres çubuğundan kopyala.
4. Yeni klasörde `VERILERI_AKTAR.bat` çalıştır; eski klasör yolunu yapıştır ve Enter'a bas.
5. Aktarım başarılıysa yeni klasörde `BASLAT.bat` çalıştır. Yeni migration uygulanır; eski hesapların ve kayıtların korunur.
6. Eski kullanıcı adı/parolanla giriş yap. Yeni analiz alanları eski taleplerde boş başlar; onları analist olarak kendin doldurabilirsin. İçerik değişikliği, eski testlerin yeniden uygulanmasını gerektirir.

Aktarım aracı SQLite backup API'siyle tutarlı kopya oluşturur ve şema/bütünlük kontrolü yapar. Kopyalama, eski projenin yerine geçen bir silme işlemi içermez. V2'yi daha önce başlatıp dolu bir veritabanı oluşturduysan araç üzerine yazmayı reddeder; dosyaları silerek ilerleme, önce mevcut veriyi kontrol et.

Sıfırdan başlamak istiyorsan aktarım adımını atlayıp aşağıdaki kurulumu uygula. Eski klasör ayrı kaldığı için eski kayıtların orada bulunur.

## Windows'ta başlatma

1. ZIP'i **Tümünü ayıkla** ile yeni bir klasöre çıkar. Önceki proje klasörünün üzerine yazma. ZIP içindeki klasör `bitirme_projesi_v2` adındadır.
2. Python 3.13 kurulu olmalı; önceki kurulumundaki 3.13.5 kullanılabilir.
3. `BASLAT.bat` dosyasına çift tıkla. Kurulum paketleri indirilir, yeni SQLite veritabanı ve demo kayıtları oluşturulur.
4. Tarayıcıda **http://127.0.0.1:8000/** adresini aç.
5. `DEMO_HESAPLARI.txt` içindeki kullanıcı adı ve parolalarla giriş yap. Dosya ilk kurulumda bilgisayarında oluşur.

Kurulum sırasında internet gerekir. Sonraki kullanımlarda aynı başlatma dosyası kayıtları ve parolaları korur. Siyah pencere açık kalmalıdır. Sunucuyu durdurmak için `Ctrl+C` kullan.

`BASLAT.bat` proje klasörüne geçer; sanal ortam yoksa oluşturur. Python 3.13 bulunamazsa `py -3` ile bulunan Python'u dener. Destek hedefi Python 3.12–3.13'tür; doğrulanan ortam için `docs/DOGRULAMA.md` dosyasını incele.

### Elle kurulum (Komut İstemi / CMD)

Önce **ZIP'ten çıkan ve manage.py içeren klasörde** Komut İstemi aç:

```bat
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py seed_demo
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Linux/macOS için `python3 -m venv .venv` ve `.venv/bin/python` kullanılır. VS Code'da bu klasörü açıp Python yorumlayıcısı olarak `.venv` içindeki Python'u seçebilirsin. Komutlarda Python yolunun açıkça yazılması, sanal ortamı etkinleştirme gereğini kaldırır.

## Roller

| Rol / Örnek kullanıcı | İzinler |
| --- | --- |
| Talep sahibi / `talep_sahibi` | Talep açar; kendi taleplerini ve bağlı kayıtlarını görür; yalnızca Yeni durumundaki kendi talebini düzenler. |
| Analist / `analist` | Talepleri analiz eder, geliştirici atar, gereksinim/senaryo tanımlar, manuel sonuç ve hata kaydeder, yeniden test eder ve tamamlar. |
| Geliştirici / `gelistirici` | Kendisine talep veya hata atanmış talepleri görür; kendisine atanmış hataya düzeltme bildirir; atanmış talebi Geliştirmede durumundan Testte durumuna geçirir. |
| Yönetici / `yonetici` | Tüm süreç kayıtlarını ve kullanıcıları yönetir; düzeltme bildirimi de yapabilir. |

Parolalar kaynak kodda sabit değildir. Demo komutu her yeni hesap için ayrı rastgele parola üretir. Üst menüdeki **Şifre** bağlantısı kendi parolanı değiştirir. Yönetici diğer hesaplar için yeni parola belirleyebilir. Hesaplar silinmez, pasif yapılır; geçmiş ilişkileri korunur.

Talep/hata ataması geliştiriciye o talebin bağlı kayıtlarını görme yetkisi verir. Uygulama tek ekip içindir; çok şirketli bir sistem değildir.

## Sunumda gösterilecek örnek akış

1. **Analist** ile giriş yap. E-posta zorunluluğu talebinin gereksinimini, senaryosunu, başarısız test sonucunu ve açık hatasını incele.
2. **Geliştirici** ile giriş yap. Hata ayrıntısında **Düzeltme bildir** seç; yapılan düzeltmeyi yaz. Durum **Yeniden test bekliyor** olur.
3. **Analist** ile giriş yap. Aynı hatanın ayrıntısından **Yeniden test et** seç. Gerçekte uyguladığın testin sonucunu kaydet. Örnek akışı göstermek için kurgusal verilerde **Geçti** seçilebilir.
4. Hatanın **Kapalı** olduğunu ve kapatan test sonucuyla bağlantısını göster. Talep ekranında **Tamamlandı** seç.
5. Gereksinimi veya senaryoyu düzenle: geçmiş sonuç değişmez, güncel sonuç **Yeniden test gerekli** olur, tamamlanmış talep **Testte** durumuna döner.
6. Gösterge panelini, talep filtrelerini, CSV indirmeyi ve işlem geçmişini göster.

Demo verilerinin tamamı kurgusaldır. Bu paket e-posta doğrulayan ayrı bir müşteri uygulaması içermez. Sistem test adımlarını otomatik uygulamaz; insanlar hedef uygulamada test yapar ve gözlemlerini buraya kaydeder.

## Süreç kuralları

Normal akış: **Yeni → Analizde → Geliştirmede → Testte → Tamamlandı**.

- Analizden geliştirmeye geçiş için en az bir gereksinim gerekir.
- Testte durumuna geçiş için her gereksinime en az bir senaryo bağlanmalıdır.
- Sonuç yalnızca Testte durumunda kaydedilir. Geçti, Kaldı veya Engellendi seçilir; gerçekleşen sonuç zorunludur.
- Tamamlamak için bütün senaryoların **en son sonuçları güncel gereksinim ve senaryo sürümlerine ait ve Geçti** olmalıdır. Açık veya yeniden test bekleyen hata bulunmamalıdır.
- Testte → Geliştirmede ve Tamamlandı → Testte geçişleri desteklenir. Tamamlanmış talebi yeniden açmak eski sonuçları geçersiz kılar.
- Gereksinim/senaryo içeriği değişirse sürüm artar. Talebin başlık, açıklama, analiz kapsamı, iş kuralları, varsayımları, bağımlılıkları veya riskleri değişirse bağlı gereksinim sürümleri artar. Öncelik veya geliştirici ataması tek başına testleri geçersiz kılmaz.
- İlgili içerik değiştiğinde kapalı/yeniden test bekleyen hatalar yeniden Açık olur. Tamamlanmış talep Testte durumuna döner. Yeni gereksinim veya senaryo eklenmesi de tamamlanmış talebi yeniden açar.
- Hata yalnızca başarısız bir test çalıştırmasından oluşturulur. Düzeltme bildirimi kapatma sağlamaz. Aynı hata için, aynı senaryoda ve güncel düzeltme girişimine bağlı **yeni başarılı yeniden test** gerekir. Kaldı sonucu hatayı açar; Engellendi sonucu yeniden test beklemeye devam eder.
- Senaryoyu normal yoldan tekrar çalıştırmak bağlı hatayı kendiliğinden kapatmaz. Hata ayrıntısındaki **Yeniden test et** bağlantısı kullanılmalıdır.
- Eski açık formların yeni içerik veya yeni düzeltme girişimini yanlışlıkla onaylaması sürüm kontrolleriyle engellenir.

Test sonuçlarında test anının içerik kopyası tutulur. Sonuçlar ve işlem günlükleri uygulamada düzenlenemez/silinemez. Bunlar veritabanı yöneticisine karşı kriptografik olarak değiştirilemez kayıtlar değildir.

## V2 özelliklerini gösterme

1. Talep ayrıntısından **Analiz alanlarını düzenle** ile iş kurallarını, varsayımları, bağımlılıkları ve risk/önlemleri doldur.
2. Aynı talepte **Ekip yorumları** bölümüne bir açıklama yaz; farklı yetkili hesapla girdikten sonra yazarını ve zamanını göster.
3. **İzlenebilirlik raporu** bağlantısını aç. Her gereksinimin senaryosuna, son testine ve hatasına tıkla.
4. Senaryosuz bir gereksinim ekleyerek raporda **Senaryo eksik** uyarısını ve kapsam oranındaki değişimi göster.
5. Raporu CSV indir; tarayıcıda Ctrl+P ile PDF önizlemesini aç.
6. Bir testi kaydettikten sonra analiz alanını değiştir; eski testin analiz kopyasının korunduğunu ve güncel testin yeniden gerekli olduğunu göster.

## Proje dosyaları

| Konum | Amaç |
| --- | --- |
| `config/settings.py` | Dil, saat dilimi, veritabanı, oturum ve uygulama ayarları |
| `workflow/models.py` | Veritabanı tabloları ve ilişkileri |
| `workflow/services.py` | Yetki, durum geçişi, sürüm ve tamamlanma kuralları |
| `workflow/permissions.py` | Roller ve erişilebilir talepler |
| `workflow/forms.py` | Giriş alanları ve doğrulama |
| `workflow/views.py`, `workflow/urls.py` | Sayfa işlemleri ve adresleri |
| `templates/`, `static/style.css` | Türkçe arayüz ve görünüm |
| `workflow/migrations/` | Veritabanı şeması ve başlangıç rolleri |
| `workflow/management/commands/` | Örnek veri ve yedekleme komutları |
| `workflow/tests.py`, `workflow/tests_v2.py`, `workflow/tests_transfer.py` | Süreç, yorum, rapor, HTTP ve veri aktarım testleri |
| `docs/` | Teknik açıklama ve doğrulama notu |

Teknolojiler: Python, Django 5.2.18, SQLite, Django Templates, HTML/CSS. Ayrı Node.js, React veya veritabanı sunucusu gerekmez. Arayüz dış CDN kullanmaz.

## Kontrol ve yedekleme

`KONTROL.bat` sistem kontrolünü, migration tutarlılığını ve testleri çalıştırır. Testler ayrı geçici test veritabanında çalışır; mevcut demo verisini sıfırlamaz.

```bat
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe manage.py test
.venv\Scripts\python.exe manage.py backup_db
```

Yedek `yedekler/` klasörüne tarihli SQLite dosyası olarak yazılır. Geri yüklemek için sunucuyu durdur, mevcut `db.sqlite3` dosyasını ayrı bir konuma taşı, seçtiğin yedeği proje köküne `db.sqlite3` adıyla kopyala ve sunucuyu aç. Yedeği geri yüklemek sonradan girilen verileri geri alır; bu yüzden mevcut dosyayı önce sakla.

`DEMO_HESAPLARI.txt`, `db.sqlite3`, yerel anahtar, sanal ortam ve yedekler kaynak kod ZIP'ine dahil edilmez. Kendi hesabını oluşturmak istersen yönetici ekranını kullan. Demo hesaplarını kullanmak istemezsen `seed_demo` komutunu atlayıp `manage.py createsuperuser` ile ilk hesabı açabilirsin. Bu hesap uygulamada Yönetici rolüne sahip olur. `/admin/` süreç kayıtlarını salt okunur gösterir; iş akışı normal uygulamadan yönetilir.

### Kod kapsamını yeniden ölçme

Kapsam ölçümü geliştirme bağımlılığıdır; normal çalıştırma için gerekmez. Windows'ta:

```bat
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
KAPSAM_KONTROL.bat
```

Linux/macOS'ta aynı sanal ortam Python'u ile:

```sh
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -W error::ResourceWarning -m coverage run manage.py test
.venv/bin/python -m coverage report
.venv/bin/python -m coverage json -o coverage.json
```

`.coveragerc`, workflow/config paketlerini ve veri_aktar.py dosyasını ölçer; test dosyalarını, migration dosyalarını ve boş paket başlangıçlarını dışarıda bırakır. Uygulamadaki “senaryo kapsamı” ile bu kod kapsamı ayrı ölçümlerdir. Tarihli ham sonuçlar `docs/verification/` içinde korunur; yeni ölçüm eski kanıt dosyalarını değiştirmez.

## Sık karşılaşılan durumlar

- **Port kullanımda:** Eski sunucuyu Ctrl+C ile durdur veya `manage.py runserver 127.0.0.1:8001` çalıştır; tarayıcıda 8001'i aç.
- **py bulunamadı:** Python kurulumunda Windows Python Launcher kurulmuş olmalı. VS Code terminalini kurulumdan sonra yeniden aç.
- **pip indirmiyor:** İnternet bağlantısını ve hata mesajını kontrol et. Kurulum penceresi açık kalır; ilk hata satırından sorunun kaynağı anlaşılır.
- **Şablon bulunamadı:** ZIP'in tamamını ayıkla; yalnızca `.py` dosyalarını kopyalama. `templates/workflow/` klasörü `manage.py` ile aynı kökün altında bulunmalıdır.
- **Giriş yapılamıyor:** Parola büyük/küçük harfe duyarlıdır. Yeni paketin kendi `DEMO_HESAPLARI.txt` dosyasını kullan; eski projenin parolası yeni veritabanına aktarılmaz.
- **seed_demo hesap rolü uyarısı:** Mevcut hesabın rolü veya aktifliği değiştirilmiştir. Komut bu hesabı zorla sıfırlamaz; hata mesajını incele. Normal başlatma için `.venv\Scripts\python.exe manage.py runserver` komutunu kullanabilirsin.

## Kapsam ve doğrulama sınırları

Bu sürüm yerel tek ekip bitirme projesi prototipidir. Bilgisayarındaki veriler doğrudan elimizde değildir. Paketteki aktarım aracı, V1 verilerini senin bilgisayarında yeni klasöre kopyalamak için hazırlanmıştır; tarafımızdan kendi bilgisayarında veri aktarımı yapılmış değildir.

Düzeltilmiş **91 test, 12 Aralık 2026'da Windows'ta 14.716 saniyede OK** sonucu verdi; kullanıcının KONTROL ekran görüntüsü bunu doğruluyor. Ekranda Python/Django sürüm numaraları görünmüyor. **13 Aralık 2026'da Linux / Python 3.13.5 / Django 5.2.18 üzerinde aynı 91 test, coverage.py 7.18.0 ile 8.930 saniyede geçti.** Ölçülen kaynaklarda ifade kapsamı **%89,20 (950/1065)**, dal kapsamı **%85,23 (225/264)**; coverage.py'nin birleşik oranı **%88,41** oldu.

13 Aralık'taki gerçek tarayıcı gösteriminde gereksinim v1 → v2 değişince önceki başarılı kayıt korundu, güncel durum yeniden test gerekli oldu, hata yeniden açıldı ve tamamlama reddedildi. Önce/sonra ekranları ve doğrulama ayrıntıları `docs/verification/` içindedir. Bunlar kurgusal demo kayıtları üzerinde uygulamanın iş akışı kanıtıdır.

Gerçek Windows veri aktarımı, katılımcılı kullanılabilirlik çalışması, çok kullanıcılı yük testi ve hedef bilgisayarda geri yükleme deneyi henüz yapılmadı. Ayrıntılı tarih ve kapsam ayrımı `docs/DOGRULAMA.md`, kullanıcı deneyi planı `docs/KULLANILABILIRLIK.md` içindedir.

İnternette kullanım için geliştirme sunucusu yerine uygun sunucu, HTTPS, gizli anahtar ve barındırma ayarları, yedekleme ve yük/güvenlik değerlendirmesi ayrıca yapılmalıdır. Bu pakette internet yayını yapılmaz.

## Dil dosyaları

Django LocaleMiddleware ve gettext kullanılır. `locale/en_messages.json` 359 arayüz metninin Türkçe → İngilizce karşılığını içerir. Hazır `django.mo` pakette bulunduğu için kullanıcının çeviri derlemesi gerekmez. Metinleri düzenlersen:

```bat
.venv\Scripts\python.exe tools\compile_languages.py
```

Komut yalnızca Python standart kütüphanesiyle standart PO/MO dosyaları üretir ve yer tutucuları doğrular. Sonra sunucuyu yeniden başlat. Kullanıcı metinleri ve eski işlem geçmişi girdileri kayıtlı oldukları dilde korunur; yeni otomatik işlem mesajları işlemin yapıldığı arayüz dilinde kaydedilir. Teknik kayıt kodları (İT, G, TS, TÇ, H) ve kullanıcı adları dil değişiminden etkilenmez.
