# Kang 2018: 2.000 hücrelik ortak model karşılaştırması

Bu çalışma, dört önceden eğitilmiş modelin aynı hücreler üzerindeki temsil kalitesini karşılaştıran keşif amaçlı bir deneydir. Sonuçlar bitirme raporunda kesin performans iddiası olarak kullanılmadan önce aşağıdaki sınırlamalar dikkate alınmalıdır.

## Veri ve değerlendirme düzeni

- Kaynak: Kang ve arkadaşlarının 2018 çalışmasına ait işlenmiş AnnData dosyası ([Figshare dosyası](https://ndownloader.figshare.com/files/34464122)). Kaynak dosyanın SHA-256 özeti örnekleme kaydında saklanmıştır.
- 24.673 hücre ve 15.706 gen içeren kaynaktan, sekiz donör ve yedi hücre tipi içindeki donör × hücre tipi gruplarından orantılı örnekleme yapılarak 2.000 hücre seçildi. Örnekleme tohumu `20261110` olarak sabitlendi.
- Megakaryositler dışarıda bırakıldı: 132 hücrenin 111'i tek donörden geldiğinden bu hücre tipi için donör dışarıda bırakmalı değerlendirme yapılamıyordu.
- Dört model ve ham sayım taban çizgisi aynı 2.000 hücrede, aynı hücre tipi etiketleriyle değerlendirildi. Her turda bir donörün tüm hücreleri test için ayrıldı; diğer yedi donör eğitimde kullanıldı (8 katlı leave-one-donor-out).
- Sınıflandırıcı, kosinüs uzaklıklı ve uzaklığa göre ağırlıklandırılmış 5 en yakın komşudur. Ham sayım taban çizgisinde 10.000'e normalize edilmiş `log1p` sayımlarına 50 bileşenli SVD uygulandı; SVD her turda yalnızca eğitim donörlerinde uyduruldu.
- Doğruluk genel doğru tahmin oranıdır. Makro F1 ve dengeli doğruluk, az örnekli sınıflardaki başarıyı da görünür kıldığı için modelleri yorumlarken özellikle önemlidir.

## Genel sonuçlar

| Yöntem | Doğruluk | Makro F1 | Dengeli doğruluk | Temsil boyutu | Çıkarım süresi | Donanım |
|---|---:|---:|---:|---:|---:|---|
| Ham sayım + SVD taban çizgisi | 0,9305 | 0,8637 | 0,8383 | 50 | — | CPU |
| scGPT | 0,9415 | 0,8950 | 0,8699 | 512 | 709,92 sn | CPU |
| Geneformer V2 104M | 0,9395 | 0,8881 | 0,8699 | 768 | 130,11 sn | RTX 3050 Ti |
| scFoundation | **0,9665** | **0,9395** | **0,9279** | 3.072 | 133,85 sn | RTX 3050 Ti |
| scBERT, tüm genlerde ortalama | 0,6200 | 0,4036 | 0,3885 | 200 | 883,73 sn | RTX 3050 Ti |

Sürelerin ölçüm kapsamları tam aynı değildir: scGPT sayacı model kurma ve ağırlık yükleme adımlarını da kapsarken diğer betiklerin sayaçları model yüklendikten sonra başlar; ayrıca scGPT CPU'da, diğer üç model GPU'da çalıştı. Bu nedenle süreler doğrudan hız karşılaştırması değildir. scFoundation'ın bu örnekteki yüksek puanı umut vericidir, ancak tek örnekleme ve tek değerlendirme düzeniyle nihai kazanan olarak ilan edilmemelidir.

## Hücre tipi başına F1

| Hücre tipi | Sayı | Ham sayım + SVD | scGPT | Geneformer | scFoundation | scBERT, tüm gen ortalaması |
|---|---:|---:|---:|---:|---:|---:|
| B hücresi | 215 | 0,9884 | 0,9813 | 0,9907 | 0,9907 | 0,2130 |
| CD14+ monosit | 466 | 0,9799 | 0,9747 | 0,9789 | 0,9852 | 0,7650 |
| CD4 T hücresi | 916 | 0,9670 | 0,9597 | 0,9640 | 0,9809 | 0,7401 |
| CD8 T hücresi | 132 | 0,6077 | 0,6667 | 0,5926 | 0,8289 | 0,1250 |
| Dendritik hücre | 42 | 0,8462 | 0,8378 | 0,9114 | 0,9091 | 0,4474 |
| FCGR3A+ monosit | 89 | 0,9591 | 0,9240 | 0,9222 | 0,9595 | 0,2313 |
| NK hücresi | 140 | 0,6979 | 0,9209 | 0,8571 | 0,9225 | 0,3030 |

Tablo, performansın hücre tipine göre değiştiğini gösteriyor. Örneğin ham sayım taban çizgisi CD4 T ve CD14+ monositlerde zaten yüksek F1 alırken, CD8 T ve NK hücrelerinde daha düşüktür. scFoundation bu sette CD8 T hücrelerinde diğer yöntemlerden daha yüksek F1 elde etmiştir. Dendritik hücre sayısı yalnızca 42 olduğu için o sınıftaki tahmin daha belirsizdir.

## scBERT için havuzlama duyarlılığı

scBERT'in özgün akışı gen temsillerinden ortalama havuzlanmış hücre vektörü yerine ince ayarlanmış bir sınıflandırıcı başlığı kullanır. Ortak k-NN karşılaştırmasında bu başlık yerine gen vektörlerinden hücre temsili oluşturmak gerektiği için üç açık havuzlama seçeneği değerlendirildi:

| scBERT temsil seçeneği | Doğruluk | Makro F1 | Dengeli doğruluk |
|---|---:|---:|---:|
| Tüm gen temsillerinin ortalaması (ana tabloda kullanılan) | 0,6200 | 0,4036 | 0,3885 |
| Yalnız tespit edilen gen temsillerinin ortalaması | 0,6955 | 0,4670 | 0,4455 |
| Tüm gen temsillerinin maksimumu | 0,6115 | 0,3898 | 0,3720 |

Havuzlama seçimi sonucu değiştiriyor; tespit edilen genler üzerinden ortalama daha iyi çıktı. Buna rağmen scBERT puanları diğer yöntemlerden düşük kaldı. Bu sonuç, scBERT'in kendi ince ayarlanmış sınıflandırıcı başlığının performansıyla aynı şey değildir ve tek başına modelin genel olarak başarısız olduğu anlamına gelmez. Adil bir model-özel karşılaştırma için scBERT'in resmi sınıflandırıcı iş akışını ayrıca değerlendirmek gerekir.

## Yorum sınırları ve sonraki adım

- Bu tek, orantılı 2.000 hücrelik örnek üzerinde alınmış keşif sonuçlarıdır; örnekleme tohumu, eğitim ayarları veya donör grubu değiştiğinde puanlar değişebilir.
- Donörleri katlara ayırmak, aynı donörden hücrelerin hem eğitim hem testte bulunmasından doğabilecek iyimserliği azaltır.
- Hücre tipi etiketleri örnekleme planını kurmak için kullanılmıştır. Embedding çıkarımı ve 5-NN değerlendirmesinde her yöntem aynı etiketleri ve aynı bölmeleri kullanmıştır.
- Modellerin ön eğitim verilerinde Kang verisinin veya ilişkili hücrelerin bulunup bulunmadığı denetlenmedi. Olası örtüşme sonuçları iyimser gösterebilir.
- Geneformer gen-token eşlemesinin resmi tokenizer ile eşleşmesi 500 hücrelik doğrulama örneğinde kontrol edilmişti; o örnekte ham sayım toplamının %89,6'sı eşleşen genlerden geldi. 2.000 hücrelik örnek için bu kapsama ayrıca raporlanmamıştır.
- scBERT, paylaşılan k-NN değerlendirmesinde ortalama veya maksimum havuzlama ile temsil edildi; resmi sınıflandırıcı başlığı kullanılmadı.
- Sonraki bilimsel adım, model ön eğitim veri örtüşmesini ve Geneformer gen kapsamasını belgelemek; ardından örnekleme/split tekrarlarıyla sonuçların kararlılığını incelemektir. scBERT için modelin resmi sınıflandırıcı iş akışını aynı donör ayrımıyla ayrıca raporlamak gerekir.

## Üretilen dosyalar

- Ortak veri: `data/kang_benchmark_2000.h5ad`
- Hücre seçimi manifestosu: `work/kang_benchmark_2000_manifest.csv`
- Örnekleme ve donör dağılımı: `work/kang_benchmark_2000_summary.json`
- Genel ve sınıf bazında ölçümler: `work/benchmark_2000_donor_holdout_results.json`
- Her hücre için gerçek etiket ve tahminler: `work/benchmark_2000_donor_holdout_predictions.csv`
- Embeddingler: `work/scgpt_local_2000_embeddings.h5ad`, `work/geneformer_local_2000_embeddings.h5ad`, `work/scfoundation_local_2000_embeddings.h5ad`, `work/scbert_local_2000_embeddings.h5ad`
- Örnekleme kodu: `work/make_kang_benchmark_2000.py`
- Değerlendirme kodu: `work/evaluate_pilot.py`
