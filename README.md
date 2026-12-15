# \# Çizgi Kılavuzlu Çatallı AGV ile Dikey Depolama ve Dijital İkiz

#

# Çizgi izleyen, çatallı bir otonom araç (AGV) ile 3 katlı dikey depolama yapan, tüm hareketleri MQTT ile bilgisayara ileten ve canlı bir \*\*dijital ikiz\*\* panelinde gösteren siber-fiziksel sistem prototipi.

#

# > \*\*Durum:\*\* Geliştirme aşamasında. Plan: \*\*14 Aralık 2026 – 14 Ocak 2027\*\*, 5 kişilik ekip.

# > BAP raporu ve TEKNOFEST başvurusu bu aşamada kapsam dışıdır. Hedef, çalışan bir prototip ve demodur.

#

# \---

#

# \## 1. Projenin amacı

#

# Düşük maliyetli bir depoda, paletin kabulünden rafa yerleşimine kadar olan akışı insansız ve izlenebilir yapmak:

#

# \- Palet Mal Kabul (A1) noktasında kabul edilir.

# \- Sorunlu/kayıtsız palet Karantina (A2) alanına ayrılır.

# \- Uygun palet ağırlığına göre 3 katlı rafa yerleştirilir (ağır alta, hafif üste).

# \- Her hareket veritabanına işlenir ve canlı dijital ikiz panelinde izlenir.

#

# \## 2. Sistem mimarisi (3 katman)

#

# | Katman | Görev | Teknoloji |

# | --- | --- | --- |

# | \*\*Saha (Edge)\*\* | Araç, asansör, sensörler | ESP32, C/C++ (Arduino) |

# | \*\*Orkestrasyon\*\* | Karar verme, haberleşme | MQTT broker (Mosquitto), Python WMS |

# | \*\*Veri ve arayüz\*\* | Stok kaydı, canlı izleme | SQL (prototipte SQLite yeterli), web tabanlı dijital ikiz |

#

# Katmanlar arası iletişim MQTT mesajlarıyla yapılır. Araç yalnızca "şu durağa git, şu kata çık" komutunu uygular, kararı WMS verir.

#

# \### MQTT konu başlıkları (taslak)

#

# | Konu | Anlamı |

# | --- | --- |

# | `agv/status` | Araç durumu (bekle, hareket, hata...) |

# | `agv/rfid` | Durak RFID okundu |

# | `agv/fork` | Çatal/asansör durumu |

# | `agv/safety` | Engel, acil durdurma |

# | `wms/mal\_kabul` | Yeni palet geldi (kimlik, ağırlık) |

# | `wms/karar` | WMS kararı (hedef durak ve kat, ya da Karantina) |

# | `db/insert`, `db/delete` | Veritabanı olayları |

#

# \### Veritabanı

#

# \- \*\*Stok:\*\* palet ID, ağırlık (g), giriş zamanı

# \- \*\*Lokasyon:\*\* durak, kat

# \- \*\*Log:\*\* tüm hareketler, Karantina ve engel alarmları

# \- Konum kodu \*\*durak + kat\*\* şeklindedir (örn. `A3-Z2`).

#

# \## 3. Saha düzeni

#

# \- \*\*A1:\*\* Mal Kabul, \*\*A2:\*\* Karantina (üst kısım)

# \- Ana transit (bus) çizgisi + \*\*2 dikey hat\*\*

# \- Her dikey hattın \*\*sonunda 1 raf\*\* (3 kat, Z1–Z3), toplam \*\*6 palet yeri\*\*

# \- Her durak zemine yapıştırılmış bir RFID etiketiyle tanımlanır

# \- Araç her göreve A1'den başlar, A1'e döner

# \- Raf hat sonunda olduğu için araç düz gidip çatalı sokar (raf önünde 90° dönüş yok)

#

#

# \## 4. Palet akışı ve yerleştirme kuralları

#

# 1\. Palet A1'e konur. Prototipte ağırlık panelden elle girilir (tartı opsiyonel).

# 2\. WMS paleti sorgular. Okunamayan/kayıtsız palet \*\*Karantina\*\*'ya gider.

# 3\. Uygunsa raf gözü seçilir:

# &#x20; - \*\*Ağır\*\* palet \*\*Z1\*\*'e (ağırlık merkezi aşağıda kalsın)

# &#x20; - \*\*Orta\*\* palet \*\*Z2\*\*'ye

# &#x20; - \*\*Hafif\*\* palet \*\*Z3\*\*'e

# &#x20; - Başlangıç eşikleri: ağır ≥ 800 g, hafif ≤ 300 g (ölçümle netleşecek)

# &#x20; - Aynı katta birden fazla boş göz varsa A1'e en yakın olan

# &#x20; - Boş göz yoksa palet Karantina'ya gider

# 4\. AGV paleti alır, çizgiyi izler, RFID ile durağı doğrular, çatalı kata kaldırıp rafa bırakır.

# 5\. Veritabanı güncellenir, AGV A1'e döner.

#

# \*\*Güvenlik kuralı:\*\* Çatal Z3'e çıkınca sürüş hızı %50 düşürülür (devrilme riski).

#

# \## 5. Dijital ikiz simülasyonu

#

# Algoritmaları donanımdan önce test etmek ve demo yedeği olarak kullanmak için hazırlandı:

# <https://claude.ai/artifact/9svWgsRRxxCEEsbKFhM1Vu>

#

# \- A1, A2, durak RFID'leri, 3 katlı raflar, araç hareketi, çatal yüksekliği

# \- Palet gönderme (ağırlık, "QR okunur" ve "ağırlık kayıtla uyuşmuyor" seçenekleri)

# \- Engel simülasyonu, Z3'te %50 hız, pil göstergesi

# \- SQL tablosu (durak–kat), log ve MQTT mesaj akışı

# \- Raf yan görünüşü

#

# Gerçek araç hazır olunca simülasyon MQTT verisini okuyacak şekilde bağlanacak. Simülasyon yedek mod olarak kalır.

#

# \## 6. Donanım

#

# \### Kontrol ve sürüş

# \- ESP32 geliştirme kartı (Wi-Fi)

# \- 2 adet 12 V redüktörlü DC motor (150 rpm, 7 kg·cm, 6 mm D mil, L tipi), TB6612FNG sürücü, 2 serbest tekerlek

# \- Çizgi takibi: TCRT5000 5 kanallı sensör

# \- Durak tanıma: RC522 RFID + 13.56 MHz etiketler

#

# \### Asansör ve çatal

# \- NEMA17 step motor (1,7 A, 40 mm) + TMC2208 sürücü

# \- T8 vidalı mil 400 mm + pirinç somun, 5 mm → 8 mm esnek kaplin

# \- 2 adet Ø8 kılavuz mil, 4 adet LM8UU, SK08 mil tutucular, KP08 yatak

# \- 2 limit switch

# \- Çatal sensörleri: VL53L0X (ToF), mikro switch, IR "palet var" sensörü

# \- Çatal, platform, palet, raf: 3D baskı ve/veya MDF/pleksi

#

# \### Güvenlik ve güç

# \- HC-SR04 (Echo çıkışına gerilim bölücü), LED, buzzer

# \- 3S pil + BMS, sigorta (5 A), ana şalter, acil durdurma

# \- LM2596 buck (5 V), motor ve step hattında kondansatörler

#

# \### Opsiyonel

# \- HX711 + yük hücresi (mal kabul tartısı), MPU6050, QR okuyucu

#

# \### Güç mimarisi

#

# ```

# 3S pil (11,1 V, dolu 12,6 V)

# &#x20; └─ ana şalter ─ sigorta (5 A)

# &#x20; ├─ 12 V hat ──► TB6612 (DC motorlar), TMC2208 (NEMA17) \[+ 100 µF]

# &#x20; └─ LM2596 ──► 5 V hat ──► ESP32 (VIN)

# &#x20; └─ 3,3 V: RC522, TCRT5000, VL53L0X, HX711 (ESP32 3V3 pininden)

# ```

#

# \- Tüm GND'ler ortaktır. DC motor uçlarına 0,1 µF seramik kondansatör takın.

# \- 4S (16,8 V) pil kullanmayın, sürücü sınırlarını aşar.

# \- ESP32 pinleri 5 V'a dayanıklı değildir: HC-SR04 Echo'sunu 1 kΩ + 2 kΩ bölücüyle bağlayın.

# \- Seçilen DC motorun \*\*durma akımı\*\* teyit edilmeli (TB6612 kanal başına yaklaşık 1–1,2 A sürekli, 3 A civarı tepe).

#

# \## 7. Açık teknik kararlar

#

# | Konu | Durum |

# | --- | --- |

# | ESP32 pin sayısı | Tüm bağlantılar yaklaşık 35 pin ister, ESP32'de kullanılabilir pin yaklaşık 25. \*\*İkinci ESP32 ya da MCP23017 genişletici\*\* gerekebilir |

# | T8 vida adımı | İlanlarda adım 8 mm (tur başına 8 mm ilerleme) görünüyor, bu tip vida kendini kilitlemeyebilir. Motor akımını bekleme sırasında tutun ya da 2 mm adımlı vida araştırın |

# | Palet kimliği | QR modül mü, RFID kart mı, yoksa kimliksiz (yalnızca ağırlık) mı? Şimdilik panelden elle giriş |

# | NEMA17 eksenel yük | Taşıyıcı + palet 1–1,5 kg'ı geçerse alt yatak ekleyin |

# | Çatal-palet ölçüleri | Palet, çatal, raf ve kat aralığı ölçü dosyasında dondurulacak |

# | 3D baskı | Yazıcı erişimi, tabla ölçüsü ve CAD bilen kişi netleşecek |

#

# \## 8. Ekip ve görev dağılımı

#

# | Kişi | Alan | Ana görevler |

# | --- | --- | --- |

# | \*\*Kişi 1\*\* | Koordinasyon, test, yardımcı üretim | Test kayıt tablosu, günlük toplantı, palet ve raf üretimi, asansör montajına yardım, asansör testleri, demo videosu |

# | \*\*Kişi 2\*\* | Yazılım: sunucu ve dijital ikiz | GitHub, MQTT, SQL, WMS, panel, uçtan uca senaryo |

# | \*\*Kişi 3\*\* | Yazılım: araç firmware | Motor sürme, çizgi izleme (PID), RFID durak, asansör firmware, çatal durum makinesi |

# | \*\*Kişi 4\*\* | Mekanik ve 3D tasarım | Ölçü dosyası, şasi, pist, asansör direği, çatal, 3D baskı |

# | \*\*Kişi 5\*\* | Elektronik ve güç | Parça testi, güç hattı, devre şeması ve pin tablosu, sensörler, güvenlik ve dayanıklılık testleri |

#

# Her işin bir \*\*yedeği\*\* vardır, bilgi tek kişide kalmaz.

#

# \## 9. Çalışma alanları (ana başlıklar)

#

# 1\. Saha ve çalışma alanı (pist, zemin, durak etiketleri, şarj köşesi)

# 2\. Mekanik (şasi, asansör, çatal, palet, raf)

# 3\. 3D tasarım ve baskı (CAD, test baskısı, baskı sırası)

# 4\. Elektronik ve güç

# 5\. Araç yazılımı (firmware)

# 6\. Sunucu yazılımı (MQTT, WMS, SQL)

# 7\. Dijital ikiz paneli

# 8\. Test ve doğrulama

# 9\. Güvenlik

# 10\. Proje yönetimi, dokümantasyon ve demo

#

# \## 10. Takvim ve kapılar

#

# | Tarih | Hedef |

# | --- | --- |

# | 14 Aralık | Başlangıç: ölçü dosyası, parça ölçümleri, elektronik tezgâh testi, MQTT ve GitHub |

# | 14–20 Aralık | Geçici şasi, güç hattı, pist, SQL/WMS iskeleti, palet ve raf üretimi |

# | 25 Aralık | \*\*Kapı 1:\*\* araç hat izliyor, durağı RFID ile tanıyıp duruyor, panelde canlı |

# | 1 Ocak | \*\*Kapı 2:\*\* asansör üç kata tekrarlı çıkıyor, WMS kat seçiyor |

# | 6 Ocak | Yeni özellik eklemeyi bırak (kapsam dondurma), sadece sağlamlaştırma |

# | 10 Ocak | \*\*Kapı 3:\*\* çatal paleti alıp bırakıyor mu? |

# | 11–14 Ocak | Demo videosu, prova, gecikme tamponu |

# | \*\*14 Ocak\*\* | \*\*Demo / teslim\*\* |

#

# \*\*Kapı kuralı:\*\* Bir kapıdaki hedef tutmuyorsa bir sonraki işe geçilmez, herkes o işe yardım eder.

#

# \*\*B planı (Kapı 3 geçilmezse):\*\* Palet çatalda hazır taşınır, asansör katlara çıkar ve dijital ikiz canlı gösterilir.

#

# \*\*Kapsamdan çıkarılanlar:\*\* BAP raporu, TEKNOFEST, QR okuyucu, 8 durak, raf önünde 90° dönüş, enerji optimizasyonu, otomatik şarj. Tartı yalnızca Kapı 2 geçilirse eklenir.

#

# \## 11. Kabul ölçütleri (örnekler)

#

# \- Araç 2 m düz gidiyor, yön kaymıyor, sürücü ısınmıyor.

# \- Çizgi izleme: pistte 10 turun en az 8'inde çizgiden çıkmıyor.

# \- RFID: 20 denemenin en az 18'inde doğru durak, tanımlı bölgede duruyor.

# \- Engel: 10 denemenin 10'unda duruyor, kalkınca devam ediyor.

# \- Asansör: Z1–Z3'e 20 tekrarda aynı konuma ulaşıyor.

# \- Çatal: 20 denemede takılmadan giriyor, hata durumunda güvenle geri çıkıyor.

# \- Uçtan uca: üç farklı ağırlıkta palet doğru kata gidiyor, kayıtsız palet Karantina'ya ayrılıyor.

# \- Dayanıklılık: 1 saat sürekli çalışma, pil ısısı normal, acil durdurma ve Wi-Fi kopması testleri geçiyor.

#

# \## 12. Güvenlik kuralları

#

# \- Pil gözetimli şarj edilir, yanmaz yüzeyde. Şişen ya da ısınan pil kullanılmaz.

# \- Her bağlantıdan önce şalter kapalıdır, sigorta takılıdır.

# \- İlk motor testlerinde araç havada (tekerlekler boşta) tutulur.

# \- Asansörde limit switch ve zaman aşımı, araçta engel sensörü ve acil durdurma bulunur.

# \- Wi-Fi koparsa araç güvenle durur.

#

# \## 13. Çalışma düzeni

#

# \- Her gün 10 dakika toplantı: dün ne bitti, bugün ne yapılacak, kim takıldı.

# \- Her gün çalışan şeyin kısa videosu ortak klasöre atılır, demo videosu bunlardan çıkar.

# \- \*\*"Bitti" tanımı:\*\* kabul ölçütü sağlandı, test kaydına yazıldı, kod/çizim ortak depoda.

# \- Ölçüler ve pin tablosu tek dosyada tutulur, değişen biri günceller ve gruba bildirir.

# \- Kritik sürücülerden (TB6612, TMC2208) yedek tutmaya çalışın.

#

# \## 14. Önerilen depo yapısı

#

# ```

# /firmware ESP32 kodu (araç, asansör, çatal)

# /server Python WMS, MQTT, SQL

# /dashboard Dijital ikiz paneli

# /cad 3D tasarım dosyaları (STEP/STL)

# /docs Ölçü dosyası, pin tablosu, devre şeması, test kayıtları

# /media Foto ve videolar

# ```

#

# \## 15. İlgili dosyalar

#

# \- `malzeme\_listesi.xlsx`: malzemeler, teknik seçim değerleri, güç bütçesi

# \- `proje\_takvimi\_14ocak.xlsx`: 14 Aralık – 14 Ocak günlük takvim ve roller

# \- Sunum (`.pptx`): proje anlatımı (24 slayt)

# \- Dijital ikiz simülasyonu: yukarıdaki bağlantı

#

# \## 16. Durum listesi

#

# \- \[x] Proje fikri ve mimari

# \- \[x] Sunum

# \- \[x] Dijital ikiz simülasyonu

# \- \[x] Malzemelerin alınması

# \- \[x] Takvim ve görev dağılımı

# \- \[ ] Parça ölçülerinin alınması ve ölçü dosyası

# \- \[ ] Elektronik parça testleri

# \- \[ ] 3D tasarım ve baskı

# \- \[ ] Güç hattı, devre şeması, pin tablosu

# \- \[ ] Firmware (sürüş, çizgi, RFID)

# \- \[ ] MQTT, WMS, SQL

# \- \[ ] Panelin gerçek veriye bağlanması

# \- \[ ] Asansör ve çatal

# \- \[ ] Uçtan uca test, demo videosu
