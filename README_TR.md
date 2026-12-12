# FRIDAY Desktop
Bu depo GitHub Actions kullanarak Windows x64 için çift tıklanabilir masaüstü uygulaması üretir.

## EXE'yi indir
1. Depodaki Actions sekmesini aç.
2. Build FRIDAY Windows EXE iş akışının tamamlanmasını bekle.
3. Başarılı run içindeki FRIDAY-Windows-x64 artifact dosyasını indir.
4. ZIP'i çıkar ve FRIDAY klasöründeki FRIDAY.exe dosyasına çift tıkla.

## Groq
EXE'nin yanında oluşturulan .env dosyasını Not Defteri ile aç. GROQ_API_KEY satırına kendi anahtarını yaz. Anahtarı GitHub'a veya başkasına gönderme.
Model GROQ_MODEL ile değiştirilebilir; varsayılan llama-3.3-70b-versatile.

## Güvenlik ve sınırlar
PIN yok. Yerel API yalnızca 127.0.0.1 adresinde dinler; LAN/telefon erişimi kapalıdır.
Desteklenen işlemler: Hesap Makinesi, Not Defteri, ekran kilidi, ayrıca onayla kapatma ve yeniden başlatma.
Telefon araması, PC kapalıyken komut yürütme, Wake-on-LAN kurulumu ve tüm Windows ayarlarını kontrol etme bu prototipte yoktur.
Windows WebView2 Runtime gereklidir.
