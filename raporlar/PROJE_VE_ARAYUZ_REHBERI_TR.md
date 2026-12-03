# Tek Hücre RNA Temsil Karşılaştırma Projesi ve Web Arayüzü — Kapsamlı Çalışma Rehberi

Bu rehber, projeyi baştan sona kendi cümlelerinle anlatabilmen, modellerin ve sınıflandırıcıların çalışma mantığını kavrayabilmen, elde edilen sayısal çıktıları doğru yorumlayabilmen ve [`webapp/`](../webapp/README.md) web arayüzündeki 10 sekmeyi sunum/savunma sırasında rahatça açıklayabilmen için hazırlanmıştır.

---

## 1. Büyük Resim: Bu Proje Ne Yapıyor?

### 1.1 Tek Hücre RNA Dizileme (scRNA-seq) Nedir?
Bir doku örneğinde (örneğin kan, pankreas veya akciğer) binlerce farklı hücre bir arada bulunur. Klasik (bulk) RNA dizileme tüm dokunun ortalamasını verirken, **tek hücre RNA dizileme (scRNA-seq)** her bir hücreyi tek tek barkodlayarak o hücrede hangi genden kaç adet RNA kopyası (sayım / UMI) okunduğunu ölçer.

Ortaya büyük bir **Hücre × Gen** matrisi çıkar:
- Satırlar: Hücreler (örneğin 2.000 hücre)
- Sütunlar: Genler (örneğin 15.000 – 30.000 gen)
- Hücre değerleri: O hücrede o gene ait tespit edilen RNA sayımı (`0, 1, 12, ...`).

**Bu verinin 3 temel zorluğu vardır:**
1. **Çok yüksek boyut:** Her hücre 20.000 civarında genle tanımlanır; doğrudan mesafe ölçmek veya klasik model eğitmek gürültüye açık hale gelir.
2. **Aşırı seyreklik (sparsity):** Matrisin yaklaşık %85–%95'i `0`'dır. Sıfır değeri her zaman o genin yokluğunu değil, düşük ifade veya yakalama sınırını da gösterebilir.
3. **Teknik farklar (batch / donör etkisi):** Farklı hastalardan (donörlerden) veya farklı laboratuvar/dizileme cihazlarından (`inDrop`, `Smart-Seq2`, `CEL-Seq2` vb.) gelen aynı tip hücreler bile teknik nedenlerle birbirinden farklı görünebilir.

### 1.2 Hücre Temsili (Embedding) Nedir?
Binlerce ham gen sayımını doğrudan kullanmak yerine, bir model bu sayımları işleyip her hücreyi örneğin **50, 64, 512, 768 veya 3.072 sayıdan oluşan yoğun bir vektöre** dönüştürür. Bu vektöre **hücre temsili (embedding)** denir.

> **Kritik nokta:** 512 boyutlu bir vektör "512 gen" demek değildir. Bu sayılar, binlerce genin birlikte oluşturduğu biyolojik örüntüleri sıkıştıran soyut özelliklerdir. İyi bir temsilde:
> - **Aynı hücre tipindeki** hücreler birbirine yakın durur,
> - **Farklı donör/cihazlardan** gelen aynı hücre tipleri birbirinden kopmaz (batch etkisi azdır),
> - Biyolojik durum farkları (ör. ilaca yanıt) tamamen silinmez.

### 1.3 Projenin Temel Sorusu
> Ön eğitimli dev tek hücre **foundation modelleri** (`scGPT`, `Geneformer`, `scFoundation`, `scBERT`), hiç yeniden eğitilmeden (zero-shot özellik çıkarıcı olarak) kullanıldığında; `SVD`, `PCA`, `Autoencoder` ve `Harmony` gibi klasik/sinirsel yöntemlerden **gerçekten daha iyi mi?** Farklı doku, farklı sınıflandırıcı, etiketsiz kümeleme/entegrasyon, az veri ve koşul değişimi altında sıralama nasıl değişiyor?

---

## 2. Veri Hangi Adımlardan Geçiyor ve Neden Yapılıyor?

Hem projedeki betiklerde (`make_kang_benchmark_2000.py`, `prepare_tissue_benchmarks.py`, `evaluate_benchmark.py`) hem de web arayüzündeki **2. Ön Hazırlık** sekmesinde veri sırayla şu **7 adımdan** geçer:

| Adım | Ne Yapılır? | Neden Yapılır? |
|---|---|---|
| **1. Ham sayım tespiti** | `.h5ad` dosyasında `X`, `layers['counts']` veya `raw.X` içindeki negatif olmayan ham sayım matrisi bulunur. | Bazı hazır dosyalarda `X` log-normalize edilmiş olabilir (ör. Pankreas setinde ham sayım `layers['counts']` içindedir). Foundation modeller kendi eğitim formatlarına uygun ön işleme yapmak için **ham sayım** ister. |
| **2. Gen kimliği çözümü** | Genlerin HGNC sembolü (`TP53`, `CD3D`) ve Ensembl kimliği (`ENSG00000...`) eşlenir. Yinelenen sembollerde en yüksek toplam sayımlı kopya korunur. | `scGPT`, `scFoundation` ve `scBERT` gen sembolleriyle; `Geneformer` ise `ENSG...` Ensembl kimlikleriyle çalışır. Sembol eşanlamlılarını çözmek için `data/hgnc_complete_set.txt` kullanılır. |
| **3. Meta veri & nadir sınıf temizliği** | Hücre tipi (`cell_type`), donör/batch (`batch`) ve varsa koşul (`condition`) sütunları standartlaştırılır; çok az hücreli sınıflar (ör. <10 veya <50 hücre) çıkarılır. | Bir sınıf yalnızca tek donörde yoğunlaşıyorsa (ör. Kang'daki Megakaryositlerin 111/132'sinin tek donörden gelmesi), o donörü test için ayırdığınızda eğitimde hiç örnek kalmaz veya değerlendirme güvenilmez olur. |
| **4. Tabakalı alt örnekleme** | `batch × cell_type` oranları korunarak (largest-remainder yöntemiyle) varsayılan **2.000 hücre** seçilir. | `scBERT` gibi modeller 16.906 tokenlık tam dizi işler. RTX 3050 Ti (4 GB VRAM) donanımında tüm modellerin makul sürede ve adil şekilde aynı hücrelerde karşılaştırılabilmesi için sabit ve temsili bir örneklem gerekir. |
| **5. `log1p(CP10K)` ve HVG seçimi** | Her hücre toplamı 10.000'e ölçeklenip `log(1+x)` uygulanır; en değişken 2.000 gen (**HVG**) seçilir. | Derin dizilenen bir hücreyi biyolojik olarak daha aktif sanmamak için toplam sayıma bölünür (`CP10K`); aşırı büyük sayıları dengelemek için `log1p` alınır; gürültülü sabit genleri elemek için en yüksek varyanslı 2.000 gen seçilir. |
| **6. Taban temsiller** | `Log1p + SVD (50D)`, `HVG + PCA (50D)`, `Autoencoder (64D)` ve `Harmony` hesaplanır. | Büyük modellerin "gerçekten ek değer katıp katmadığını" ölçebilmek için güçlü ve hızlı referans noktaları oluşturulur. |
| **7. Foundation modeller** | Her model kendi resmi ön işleme hattıyla aynı 2.000 hücreden embedding çıkarır. | Modeller farklı tokenizasyon ve gen sözlükleriyle eğitildiği için hepsine aynı normalize matrisi vermek adil olmaz; her biri kendi resmi protokolüyle beslenir. |

### Veri Sızıntısı (Data Leakage) Nasıl Önleniyor?
- **Leave-One-Group-Out (LOGO) Çapraz Doğrulama:** Rastgele hücre bölmesi yapılsaydı aynı hastanın (donörün) hücreleri hem eğitimde hem testte olurdu; model hücre tipini değil hastanın ölçüm imzasını ezberleyip yapay olarak yüksek puan alırdı. Bu yüzden her turda **bir donörün/batch'in tüm hücreleri testte bırakılır**, kalan tüm donörler eğitimde kullanılır.
- **Kat içi taban uydurma:** Denetimli sınıflandırmada `SVD`, `PCA` ve `Autoencoder` her turda **yalnızca eğitim donörleri** üzerinde eğitilir, sonra test donörü dönüştürülür.
- **Harmony istisnası:** `Harmony` tüm hücrelerin `batch` etiketini kullanarak uzayı düzeltir (transdüktif). Bu nedenle test aşamasında veri sızıntısı olmaması için denetimli sınıflandırmada kullanılmaz, yalnızca **etiketsiz kümeleme ve entegrasyon** analizinde yarışır.

---

## 3. Karşılaştırılan Temsil Yöntemleri Nasıl Çalışır?

### 3.1 Taban Yöntemler (Baselines)

| Yöntem | Nasıl Çalışır? | Güçlü Yönü / Rolü |
|---|---|---|
| **`Log1p + SVD (50D)`** | `log1p(CP10K)` uygulanmış tüm gen matrisini doğrusal tekil değer ayrıştırması (TruncatedSVD) ile 50 boyuta indirir. HVG filtresi koymaz. | Tüm genlerdeki küresel doğrusal varyansı koruduğu için özellikle temiz sinyalli PBMC ve Pankreas sınıflandırmasında çok güçlü bir klasik rakiptir. |
| **`HVG + PCA (50D)`** | Önce en değişken 2.000 geni seçer, standartlaştırır (ortalama 0, std 1) ve 50 ana bileşene (PCA) indirir. | Tek hücre biyoinformatiğinin en standart başlangıç hattıdır. |
| **`Autoencoder (64D)`** | PyTorch ile kurulan simetrik yapay sinir ağı: `2000 (HVG) → 512 → 128 → 64 (darboğaz) → 128 → 512 → 2000`. `LayerNorm`, `GELU` ve `Dropout(0.1)` içerir; girdiyi en az hatayla (MSE) yeniden üretmeyi öğrenerek 64 boyutlu doğrusal olmayan özeti çıkarır. | Hocanın özellikle eklememizi istediği **doğrusal olmayan sinirsel taban**. Sınıflandırmada `SVD`'den biraz daha düşük kalsa da, **donör/batch karıştırmada** (`ASW_batch`) PBMC ve Akciğer'de birinci/ikinci sıraya çıkmış, Pankreas'ta füzyona (+0,68 puan) ek katkı sağlamıştır. |
| **`Harmony (HVG+PCA)`** | `HVG + PCA` uzayında hücreleri yumuşak k-means ile kümeler, sonra aynı kümedeki farklı batch merkezlerini birbirine doğru iteratif olarak çeker. | Yalnızca **etiketsiz kümeleme ve batch entegrasyonu** referansıdır. Pankreas ve Akciğer'de `Overall scIB` birincisidir. |

### 3.2 Dört Hazır Foundation Model

| Model | Ön Eğitim & Ölçek | Veriyi Nasıl İşler (Tokenizasyon)? | Hücre Vektörü Nasıl Alınır? |
|---|---|---|---|
| **`scGPT`** | 33M+ insan hücresi üzerinde maskeli/üretken Transformer ön eğitimi | Sözlüğündeki sıfır olmayan genleri alır (en fazla 1.200 gen); ifade değerlerini her hücre içinde ~50 nicelik dilimine (**binning**) ayırır. | Dizi başındaki `<cls>` belirtecinin son katman vektörü: **512 boyut**. |
| **`Geneformer V2 104M`** | 104M insan hücresi üzerinde maskeli dil modeli | **Ensembl ID** kullanır. Gen ifadelerini ön eğitim medyanlarına bölüp **büyükten küçüğe sıralar** (max 4.096 gen). Yani sayısal değerleri değil, genlerin **göreli sıralamasını** kodlar. | `<cls>` belirtecinin son gizli durum vektörü: **768 boyut**. |
| **`scFoundation`** | 50M+ insan hücresi üzerinde asimetrik Transformer (`MAE`) | Sabit **19.264 gen** listesine hizalar; `log1p(CP10K)` uygular, sürekli değerleri öğrenilmiş *auto-discretization* katmanından geçirir; `t4` çözünürlük ve `log₁₀(toplam sayım)` tokenı ekler. | İki özel özet tokenı + gen çıktılarının `max` ve `mean` özetlerinin birleşimi: **3.072 boyut**. *(Uzun hücrelerde VRAM taşmaması için FP16 autocast ile ≤0,66 GB VRAM'de çalışır.)* |
| **`scBERT`** | PanglaoDB verisinde Performer (lineer dikkat) ön eğitimi | Sabit **16.906 gen** sırası ve `gene2vec` konum gömüleri kullanır; `log2(1+CP10K)` değerini 5'te kesip tam sayı düzeylerine çevirir. | Resmî akışta sınıflandırıcı başlığıyla ince ayar yapılır. Ortak sıfır-atış testte gen vektörlerinden `mean all`, `mean detected` ve `max` havuzlamalarıyla **200 boyut** alındı. |

> **Önemli Not (`Geneformer` neden koşul geçişinde çok güçlü çıktı?):** `Geneformer` genlerin ham sayısal büyüklüğünü değil **sırasını (rank)** kullandığı için, bir hücre uyarıldığında (`ctrl → stim`) toplam ifade ölçeği değişse bile baskın kimlik genlerinin sırası büyük ölçüde korunur. Bu sayede `ctrl ↔ stim` geçişinde `0,91+` F1 ile en dayanıklı modellerden biri oldu.

> **Önemli Not (`scBERT` neden düşük görünüyor?):** `scBERT`, makalesinde doğrudan kendi sınıflandırıcı başlığıyla hedef veride *fine-tune* edilmek üzere tasarlanmıştır; `<cls>` özet tokenı yoktur. Tüm genlerin ortalamasını aldığımızda seyrek sıfırlar sinyali bastırdığı için sıfır-atış puanları düşük kaldı (`mean detected` ve `max` ile `LogReg` kullanıldığında puanı 0,46–0,66 bandına yükselmektedir).

---

## 4. Sınıflandırma Modelleri ve Değerlendirme Ölçütleri

### 4.1 Neden 4 Farklı Sınıflandırıcı Kullanıyoruz?
İlk pilot deneyde yalnızca `5-NN` kullanılmıştı; ancak tek sınıflandırıcı modellerin gerçek ayrım gücünü gizleyebiliyor. Bu nedenle aynı temsillerin üzerine **4 farklı matematiksel aileden** sınıflandırıcı kurulur:

1. **`kNN-5` (Kosinüs mesafeli 5 En Yakın Komşu):** Eğitim yapmaz; test hücresinin en yakın 5 komşusuna bakarak mesafe ağırlıklı oy verir. *Ne ölçer?* Temsil uzayının ham yerel komşuluk geometrisi ne kadar temiz? *Zayıf yönü:* Boyut arttıkça veya birkaç gürültülü eksen mesafeyi bozdukça (ör. `Geneformer` Pankreas'ta `0,7180`) performansı düşebilir.
2. **`LogReg` (L2 Düzenlileştirilmiş Lojistik Regresyon — Linear Probe):** Önce her özelliği `StandardScaler` ile ölçekler, sonra sınıfları ayırmak için en uygun doğrusal hiperdüzlemleri öğrenir. *Ne ölçer?* Hücre tipleri temsil uzayında **doğrusal olarak ayrılabilir** mi? `Geneformer` (`0,718 → 0,868`) ve `scFoundation` (`0,851 → 0,920`) bu sayede gerçek potansiyelini göstermiştir.
3. **`SVM-RBF` (Radyal Tabanlı Çekirdekli Destek Vektör Makinesi):** Veriyi örtük olarak yüksek boyutlu bir uzaya taşıyıp doğrusal olmayan, pürüzsüz karar sınırları çizer. Özellikle PBMC'de en yüksek skorları (`Geneformer: 0,9418`, `scFoundation: 0,9408`, `SVD: 0,9404`) vermiştir.
4. **`MLP` (256 → 128 Çok Katmanlı Algılayıcı):** İki gizli katmanlı sinir ağıdır; birden çok özelliğin karmaşık doğrusal olmayan kombinasyonlarını öğrenebilir. Pankreas'ta `SVD` (`0,9527`) ve Akciğer'de `Geneformer` (`0,8477`) ile zirveye çıkmıştır.

### 4.2 Başarı Ölçütleri Ne Anlama Geliyor?

#### A) Denetimli Sınıflandırma Ölçütleri
- **Doğruluk (Accuracy):** Tüm hücrelerin yüzde kaçı doğru tahmin edildi? *Dikkat:* CD4 T hücresi çok fazla, Dendritik hücre çok azsa model azınlık sınıfını tamamen kaçırsa bile doğruluk yüksek görünebilir.
- **Makro F1 (Ana ölçüt):** Her hücre tipi için ayrı F1 (`2 × Kesinlik × Duyarlılık / (Kesinlik + Duyarlılık)`) hesaplanır ve sınıf büyüklüğüne bakılmadan **eşit ağırlıklı ortalaması** alınır. Az bulunan sınıflardaki başarısızlığı hemen yakalar.
- **Dengeli Doğruluk (Balanced Accuracy):** Her sınıfın duyarlılığının (recall) eşit ağırlıklı ortalamasıdır.
- **Nadir Sınıf F1:** Veri setindeki en az hücreye sahip 2 sınıfın F1 ortalamasıdır (ör. Akciğer'de lenfatik endotelyal hücre [15 hücre] ve T hücresi [49 hücre]).

#### B) Etiketsiz Kümeleme ve Entegrasyon (`scIB`) Ölçütleri
Model hiç hücre tipi etiketi görmeden embedding'ler incelenir:
- **Biyolojik Koruma (`AvgBIO`):**
  - `ARI` (Adjusted Rand Index) & `NMI`: K-means kümelerinin gerçek hücre tipleriyle örtüşmesi (`1` = mükemmel).
  - `ASW hücre`: Aynı tipteki hücrelerin küme içi sıkılığı ve diğer tiplerden uzaklığı (`[0, 1]` ölçeğine çekilmiş siluet skoru).
  - `AvgBIO = (ARI + NMI + ASW_hücre) / 3`
- **Batch / Donör Entegrasyonu (`AvgBatch`):**
  - `ASW batch`: Her hücre tipinin *kendi içinde* farklı donör/batch'lerin ne kadar karıştığı (`1` = donör farkı silinmiş, ideal karışım).
  - `Graf Bağlantılılığı (Graph Connectivity)`: 15-NN grafında aynı tipteki hücreler tek bir bağlı bileşen oluşturabiliyor mu? (Kopuk adacıklar varsa skor düşer.)
  - `iLISI (normalize)`: Her hücrenin en yakın 30 komşusunda kaç farklı donörün dengeli biçimde bulunduğu (`0` = komşular hep aynı donörden; `1` = tüm donörler eşit karışmış).
  - `AvgBatch = (ASW_batch + Graf + iLISI) / 3`
- **Genel scIB Skoru:** `0,6 × AvgBIO + 0,4 × AvgBatch` (literatür standardı: biyoloji korumaya %60, batch temizlemeye %40 ağırlık).

#### C) Biyolojik Anlamlılık Ölçütleri
- **kNN Saflığı (15):** Bir hücrenin en yakın 15 komşusunun yüzde kaçı aynı hücre tipindedir?
- **Batch-arası Saflık:** Yalnızca *farklı donör/batch'ten gelen* komşulara bakıldığında aynı hücre tipinde olma oranı nedir? (Donör etkisinden bağımsız saf biyolojik sinyali ölçer.)
- **Koşul ASW:** Aynı hücre tipi içinde `ctrl` ile `stim` (veya `smoking`) biyolojik durumlarının ayrışma derecesi.

---

## 5. Çıktılar Bize Ne Gösterdi? (3 Doku + Özgün Analizlerin Yorumu)

### 5.1 Üç Doku Neden Seçildi ve Nasıl Farklılaşıyor?
1. **PBMC — Kang 2018 (2.000 hücre, 8 donör, 7 sınıf):** İyi ayrışan bağışıklık hücreleri + `ctrl`/`stim` interferon uyarımı. Tabanlar zaten güçlü (`SVD: 0,9404`), `Geneformer` (`0,9418`) ve `scFoundation` (`0,9408`) çok yakın.
2. **Pankreas — scIB (2.000 hücre, 9 teknoloji, 10 sınıf):** `inDrop1-4`, `celseq`, `celseq2`, `smartseq2`, `smarter`, `fluidigmc1` gibi çok farklı cihazlar içerdiği için **sert teknik batch etkisi** taşır. `Log1p+SVD` (`0,9527` MLP) ve `scFoundation` (`0,9198` LogReg) öne çıkarken, etiket kullanmadan batch karıştırmada `Harmony` (`0,6081`) ve `Autoencoder` (`0,5392`) tüm sıfır-atış foundation modellerini geçmiştir.
3. **Akciğer — CELLxGENE (2.000 hücre, 12 donör, 9 sınıf):** Klasik tabanların en çok zorlandığı dokudur (`Autoencoder: 0,7213`, `PCA: 0,7408`, `SVD: 0,7716`). Buna karşılık foundation modeller **`scGPT` (`0,8511`)**, **`Geneformer` (`0,8477`)** ve **`scFoundation` (`0,8306`)** **+8 ila +13 puan** öne geçmiştir. Sebebi nadir sınıflarda (`Nadir Sınıf F1`: `PCA 0,1666`, `Autoencoder 0,2269` iken `Geneformer 0,7148`, `scGPT 0,7117`) ön eğitimli bilginin devreye girmesidir.

### 5.2 Dört Özgün Analizden Çıkan Ana Dersler
1. **Temsil Füzyonu (Birleştirme):** Farklı mimarilerin (`scGPT` binning + `Geneformer` rank + `scFoundation` sürekli/panel) öğrendiği temsilleri **öğrenilebilir softmax ağırlıklarıyla** ortak 128 boyutta birleştirdiğimizde:
   - Akciğer'de `0,9011` Makro F1'e ulaşılarak en iyi tekil model (`0,8511`) **+5,00 puan** geçildi.
   - Pankreas'ta `Autoencoder + 3 FM` füzyonu `0,9401` ile yalnızca 3 FM füzyonunu (`0,9333`) da geçti — yani Autoencoder ile foundation modeller birbirini tamamlıyor.
2. **Az Veri Stres Testi (`%10 – %100` eğitim hücresi):** Akciğer'de yalnızca **%10** eğitim verisiyle `scFoundation` (`0,7489`) ve `scGPT` (`0,7269`), **%100** veriyle eğitilen `Autoencoder` (`0,7135`) skorunu geçti. Bu, etiketli verinin kıt olduğu dokularda foundation modellerin pratik değerini gösterir.
3. **Biyolojik Koşul Geçişi (`ctrl ↔ stim`):** Kang'da sadece uyarılmamış (`ctrl`) hücrelerle eğitilip interferon-uyarılmış (`stim`) hücrelere genellendiğinde (ve tersinde), `Geneformer` (`0,9177` / `0,9103`) ve `scFoundation` (`0,9170` / `0,9150`), `Autoencoder`'ı (`0,7394` / `0,6360`) **+18 ila +27 puan** geride bıraktı.
4. **Biyolojik Hata & Marker Gen Gradyanı:** Hatalar rastgele gürültü değildir. Örneğin Kang'da `scFoundation`'ın `NK` diye tahmin ettiği 14 `CD8 T` hücresinde T-hücre marker'ları (`CD3D`, `CD2`) düşerken sitotoksik NK marker'ları (`TYROBP`, `GNLY`) yükselmiştir; yani bu hücreler biyolojik olarak iki tipin geçiş sınırındadır.

> **Özetle savunma cümlesi:** *"Hiçbir yöntem her dokuda ve her görevde tek başına en iyisi değildir. Etiketsiz kümeleme/batch entegrasyonunda `Harmony` ve `Autoencoder` gibi hafif yöntemler son derece rekabetçidir (Kedzierska et al., 2025); ancak zor dokularda nadir hücre tiplerinin tanınmasında, çok az etiketli veride, biyolojik koşul kaymalarında ve çoklu temsil füzyonunda foundation modeller belirgin üstünlük sağlar (Liu et al., 2026)."*

---

## 6. Web Arayüzü (`webapp/`) Rehberi — Sekme Sekme Kullanım

Arayüzü başlatmak için:
```powershell
$env:PYTHONPATH = "c:\BitProRap\work\eval_deps;c:\BitProRap\work\gpu_deps;c:\BitProRap\work\pilot_deps;c:\BitProRap\webapp"
C:\Python313\python.exe c:\BitProRap\webapp\run.py
```
Tarayıcıda `http://127.0.0.1:8000` açılır. Üst çubukta **Aktif veri seti seçici**, **arka plan iş durumu**, **GPU/CPU rozeti** ve **Tema (açık/koyu)** düğmesi; sol alt köşede ise kaç foundation modelin çalıştırılabilir olduğu ve `Harmony` durumu görünür.

### Sekme 1 — Veri Yükleme
- **Sol kart (Yeni veri yükle):** Herhangi bir `.h5ad` dosyasını sürükle-bırakla yükler. Sunucu dosyayı tarayıp hücre/gen sayısını ve aday meta veri sütunlarını otomatik bulur.
- **Sağ kart (Projedeki hazır veri setleri):** Rapordaki 3 dokuyu (`PBMC`, `Pankreas`, `Akciğer`) tek tıkla ekler ve projede önceden hesaplanmış hazır embedding'leri otomatik bağlar.
- **Yapılandırma kartı:** Hücre tipi (`label_key`), batch/donör (`batch_key`), koşul (`condition_key`), sayım matrisi kaynağı (`X`, `layers['counts']`, `raw.X`), maksimum hücre (varsayılan `2.000`), Autoencoder boyutu/epoch sayısı ve çalıştırılacak foundation modeller seçilip **"Ön hazırlığı başlat"** denir.

### Sekme 2 — Ön Hazırlık
- **Canlı adım takipçisi:** 7 adımı tek tek süreleriyle gösterir (`⟳` çalışıyor, `✓` tamam, `⚠` uyarı).
- **Özet & QC Grafikleri:** 6 özet karo (hücre, gen, hücre tipi, batch, medyan sayım, seyreklik) ve 4 QC grafiği (hücre tipi dağılımı, batch dağılımı, hücre başına UMI histogramı, tespit edilen gen histogramı).
- **Temsiller ve Foundation Modeller:** Oluşturulan taban temsilleri listeler; eksik ağırlık varsa Colab'da üretilmiş hazır embedding dosyasını (`.h5ad`, `.csv`, `.npy`) yükleme veya model çalıştırma imkanı verir. Ayrıca hazırlanmış `prepared.h5ad` ve manifest `.csv` indirilebilir.

### Sekme 3 — Sınıflandırma
- Seçilen temsiller × 4 sınıflandırıcı (`kNN-5`, `LogReg`, `SVM-RBF`, `MLP`) için Leave-One-Group-Out CV çalıştırır.
- **Ne gösterir?**
  - Sütun bazlı ısı haritalı **Makro F1 tablosu** (en yüksek hücre çerçeveli).
  - Metrik seçicili yatay çubuk grafik (`Makro F1`, `Doğruluk`, `Dengeli doğruluk`, `Nadir sınıf F1`).
  - **Donör / batch bazında Makro F1 matrisi:** Hangi donörün/teknolojinin testte en zor olduğunu gösterir.
  - **Ayrıntı kartı:** Seçilen model+sınıflandırıcı için sınıf bazında Precision/Recall/F1 tablosu ve **Karışıklık Matrisi (Confusion Matrix)**.

### Sekme 4 — Kümeleme & Entegrasyon
- Etiketsiz değerlendirme yapar (burada `Harmony` de seçilebilir).
- **Ne gösterir?**
  - Tüm `scIB` ve biyolojik saflık sütunlarını içeren ısı haritalı tablo.
  - **Biyoloji – Entegrasyon Dengesi grafiği (Scatter):** Yatay eksen `AvgBIO`, dikey eksen `AvgBatch`. **Sağ üst köşeye en yakın yöntem en dengeli ve başarılıdır.**
  - Komşuluk saflığı grafiği (`kNN saflık`, `Batch-arası saflık`, `Nadir sınıf ASW`).

### Sekme 5 — Görselleştirme
- Sol ve sağda iki panel açılır (ör. solda `HVG + PCA`, sağda `scFoundation` veya `Harmony`).
- **2B `t-SNE` veya `PCA`** projeksiyonu çizer; noktaları **Hücre tipi**, **Batch / donör** veya **Koşul**'a göre renklendirebilirsiniz.
- *Nasıl okunur?* "Hücre tipi" renginde aynı renkler ayrı temiz adacıklar oluşturuyorsa biyoloji korunmuştur; "Batch" renginde renkler aynı adacık içinde iç içe geçmişse batch etkisi başarıyla giderilmiştir.

### Sekme 6 — Temsil Füzyonu
- En az 2 temsil seçilip `Concat + LogReg` ve/veya `Öğrenilebilir ağırlıklı füzyon` (epoch ve ortak projeksiyon boyutu ayarlanabilir) çalıştırılır.
- En iyi tekil modele göre **füzyon kazancını (puan farkı)** ve **öğrenilen softmax ağırlıklarını** çubuk grafikte gösterir (toplam = 1; hangi modele ne kadar güvenildiğini gösterir).

### Sekme 7 — Az Veri Testi
- Eğitim verisinin `%5, %10, %25, %50, %75, %100` oranlarıyla çoklu tohum tekrarlı öğrenme eğrisi çizer.
- *Nasıl okunur?* Çizginin sol uçtaki (`%10`) değeri ne kadar yüksekse ve eğri ne kadar yataysa, o temsil az etiketli veride o kadar dayanıklıdır.

### Sekme 8 — Koşul Geçişi
- Veri setinde `condition` sütunu varsa (ör. Kang `ctrl` ↔ `stim`, Akciğer `smoking`), iki koşul seçilip birinde eğitip diğerinde test eder (çift yönlü `A → B` ve `B → A`).

### Sekme 9 — Hata Analizi
- Seçilen temsil ve sınıflandırıcının en sık yaptığı hata çiftlerini (ör. `CD8 T → NK: 14 hücre`) bulur ve o çiftin ayırt edici **marker gen gradyanını** tablo olarak verir (doğru sınıflandırılanların vs. yanlış sınıflandırılanların ortalama gen ifadesi).

### Sekme 10 — Genel Özet & Geçmiş
- O veri setinde çalıştırılmış en son **Sınıflandırma, Kümeleme, Füzyon, Az Veri ve Koşul Geçişi** sonuçlarını tek bir özet tabloda birleştirir, **otomatik Türkçe bulgu cümleleri** üretir ve geçmiş tüm kayıtların **CSV / JSON** olarak indirilmesini veya tekrar açılmasını sağlar.
