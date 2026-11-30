# Open Game Jam – Busan Geçidi: Tam Brifing

## 0. Bağlam
- **Ana proje:** Busan. GTA + Solo Leveling tarzı bir MMO. Açık dünya, avcılar, geçitler (gate), zindanlar, seviye ve rütbe sistemi.
- **Yarışma:** Open Game Jam. Teslim **18 Aralık**. Oyun **tarayıcıda** çalışacak. **İlk yükleme ≤ 50 MB.**
- **Amaç:** Busan dünyasındaki bir geçidin/zindanın tarayıcıda oynanan kısa bir versiyonunu yapmak. Hem yarışmaya katılmak hem ana oyunun zindan sistemini test etmek ve tanıtmak.
- **Motor:** Three.js (Vite + JavaScript/TypeScript). UE5 tarayıcıya çıkmadığı için kullanılmıyor.
- **Repo:** `berat466/name`, dal `claude/adoring-newton-iycc2f`.

## 1. Hikâye
1. Bir avcı (oyuncu) bir portaldan geçip geçide/zindana girer.
2. Geçidin içi bir **çöl**. Gize platosu; piramitler gerçek konumlarında.
3. Oyuncu çölde **rastgele bir noktada** doğar.
4. Hedef: boss'un beklediği **Keops piramidi** (en büyüğü).
5. **İskelet askerler** çölün her yerine dağılmış. Piramide yaklaştıkça güçlenirler.
6. Piramidin içinde **boss savaşı: Anubis.**
7. Boss ölür, oyuncu zindandan çıkmaya başlar.
8. **Final sahnesi:** Çıkarken oyuncu arkasına döner. **Gizemli bir figür** boss'un yanına gelir ve onu **diriltir.**
9. **Gizemli figür = ana kötü = oyunun yapımcısının karakteri.** Bütün geçitleri ve zindanları açan, her şeyin arkasındaki kişi. Kimliği açıklanmaz; ana oyun boyunca uzaktan avcıları izleyen bir gizem olarak kalır. Bu sahne onun ilk göründüğü an.

## 2. Oyun tarzı
- **Kamera: FPS (birinci şahıs).** Ekranda oyuncunun kolları, elleri ve kılıcı görünür.
- **Dövüş: VR gibi serbest kılıç + Mordhau benzeri gerçekçilik** (mekaniği ilham, içerik kopya değil).

### Kontroller
| Tuş | İşlev |
|---|---|
| Fare | Kamerayı çevirir (normal) |
| **Sol tık basılı + fare sürükleme** | **Serbest kılıç kontrolü (360°).** Kamera durur, fare kılıçlı eli sürer (IK). Dikey, iki yana yatay, çapraz, her açı. Bırakınca fare yeniden kamerayı çevirir. |
| **Sağ tık** | **Saplama**, kılıcın o an baktığı yöne |
| **Ctrl basılı** | **Blok / parry.** Doğru anda basmak parry, basılı tutmak blok (stamina harcar). |
| W A S D | Hareket |
| Boşluk | Kaçınma |
| Q (öneri) | Kalkan büyüsü |
| E (öneri) | Saldırı büyüsü |

- **Ekranda küre, daire, ok, yön göstergesi YOK.** Kılıç ve kol ne olduğunu kendisi gösterir. En fazla savuruş sırasında hafif bir kesik izi (trail).
- **Hasar savuruş hızından gelir:** yavaş hareket kesmez, hızlı savuruş keser. Hasar kılıcın gerçek izinden (hitbox) hesaplanır; iskelet kılıcın geçtiği çizgiden kesilir/dağılır.
- Parry sonrası riposte; stamina biterse blok kırılır.
- **Ctrl güvenliği:** Ctrl+W/Ctrl+T gibi tarayıcı kısayolları oyun tarafından engellenemez. Oyun açıkken `beforeunload` ile "Siteden ayrılmak istiyor musunuz?" onayı istenir; Chrome tam ekranda Keyboard Lock API ile Ctrl kısayolları yakalanır.

### Yetenekler
1. **Kalkan büyüsü (aktif):** Kısa süreli koruma, gelen hasarı emer. Bekleme süreli.
2. **Saldırı büyüsü (aktif):** Uzaktan hasar. Türü karar verilmedi (kılıçtan fırlayan kesik dalgası / kum patlaması / başka).
3. **Kılıç Ustalığı (pasif):** Kılıç kullandıkça seviye atlar, stat puanıyla değil.
   - Sv.1: Temel.
   - Sv.2: Gereken savuruş hızı eşiği düşer, hasar +%10.
   - Sv.3: Kritik şansı artar, stamina tüketimi azalır.
   - İleri seviyeler: parry penceresi uzar, özel kesişler açılır. Ana oyuna taşınır.
- **Düşman yoğunluğu:** Çölde çok sayıda iskelet (dalga dalga değil, dağınık), piramit içinde tek zor boss. Soulslike ağırlığında dövüş, hack-and-slash kadar kalabalık değil.

## 3. Dünya
- **Arazi:** Gize platosu merkezli **7x7 km**, Copernicus DEM GLO-30 (30 m) verisinden. Üstüne prosedürel kum tepesi/dalgacık detayı.
  - Parçalara bölme (chunk) + LOD; sadece yakındaki parçalar yüklü.
  - Çarpışma doğrudan heightmap'ten.
  - DEM'deki mevcut piramit tepeleri düzleştirilir, modeller onların yerine konur.
  - Doğudaki Kahire/Nil vadisi çöle çevrilir; kenarda fırtına duvarı/kum tepeleri.
- **Piramitler gerçek konum, ölçü ve yönlerinde:** Keops (~230 m taban, ~139 m), Kefren, Mikerinos, kraliçe piramitleri.
- **Doku:** Polyhaven CC0 kum/kaya PBR dokuları; eğim/yüksekliğe göre karışım, tekrar gizleme. KTX2 sıkıştırma.
- **Hava:** **Kum fırtınası.** Hacimli sis, uçan kum parçacıkları, rüzgâr çizgileri. Uzağı gizler (performans).
- **Gökyüzü:** Polyhaven tozlu HDRI.
- **Koordinat kuralı:** 1 birim = 1 m, Y yukarı, (0,0,0) = Keops tabanının merkezi.

## 4. Seviye ve rütbe sistemi
**Rütbe tablosu (1–1000):**

| Rütbe | Seviye |
|---|---|
| E | 1–50 |
| D | 50–120 |
| C | 120–200 |
| B | 200–300 |
| A | 300–400 |
| S | 400–599 |
| SS | 600–749 |
| SSS | 750–899 |
| EX (Mitolojik) | 900–1000 |

**Bu geçitte:**
- **İskeletler: C rütbesi.** Seviye piramide olan mesafeyle kesintisiz artar: kenarda **120**, ortada ~**160**, piramit önünde **200**.
- **Boss Anubis: B rütbesi, 250. seviye.**
- **Oyuncu: C rütbeli avcı.** Başlangıç seviyesi **karar verilmedi: 140 mı 180 mi** (öneri 140).

**Kurallar:**
- Seviye başına **10 stat puanı**. Başlangıç puanları portaldan önce dağıtılır (hazır yapılar: güç / çeviklik / dengeli).
- XP gereksinimi: `seviye² × 10`.
- Statlar: **Güç** (hasar), **Dayanıklılık** (can, stamina), **Çeviklik** (savuruş/kaçınma hızı, fare hız eşiğini düşürür), **Algı** (kritik).
- **İrade** (özel stat): puanla artmaz. Piramide ulaşmak +1, boss'u yenmek +2; her puan tüm statlara +%3.
- Kendinden 50+ seviye yüksek düşmana verilen hasar azalır.
- Rütbe atlama: seviye eşiği **ve** o rütbede bir boss yenmek.
- Unvan: boss'u yenen **"Geçidi Aşan"** unvanını alır (+1 İrade, ana oyuna taşınır).
- Overgeared'den alınan ders: gerçek güç sıçraması seviye puanından değil eşya/unvan/başarıdan gelir (ana oyun için).

## 5. Animasyon
- Hazır animasyon kaynakları başarısız: Tripo karakteri dans ettiriyor, Mixamo istenmiyor, UE5/Paragon içerikleri lisans gereği tarayıcıda kullanılamaz. Başkasının oyunundan (Elden Ring vb.) hareket kopyalamak yok.
- **Karar: animasyonlar kodla üretilecek.**
  - FPS kollar ve kesişler: fare + IK + kodla keyframe (hızlanma eğrileri, duruş anı).
  - **Katmanlı sistem + kemik maskesi:** alt beden bir animasyondan, sağ kol kılıç/IK'dan, sol kol duruma göre (ör. fırtınada eli yüze siper etme). Durum makinesi + tetik bölgeleri.
  - Düşmanlar: yürüme (prosedürel, ayak IK), saldırı, hasar alma kodla; **ölüm = ragdoll/kemiklerin dağılması.**
  - Anubis: ağır, yavaş, abartılı saldırılar; faz geçişi; final sahnesi için diriliş.

## 6. Asset durumu
| Asset | Durum |
|---|---|
| Avcı/oyuncu (asker, Tripo, parmaklı rig) | Hazır. Kılıç sağ ele **milimetrik** oturtuldu (her parmak boğumu 0,06–0,48 mm, içe girme yok), yumruk varsayılan poz. `assets/characters/soldier_sword.glb` |
| Kılıç | Hazır. `assets/weapons/sword.glb` |
| Anubis (boss, aynı rig yapısı) | Hazır, silahı yok |
| İskelet askerler (silahsız, T/A-pose) | Hazır ama repoya henüz yüklenmedi |
| İskelet silahı | Yok (öneri: khopesh veya mızrak) |
| Anubis silahı | Yok (öneri: was-asası veya büyük balta) |
| Gizemli kötü karakter | Yok |
| Portal | Kodla efekt |
| Piramit, çevre objeleri, piramit içi arena | Yapılacak |

- Silah oturtma scriptleri: `tools/blender/grip2.py` (yerleştirme + parmak sarma), `tools/blender/refine.py` (milimetrik ayar), `tools/blender/verify_mm.py` (ölçüm), `tools/blender/bake.py` (tutuşu animasyonlara gömme). Aynı iskelet yapısındaki Anubis ve iskeletlere aynen uygulanabilir.
- Blender 5.2 arayüzsüz (headless) Python ile çalıştırılıyor.

## 7. 50 MB ilk yükleme sınırı
- Mevcut GLB'ler 13–15 MB. **Zorunlu:** Draco/meshopt geometri sıkıştırma, KTX2/WebP dokular, 1K–2K doku boyutu, poligon azaltma (gltf-transform).
- İlk paket: oyuncu + kılıç + yakın arazi parçaları + iskelet. Boss, piramit içi ve uzak parçalar oyun sırasında arka planda yüklenir.
- Heightmap küçük (7x7 km × 30 m ≈ 233×233 nokta), sorun değil.

## 8. Açık sorular
1. Oyuncu başlangıç seviyesi: 140 mı 180 mi?
2. Bir oyun turu kaç dakika sürsün? (henüz karar yok)
3. Open Game Jam'in teması ve yapay zekâ ile üretilmiş asset kuralı (Tripo/Meshy modelleri için kritik).
4. Gizemli kötü karakterin modeli ne zaman/nasıl gelecek?
5. İskelet ve Anubis silahlarının türü.
6. Saldırı büyüsünün türü.
7. Yetenek tuşları Q/E olarak kalsın mı?
