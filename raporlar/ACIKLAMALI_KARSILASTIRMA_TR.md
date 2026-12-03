# Tek Hücre RNA Verisinde Hazır Modellerin Karşılaştırılması

## Bu çalışma neyi cevaplamaya çalışıyor?

Projemiz, tek hücre RNA dizileme verisinde hücreleri temsil etmek için kullanılabilecek yöntemleri inceleyip karşılaştırıyor. Bu çalışma, bu amaca yönelik ilk ortak deneyimizdir. Şu soruyu soruyoruz:

> Aynı hücrelerin gen sayımlarını farklı ön eğitimli modellere verdiğimizde, her modelin ürettiği hücre temsili daha önce görülmemiş bir donörden gelen hücrenin tipini tanımaya yardımcı oluyor mu?

Bu aşamada kendi derin öğrenme modelimizi geliştirmedik, modelleri hücre tipi etiketleriyle ince ayarlamadık ve farklı modellerin temsillerini birleştirmedik. Dört hazır modelin temsillerini ayrı ayrı çıkardık ve aynı sınıflandırma yöntemiyle karşılaştırdık.

## Tek hücre RNA analizi ve ham sayım

Tek hücre RNA dizilemesinde, bir örnekteki hücreler ayrı ayrı incelenerek hangi genlerden ne kadar RNA sinyali geldiği ölçülmeye çalışılır. Hücre barkodları ölçümlerin hücrelere bağlanmasına, birçok yöntemdeki UMI işaretleri de aynı RNA molekülünün tekrar okunuşlarını ayıklamaya yardım eder. Sonuç, satırları hücreleri ve sütunları genleri gösteren bir sayım tablosudur. [Tek hücre dizilemesinde barkod ve UMI kullanımı](https://pmc.ncbi.nlm.nih.gov/articles/4481139/)

| Hücre | Gen A | Gen B | Gen C |
|---|---:|---:|---:|
| Hücre 1 | 12 | 0 | 4 |
| Hücre 2 | 1 | 9 | 0 |

Burada her satır bir hücreyi, her sütun bir geni gösterir. `12`, Gen A için o hücreden 12 sayım sinyali elde edildiğini; `0` ise bu ölçümde o gen için sayım çıkmadığını belirtir. Sıfır, genin hücrede kesinlikle bulunmadığını kanıtlamaz; düşük ifade veya ölçüm sınırları nedeniyle sinyal yakalanmamış olabilir.

Kullandığımız Kang 2018 AnnData dosyasının tam boyutu **24.673 hücre × 15.706 gen** idi. Ortak karşılaştırma için bunun içinden, sekiz donör ve yedi hücre tipi dağılımını koruyacak şekilde 2.000 hücre seçtik. AnnData/H5AD, sayım matrisini ve hücre/gen bilgilerini birlikte saklayan dosya biçimidir.

Ham sayım, model için henüz ölçekleme ve dönüştürme yapılmamış sayım matrisidir. Hücrelerin toplam sayım miktarları farklı olabilir. Çok sayım elde edilmiş bir hücre, her genini biyolojik olarak daha çok ifade ediyor demek olmayabilir; örneğin deneyde o hücre daha derin okunmuş olabilir. Bu nedenle sayımları hücre toplamına göre ölçekleme, logaritma uygulama, genleri sıralama veya sayım değerlerini kategorilere ayırma gerekebilir. Bu işlemler hem ölçüm ölçeğini karşılaştırılabilir kılmayı hem de modeli kendi eğitiminde gördüğü girdi biçimiyle beslemeyi amaçlar.

## Gen sembolleri ve Ensembl kimlikleri

Genler günlük kullanımda `TP53` gibi sembollerle anılır. Ancak sembollerin eş anlamlıları veya değişmiş yazımları olabildiğinden bazı modeller daha düzenli gen kimlikleri kullanır. Ensembl, genler için `ENSG...` biçiminde kimlikler sağlayan genom veri tabanıdır. Geneformer'ın sözlüğü Ensembl kimlikleriyle çalıştığı için gen sembollerini Ensembl kimliklerine eşledik. Geneformer sözlüğünde karşılığı bulunmayan veya eşlenemeyen genler modele alınmadı.

Diğer modeller de kendi gen sözlüklerini veya sabit gen listelerini kullanıyor. Dolayısıyla bütün modeller **aynı 2.000 hücreden** başladı; fakat her model için eşleşen gen alt kümesi ve sayım dönüşümü birebir aynı değildi. Bu karşılaştırma, yalnızca sinir ağlarının mimarisini değil, kullandığımız model özel giriş hazırlığını da içeriyor.

## Hücre temsili (embedding) nedir?

Ön eğitimli model, gen kimliklerini ve ifade düzeylerini kendi öğrenilmiş ağı içinde işler. Sonuçta her hücre için bir sayı vektörü verir; buna **hücre temsili** veya **embedding** denir.

Vektördeki her sayı tek bir gene karşılık gelmez. Örneğin 512 boyutlu bir vektör “512 gen” anlamına gelmez. Bu sayılar, birçok genin birlikte oluşturduğu örüntüleri kodlayan öğrenilmiş özelliklerdir. Benzer gen ifade örüntüsüne sahip hücrelerin vektörlerinin bu temsil uzayında birbirine yakın olması beklenir. Bu yakınlığın hücre tiplerini ayırmaya yarayıp yaramadığını sonraki sınıflandırma adımıyla ölçüyoruz.

## Dört modelin veriyi işleme biçimi

**Token**, modelin işlediği küçük birimdir. Büyük dil modellerinde token çoğunlukla kelime veya kelime parçasıdır; tek hücre modellerinde gen kimliği ve ifade düzeyi birlikte veya ayrı bileşenlerle temsil edilir.

| Model | Bu çalışmada girdi nasıl hazırlandı? | Hücre vektörünü nasıl aldık? |
|---|---|---|
| **scGPT** | Modelin gen sözlüğünde bulunan genler kullanıldı. Sıfır olmayan genler ile sayımları modele verildi. Resmî veri birleştirici, her hücrenin sıfır olmayan değerlerini yaklaşık 50 nicelik düzeyine ayırdı; sıfırlar sıfır kaldı. Girdi sınırı 1.200 belirteçti; daha uzun dizilerde kod örnekleme uygulayabilir. | Dizi başına eklenen `<cls>` belirtecinin son katmandaki temsili alındı: **512 sayı**. scGPT'nin hücre embedding akışında CLS konumu hücre temsili olarak kullanılır. [scGPT makalesi](https://www.nature.com/articles/s41592-024-02201-0) |
| **Geneformer V2 104M** | Gen sembolleri Ensembl kimliklerine eşlendi. Gen ifade değerleri hücre toplamına ve Geneformer'ın ön eğitim verisinden gelen gen başına medyan değerlerine göre ölçeklendi. Genler bu değere göre büyükten küçüğe sıralanıp belirteç dizisine çevrildi; V2 dizisine `<cls>` ve `<eos>` özel belirteçleri eklendi. | Son katmandaki `<cls>` konumunun temsili alındı: **768 sayı**. Girdi genlerin göreli sırasını taşır. [Geneformer tokenizer kodu](https://huggingface.co/ctheodoris/Geneformer/blob/refs%2Fpr%2F320/geneformer/tokenizer.py) |
| **scFoundation** | Girdi, modelin sabit 19.264 genlik listesine hizalandı; bizim verimizden **12.290 gen** eşleşti. Sayımlar hücre toplamına göre ölçeklenip `log1p` dönüşümü uygulandı. Modele `t4` çözünürlük bilgisi ve hücrenin log toplam sayım bilgisi eklendi. Sürekli ifade değerlerini modelin öğrenilmiş auto-discretization katmanı kodladı. | İki özel özet konumu ile gen çıktılarının maksimum ve ortalama özetleri birleştirildi: **3.072 sayı**. Bu, 3.072 gen kullanıldığı anlamına gelmez. [scFoundation embedding kodu](https://github.com/biomap-research/scFoundation/blob/main/model/get_embedding.py), [öğrenilmiş ifade kodlayıcısı](https://github.com/biomap-research/scFoundation/blob/main/model/pretrainmodels/mae_autobin.py) |
| **scBERT** | Girdi 16.906 konumlu sabit gen sırasına hizalandı; verimizden **12.213 gen** eşleşti. Sayımlar hücre toplamına normalize edildi, `log2(1+x)` dönüşümü uygulandı, 5'te sınırlandı ve tam sayı düzeylerine çevrildi. Gen kimliği sabit konum/gene2vec bilgisiyle modele taşındı. | Her gen için alınan vektörlerin ortalamasını aldık: **200 sayı**. Ayrıca yalnız tespit edilen genlerin ortalamasını ve maksimum havuzlamayı da denedik. Resmî scBERT ince ayarlı hücre tipi sınıflandırıcısı bu ortak testte kullanılmadı. [scBERT'in resmi deposu](https://github.com/TencentAILabHealthcare/scBERT) |

### Sayım değerleri neden gruplara veya aralıklara çevriliyor?

Her model ham ve sınırsız sayımları aynı şekilde işlemiyor. Bazıları, ön eğitimde beklediği girdi biçimine uyum için ifade düzeylerini kategorilere çeviriyor. Bu, sınırsız değer aralığını daha yönetilebilir hale getiriyor ve hücre içindeki göreli ifade düzeylerini vurgulayabiliyor. Ancak dört model **aynı aralık bölme işlemini** kullanmıyor:

- **scGPT:** Hücre içindeki sıfır olmayan ifade değerlerini nicelik dilimlerine ayırıyor; sıfırlar ayrı kalıyor.
- **scBERT:** Normalize edilmiş ve logaritmik değeri 5 ile sınırlayıp tam sayı düzeyine çeviriyor.
- **scFoundation:** Logaritmik sürekli değerleri kendi öğrenilmiş ifade kodlayıcısından geçiriyor; bizim kodumuz sabit aralıklara bölmüyor.
- **Geneformer:** Genleri medyan ölçekli ifade değerlerine göre sıralıyor; ana temsil bilgisi genlerin sıralı dizisi.

Bu dönüşümler rastgele seçilmedi; modellerin resmi kodlarında tarif edilen giriş biçimlerine dayanıyor.

## CLS belirteci ne işe yarıyor?

`<cls>`, model tarafından tanınan özel bir işarettir; gerçek bir gen değildir. scGPT ve Geneformer gibi modellerde gen dizisinin başına eklenir. Transformer, gen belirteçlerini birbirleriyle ilişkili biçimde işler ve son katmanda CLS konumunda oluşan vektör hücre özeti olarak alınır. scGPT makalesi CLS konumundaki çıktıyı hücre temsili olarak açıklar. [scGPT makalesi](https://www.nature.com/articles/s41592-024-02201-0)

Basit benzetmeyle CLS, “bütün grubu özetle” diye konmuş bir başlık alanı gibidir. Model diğer gen belirteçlerini işlerken bu alanın temsilini de günceller. Her modelde CLS bulunmaz veya kullanılmaz; bizim scBERT hücre vektörümüz gen vektörlerinin ortalamasından geldi.

## Hücre tipi tahmini nasıl yapıldı?

Hazır modeller bu çalışmada doğrudan “bu CD4 hücresidir” diye etiket üretmedi. Önce her modelden hücre vektörü aldık, sonra bütün yöntemlere aynı **5 en yakın komşu (5-NN)** sınıflandırmasını uyguladık:

1. Sınanacak hücrenin vektörünü aldık.
2. Eğitim hücrelerinin vektörlerine kosinüs uzaklığıyla ne kadar benzediğini hesapladık.
3. En yakın beş hücrenin bilinen hücre tipi etiketlerini inceledik.
4. Yakın komşuların oylarıyla tahmin yaptık; daha yakın komşunun oyu daha ağırlıklıydı.

Hücre tipi etiketleri embedding çıkarılırken derin modellere verilmedi. Etiketler, k-NN yöntemini eğitim örneklerinde kurmak ve tahminleri değerlendirmek için kullanıldı.

Rastgele hücre bölmesi yapsaydık, aynı donörden hücreler hem eğitim hem testte yer alabilirdi. Donöre özgü ölçüm örüntüleri sonucu olduğundan iyi gösterebilirdi. Bu nedenle **leave-one-donor-out** kullandık: her turda bir donörün bütün hücreleri testte kaldı, diğer yedi donör eğitimde kullanıldı. Sekiz turun sonunda 2.000 hücrenin her biri, kendi donörü eğitimde yokken bir kez sınandı.

## Ham sayım taban çizgisi

Ön eğitimli modellerin katkısını görmek için daha basit bir yöntem de ekledik:

1. Ham sayımları hücre başına 10.000'e normalize ettik.
2. `log1p` dönüşümü uyguladık.
3. SVD ile 50 bileşene indirdik.
4. Aynı 5-NN sınıflandırmasını kullandık.

SVD, binlerce gen sütunundaki değişimi daha az sayıda birleşik özellikte özetler. Her donör turunda SVD yalnız eğitim donörlerine uyduruldu. Bu taban çizgisi foundation model değil; klasik makine öğrenmesi/istatistiksel bir karşılaştırmadır.

## Başarı ölçütleri

| Ölçüt | Anlamı |
|---|---|
| **Doğruluk (accuracy)** | Tüm sınama hücrelerinin ne kadarı doğru tahmin edildi? |
| **Kesinlik (precision)** | Model belirli bir hücre tipi dediğinde, tahminlerinin ne kadarı doğru? |
| **Duyarlılık (recall)** | Gerçekten o hücre tipi olanların ne kadarını model buldu? |
| **F1** | Kesinlik ve duyarlılığı birlikte özetler. Formülü `2 × kesinlik × duyarlılık / (kesinlik + duyarlılık)` şeklindedir. Biri düşükse F1 düşer. |
| **Makro F1** | Her hücre tipi için F1 hesaplanır ve yedi sınıf eşit ağırlıkla ortalanır. Çok sayıdaki CD4 sınıfı az sayıdaki dendritik sınıfı gölgelemez. |
| **Dengeli doğruluk** | Her sınıfın duyarlılığı eşit ağırlıkla ortalanır. |

F1 ve makro ortalama tanımları [scikit-learn belgesinde](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html) açıklanır. Örnekte CD4 T hücresi 916, dendritik hücre 42 olduğu için yalnızca genel doğruluğa bakmak yeterli değildir.

## Sonuçlar

| Yöntem | Doğruluk | Makro F1 | Dengeli doğruluk |
|---|---:|---:|---:|
| Ham sayım + 50 bileşenli SVD | 93,05% | 86,37% | 83,83% |
| scGPT | 94,15% | 89,50% | 86,99% |
| Geneformer V2 104M | 93,95% | 88,81% | 86,99% |
| **scFoundation** | **96,65%** | **93,95%** | **92,79%** |
| scBERT — tüm genlerin ortalaması | 62,00% | 40,36% | 38,85% |
| scBERT — tespit edilen genlerin ortalaması | 69,55% | 46,70% | 44,55% |
| scBERT — gen vektörlerinin maksimumu | 61,15% | 38,98% | 37,20% |

### Hücre tipi başına F1

| Hücre tipi | Sayı | Ham sayım + SVD | scGPT | Geneformer | scFoundation | scBERT, tüm gen ortalaması |
|---|---:|---:|---:|---:|---:|---:|
| B hücresi | 215 | 0,9884 | 0,9813 | 0,9907 | 0,9907 | 0,2130 |
| CD14+ monosit | 466 | 0,9799 | 0,9747 | 0,9789 | 0,9852 | 0,7650 |
| CD4 T hücresi | 916 | 0,9670 | 0,9597 | 0,9640 | 0,9809 | 0,7401 |
| CD8 T hücresi | 132 | 0,6077 | 0,6667 | 0,5926 | 0,8289 | 0,1250 |
| Dendritik hücre | 42 | 0,8462 | 0,8378 | 0,9114 | 0,9091 | 0,4474 |
| FCGR3A+ monosit | 89 | 0,9591 | 0,9240 | 0,9222 | 0,9595 | 0,2313 |
| NK hücresi | 140 | 0,6979 | 0,9209 | 0,8571 | 0,9225 | 0,3030 |

### Sonuçları nasıl yorumlamalıyız?

- **scFoundation bu deneyde en yüksek puanları aldı.** Ham sayım taban çizgisine göre doğruluk 3,60 yüzde puanı ve makro F1 7,58 yüzde puanı daha yüksekti. Bu sette CD8 T hücreleri için de diğer yöntemlerden daha yüksek F1 elde etti.
- **scGPT ve Geneformer ham sayım taban çizgisinin biraz üzerinde kaldı.** Bu veri ve sabit k-NN yöntemi için temsilleri faydalı görünüyor; fark scFoundation kadar belirgin değil.
- **Ham sayım + SVD de güçlü sonuç verdi.** Bu veri setindeki seçili hücre tipleri temel gen ifade örüntülerinden de ayrılabiliyor. Foundation model kullanımı her koşulda büyük fark yaratır varsayımıyla hareket etmemeliyiz.
- **scBERT sonucu havuzlama yöntemine duyarlıydı.** Tespit edilen genlerin ortalaması daha iyi sonuç verdi. Buna rağmen puanları diğer yöntemlerden düşüktü. Bu testte scBERT'in kendi ince ayarlanmış hücre tipi sınıflandırıcısı kullanılmadı; sonuç resmi akışının başarısıyla aynı şey değildir.

## Bu çalışma projemiz için neden önemli?

1. **Model seçimine ölçülebilir dayanak sağlar.** Modelleri yalnızca tanıtımlarına göre değil, aynı hücrelerdeki performanslarına göre değerlendiriyoruz.
2. **Karşılaştırma koşullarını ortaklaştırır.** Hücre örneği, donör ayırımı, k-NN ve ölçütleri ortak tuttuk.
3. **Yeni donörlere genellemeyi sınar.** Tüm bir donörü testte tutmak, aynı donörün hücrelerinin eğitim ve testte karışmasını azaltır.
4. **Basit taban çizgisiyle ek katkıyı ölçer.** Bir modelin yüksek puanı, klasik yönteme göre ne kattığıyla birlikte değerlendirilir.
5. **Sonraki denemeleri yönlendirir.** scFoundation ayrıntılı doğrulamaya değer adaydır; scBERT için resmi sınıflandırıcı akışını ayrıca denemek gerekir. Modellerin ön eğitim verilerinde Kang verisiyle örtüşme olup olmadığı kontrol edilmelidir.

## Sınırlamalar

- Bu, Kang verisinin 24.673 hücresinden seçilmiş tek bir 2.000 hücrelik örnekle yapılan keşif karşılaştırmasıdır. Tam veri setinde veya başka veri setlerinde aynı sıralama garanti değildir.
- Orantılı örnekleme donör ve hücre tipi etiketleri kullanılarak yapıldı. Bu etiketler embedding üretirken modellere verilmedi; ancak örnek seçimini ve sonuç değerlendirmesini etkiledi.
- Megakaryositler dışarıda bırakıldı: 132 hücrenin 111'i tek donörden geldiği için bu sınıfta donör dışarıda bırakmalı değerlendirme yapılamadı.
- Modellerin ön eğitim verilerinde Kang hücrelerinin veya aynı kaynak çalışmanın bulunup bulunmadığı denetlenmedi. Olası örtüşme test puanlarını iyimser gösterebilir.
- Model özel gen eşlemesi ve sayım dönüşümleri gerçek kullanım için gerekli olsa da karşılaştırma yalnız sinir ağı mimarilerini ölçmüyor; her modelin giriş hazırlama hattını da içeriyor.
- scBERT için kullanılan ortalama/maksimum havuzlama, resmi ince ayarlı sınıflandırıcı başlığının yerine geçen uyarlamalardır.
- Bu **füzyon deneyi değildir**. Füzyon, örneğin scGPT ve scFoundation vektörlerini birleştirip yeni temsili ayrıca sınamak olurdu; henüz yapılmadı.
- Başarı puanları, veri setindeki hücre tipi anotasyonlarının doğruluğuna bağlıdır; bu etiketleri değerlendirme referansı kabul ettik.

## Süre ve donanım notu

2.000 hücrede kaydedilen süreler scGPT için 709,92 sn CPU, Geneformer için 130,11 sn RTX 3050 Ti, scFoundation için 133,85 sn RTX 3050 Ti ve scBERT için 883,73 sn RTX 3050 Ti idi. Bunları doğrudan hız sıralaması olarak okumamak gerekir: scGPT sayacı model kurma/ağırlık yükleme adımlarını da kapsarken diğer betiklerin sayaç başlangıçları farklıydı; ayrıca scGPT CPU'da, diğer üç model GPU'da çalıştı.

## Üretilen dosyalar

- Ortak 2.000 hücrelik veri: [`../data/kang_benchmark_2000.h5ad`](../data/kang_benchmark_2000.h5ad)
- Hücre seçim manifestosu: [`kang_benchmark_2000_manifest.csv`](../work/kang_benchmark_2000_manifest.csv)
- Örnekleme ve donör dağılımı: [`kang_benchmark_2000_summary.json`](../work/kang_benchmark_2000_summary.json)
- Genel ve sınıf bazında ölçümler: [`benchmark_2000_donor_holdout_results.json`](../work/benchmark_2000_donor_holdout_results.json)
- Hücre bazında tahminler: [`benchmark_2000_donor_holdout_predictions.csv`](../work/benchmark_2000_donor_holdout_predictions.csv)
- scGPT embedding: [`scgpt_local_2000_embeddings.h5ad`](../work/scgpt_local_2000_embeddings.h5ad)
- Geneformer embedding: [`geneformer_local_2000_embeddings.h5ad`](../work/geneformer_local_2000_embeddings.h5ad)
- scFoundation embedding: [`scfoundation_local_2000_embeddings.h5ad`](../work/scfoundation_local_2000_embeddings.h5ad)
- scBERT embedding ve alternatif havuzlamalar: [`scbert_local_2000_embeddings.h5ad`](../work/scbert_local_2000_embeddings.h5ad)
- Örnekleme kodu: [`make_kang_benchmark_2000.py`](../work/make_kang_benchmark_2000.py)
- Değerlendirme kodu: [`evaluate_pilot.py`](../work/evaluate_pilot.py)

Özgün veri kaynağı: [Kang 2018 işlenmiş AnnData, Figshare dosyası 34464122](https://ndownloader.figshare.com/files/34464122). Örnekleme tohumu `20261110` olarak sabitlendi; kaynak veri ve HGNC eşleme dosyasının SHA-256 özetleri `kang_benchmark_2000_summary.json` içinde kayıtlıdır.
