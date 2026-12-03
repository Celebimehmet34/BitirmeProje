# Üç Farklı Dokuda Tek Hücre RNA Temsil Yöntemlerinin Kapsamlı Karşılaştırması

Bu rapor, ilk Kang PBMC pilot çalışmasının ([`ACIKLAMALI_KARSILASTIRMA_TR.md`](ACIKLAMALI_KARSILASTIRMA_TR.md)) ardından danışman geri bildirimleri ve güncel literatür ([Kedzierska et al., 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12007350/); [Liu et al., 2026](https://www.biorxiv.org/content/10.64898/2026.06.18.733285v1)) doğrultusunda genişletilen **3 dokulu, çok sınıflandırıcılı, kümeleme/entegrasyon ve özgün analizli** karşılaştırma deneylerinin tam özetidir.

---

## 1. Deney Düzeni ve Değerlendirme Mimarisi

### 1.1 Üç Doku Veri Seti (RTX 3050 Ti için 2.000'er Hücrelik Tabakalı Örnekler)

| Doku | Dosya | Boyut | Batch / Donör Sayısı | Sınıf Sayısı | Biyolojik / Teknik Özellik |
|---|---|---|---:|---:|---|
| **PBMC (Kan)** | [`../data/kang_benchmark_2000.h5ad`](../data/kang_benchmark_2000.h5ad) | 2.000 × 15.706 | 8 donör (`replicate`) | 7 | IFN-β uyarılmış (`stim`) vs kontrol (`ctrl`) koşulu içerir |
| **Pankreas** | [`../data/pancreas_benchmark_2000.h5ad`](../data/pancreas_benchmark_2000.h5ad) | 2.000 × 19.093 | 9 teknoloji/batch (`tech`) | 10 | `inDrop1-4`, `celseq`, `celseq2`, `smartseq2`, `smarter`, `fluidigmc1` — güçlü teknik batch etkisi |
| **Akciğer** | [`../data/lung_benchmark_2000.h5ad`](../data/lung_benchmark_2000.h5ad) | 2.000 × 30.074 | 12 donör (`donor_id`) | 9 | Normal yetişkin akciğer (`smoking` meta verisi ile); nadir sınıflar içerir |

### 1.2 Karşılaştırılan Yöntemler ve Değerlendirme Ayakları

- **Taban Yöntemler (Baselines):**
  - `Autoencoder (64D)`: En değişken 2.000 gen (`log1p(CP10K)` + standartlaştırma) üzerinde RTX 3050 Ti CUDA ile eğitilen simetrik MLP Autoencoder (`2000→512→128→64→128→512→2000`). Denetimli CV katlamalarında **yalnızca eğitim donör/batch'leri** üzerinde eğitilmiştir (sıfır veri sızıntısı).
  - `HVG + PCA (50D)` ve `Log1p + SVD (50D)` (yalnızca eğitim verisine uydurularak).
  - `Harmony (HVG+PCA)` (`harmonypy==0.0.10`): Etiketsiz kümeleme ve batch entegrasyonu karşılaştırması için.
- **Hazır Modeller (Foundation Models):** `scGPT` (512D), `Geneformer V2 104M` (768D), `scFoundation` (3.072D, uzun hücreler için FP16 autocast ile ≤0,66 GB VRAM), `scBERT` (200D; `mean all`, `mean detected`, `max` havuzlamaları).
- **4 Sınıflandırıcı (Leave-One-Group-Out CV):** `kNN-5` (kosinüs), `LogReg` (L2 lineer probe), `SVM-RBF`, `MLP` (256→128).
- **Kümeleme, Entegrasyon ve Biyolojik Anlamlılık ([`evaluate_benchmark.py`](../work/evaluate_benchmark.py)):** `ARI`, `NMI`, `ASW_cell`, `AvgBIO`, `ASW_batch`, `Graph Connectivity`, `iLISI_norm`, `AvgBatch`, `Overall scIB (0.6·AvgBIO + 0.4·AvgBatch)`, `cross_batch_purity_15`, `rare_class_asw` ve `condition_asw_within_celltype`.

---

## 2. Sınıflandırma Sonuçları: Çoklu Sınıflandırıcı ve 3 Doku Kıyaslaması (Makro F1)

| Yöntem | PBMC kNN-5 | PBMC En İyi (Sınıf.) | Pankreas kNN-5 | Pankreas En İyi (Sınıf.) | Akciğer kNN-5 | Akciğer En İyi (Sınıf.) |
|---|---:|---:|---:|---:|---:|---:|
| `Log1p + SVD (50D)` | 0,8637 | 0,9404 (SVM-RBF) | **0,9123** | **0,9527 (MLP)** | 0,6875 | 0,7716 (MLP) |
| `HVG + PCA (50D)` | 0,8770 | 0,9142 (SVM-RBF) | 0,8723 | 0,9223 (SVM-RBF) | 0,6800 | 0,7408 (MLP) |
| `Autoencoder (64D)` | 0,8334 | 0,8855 (SVM-RBF) | 0,8583 | 0,8940 (SVM/MLP) | 0,6722 | 0,7213 (MLP) |
| `scGPT` | 0,8950 | 0,9293 (MLP) | 0,7490 | 0,8043 (LogReg) | 0,7284 | **0,8511 (LogReg)** |
| `Geneformer V2 104M` | 0,8881 | **0,9418 (SVM-RBF)** | 0,7180 | 0,8683 (LogReg) | 0,7368 | 0,8477 (MLP) |
| `scFoundation` | **0,9395** | 0,9408 (SVM-RBF) | 0,8514 | 0,9198 (LogReg) | **0,7962** | 0,8306 (LogReg) |
| `scBERT (mean detected)` | 0,4670 | 0,6561 (LogReg) | 0,2201 | 0,5104 (LogReg) | 0,2710 | 0,4566 (LogReg) |
| `scBERT (max)` | 0,3898 | 0,5976 (LogReg) | 0,2931 | 0,6085 (MLP) | 0,2639 | 0,4799 (LogReg) |

### Temel Çıkarımlar
1. **Tek sınıflandırıcı sıralamayı çarpıtıyor:** `kNN-5` kullanıldığında geride görünen `Geneformer V2 104M`, `SVM-RBF`/`LogReg` ile PBMC'de `0,8881 → 0,9418`, Pankreas'ta `0,7180 → 0,8683`, Akciğer'de `0,7368 → 0,8477` Makro F1'e sıçradı.
2. **Doku ve görev bağımlılığı (Liu et al., 2026 ile uyumlu):** Hiçbir model her dokuda tek başına en iyi değil:
   - **PBMC'de** `Geneformer`, `scFoundation` ve `Log1p+SVD` ~`0,94` düzeyinde başa baş.
   - **Pankreas'ta** `Log1p+SVD` (`0,9527`) ve `HVG+PCA` (`0,9223`) güçlü kalırken foundation modellerden yalnızca `scFoundation` (`0,9198`) bu düzeye yaklaştı.
   - **Akciğer'de** taban yöntemler `0,72–0,77` bandında kalırken, foundation modeller (`scGPT: 0,8511`, `Geneformer: 0,8477`, `scFoundation: 0,8306`) **+8 ila +13 puan** fark yarattı. Bu farkın ana kaynağı nadir Akciğer sınıflarıdır (`rare_class_mean_f1`: `PCA 0,1666`, `Autoencoder 0,2269`, `SVD 0,2466` vs `Geneformer 0,7148`, `scGPT 0,7117`).

---

## 3. Kümeleme, Batch Entegrasyonu ve Biyolojik Koruma (Etiketsiz Değerlendirme)

| Yöntem | PBMC `AvgBIO` | PBMC `AvgBatch` | PBMC `scIB` | Pankreas `AvgBIO` | Pankreas `AvgBatch` | Pankreas `scIB` | Akciğer `AvgBIO` | Akciğer `AvgBatch` | Akciğer `scIB` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `Log1p + SVD (50D)` | **0,5703** | 0,8059 | **0,6645** | 0,4694 | 0,5514 | 0,5022 | 0,5471 | 0,6475 | 0,5872 |
| `HVG + PCA (50D)` | 0,5486 | 0,8085 | 0,6526 | 0,4176 | 0,5531 | 0,4718 | 0,5072 | 0,6193 | 0,5520 |
| `Autoencoder (64D)` | 0,5368 | **0,8341** | 0,6557 | 0,4742 | 0,6368 | 0,5392 | 0,4755 | 0,6838 | 0,5588 |
| `Harmony (HVG+PCA)` | 0,5488 | 0,8335 | 0,6627 | **0,5468** | **0,7001** | **0,6081** | **0,5765** | **0,7316** | **0,6385** |
| `scGPT` | 0,4911 | 0,8017 | 0,6154 | 0,4087 | 0,6139 | 0,4908 | 0,5527 | 0,6505 | 0,5918 |
| `Geneformer V2 104M` | 0,5024 | 0,8148 | 0,6273 | 0,3802 | 0,5365 | 0,4427 | 0,5467 | 0,6953 | 0,6061 |
| `scFoundation` | 0,5613 | 0,7857 | 0,6510 | 0,4582 | 0,6007 | 0,5152 | 0,5671 | 0,6564 | 0,6028 |
| `scBERT (max)` | 0,2807 | 0,6557 | 0,4307 | 0,2025 | 0,5361 | 0,3359 | 0,1563 | 0,5042 | 0,2954 |

- **Kümeleme ve entegrasyonda (Kedzierska et al., 2025 ile uyumlu):** Pankreas ve Akciğer'de **`Harmony (HVG+PCA)`** açık ara en yüksek `Overall scIB` skorunu (`0,6081` ve `0,6385`) aldı. Pankreas'ta **`Autoencoder (64D)`** (`0,5392`) tüm sıfır-atış foundation modelleri (`0,4427–0,5152`) geçti. Akciğer'de ise `Geneformer` (`0,6061`) ve `scFoundation` (`0,6028`) `SVD`/`PCA`/`Autoencoder` tabanlarını geçti ancak `Harmony`'nin gerisinde kaldı.

---

## 4. Özgün Analizler ([`run_novel_analyses.py`](../work/run_novel_analyses.py) & [`analyze_bio_and_costs.py`](../work/analyze_bio_and_costs.py))

### 4.1 Öğrenilebilir Ağırlıklı Temsil Füzyonu (Representation Fusion)

| Füzyon Stratejisi | PBMC Makro F1 (Doğruluk) | Pankreas Makro F1 (Doğruluk) | Akciğer Makro F1 (Doğruluk) |
|---|---:|---:|---:|
| En İyi Tekil Hazır Model | 0,9418 (Geneformer SVM) | 0,9198 (scFoundation LR) | 0,8511 (scGPT LR) |
| `Concat (scFoundation + Geneformer)` | 0,9425 (0,9680) | 0,9281 (0,9430) | 0,8775 (0,9380) |
| `Concat (3 FM: scGPT + GF + scF)` | 0,9370 (0,9655) | 0,9255 (0,9410) | 0,8827 (0,9375) |
| `Concat (Autoencoder + scFoundation)` | 0,9343 (0,9625) | 0,9169 (0,9335) | 0,8281 (0,9140) |
| **`Learnable Weighted Fusion (3 FMs)`** | **0,9450 (0,9705)** | 0,9333 (0,9490) | **0,9011 (0,9440)** |
| **`Learnable Weighted Fusion (AE + 3 FMs)`** | 0,9429 (0,9690) | **0,9401 (0,9450)** | 0,8857 (0,9405) |

- **Akciğer'de** 3 hazır modelin öğrenilebilir ağırlıklı füzyonu (`0,9011` Makro F1; ortalama öğrenilen ağırlıklar: `scGPT=0,2894`, `Geneformer=0,3832`, `scFoundation=0,3274`) en iyi tekil modeli **+5,00 yüzde puanı** geçti.
- **Pankreas'ta** `AE + 3 FMs` füzyonu (`0,9401`) yalnızca 3 FM füzyonunu (`0,9333`) da geçti; Autoencoder ile hazır modellerin tamamlayıcı bilgi taşıdığını gösterdi.

### 4.2 Az Veri Stres Testi (`%10`, `%25`, `%50`, `%100` Eğitim Verisi — 3 Tohum Ortalaması, LogReg Makro F1)

| Yöntem | PBMC %10 → %100 | Pankreas %10 → %100 | Akciğer %10 → %100 |
|---|---:|---:|---:|
| `Autoencoder (64D)` | 0,7727 → 0,8867 | 0,8040 → 0,9131 | 0,6315 → 0,7135 |
| `scGPT` | 0,8606 → 0,9143 | 0,7254 → 0,8043 | 0,7269 → **0,8511** |
| `Geneformer V2 104M` | 0,8174 → 0,9300 | 0,6327 → 0,8683 | 0,6951 → 0,8472 |
| `scFoundation` | **0,8892** → **0,9346** | **0,8619** → **0,9198** | **0,7489** → 0,8306 |
| `scBERT (mean detected)` | 0,4096 → 0,6561 | 0,2749 → 0,5104 | 0,2440 → 0,4566 |

- Akciğer'de yalnızca **%10 eğitim verisiyle** `scFoundation` (`0,7489`) ve `scGPT` (`0,7269`), `%100` veriyle eğitilen `Autoencoder` (`0,7135`) skorunu geçti. Pankreas'ta ise `%10` veride `Autoencoder` (`0,8040`) hem `scGPT` (`0,7254`) hem `Geneformer`'dan (`0,6327`) daha dayanıklı çıktı.

### 4.3 Biyolojik Durum Geçişi (`ctrl ↔ stim` — Kang PBMC IFN-β Uyarımı)

| Yöntem | `ctrl → stim` (LogReg F1 / kNN-5 F1) | `stim → ctrl` (LogReg F1 / kNN-5 F1) |
|---|---:|---:|
| `Autoencoder (64D)` | 0,7394 / 0,7322 | 0,6360 / 0,6184 |
| `scGPT` | 0,8258 / 0,8384 | 0,7271 / 0,8519 |
| `Geneformer V2 104M` | **0,9177** / 0,8936 | **0,9103** / 0,8251 |
| `scFoundation` | 0,8078 / **0,9170** | 0,8360 / **0,9150** |
| `scBERT (mean detected)` | 0,6386 / 0,4528 | 0,4507 / 0,3673 |

- Uyarılmamış (`ctrl`) hücrelerde eğitilip interferon-uyarılmış (`stim`) hücrelere genellemede (ve tersinde) **sıra tabanlı Geneformer** (`0,9177` / `0,9103` LogReg) ve **scFoundation** (`0,9170` / `0,9150` kNN-5), klasik `Autoencoder`'ı (`0,7394` / `0,6360`) **+18 ila +27 puan** geride bıraktı.

### 4.4 Biyolojik Hata ve Marker Gen Gradyanı Analizi ([`biological_error_analysis.json`](../work/biological_error_analysis.json))

- **PBMC (`scFoundation`):** En sık karışma `CD8 T → NK` (14 hücre). Karışan bu hücrelerde T-hücre marker'ları (`CD3D`: `2,155 → 0,745 → 0,099`, `CD2`: `1,998 → 1,063 → 0,544`) düşerken sitotoksik NK marker'ları (`TYROBP`: `0,138 → 0,808 → 1,653`, `GNLY`: `2,591 → 2,891 → 4,708`) yükselmektedir; yani hatalar biyolojik olarak geçiş sınırındaki sitotoksik T/NK hücrelerinde yoğunlaşmaktadır.
- **Akciğer (`scGPT`):** En sık karışma `AT2 → endotelyal hücre` (10 hücre); bu 10 hücrede endotelyal marker'lar (`CLDN5`: `0,222 → 1,092 → 2,470`, `LDB2`: `0,276 → 1,269 → 2,780`) belirgin biçimde yükselmiştir.

---

## 5. Üretilen Ana Dosyalar

- 3 Doku Benchmark Girdileri: [`../data/kang_benchmark_2000.h5ad`](../data/kang_benchmark_2000.h5ad), [`../data/pancreas_benchmark_2000.h5ad`](../data/pancreas_benchmark_2000.h5ad), [`../data/lung_benchmark_2000.h5ad`](../data/lung_benchmark_2000.h5ad)
- Değerlendirme & Analiz Kodları: [`evaluate_benchmark.py`](../work/evaluate_benchmark.py), [`prepare_tissue_benchmarks.py`](../work/prepare_tissue_benchmarks.py), [`run_novel_analyses.py`](../work/run_novel_analyses.py), [`analyze_bio_and_costs.py`](../work/analyze_bio_and_costs.py)
- Doku Bazlı Ölçümler: [`kang_2000_comprehensive_results.json`](../work/kang_2000_comprehensive_results.json), [`pancreas_2000_comprehensive_results.json`](../work/pancreas_2000_comprehensive_results.json), [`lung_2000_comprehensive_results.json`](../work/lung_2000_comprehensive_results.json)
- Özgün Analiz Çıktıları: [`novel_analyses_results.json`](../work/novel_analyses_results.json), [`novel_low_data_stress.csv`](../work/novel_low_data_stress.csv), [`novel_kang_cross_condition.csv`](../work/novel_kang_cross_condition.csv), [`biological_error_analysis.json`](../work/biological_error_analysis.json)
