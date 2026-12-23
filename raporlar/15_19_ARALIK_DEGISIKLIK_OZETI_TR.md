# Proje Değişiklik Özeti: 15–19 Aralık Güncellemeleri

**Proje:** Tek Hücreli RNA Dizileme (scRNA-seq) Verilerinde Temsil Öğrenme Yöntemlerinin İncelenmesi ve Karşılaştırılması — *15 Aralık Öncesi → 15 (`adbb3ed`) & 19 (`6415c82`) Aralık Güncellemeleri*

## 1. Özet Karşılaştırma: Önceki Durum vs. Yeni Durum

| Bileşen | Önceki Durum (3 Aralık) | Yeni Durum (15–19 Aralık Sonrası) |
| :--- | :--- | :--- |
| **Veri Setleri** | 3 ana doku (2.000 hücre): Kang PBMC, Pankreas, Akciğer | **6 veri seti** (+3 yeni): Tabula Sapiens Karaciğer (2k), scIB Human Immune (2k), **PBMC 68k** (tam **65.877 hücre** + arayüzde 10k alt küme) |
| **Temel Modeller (FM)** | 4 model: `scGPT`, `Geneformer V2 104M`, `scFoundation`, `scBERT` | **7 model** (+3 yeni): `GenePT` (15 Ara), `CellPLM 85M` (19 Ara), `Geneformer V1 10M` (19 Ara) |
| **Taban / Üretken Modeller** | 4 yöntem: `Log1p+SVD`, `HVG+PCA`, `Autoencoder`, `Harmony (sadece HVG+PCA)` | **6 yöntem** (+2 yeni): `scVI 30D` (15 Ara), değiştirilmemiş **`Raw Counts`** (19 Ara) |
| **Değerlendirme Metrikleri** | Macro-F1, Accuracy, scIB (`AvgBIO`, `AvgBatch`, `Overall`), Füzyon | + **Çok sınıflı OvR Macro/Weighted ROC-AUC**, sınıf bazlı AUC, OOF olasılıkları ve **ROC eğrileri** |
| **Batch Düzeltme (Harmony)** | Yalnızca `HVG+PCA` üzerine tekil deneme | **Tüm temsil yöntemlerine** sistematik Harmony (5 çok-batch'li dokuda *Öncesi vs. Sonrası* analizi) |
| **Web Arayüzü & Donanım** | 3 hazır veri seti, Macro-F1/scIB/UMAP/Füzyon sekmeleri | **6 hazır veri seti**, `CellPLM` & `Geneformer V1` desteği, **ROC-AUC** görünümü, yerel **CUDA/GPU** desteği |
| **Bitirme Raporu** | Ara Rapor 2 (Bölüm 1–3 tamam, Bölüm 4–5 taslak) | **Final Rapor** (Bölüm 4–5 tam, 6 veri seti hücre dağılımı, ROC & Harmony figürleri, Abstract, Ekler) |

## 2. Önceki Durum (15 Aralık Öncesi)
- **3 Ana Veri Seti (2.000 hücre):** Kang PBMC (8 donör, 7 sınıf, IFN-β), Human Pancreas (9 teknoloji, 10 sınıf) ve Human Lung (12 donör, 9 sınıf, nadir hücre tipleri).
- **Mevcut Modeller:** 4 temel model (`scGPT`, `Geneformer V2 104M`, `scFoundation`, `scBERT`) ve 4 taban yöntem (`Log1p+SVD`, `HVG+PCA`, `Autoencoder`, yalnızca `HVG+PCA` üzerinde `Harmony`).
- **Protokol:** Sızıntısız LOGO çapraz doğrulama, 4 sınıflandırıcı (`kNN-5`, `LogReg`, `SVM-RBF`, `MLP`), Macro-F1 / scIB değerlendirmesi, öğrenilebilir ağırlıklı füzyon ve yerel web arayüzü (`.h5ad` yükleme).

## 3. 15 Aralık Güncellemesi (`adbb3ed`) — İki Yeni Temsil Eklendi

Bu aşamada 3 ana doku (Kang PBMC, Akciğer, Pankreas) için iki farklı paradigmadan model eklendi:

1. **GenePT (Literatür / LLM Tabanlı Temel Model):** Transkriptomik ön eğitim yerine biyomedikal literatürden elde edilmiş gen metin gömmelerinin hücre ifadesiyle ağırlıklandırılmış ortalamasını kullanır. Genel hücre soylarını yakalasa da (ROC-AUC `0.957–0.993`), ince ayrımlı Macro-F1'de transkriptomik transformer'ların gerisinde kaldığı görüldü.
2. **scVI (30D — Batch-Duyarlı Üretken Model):** Hem etiket-bağımsız batch entegrasyonu hem de sızıntısız (out-of-fold / indüktif) sınıflandırma için eklendi. Özellikle etiket-bağımsız **scIB** metriklerinde Akciğer'de (`0.6834`) lider, Pankreas'ta (`0.6710`) en güçlü normalize yöntem oldu.

## 4. 19 Aralık Büyük Güncellemesi (`6415c82`) — Hoca İsteklerinin Tamamı

### 4.1. Ham Sayım Taban Yöntemi (`Raw Counts`)
- Verinin **hiç değiştirilmeden** (normalizasyon, log dönüşümü veya boyut indirgeme olmadan) doğrudan sınıflandırıcılara verilmesi durumu eklendi.
- **Temel Bulgu:** Ham sayımlar tüm veri setlerinde en düşük başarımı verdi (Kang F1 `0.8001`, Akciğer `0.7398`); kütüphane boyutu ve teknoloji farkları yüzünden `SVM-RBF` neredeyse çöktü (Kang `0.3803`, Pankreas `0.1232`). Basit `Log1p+SVD` bile tek başına `+0.066` ile `+0.140` Macro-F1 artışı sağladı.

### 4.2. Çok Sınıflı ROC-AUC ve ROC Eğrileri
- `evaluate_benchmark.py` güncellenerek her temsil ve sınıflandırıcı için eşik-bağımsız **Macro OvR ROC-AUC**, **Weighted ROC-AUC**, sınıf bazlı AUC ve OOF olasılık çıktıları eklendi (`SVC` tarafında `decision_function + softmax` ile hızlandırıldı).
- Toplu 3-doku karşılaştırma, sınıflandırıcı bazlı (`kNN-5 / LogReg / SVM-RBF / MLP`) ve sınıf bazlı ROC eğrileri otomatik çizdirildi; web arayüzündeki sınıflandırma sekmesine **ROC-AUC** sütunu eklendi.

### 4.3. Tüm Temsillere Sistematik Harmony Batch Düzeltmesi
- Daha önce yalnızca `HVG+PCA` için denenen Harmony, **tüm taban yöntemlere ve tüm temel modellere** ayrı ayrı uygulandı (5 çok-batch'li veri setinde *Öncesi vs. Sonrası* `Δ Macro-F1` ve `Δ scIB` ölçüldü).
- **Temel Bulgu:** Harmony her durumda faydalı değildir; etkisi batch yapısına bağlıdır:
  - **Güçlü teknoloji/donör farkında kazançlı:** Pankreas'ta scIB `+0.193`'e kadar yükseldi (`CellPLM` Macro-F1 `+0.069`, `Autoencoder` `+0.035`); Akciğer'de `scVI` `+0.068`, `Log1p+SVD` `+0.066` F1 kazandı; scIB Immune'da tüm modellerin scIB skoru arttı.
  - **Hafif veya dengesiz batch'te aşırı düzeltme:** Kang PBMC (hafif donör farkı) ve Tabula Sapiens Liver (dengesiz sınıf dağılımlı batch'ler) üzerinde biyolojik sınırları bulanıklaştırarak Macro-F1'i düşürdü.

### 4.4. İki Yeni Temel Model (Toplam 7 Foundation Model)
- **CellPLM (85M):** Hafif ve çok hızlı bir temel model; 6 veri setinin tamamında çalıştırıldı. Özellikle tam **65.877 hücrelik PBMC 68k** veri setinde CPU'da ~2 dakikada çıkarım yapıp **en yüksek Macro-F1 (`0.4987`) ve Macro ROC-AUC (`0.8924`)** skorunu elde etti.
- **Geneformer V1 (10M):** 30M hücrede eğitilmiş V1 modeli eklenerek 104M hücreli **V2 (104M)** ile doğrudan ölçek kıyaslaması yapıldı. V2'nin 3 ana dokuda V1'e göre **`+0.095` ile `+0.236` Macro-F1** daha yüksek çıkması, ön eğitim ölçeğinin zero-shot kalitesindeki belirleyici etkisini kanıtladı.

### 4.5. Üç Yeni Veri Seti (Toplam 6 Veri Seti)

| Yeni Veri Seti | Boyut / Alt Küme | Batch Yapısı | Sınıf | Öne Çıkan Bulgu |
| :--- | :--- | :--- | :---: | :--- |
| **Tabula Sapiens Liver** | 5.007 → 2.000 hücre | 3 donör×yöntem | 10 | Dengesiz batch'lerde `Log1p+SVD` (`0.4633`) lider; Harmony aşırı düzeltme yapıyor. |
| **scIB Human Immune** | 33.506 → 2.000 hücre | 10 çalışma/batch | 16 | Makale kaynaklı çok-çalışmalı atlas; `Log1p+SVD` F1 (`0.8281`), `Autoencoder` AUC (`0.9856`) önde; Harmony tüm modellerde scIB'yi artırıyor. |
| **PBMC 68k (Zheng 2017)** | **65.877 tam hücre** (+10k web alt kümesi) | 5-katlı katmanlı CV | 11 | Büyük ölçek testi; **`CellPLM 85M`** hem F1 (`0.4987`) hem AUC (`0.8924`) lideri. |

### 4.6. Hücre Dağılımları, Web Arayüzü, GPU ve Final Rapor (`ed10d72`, `f31c5a1`)
- 6 veri setinin sınıf dağılım grafiği (`dataset_cell_distributions_6.pdf`) üretildi; web arayüzüne 3 yeni veri seti kartı, `CellPLM` / `Geneformer V1` desteği, `ROC-AUC` sütunu ve yerel **CUDA (RTX 4060)** PyTorch desteği eklendi.
- 22 Aralık'ta `makale/arge.tex` YTÜ `BLM9000` Final Report şablonuna (tek sayfa kapak, İngilizce Abstract, Bölüm 4–5 tüm tablolar/figürler, web uygulamasının anlatımı ve Ekler/GitHub linki) getirildi.
