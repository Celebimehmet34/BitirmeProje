# Tek Hücre RNA Dizileme Verisinde Temsil Öğrenme Yöntemlerinin Karşılaştırılması

**Yıldız Teknik Üniversitesi — Bilgisayar Mühendisliği Bölümü (BLM9000 Bitirme Çalışması)**  
Ekip: Mehmet Çelebi, Mustafa Dane

Bu depo; `scGPT`, `Geneformer V2 104M`, `scFoundation` ve `scBERT` ön eğitimli tek hücre foundation modellerini, klasik/sinirsel taban yöntemlerle (`Autoencoder`, `HVG + PCA`, `Log1p + SVD`, `Harmony`) **3 farklı doku** (PBMC, Pankreas, Akciğer) üzerinde karşılaştıran kodları, değerlendirme sonuçlarını ve raporları içerir.

## Raporlar ve Özetler

- **Üç Doku Kapsamlı Karşılaştırma Raporu:** [`raporlar/UC_DOKU_KARSILASTIRMA_RAPORU_TR.md`](raporlar/UC_DOKU_KARSILASTIRMA_RAPORU_TR.md) ([PDF](raporlar/pdf/UC_DOKU_KARSILASTIRMA_RAPORU_TR.pdf))
- **Proje ve Arayüz Rehberi:** [`raporlar/PROJE_VE_ARAYUZ_REHBERI_TR.md`](raporlar/PROJE_VE_ARAYUZ_REHBERI_TR.md) ([PDF](raporlar/pdf/PROJE_VE_ARAYUZ_REHBERI_TR.pdf))
- **İlk Kang PBMC Açıklamalı Karşılaştırma:** [`raporlar/ACIKLAMALI_KARSILASTIRMA_TR.md`](raporlar/ACIKLAMALI_KARSILASTIRMA_TR.md)
- **Ara Rapor 1 (LaTeX / PDF):** [`makale/arge.tex`](makale/arge.tex), [`makale/arge.pdf`](makale/arge.pdf), [`makale/kaynaklar.bib`](makale/kaynaklar.bib)

## Web Arayüzü

Tüm analizler, veri yükleme ve otomatik ön hazırlıkla birlikte web arayüzünden çalıştırılabilir:

```bash
pip install -r webapp/requirements.txt
python webapp/run.py   # http://127.0.0.1:8000
```

Ayrıntılar: [`webapp/README.md`](webapp/README.md)

## Dizin Yapısı

- `data/`: 3 dokuya ait 2.000'er hücrelik tabakalı benchmark dosyaları (`kang_benchmark_2000.h5ad`, `pancreas_benchmark_2000.h5ad`, `lung_benchmark_2000.h5ad`) ve veri kaynağı belgeleri ([`data/README.md`](data/README.md)). *(Ham büyük `.h5ad` dosyaları ve model ağırlıkları boyut nedeniyle repoya eklenmemiştir.)*
- `work/`:
  - `prepare_kang_pilot.py`, `make_kang_benchmark_2000.py`, `prepare_tissue_benchmarks.py`: Veri hazırlama betikleri.
  - `run_scgpt_local.py`, `run_geneformer_local.py`, `run_scfoundation_local.py`, `run_scbert_local.py`: Her modelin kendi resmi ön işleme hattıyla embedding çıkarma betikleri.
  - `evaluate_benchmark.py`: `Autoencoder (64D)`, `HVG+PCA`, `Log1p+SVD`, `Harmony` + 4 sınıflandırıcı (`kNN-5`, `LogReg`, `SVM-RBF`, `MLP`) + scIB kümeleme/entegrasyon ve biyolojik anlamlılık değerlendirmesi.
  - `run_novel_analyses.py`: Öğrenilebilir ağırlıklı temsil füzyonu, az veri (%10–%100) stres testi ve Kang `ctrl ↔ stim` koşul geçişi analizi.
  - `analyze_bio_and_costs.py`: Hata çiftleri ve biyolojik marker gen gradyanı analizi.
  - `*_comprehensive_results.json`, `*_summary.csv`, `novel_*.json/csv`: Üretilen tüm sayısal sonuçlar ve hazır hücre embedding dosyaları (`*_2000_embeddings.h5ad`).
- `colab/`: İlk pilot Google Colab defterleri.
- `raporlar/`: Türkçe raporlar (`.md`, `.html`); PDF çıktıları `raporlar/pdf/` altında.
- `makale/`: Ara rapor LaTeX kaynağı (`arge.tex`), kaynakça (`kaynaklar.bib`), derlenmiş PDF ve logo.

## Hızlı Yeniden Çalıştırma (Hazır Embedding'lerle)

```bash
python work/evaluate_benchmark.py --input data/kang_benchmark_2000.h5ad --tag kang_2000 --label-key cell_type --batch-key replicate --condition-key label
python work/run_novel_analyses.py
python work/analyze_bio_and_costs.py
```
