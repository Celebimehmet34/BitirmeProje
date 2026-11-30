# Kang 2018: 500 hücrelik teknik pilot

Bu dosya ara rapor için kesin sonuç değildir. Aynı 500 hücre üzerinde dört önceden eğitilmiş modelin hücre temsilleri çıkarıldı. Hücre sırası ve sonlu sayısal çıktılar dört dosyada da doğrulandı.

| Yöntem | Çıktı boyutu | Aygıt | Model işlem süresi | En yüksek ayrılan GPU belleği |
|---|---:|---|---:|---:|
| scGPT | 512 | CPU | 208,02 sn | uygulanmaz |
| Geneformer V2 104M | 768 | RTX 3050 Ti | 32,86 sn | 0,659 GB |
| scFoundation | 3072 | RTX 3050 Ti | 32,61 sn | 0,910 GB |
| scBERT | 200 | RTX 3050 Ti | 204,42 sn | 0,898 GB |

Süreler yalnız modelin temsil çıkarma işlemini kapsar; ağırlık indirme, kurulum ve veri hazırlama dahil değildir. scGPT başka aygıtta çalıştığı için süreler doğrudan hız karşılaştırması olarak kullanılmamalıdır.

## Ön hücre tipi karşılaştırması

Sekiz bağışçı için sırayla bir bağışçı dışarıda bırakıldı. Her yöntemin 500 hücrelik temsilinde, kalan bağışçıların hücreleriyle kosinüs uzaklığına dayalı, uzaklık ağırlıklı 5 en yakın komşu sınıflandırması yapıldı. Ham sayım karşılaştırmasında 10.000'e normalize edilmiş log1p değerlerinin 50 bileşenli SVD temsili kullanıldı; SVD her turda yalnız eğitim bağışçılarına uyduruldu.

| Yöntem | Doğruluk | Makro F1 | Dengeli doğruluk |
|---|---:|---:|---:|
| Ham sayım + SVD | 0,8220 | 0,5955 | 0,5826 |
| scGPT | 0,9100 | 0,7968 | 0,7640 |
| Geneformer V2 104M | 0,9100 | 0,7856 | 0,7528 |
| scFoundation | 0,9460 | 0,8901 | 0,8630 |
| scBERT | 0,5000 | 0,2654 | 0,2688 |

Bu ölçüm, model üstünlüğü için son karar değildir. 500 hücre içinde dendritik hücre sayısı yalnız 7'dir. Modellerin ön eğitim verisiyle Kang verisinin örtüşmesi incelenmedi. Geneformer için HGNC sembolünden Ensembl kimliğine eşleme kullanıldı; resmî Geneformer tokenizer'ı 500 hücrenin tamamında aynı gen-token dizilerini üretti. Bu model söz konusu örnekte ham sayım toplamının %89,6'sını eşleşen genlerden işledi. scBERT için 16.906 genin sırası özgün Panglao H5AD dosyasıyla karşılaştırıldı ve birebir eşleşti. scBERT vektörleri gen temsillerinin ortalamasıyla çıkarıldı; üreticinin sınıflandırma akışı ise ince ayarlanmış sınıflandırıcı başlığını kullanır. Bu nedenle scBERT'in düşük pilot puanı, bu havuzlama tercihiyle birlikte değerlendirilmelidir.

## Model girdilerinin doğrulanması

scGPT 500 hücrenin ham, negatif olmayan tam sayı sayımlarını resmî `embed_data` yolundan işledi. İlk 10 hücreyi tekrar çalıştırdığımızda saklanan temsillerle en yüksek mutlak fark 1,2×10⁻⁷ oldu. En fazla 1.200 gen girdisi sınırı nedeniyle 500 hücrenin 7'sinde resmî kod genleri rastgele örnekledi.

Geneformer'ın yerel tokenleştirmesi 500 hücrenin tamamında resmî tokenizer ile eşleşti. scFoundation gen sırası ve normalizasyonu üreticinin `get_embedding.py` akışıyla karşılaştırıldı; ilk 10 hücrede vektörlerin en yüksek mutlak farkı 1,91×10⁻⁶ oldu. scBERT gen sırası, model ağırlığındaki gen konum vektörleri ve sayım normalizasyonu doğrulandı.

scFoundation ve scBERT ağırlık dosyalarının boyutları yazarların dağıttığı dosyalarla eşleşti. Yazarlar tarafından yayımlanmış sağlama toplamı bulunmadığından dosya kimliği kriptografik özetle doğrulanmadı.

## Kaynak ve dosyalar

- Ortak giriş: `data/kang_pilot_500.h5ad`
- Model çıktıları: `work/scgpt_local_500_embeddings.h5ad`, `work/geneformer_local_500_embeddings.h5ad`, `work/scfoundation_local_500_embeddings.h5ad`, `work/scbert_local_500_embeddings.h5ad`
- Ölçümler: `work/pilot_500_donor_holdout_results.json`
- Girdi doğrulama kayıtları: `work/model_input_validation.json`
- Doğrulama kodu: `work/validate_model_inputs.py`
- Hücre bazında tahminler: `work/pilot_500_donor_holdout_predictions.csv`
- Yeniden çalıştırma kodu: `work/run_geneformer_local.py`, `work/run_scfoundation_local.py`, `work/run_scbert_local.py`, `work/evaluate_pilot.py`

Model uygulama kaynakları: [scGPT](https://github.com/bowang-lab/scGPT), [Geneformer](https://huggingface.co/ctheodoris/Geneformer), [scFoundation](https://github.com/biomap-research/scFoundation), [scBERT](https://github.com/TencentAILabHealthcare/scBERT). scFoundation ağırlığı [GenBio AI aynasından](https://huggingface.co/genbio-ai/scFoundation), scBERT ağırlığı [GlyGen kamuya açık dosyasından](https://data.glygen.org/ln2data/releases/tmp/) alındı. scBERT gen sırası, [resmî Panglao H5AD dosyasından](https://drive.google.com/file/d/1fNZbKx6LPeoS0hbVYJFI8jlDlNctZxlU/view) okunan gen sırasıyla karşılaştırıldı. scFoundation ağırlığının bayt sayısı [BioMap ekibinin paylaştığı](https://github.com/biomap-research/scFoundation/issues/76) dosyayla eşleşir; scBERT ağırlığının boyutu resmî Weixin paylaşımıyla eşleşir. Yayımlanmış kriptografik özet olmadığından bu iki ağırlık için sağlama toplamı doğrulaması yapılamadı.
