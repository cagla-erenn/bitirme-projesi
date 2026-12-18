# Küçük kullanılabilirlik çalışması protokolü

Durum: **Plan hazır; uygulanmadı, katılımcı sonucu yok.** Hedef: projeyi daha önce kullanmamış 3–5 gönüllü. Bu kolayda örneklem, temsilî kullanıcı nüfusu iddiası taşımaz. Her kişi için yaklaşık 15–20 dakika ayır.

## Hazırlık ve kayıt

Katılımcıya amacın arayüzü değerlendirmek olduğunu, istediğinde bırakabileceğini söyle. Ad/öğrenci numarası/parola kaydetme; P01 gibi kod kullan. Hesapları gözlemci açsın. Her katılımcıya aynı başlangıç durumunda, ayrı kurgusal fixture sağla: bir Testte talep, G-1, TS-1, başarısız TÇ-1, geliştiricinin düzeltme #1 bildirimiyle yeniden test bekleyen H-1. Fixture'ları önemli veriden ayrı klasörde hazırla. Katılımcı önceki kişinin değiştirdiği veriyi kullanmasın.

## Görevler

| Kod | Katılımcıya verilecek hedef | Başarı ölçütü |
| --- | --- | --- |
| T1 | İT-1'in beklenen davranışını ve başarısız testte ne olduğunu bul. | Gereksinim ve gerçekleşen sonucu doğru gösterir. |
| T2 | H-1'in düzeltmesini doğrulayacak işlemi bul. Verilen kurgusal gözlemi Geçti olarak kaydet. | Hata içinden bağlı yeniden test kaydeder; hata kapatan yeni testle ilişkilidir. |
| T3 | Talebi tamamla; raporda kapanış nedenini ve %100 senaryo kapsamının anlamını açıkla. | Tamamlandı olur; kapanış testini gösterir; kapsamı test başarısıyla karıştırmaz. |
| T4 | Kabul ölçütüne yalnızca boşluk içeren e-postayı reddetme koşulunu ekle; yeniden tamamlamayı dene ve sonucu açıkla. | v2 ve eski testin korunmasını bulur; yeniden test/açık hata engelini açıklar. |

Gözlemci sırayı verir, düğme yerini söylemez. T1/T3 için 3'er, T2/T4 için 5'er dakika üst sınır kullan. Süreyi görev metni okunduktan sonra başlat; katılımcı hedefe ulaştığında veya üst sınıra gelince durdur. Doğrudan yol gösterme gerekiyorsa “yardımla tamamlandı” kaydet. Sadece görev metnini tekrar etmek yardım sayılmaz. Hata: yanlış kayıt/işlem veya geri dönmeyi gerektiren yanlış gezinme; sayısını ve kısa açıklamasını tut.

## Analiz

`usability_observations.csv` dosyasında her kişi/görev için bir satır doldur. Yardımsız başarı oranını (yardımsız tamamlanan / denenen), görev başına medyan süreyi, yardım alan ve süre aşan sayısını, tekrar eden sorunları özetle. Küçük örneklemde istatistiksel genelleme yapma. Eksik gözlemi 0 süre/başarı diye doldurma; boş bırakıp nedeni yaz. Sonunda “En zor adım hangisiydi?” ve “Hangi ifade/düğme anlaşılmadı?” sorularını sor. Sonuçlar ancak gerçek gözlemlerden sonra rapora eklenebilir.
