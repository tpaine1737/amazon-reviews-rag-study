# AIMultiple RAG Assessment — Aşama 2 Veri Seçimi ve Hazırlama Karar Raporu

**Araştırma ve erişim tarihi:** 19 Ekim 2026, Europe/Istanbul  
**Araştırma kesim tarihi:** 19 Ekim 2026  
**Kapsam:** Veri seçimi, örnekleme, kalite denetimi tasarımı, preprocessing, metadata bağlantısı, kaynak kimliği ve corpus freeze.  
**Durum:** Araştırmaya dayalı öneri; veri üzerinde uygulanmış veya kullanıcı tarafından kabul edilip çalıştırılmış bir plan değildir.

Bu rapor, sağlanan **aimultiple-stage2-data-research-prompt(1).md**, bu görüşmedeki Aşama 1 karar raporu ve yeniden okunan [özgün assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) temelinde hazırlandı.

Araştırmada yalnız dokümanlar, makaleler, yayımlanmış şema örnekleri, resmî dosya listeleri ve loader kaynak metni incelendi. Veri arşivleri indirilmedi veya stream edilmedi; gerçek dataset kayıtları ve dataset viewer açılmadı. Örnekleme, audit, preprocessing, embedding, indeksleme veya deney yürütülmedi. Uygulama kodu, çalıştırma komutu veya nihai değerlendirme soruları bu raporun parçası değildir.

**Kanıt etiketleri:** “Doğrulandı” yayımlanmış kaynak bilgisini; “yayımlanmış örnek” dokümandaki örneği; “öneri” mühendislik kararını; **pending implementation** ise ancak gelecekte veri veya ortam üzerinde doğrulanabilecek koşulu ifade eder. Yayımlanmış istatistikler, gelecekte seçilecek corpus’un ölçülmüş sonuçları değildir.

## 1. Yönetici önerisi

**Önerim:** Belirtilen UCSD review–metadata dosya çiftini kullan; uygun kaynak review kayıtlarından tam kayıt byte eşitliğine dayalı duplicate temizliği sonrasında **25.000 review** seç. Bütün uygun adayları gören, sabit SHA-256 önceliğiyle sıralanan bir örneklem ve en fazla **5.000 sıralı rezerv** kullan. Metadata’yı seçimden sonra **parent_asin üzerinden left lookup/join** ile bağla. Canonical kaynakları iki JSONL dosyasında sakla; seçimi, dönüşümleri, bağlantıları ve dosya kimliklerini manifest ile dondur.

| Karar | Önerilen varsayılan |
|---|---|
| Release / kategori | Amazon Reviews 2023 / **Health_and_Personal_Care** |
| Ana review kaynağı | [Health_and_Personal_Care.jsonl.gz](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/review_categories/Health_and_Personal_Care.jsonl.gz) |
| Ana metadata kaynağı | [meta_Health_and_Personal_Care.jsonl.gz](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/meta_categories/meta_Health_and_Personal_Care.jsonl.gz) |
| Nihai hedef | Filtreleme ve exact-byte dedup sonrasında **25.000 uygun kaynak review kaydı** |
| Seçim birimi | Review kaydı; ürün, kullanıcı, metadata veya chunk değil |
| Örnekleme | Tüm uygun evrenden deterministik, sözde rastgele **hash sıralaması** |
| Seed / seçim sürümü | **42** / **aimultiple-stage2-review-sampling-v1** |
| Aday havuzu | En fazla **30.000**; ilk 25.000 ana, kalan en fazla 5.000 rezerv |
| Ürün başına cap | **Yok** |
| Rating / tarih / helpfulness kotası | **Yok**; dağılımlar raporlanacak |
| İngilizce filtresi | **Yok**; dil kapsamı denetlenecek, sonraki değerlendirme kapsamı açıklanacak |
| Metadata’sı olmayan review | Tut; missing-match durumunu işaretle |
| Join | **review.parent_asin = metadata.parent_asin**; review satırı çoğaltma yok |
| Preprocessing | Ham içerik korunur; ayrı, sınırlı ve izlenebilir normalize görünüm |
| Canonical format | **reviews.jsonl** ve **metadata.jsonl** |
| Kaynak kimliği | Açılmış kaynak akışı SHA-256’sı + fiziksel satır konumu + kaynak türü |
| Freeze | Seçilmiş kaynak üyeliği, canonical içerik, metadata bağlantıları ve politikalar birlikte sabit |
| Stage 2 uygulama payı | **75 dakika hedef, 90 dakika karar sınırı**; bütün assessment sekiz saat |

**Önemli sınır:** Exact-byte dedup, 25.000 kaydın gerçek dünyada birbirinden bağımsız 25.000 müşteri olayı olduğunu kanıtlamaz. Aynı yorumun farklı biçimde serialize edilmiş veya güncellenmiş kayıtları kalabilir. Bu basit politikanın kapsamı raporlanmalıdır.

Aşama 1’de önerilen LanceDB, BGE-base ve ayrı review/metadata dokümanları bu sözleşmeyle uyumludur. Bunları kullanıcı tarafından kabul edilmiş veya uygulanmış saymıyorum. Teknoloji seçimini yeniden açmayı gerektiren ölçülmüş bir veri sorunu henüz yok. Tek somut netleştirme, önceki reservoir önerisi yerine **sabit rezerv sırası ve yeniden seçim kolaylığı için hash sıralaması** kullanılmasıdır.

Bu örneklem, ürün yorumları üzerinde kanıta dayalı RAG araştırmasına hizmet eder. Tüm Amazon müşterilerini, güncel ürünleri veya kategori genelindeki şikâyet sıklığını temsil ettiği iddia edilmemelidir.

## 2. Gereksinim doğrulaması

Özgün Google Docs belgesi bu araştırmada doğrudan okunabildi. Çalışma özetindeki temel gereksinimlerle çelişki görülmedi; API yanıtı belge revision ID’si vermediği için belirli bir revision’a erişildiği ileri sürülmüyor. [Özgün assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing)

| Konu | Özgün belgede doğrulanan | Aşama 2 sonucu |
|---|---|---|
| Zaman | Tüm çalışma için sekiz saat | Veri hazırlama ayrı bir sekiz saatlik iş değil |
| Veri | Amazon Reviews 2023, Health & Personal Care; en az 25.000 review ve mevcut matching metadata | Belirtilen kategori ve kaynak çifti korunacak |
| Sampling / preprocessing | Seçimler açıklanmalı; kaynak kimlikleri korunmalı | Politika sürümü, reason kayıtları ve lineage gerekli |
| Corpus | Deneyler boyunca aynı corpus | Sessiz top-up, eleme veya düzeltme yapılmayacak |
| Baseline | Dense RAG ve aynı generator ile no-retrieval | Canonical veriye generated answer veya gold soru eklenmeyecek |
| Araç koşulları | Yerel ücretsiz açık kaynak vector DB, açık kaynak embedding, free-tier generator | Veri planı bu mimariyi gereksiz ek servis olmadan destekleyecek |
| Evaluation | En az 30 soru; tuning’den önce en az 10 dev / 20 test; reviews ve metadata gerektiren sorular | Kaynak türleri ve evidence span’leri korunacak; sorular şimdi yazılmayacak |
| Kalite boyutları | Retrieval, answer quality, grounding | Kaynak kanıtı ile sonradan türetilen metin ayrılacak |
| Araştırma | En az üç primary source; müdahaleden önce dört hipotez; iki bağlı deney | Corpus değişikliği deney etkisiyle karıştırılmayacak |
| İkinci deney | İlk açıklamayı alternatifinden ayıran takip testi; ikinci iyileştirme şart değil | Veri yalnız iyi sonuç veren örneklerle yeniden seçilmeyecek |
| Teslim | Kod, config, bağımlılıklar, talimatlar, evaluation/evidence/outputs, RESEARCH_LOG.md, REPORT.md, ZIP | Veri ve kaynak erişimi için yeniden oluşturma sözleşmesi gerekli |
| Metrik replay | Yeni generative çağrı olmadan saved output’tan tekrar hesaplama | Tam corpus rebuild ile offline metric replay farklı yollar olacak |

### Özgün koşul ile önerilen operasyonel yorum

Özgün belge “en az 25.000 review ingest et” diyor. **Filtreleme ve dedup sonrasında final corpus’ta en az 25.000 uygun review kalması**, bu raporun ihtiyatlı operasyonel yorumudur; belgenin birebir teknik tanımı gibi sunulmamalıdır.

Aşağıdakiler assessment’ın açık zorunlulukları değildir: tam 25.000 seçmek, seed 42, hash örnekleme, ürün başına cap koymamak, JSONL seçmek, belirli metadata coverage yüzdesi veya product-disjoint soru split’i. Bunlar bu rapordaki gerekçeli önerilerdir.

Aşama 1 raporu mevcut bağlamdır. Oradaki başlangıç chunk/k/embedding ayarları burada yeniden optimize edilmiyor; canonical sözleşme farklı downstream temsil biçimlerini destekleyecek şekilde tasarlanıyor.

## 3. Kaynak envanteri ve şema bulguları

### 3.1. Ana kaynak envanteri

Bütün doküman erişimleri **19 Ekim 2026** tarihinde yapıldı. “Güncelleme tarihi bilinmiyor” ifadesi, erişim gününün yayın tarihi gibi kullanılmadığını gösterir. Kaynakların tam tamamlayıcı listesi Bölüm 13’tedir.

| Kaynak / URL | Rol ve otorite | Yayın / güncelleme bilgisi | Doğrulama sınırı |
|---|---|---|---|
| [Özgün assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) | Görev sahibi; gereksinimler | Belge tarihi/revision belirtilmedi | Metin doğrudan okundu |
| [Amazon Reviews’23 ana dokümanı](https://amazon-reviews-2023.github.io/) | McAuley Lab; kimlik, istatistik, alan sözlüğü | Sayfada ©2024; güvenilir son güncelleme tarihi değil | Kategori arşivinin gerçek satırlarını doğrulamaz |
| [Native JSON örnekleri](https://amazon-reviews-2023.github.io/data_loading/jsonl.html) | Yazarların raw-format açıklaması | Sayfada ©2024; son güncelleme belirsiz | Yayımlanmış All_Beauty örneği, bizim kategori audit’i değil |
| [Hugging Face yükleme örnekleri](https://amazon-reviews-2023.github.io/data_loading/huggingface.html) | Yazarların loader arayüzü açıklaması | Sayfada ©2024; son güncelleme belirsiz | Güncel runtime’da çalıştırılmış sayılmaz |
| [Resmî HF README](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/raw/main/README.md) | McAuley-Lab hesabı; dağıtım ve config bilgisi | Repo geçmişi 2024 yayım olayları içeriyor; main hareketli | Örnekler, raw dosyalar ve Parquet config’leri aynı şey değil |
| [Resmî loader kaynağı](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/blob/main/Amazon-Reviews-2023.py) | Yazarların yayımladığı dönüştürme mantığı | Dosya adı için 6 Mart 2024 geçmiş kaydı; main hareketli | Kaynak metni okundu; loader çalıştırılmadı |
| [Review dosya listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/review_categories) | Resmî mirror dosya metadata’sı | İlk yayın geçmişi 2024; görüntülenen durum 19 Ekim 2026 | Dosya içeriği ve aktarım denenmedi |
| [Metadata dosya listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/meta_categories) | Resmî mirror dosya metadata’sı | Kategorize metadata geçmişinde Şubat 2024 kayıtları | Yerel arşivle byte eşitliği bilinmiyor |
| [BLaIR makalesi](https://arxiv.org/abs/2403.03952v2) | Dataset yazarları; araştırma bağlamı | v1: 6 Mart 2024; v2: 20 Nisan 2026 | Makale tarihi review’lerin tarihini değiştirmez |
| [Dataset lisansı tartışması](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/discussions/1) | McAuley-Lab organizasyon yazarının açıklaması | 8 Mart ve 8 Aralık 2024 tarihli yanıtlar | Genel yeniden dağıtım lisansı sağlamıyor |
| [Resmî repository](https://github.com/hyp1231/AmazonReviews2023) | İşleme scriptleri ve BLaIR kodu | Main hareketli; erişim tarihi kayıtlı | Kodun lisansı ham review metninin lisansı değil |

Yukarıda verilen iki **mcauleylab.ucsd.edu .jsonl.gz** URL’si gelecekteki ana veri girdileridir. Bu araştırmada arşivlere istek yapılmadığından erişilebilirlikleri, redirect zincirleri, boyutları ve checksum’ları test edilmiş değildir.

### 3.2. Release, kategori, büyüklük ve zaman kapsamı

Resmî tabloda Health_and_Personal_Care için yayımlanan yuvarlanmış sayılar:

| Yayımlanmış ölçü | Değer | Nasıl okunmalı? |
|---|---:|---|
| Kullanıcı | 461,7 bin | Seçilecek örneklemin kullanıcı sayısı değil |
| Ürün/item | 60,3 bin | Review’lerden sayılmış; metadata satır sayısı değil |
| Rating/review | 494,1 bin | Final uygun kayıt sayımız değil |
| Review tokenı | 23,9 milyon | Dokümanın tokenizer tanımına bağlı; byte sayısı değil |
| Metadata tokenı | 40,3 milyon | Metadata sözlüklerinin metinleştirilmesine dayalı; byte sayısı değil |

Yazarlar bazı ürünlerin metadata’sının bulunmadığını açıkça belirtiyor. Release’in genel zaman aralığı **Mayıs 1996–Eylül 2023**; Health_and_Personal_Care alt kümesinin gerçek minimum/maksimum tarihi henüz bilinmiyor. Health_and_Household ve Beauty_and_Personal_Care farklı kategoriler. [Resmî istatistikler](https://amazon-reviews-2023.github.io/)

HF dosya listelerinde ilgili **açılmış JSONL mirror nesneleri** yaklaşık **227 MB review** ve **118 MB metadata** olarak görünüyor. Bunlar istenen gzip arşivlerinin transfer boyutları veya yerel dosyaların ölçülmüş boyutları değildir. [Review listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/review_categories), [metadata listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/meta_categories)

2026 tarihli araştırma, veri setini güncel bir 2026 ürün/yorum koleksiyonuna dönüştürmez. Fiyatlar, ürün açıklamaları ve aggregate rating değerleri tarihsel kaynak beyanları olarak kullanılmalıdır.

### 3.3. Dokümantasyon çelişkileri ve giriş yolu kararı

| Konu | Yayımlanmış bulgular | Gelecekteki karar kuralı |
|---|---|---|
| Zaman alanı | Ana sayfa Quick Start: **sort_timestamp**; alan sözlüğü ve native/HF örnekleri: **timestamp** | İkisini ham içerikte koru; dosyada hangi alanın kullanıldığını denetle. Eşitlik doğrulanmadan alias kabul etme |
| Helpfulness | Ana örnek: **helpful_votes**; diğer sözlük/örnekler: **helpful_vote** | Canonical değer ve kaynak alan adı ayrı; birlikte bulunup farklıysa conflict |
| Zaman birimi | Sözlük Unix time diyor; örnek sayılar milisaniyeyle uyumlu | Milisaniye ön beklenti; basamak sayısı tek başına birim doğrulaması değil |
| details | Native örnekte object; HF örneğinde JSON içeren string | Gerçek raw tipi doğrula; otomatik ikinci parse yalnız belgelenmiş dönüşümle |
| price | Native null/number; HF örneğinde **"None"** string’i de var | Null ile string’i eşitlemeden raw değeri koru; açık sentinel dönüşümü kaydet |
| Media | Native list-of-objects; HF örneğinde dict-of-lists görünebiliyor | Kaynak formatı ile loader sunumunu karıştırma |
| Ek alanlar | Loader bazı eksik optional alanları null ile dolduruyor | “Kaynakta yok” ile “loader null ekledi” ayrımını koru |

Bu karşılaştırma [ana doküman](https://amazon-reviews-2023.github.io/), [native örnekler](https://amazon-reviews-2023.github.io/data_loading/jsonl.html) ve [HF örnekleri](https://amazon-reviews-2023.github.io/data_loading/huggingface.html) arasındadır. Örnekler gerçek Health_and_Personal_Care arşivinin şemasını ispatlamaz.

Yayımlanmış loader; metadata details/price alanlarını dönüştürüyor, bazı optional üyeleri ekliyor ve geniş bir exception yakalayıcısıyla başarısız kayıtları atlayabiliyor. Bu nedenle raw arşiv ve loader çıktısı aynı satır kimliğine veya aynı kayıt sayısına sahip varsayılmamalı. [Loader kaynağı](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/blob/main/Amazon-Reviews-2023.py)

Erişim tarihinde HF README’nin config metadata’sı dokuz metadata Parquet yapılandırması gösterirken eski loader daha geniş raw config’ler içeriyor; bu YAML listesinde Health_and_Personal_Care yok. Raw JSONL dosyaları ise listede mevcut. Bu bulgu, resmî örneklerin güncel bir datasets kurulumunda çalıştırıldığını ileri sürmemeyi gerektiriyor. [Resmî README](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/raw/main/README.md)

**Ana karar:** Doğrudan verilen raw JSONL.gz kaynakları üzerinden, satır kaybını görünür tutan bir gelecekteki okuma prosedürü. Hazır recommendation split’i veya otomatik dönüştürülmüş dataset görünümü kullanılmasın.

Resmî README bugün aynı kategori dosyalarını başka bir UCSD host’unda da bağlıyor:

- [UCSD datarepo review adresi](https://datarepo.eng.ucsd.edu/mcauley_group/data/amazon_2023/raw/review_categories/Health_and_Personal_Care.jsonl.gz)
- [UCSD datarepo metadata adresi](https://datarepo.eng.ucsd.edu/mcauley_group/data/amazon_2023/raw/meta_categories/meta_Health_and_Personal_Care.jsonl.gz)

Bunlar **belgelenmiş alternatif adreslerdir; bu araştırmada çalışır veya byte bakımından eşdeğer diye doğrulanmadılar**. Gelecekte fallback gerekirse kaynak URL, redirect/provenance ve dosya kimliği açıkça kaydedilmeli; önceden frozen kaynakla eşitlik hash üzerinden kontrol edilmelidir. İki dosyayı da içeren ortak HF revision seçilmeden yalnız review ekleme commit’i pinlenmemelidir.

### 3.4. Geçici review alan sözlüğü

Türler yayımlanmış sözlüğe/örneklere dayanır; gerçek arşiv doğrulaması **pending implementation**. Konumlar: **R** = retrieval metninde kullanılabilir; **F** = typed metadata/filtre ve audit; **P** = provenance veya ham saklama. F etiketi, baseline’da otomatik filtre uygulanacağı anlamına gelmez.

| Alan | Belgelenmiş anlam / beklenen tip | Kullanım ve konum | Null / hata politikası |
|---|---|---|---|
| rating | Review puanı; number, 1–5 | **F**, gerektiğinde açık “review rating” etiketiyle **R** | Eksik/invalid ayrı; 0’a doldurma yok; kullanılabilir review metni sırf bu yüzden silinmez |
| title | Review başlığı; string | **R**; body’den ayrı field path | Boş olabilir; body yeterliyse tut |
| text | Review gövdesi; string | **R**, tam kaynak kanıtı | Body boş, title anlamlıysa title-only olarak tut; ikisi de kullanılamazsa dışla |
| asin | Review’deki ürün/varyant ID’si; string | **F + P**, gerekirse kimlik etiketi | Yoksa variant_unknown; parent_asin’den kopyalama yok |
| parent_asin | Parent ürün ID’si; string | **F + P**, join ve ürün kapsamı | Eksik/boş/kullanılamaz tip, ana plana göre kayıt karantinası/uygunluk dışı |
| user_id | Reviewer ID’si; string | **P**, gerekirse yerel bağımsızlık denetimi | Eksikliği işaretle; sahte kullanıcı ID’si üretme; hosted prompt’a koyma |
| timestamp | Review zamanı; integer Unix time | **F + P**, birim doğrulanırsa tarih etiketiyle **R** | Ham değer + alan adı + birim durumu; invalid değer tarih sorusuna kanıt olmaz |
| sort_timestamp | Bir yayımlanmış örnekte görülen zaman alanı | **P**, doğrulanmış mapping sonrası **F** | timestamp ile eşdeğerliği varsayılmayacak |
| verified_purchase | Satın alım doğrulama durumu; Boolean | **F**, açıkça gerektiğinde **R** | Eksik değer false değildir; string/number körlemesine bool’a çevrilmez |
| helpful_vote / helpful_votes | Helpfulness sayacı; integer beklentisi | **F + P** | Eksik ile 0 ayrı; negatif/uyumsuz tip invalid; alias kuralı bekliyor |
| images | Kullanıcı medyası; structured list | URL/alanları **P**; görsel kanıt olarak **R** değil | Absent/null/empty ayrımı korunur; medya indirilmez |

Review alanlarının anlamları için [resmî sözlük](https://amazon-reviews-2023.github.io/#data-fields), temsil örnekleri için [native JSON açıklaması](https://amazon-reviews-2023.github.io/data_loading/jsonl.html) temel alındı.

Dokümanda evrensel bir native **review_id** garantisi yok. Yeni kaynak kimliği eklemek gerekli; bu kimlik Amazon’un kendi review ID’si gibi sunulmayacak. Alanları belgedekinden daha katı bir şemaya zorlayıp sessiz kayıp yaratmamak gerekir.

### 3.5. Geçici metadata alan sözlüğü

| Alan | Belgelenmiş anlam / beklenen tip | Kullanım ve konum | Null / hata politikası |
|---|---|---|---|
| parent_asin | Parent ürün kimliği; string | **F + P**, zorunlu eşleme | Kullanılamaz key, metadata karantinası; key uydurma yok |
| title | Ürün adı; string | **R**, ayrı metadata kaynağı | Eksikliği işaretle; başka üründen başlık doldurma yok |
| main_category | Ana domain; string | **F**, gerektiğinde **R** | Dosya kategorisinden ayrı sakla; uyumsuzluk otomatik kategori değişimi değil |
| categories | Hiyerarşik kategori listesi | **F + R** | Liste sırası korunur; boş liste “ürünsüz” demek değil |
| features | Özellik maddeleri; list | **R**, öğe bazında kaynak konumu | Boş olabilir; ürün hakkında sentetik özellik üretme yok |
| description | Açıklama parçaları; list | **R**, öğe sırası korunur | Eksik/empty ayrımı; uzunluk nedeniyle canonical kayıp yok |
| details | Ürün özellikleri; object | Seçili etiketli alanlar **R**; tamamı **P** | Beklenmeyen tip ham saklanır; parse kuralı açık; genel string’e körlemesine indirgeme yok |
| store | Mağaza adı; string | Etiketli **R/F** | **Brand yerine kullanılmaz** |
| details içindeki Brand vb. | Yalnız gerçekten varsa markaya ilişkin kaynak alanı | Alan path’iyle **R/F** | Güvenilir top-level brand varmış gibi varsayma; store’dan türetme yok |
| price | Crawl anındaki USD fiyatı olarak belgelenmiş number | Tarihsel kapsam etiketiyle **R/F** | Raw gösterim korunur; null/"None"/aralık/invalid ayrı; güncel fiyat sayılmaz |
| average_rating | Ürün sayfasındaki aggregate rating; number | **R/F**, metadata aggregate etiketi | Seçilmiş review ortalamasıyla doldurma/değiştirme yok |
| rating_number | Ürün sayfasındaki rating sayısı; integer | **R/F**, kaynak popülasyonu belirtilir | Yerel örneklem review sayısı değil |
| images | Ürün medyası; structured list | Referansları **P** | Görsel içeriği okunmuş sayılmaz |
| videos | Video metadata’sı; list | Referansları **P** | Video indirme/yorumlama yok; varsa media user_id prompt’a girmez |
| bought_together | Kaynakta önerilen bundle/ilişki; list/null | **P**, başlangıç retrieval metninin dışında | Birlikte satın alma olayı veya nedensel ilişki diye yorumlama yok |

Kaynak: [metadata sözlüğü](https://amazon-reviews-2023.github.io/#for-item-metadata) ve [native metadata örneği](https://amazon-reviews-2023.github.io/data_loading/jsonl.html). Buradaki **R/F/P yerleştirmeleri ve null politikaları öneridir**.

Resmî sözlük price için USD der; bunu belgesel currency bilgisi olarak kaydet. Bir değerde başka para birimi, aralık veya belirsiz birim varsa sessiz sayı/kur dönüşümü yapma. Metadata’ya review timestamp’ini crawl tarihi diye ekleme; böyle bir eşzamanlılık belgelenmiyor.

### 3.6. Kullanım koşulları ve attribution

Resmî repository’nin MIT metni yazılım ve beraberindeki dokümantasyonu kapsıyor. McAuley-Lab yazarı, 8 Mart 2024 açıklamasında dataset’e lisans atayacak konumda olmadıklarını ve veriyi öncelikle araştırma için sunduklarını belirtiyor. Sonraki tez kullanımı yanıtı genel raw-data redistribution lisansı değildir. **Ham Amazon Reviews 2023 verisini MIT/CC lisanslı diye etiketlemiyorum.** [Kod lisansı](https://github.com/hyp1231/AmazonReviews2023/blob/main/LICENSE), [yazar açıklaması](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/discussions/1)

Öneri: kaynak URL’lerini, McAuley Lab atfını, ilgili makaleyi, erişim tarihini ve yapılan dönüşümleri kaydet. Public GitHub’a raw arşivleri veya 25.000 yorumluk corpus kopyasını varsayılan olarak ekleme. Kaynak kanıtı içeren assessment ZIP’i ile corpus rebuild yolunun nasıl birlikte düzenleneceği Bölüm 8’de açıklanıyor; özel ZIP veya kısa alıntı olmasının tek başına genel izin yarattığı varsayılmıyor.

## 4. Karar matrisi

Assessment’a uyum **hard gate** olarak ele alındı. Zaman/sadelik, kanıt kapsamı, tekrar üretim ve kaynak tüketimi karşılaştırıldı; ölçülmemiş seçeneklere ondalıklı puanlar verilmedi. Güven düzeyi kararın savunulabilirliğini gösterir; verinin henüz ölçülmemiş kalitesini göstermez.

| Karar | Ana öneri ve alternatifler | Gerekçe / trade-off | Güven | Fallback tetikleyicisi ve yolu | Gelecekte kabul kontrolü |
|---|---|---|---|---|---|
| Kaynak | Verilen raw UCSD çifti; alternatif resmî UCSD adresi/HF raw mirror | Kaynak anlamını ve alanları korur; loader’ın sessiz dönüşümleri yok | Yüksek, erişim koşullu | Ana adres erişilemiyorsa belgelenmiş resmî alternatif; eşdeğerlik belirsizse sessiz geçiş yok | Aynı release/kategori; actual URL ve source identity kayıtlı |
| Nihai sayı | **25.000**; alternatif 30.000 veya 50.000 | Minimumu karşılar, sonraki araştırmaya süre bırakır | Yüksek | Uygun evren <25.000 ise kaynak/parser/politika hatası araştırılır; minimum düşürülmez | Final uygun kayıt ≥25.000; chunk’lar sayılmamış |
| Seçim algoritması | **Hash sıralaması**; reservoir geçerli alternatif | Sıralı rezerv ve tekrarlanabilir üyelik; hash davranışı varsayımı açıklanır | Yüksek | Hash sözleşmesi güvenilir uygulanamıyorsa freeze öncesi sabit akışlı reservoir | Aynı kaynak/politika aynı seçimi verir; seçilmiş liste korunur |
| Ürün ve rating dağılımı | **Cap/kota yok**; alternatif product-first veya stratified | Review ağırlıklı evreni korur; ürünlere eşit temsil vermez | Orta–yüksek | Kaynak yapısı gerekli kanıt türlerini desteklemiyorsa yeni örneklem tasarımı ayrı karardır | Kapsam/derinlik ve yoğunlaşma raporu; model sonuçlarına göre seçim yapılmamış |
| Duplicate | **Tam kayıt byte eşitliği**; alternatif semantic/near-duplicate | En az yanlış birleştirme; biçim değiştirmiş kopyalar kalabilir | Yüksek | Aynı olayın farklı sürümleri belirginleşirse daha geniş kural ayrı sürümde | Full-record bytes doğrulanmış; alias listesi ve removal nedeni mevcut |
| Metadata | **Seçim sonrası left lookup**; inner join alternatif | Metadata’sız review’leri görünür tutar; birleşik sorularda kanıt eksikliği kalabilir | Yüksek | Kaynak/parsing hatası varsa düzelt; gerçek eksiklikse corpus’u gizlice değiştirme | Review sayısı değişmez; review/product coverage ayrı |
| Preprocessing | **Minimal, hamı koruyan**; alternatif agresif temizlik/çeviri/LLM rewrite | Anlam ve citation izini korur; bazı gürültüler kalır | Yüksek | Sistematik markup/encoding sorunu doğrulanırsa tek ek kural ve sürüm | Kaynak/normalize metin bağlantısı; negation/sayı/birim korunmuş |
| Dil | **Otomatik English-only eleme yok** | Yanlış kısa-metin tespitinden kaçınır; English encoder’ın kapsam sınırı kalır | Orta | Kanıtın dili değerlendirme kapsamıyla uyuşmazsa sonraki temsil/model kararı gözden geçirilir | Denetlenen örneklem ve unknown dil sınıfı ayrı; dil varsayımı gizlenmemiş |
| Canonical depolama | **JSONL**; Parquet/SQLite alternatif | Nested kaynak yapısı, okunabilirlik ve az bağımlılık | Yüksek | Ölçülmüş bellek/lookup sorunu varsa SQLite çalışma alanı veya Parquet türevi | Tek canonical kaynak; typed status ve deterministik serialization |
| Kimlik / freeze | **Stream hash + locator; manifest** | Kaynağa kesin dönüş; upstream değişince yeni kimlik gerekir | Yüksek | Kaynak değişirse açık yeni sürüm; eski run’larla sessiz eşleme yok | ID collision yok, bütün atıflar çözülüyor, run manifest’i eşleşiyor |
| Paylaşım | **Rebuild manifest’i + gerekli saved evidence/output** | Ham corpus’un açık dağıtım iznini varsaymaz | Koşullu | Kanıt paylaşım kapsamı belirsizse teslim kapsamı netleştirilir | Zorunlu source evidence eksiltilerek tamamlandı denmemiş |

### Sampling seçeneklerinin anlamı

| Politika | Dahil edilme mantığı | Güçlü taraf | Bias / maliyet | Tercih |
|---|---|---|---|---|
| İlk N uygun review | Dosyada önce gelenler | Hızlı geçici smoke | Tam kategori taranmaz; dosya sırası bias’ı | Final corpus için seçilmez |
| Review düzeyinde reservoir | İdeal rastgele seçim altında her uygun review’e eşit şans | Tek geçiş; evren büyüklüğü önceden gerekmiyor | Akış sırası, RNG ve replacement ayrıntıları tekrarı etkiler | Geçerli fallback |
| Review düzeyinde hash sırası | Her uygun tam kayda sabit sözde rastgele öncelik | Aynı bytes için sıradan bağımsız üyelik; rezerv açık | Hash varsayımı ve exact byte tanımı kaydedilmeli | **Ana seçim** |
| Önce ürün, sonra review | Ürün ve ürün içi aşamalı seçim | Ürün kapsamı/derinliği yönetilebilir | Review dahil edilme olasılıkları değişir; daha fazla kural | İlk baseline’da seçilmez |
| Rating/yıl gibi stratification | Önceden belirlenmiş katman oranları | Nadir durumları artırabilir | Doğal prevalence değişebilir; küçük hücreler ek iş | Corpus yerine değerlendirme kapsamı planında düşün |
| Cap’li hybrid | Ürün başına sınırlı review + top-up | Büyük ürün yoğunlaşmasını azaltabilir | Örneklemin hedefi değişir; cap için veri gerekçesi yok | Ölçülmüş gerekçe olmadan eklenmez |

Reservoir yaklaşımının temel dayanağı [Vitter, 1985](https://www.cs.umd.edu/~samir/498/vitter.pdf); küçük hash değerleriyle seçim için ilgili temel kaynak [Thorup, 2013](https://arxiv.org/abs/1303.5479). Bu kaynaklar, bu veri üzerinde kalite veya temsil başarısı ölçmüş değildir. Önerilen SHA-256 düzeni, makaledeki bütün olasılıksal garantilerin birebir uygulanması veya ağırlıklı priority sampling implementasyonu olarak sunulmamalıdır.

## 5. Örnekleme spesifikasyonu

### 5.1. Amaç ve aday evren

Aday evren, **sabitlenen Health_and_Personal_Care review arşivinin tamamındaki**, aşağıdaki uygunluk kurallarını sağlayan kaynak kayıtlardır. Metadata, review seçiminden sonra bağlanır. Rating, tarih, dil, verified purchase, helpfulness veya gelecekteki test sorusuna uygunluk seçim olasılığını değiştirmez.

| Kontrol | Önerilen karar |
|---|---|
| Okunabilir UTF-8 ve geçerli JSON object | Zorunlu; sessiz decoding replacement veya parse atlama yok |
| Kullanılabilir parent_asin | Zorunlu; nonempty string ve belirsiz kontrol/boşluk içermeyen kaynak anahtarı |
| Review title veya body | En az biri string ve minimal normalize görünümde boş olmayan review metni |
| asin | Eksik olabilir; variant_unknown flag’i |
| user_id | Eksik olabilir; provenance eksikliği flag’i |
| Rating / timestamp / helpfulness | Optional typed alan; hatası tek başına metin kaydını elemez |
| Exact duplicate | Byte-eşit tam kaynak kaydı tek temsilciye indirilir |
| Metadata eşleşmesi | Uygunluk koşulu değil |
| Olumsuz/çok kısa/uzun/az helpful review | Başlı başına dışlama nedeni değil |

Sadece rating’i olan, review title/body’si kullanılamayan bir kayıt text RAG corpus’una sayılmaz. “Great” gibi kısa ama gerçek bir review metni ise keyfi uzunluk eşiğiyle elenmez. Title-only review tutulur ve body varmış gibi gösterilmez.

Parent ID zorunluluğu, ürün odaklı eşleme yapabilmek için seçilmiş bir mühendislik filtresidir. Parent ID’si bozuk kayıtların içerik dağılımı farklı olabilir; gelecekte kaç kayıt etkilediği açıklanmalıdır. ID’lere körlemesine uppercase/trim uygulamak yerine beklenmeyen biçim flag’lenir; belgelenmemiş biçim kuralıyla geçerli ID’ler topluca elenmez.

### 5.2. Mantıksal işlem sırası

Gelecekteki prosedür aşağıdaki sırayı korumalıdır:

1. Kaynak dosya çifti, gerçek aktarım adresleri ve arşiv byte kimlikleri kayıt altına alınır.
2. Review kaynağı baştan sona okunur; açılmış byte akışı ve **temizlik öncesi fiziksel satır konumu** korunur.
3. Parse/alan durumu ve minimal metin uygunluğu kontrol edilir; her dışlamanın ana nedeni kaydedilir.
4. Tam kaynak kayıtları exact-byte kurala göre tekilleştirilir; seçilecek evren uygun ve unique-source-record havuzudur.
5. Her uygun benzersiz kayda aynı tanımla sampling priority verilir; en düşük en fazla 30.000 öncelik tutulur.
6. İlk 25.000 ana kayıt ve varsa kalan rezerv ayrılır; reserve kayıtları deney corpus’una dahil sayılmaz.
7. Seçilmiş parent kümesi için metadata kaynağı taranır; bütün uygun matching metadata kayıtları ve varsa çelişkiler korunur.
8. Canonical görünüm, linkler ve gelecekteki audit çıktıları tamamlanır; sayılar uzlaştırılır.
9. Gerekirse yalnız önceden tanımlanmış uygunluk hataları için deterministic top-up uygulanır.
10. Bütün hard gate’ler geçince corpus dondurulur; final soru seti/tuning bundan sonra başlar.

Fiziksel implementasyon bu adımların bir kısmını aynı scan’e sığdırabilir. Mantıksal olarak **önce ham 25.000 satır seçip sonra eksikleri rastgele tamamlamak** bu sözleşmeyi karşılamaz.

### 5.3. Hash sırasının kesin tanımı

Bu bölüm bir uygulama talimatı sözleşmesidir; kod veya çalıştırılmış algoritma değildir.

| Unsur | Önerilen tanım |
|---|---|
| Raw-record fingerprint girdisi | Orijinal UTF-8 fiziksel JSON satırının bytes’ı; **yalnız varsa son LF veya CRLF çıkarılır** |
| Korunacak bytes | JSON içindeki/çevresindeki diğer whitespace, anahtar sırası, sayı gösterimi, Unicode escape gösterimi ve bütün alanlar |
| Raw fingerprint | SHA-256, tam 256 bit |
| Sampling namespace | **aimultiple-stage2-review-sampling-v1** |
| Seed | ASCII decimal **42** |
| Priority girdisi | Namespace, tam kategori adı, seed ve raw fingerprint’in 64 karakter küçük harf hex gösterimi; bu sırada, aralarında bir LF ve sonunda LF |
| Priority digest | SHA-256; tam 64 karakter küçük harf hex değerine göre artan lexicographic sıra |
| Tie-break | Önce raw fingerprint; farklı fingerprint’ler eşit priority alırsa deterministik ikincil sıra |
| Gerçek collision | Aynı raw fingerprint altında farklı bytes varsa duplicate kabul edilmez; **hard failure** |
| Duplicate temsilcisi | Aynı frozen kaynakta en küçük fiziksel satır numarası; diğer locator’lar alias |
| Canonical çıktı sırası | Kaynak türü ve orijinal source locator sırası; sampling priority sırasıyla karıştırılmaz |

SHA-256 standard library’de belgelenmiş bir digest seçeneğidir. Kalıcı kimlikte çalışma sürecine bağlı dil içi hash çıktısı kullanılmamalıdır. [Python hashlib](https://docs.python.org/3.12/library/hashlib.html)

**Neden raw satır bytes’ı?** Hash girdisi oluşturmak için JSON’u yeniden serialize etmek, Unicode normalize etmek veya sayıları dönüştürmek gerekmiyor. Böylece “duplicate anahtarı” ile daha sonra kurulacak normalize metin birbirine bağlanmıyor. Canonical çıktıların deterministik serialization’ı ayrı bir sözleşmedir.

**İddianın sınırı:** Aynı raw record bytes’ları farklı satır sırasına konursa seçilmiş içerik üyeliği değişmez; stream hash’i ve locator tabanlı ID’ler değişir. JSON aynı anlamı farklı anahtar/sayı/escape gösterimiyle taşırsa bytes değişir, dolayısıyla seçim de değişebilir. Bu politika reserialization’dan bağımsız değildir.

Sabit hash sırası deterministiktir. Eşit şanslı davranış için kriptografik hash’in yeterince rastgele dağıldığı mühendislik varsayımı kullanılır; bu sabit örneklemin nüfusu temsil ettiği veya formel basit rastgele örneklem garantisi verdiği ileri sürülmez.

### 5.4. Hedef, rezerv ve top-up

| Boyut | Karar |
|---|---|
| **25.000 nihai review** | Ana tercih; sonraki embedding/evaluation yükünü sınırlar |
| **30.000 nihai review** | Review hacmi %20 artar; daha iyi evidence coverage garanti değil |
| **50.000 nihai review** | Review hacmi iki kat; ölçülmüş ihtiyaç olmadan sekiz saatlik bütçeye eklenmez |
| **30.000 aday / 25.000 final** | Ana plandaki rezerv düzeni; 30.000 final corpus anlamına gelmez |

**Rezerv bir attrition tahmini değildir.** “Verinin %20’si bozuk” gibi bir bilgi yok. En fazla 5.000 yedek, son kabul kontrolleri ve belirlenmiş teknik dışlamalar için operasyonel paydır; hiç kullanılmayabilir.

- Uygun benzersiz evren en az 30.000 ise 25.000 ana ve 5.000 rezerv ayrılır.
- Evren 25.000–29.999 ise 25.000 ana ve mevcut kalan kadar rezerv yeterlidir.
- Evren 25.000’den küçükse minimum şart sağlanmamıştır; kayıt çoğaltma veya chunk sayma ile tamamlanmaz.
- Ana kayıttaki bir sorun önceden tanımlanmış eligibility kuralını tetiklerse, aynı global priority sırasındaki bir sonraki uygun kayıt kullanılır.
- Rezerv biterse aynı kaynağın aynı kuralla tam taraması tekrar edilir; dosyanın kalanından ilk rastgele uygun satır alınmaz.
- Yeni bir eligibility/temizlik kuralı keşfedildiyse yalnız seçilmiş hatalı örneğe uygulanmaz; bütün aday evren için geçerli olacak şekilde yeniden değerlendirilir.
- Freeze sonrasında top-up yapmak yeni corpus sürümü gerektirir.

Reservoir fallback seçilecekse; fiziksel kaynak sırası, RNG ve sürümü, seed, replacement algoritması, rezervi ana örnekten ayırma yöntemi ve tam selected list kaydedilmelidir. Python belgeleri çoğu random algoritmasının sürümler arasında değişebileceğini açıklıyor; tek seed yeterli değildir. [Python random](https://docs.python.org/3.12/library/random.html#notes-on-reproducibility)

### 5.5. Ürün kapsamı, derinlik ve temsil

Ana seçimde ürün başına cap yoktur. Çok review alan bir ürünün daha fazla temsil edilmesi review düzeyindeki hedefin sonucudur. “Her ürün eşit temsil ediliyor” veya “ürünlerin tipik deneyimi ölçülüyor” denmemelidir.

Aşağıdaki sayılar **önerilen inceleme hedefleridir; zorunlu seçim kotası veya ölçülmüş uygulanabilirlik sonucu değildir**:

| Önerilen inceleme hedefi | Gerekçe | Hedef sağlanmazsa |
|---|---|---|
| En az **1.000 farklı parent** | 25.000 review’ün dar birkaç ürüne yığılmadığını hızlı kontrol etmeye yarayan kaba kapsam hedefi | Ürün yoğunlaşmasını ve seçim uygulamasını incele; otomatik cap uygulama |
| En az **40 parent’ta metadata + en az 3 ayrı review** | Gelecekte az sayıda karma soru/karşılaştırma hazırlamak için 30 soru minimumunun üzerinde aday ürün payı | Mevcut kanıt türlerini değerlendir; üç review şartını tüm corpus’a dayatma |
| En az 2, 3, 5, 10 review’ü olan parent sayıları | Tek eşikle derinliği gizlememek | Dağılımı raporla |
| En büyük ürün ve ilk 10 ürünün payı | Review düzeyindeki yoğunlaşmayı görünür tutmak | Büyük payı veri özelliği mi hata mı diye incele |
| Matched parent ve variant çeşitliliği | Parent/variant ayrımının soru tasarımına etkisi | Varyantlar arası aktarım sınırını koru |

1.000 ve 40 evrensel kalite eşikleri değildir. İlkine ulaşmak kanıtın doğru/yararlı olduğunu, ikincisine ulaşmak 40 ürünün üç bağımsız görüş içerdiğini kanıtlamaz. Hedefler yalnız **performans sonuçları görülmeden yapılacak yapısal inceleme** içindir.

Kapsam beklenenden zayıf çıkarsa önce yanlış kategori, bozuk parent eşlemesi ve sampling hatası araştırılır. Gerçek dağılım buysa sınırlama raporlanır. 30.000’e genişletme veya cap’li yeni tasarım gerekiyorsa bu ayrı, açık bir veri kararıdır; final sorular ve model çıktıları görülmeden verilmelidir. Adaptif genişletilen örneklem baştan ilan edilmiş sabit büyüklükte örneklem gibi sunulmaz.

Rating dağılımı, tarihler, uzunluklar, verified purchase ve helpfulness seçilmiş ve uygun evrende ayrı raporlanmalı. Eksik rating/tarih/dil değerleri paydadan gizlenmemeli. Olumsuz ve azınlıktaki görüşler “gürültü” olarak ayıklanmamalı. Resmî recommendation türevlerinin user–item tekrarlarını earliest interaction’a indirmesi, bu RAG corpus’una taşınacak bir dedup kuralı değildir. [Benchmark işleme açıklaması](https://github.com/hyp1231/AmazonReviews2023/blob/main/benchmark_scripts/README.md)

## 6. Kalite ve preprocessing planı

### 6.1. Denetim seviyeleri

**Hard failure:** Corpus freeze durur; giderilmeden “hazır” denmez.  
**Warning / inceleme:** Kayıt veya alan korunabilir; etkisi ve gerekçesi yazılır.  
**Betimsel:** Dağılım ölçülür; tek başına eleme yaratmaz.

Aşağıdaki tablonun bütün gerçek veri kontrolleri **pending implementation** durumundadır. “0” eşikleri beklenen ölçüm değil, gelecekte geçerli olacak invariant’lardır.

| Kontrol | Grain / payda | Seviye | Önerilen eşik / gerekçe | Düzeltme | Saklanacak kanıt |
|---|---|---|---|---|---|
| Doğru dosya/release/kategori | İki kaynak dosyası | Hard | Yanlış kaynak için 0 tolerans | Doğru pair; kaynak değişimini kaydet | URL, dosya adı, kaynak manifest’i |
| Gzip bütünlüğü ve tam okuma | Her arşiv | Hard | EOF’a kadar okunmalı; bozuk/truncated archive kabul edilmez | Aynı kaynağı yeniden edin; partial dosyayı final sayma | Byte sayısı, bütünlük durumu, hata |
| Frozen source hash | Her kaynak | Hard | Beklenen digest ile tam eşitlik | Drift’i açıkla; yeni sürüm veya durma | Beklenen/gerçek digest |
| UTF-8 / JSON parse | Boş olmayan fiziksel satırlar | Warning; sistematik hata incelemesi | Her hata sayılır; evrensel “kabul edilebilir %” uydurulmaz | Satır karantinası; parser/schema hatasını bütün evrende düzelt | Locator, ana neden, hata türü |
| JSON object olmama, duplicate key, nonfinite sayı | Parse edilmeye çalışılan kayıtlar | Kayıt karantinası | Ambiguous veri sessizce düzleştirilmez | Strict okuma; kaynak korunur | Ham referans ve hata sınıfı |
| Zorunlu parent anahtarı | Parse edilmiş review/metadata object’leri | Kayıt karantinası | Kullanılamaz parent final seçime giremez | Tahminle doldurma yok; dışlama kaydı | Eksik/invalid ayrı sayılar |
| Title/body boşluğu | Review object’leri | Eligibility | İkisinde de usable string yoksa dışla | Title-only’yi ayrı koru | Body-only/title-only/empty sayaçları |
| Çok kısa / uzun metin | Uygun review’ler | Betimsel + warning | Minimum kelime filtresi yok; uzunluk percentilleri/maksimum | Canonical tam metni koru; sonra chunking | Uzunluk dağılımı ve örnek locator’lar |
| Tam kayıt duplicate’ı | Uygun review occurrence’ları | Deterministik dedup | Byte-eşit tam kayıt başına tek temsilci | Alias map; kaldırma nedeni | Fingerprint ve bütün kaynak locator’ları |
| Aynı/çok benzer review metni | Uygun ve selected review’ler ayrı | Warning | Text eşitliği otomatik event eşitliği değil | İnceleme flag’i; otomatik semantic merge yok | Grup boyutu, parent/user/time farkları |
| Rating aralığı/tipi | Rating bulunan review’ler; missing ayrıca | Warning / alan invalid | Sonlu sayı ve 1–5; Boolean sayısal rating sayılmaz | Typed null+status; raw değer korunur | Valid/missing/invalid |
| Timestamp alias/birim | Zaman alanı bulunan review’ler | Şema incelemesi | Mapping açıklanmadan tarih iddiası yok | Alan/birim politikası; conflict flag | Alan adı, raw değer, unit/status |
| Tarih plausibility | Birimi doğrulanmış tarihler | Warning | Release’in genel ay aralığı tarama ipucu; otomatik evrensel filtre değil | Birim/parser/kaynak kontrolü | Out-of-range ve unknown sayıları |
| verified_purchase/helpfulness | Alanı bulunan review’ler | Warning / alan invalid | Bool ve nonnegative integer beklentisi; unknown ≠ false/0 | Açık typed dönüşüm | Dönüşüm ve hata sayıları |
| Dil | Denetlenen örneklem; yöntem ve n belirtilir | Betimsel + warning | Kısa metinde unknown kabul edilir | İngilizce filtre/çeviri yok; kapsamı raporla | Örneklem seçimi ve language labels |
| HTML/entity/Unicode | Metni olan kaynak alanlar | Warning | Negation, sayı, birim veya isim kaybı kabul edilmez | Minimal dönüşüm; sorunlu alanı görünümden ayır | Önce/sonra field referansları, dönüşüm sürümü |
| Optional field tipleri | Alanı olan kayıtlar | Warning / alan karantinası | Eksik, null, empty ve invalid farklı | String’e kör coercion yok | Alan/tip dağılımı |
| Metadata parent key tekrarı | Geçerli metadata key grupları | İnceleme; unresolved mapping hard | Exact duplicate ve farklı kaynak kaydı ayrılmalı | Bölüm 7’deki açık conflict sözleşmesi | Key→source ID listesi |
| Review satır çoğalması | Seçilen review’ler | Hard | Join öncesi/sonrası review sayısı eşit | Flatten yerine referans listesi | Önce/sonra sayaç ve link kontrolü |
| Metadata eşleşmesi | Bütün selected review ve distinct parent ayrı | Warning | %100 varsayılmaz; evrensel %95 barajı yok | Yanlış join’i düzelt; gerçek missing’i koru | İki coverage paydası, unmatched listesi |
| Betimleyici metadata | Eşleşen selected parent ve kaynak kayıtlar ayrı | Warning | Key eşleşmesi useful evidence demek değil | Boş descriptive alanları ayrı say | Title/features/description/details coverage |
| Metadata çelişkisi / birim / fiyat | İlgili alanı olan metadata kaynakları | Warning; sessiz merge hard | Unsupported currency/variant/attribute türetme yok | Kaynaklar ayrı, conflict etiketli | Field path ve çelişen kaynaklar |
| Selected–eligible dağılım farkı | Her evren için aynı tanımlı geçerli+unknown sınıflar | Betimsel | Rating/tarih/uzunluk farkı otomatik hata değil | Seçim uygulamasını kontrol et; doğal farkı yaz | Histograms/bin counts, paydalar |
| Ürün kapsamı ve derinlik | Selected parent’lar | Warning | Bölüm 5.5’teki plan hedefleri; quota değil | Kaynak yapısı incelemesi | Parent sayısı, ≥2/3/5/10 review grupları |
| Açıklanamayan kayıt kaybı | Record-accounting denklemleri | Hard | Fark 0 olmalı | Reason precedence ve count akışını düzelt | Aşama sayaçları |
| ID collision / çözülemeyen kaynak | Bütün canonical kayıt ve linkler | Hard | 0 collision, 0 unresolvable locator | Kimlik/persistence hatasını düzelt | ID ve reference audit özeti |
| Final review minimumu | Exact-byte dedup sonrası selected review | Hard | **En az 25.000** | Deterministik top-up veya blocker | Final membership listesi |
| Corpus sürüm tutarsızlığı | Karşılaştırılacak run manifest’leri | Hard | Aynı frozen fingerprint | Yeni sürüm ve etkilenen rerun | Corpus/config kimlikleri |

Parse hatasının tek kayıtta olması ile bütün dosyada beklenmeyen schema kullanılması aynı durum değildir. Her ikisi görünür olmalı; bir loader’ın çok sayıda satırı sessizce atlamasına izin verilmemeli. JSON kütüphanelerinin varsayılanları duplicate key veya nonfinite sayılarda kayıpsız strict davranış sağlamayabilir. [Python JSON davranışı](https://docs.python.org/3.12/library/json.html)

### 6.2. Kayıt muhasebesi ve paydalar

Tek bir “% temiz” sayısı yeterli değil. Önerilen gelecekteki hesaplar:

| Aşama | Kimlik / sayım tanımı |
|---|---|
| Physical lines | Kaynak açılmış akışındaki bütün fiziksel satırlar; temizlik öncesi |
| Blank | Boş satırlar; bir review sayılmaz |
| Nonblank encountered | Physical lines eksi blank |
| Parse failure / parsed | Nonblank’ın birbirini dışlayan iki parçası |
| Nonobject / objects | Parsed değerlerin birbirini dışlayan iki parçası |
| Hard-ineligible / eligible occurrences | Object’lerin zorunlu eligibility’ye göre ayrımı |
| Exact duplicate occurrences / eligible unique | Uygun occurrences’ın dedup sonrası ayrımı |
| Candidate pool | En düşük en fazla 30.000 priority |
| Initial selected / reserve | İlk 25.000 ve kalan adaylar |
| Pre-freeze rejected / promoted | Final kontrollerde dışlanan ve aynı sıradan yerine alınan kayıtlar |
| Final retained | Initial selected − pre-freeze rejected + promoted |

Temel uzlaştırmalar:

- Physical lines = blank + nonblank.
- Nonblank = parse failure + parsed.
- Parsed = nonobject + objects.
- Objects = hard-ineligible + eligible occurrences.
- Eligible occurrences = exact duplicate occurrences removed + eligible unique.
- Final retained = initial selected − rejected + promoted.

Duplicate JSON key/nonfinite gibi strict-parse sorunları parse failure içinde; eksik zorunlu parent veya kullanılabilir metin olmaması hard-ineligible içinde sayılabilir. **Bu precedence uygulama öncesi sabitlenmeli.** Bir kaydın ana terminal nedeni count tablosunda yalnız bir kez yer alır; çoklu quality flag’leri ayrı tutulur. Flag yüzdeleri toplanıp toplam kayıp oranı yapılmaz.

Review ile metadata muhasebesi ayrı tutulur. Unique parent, metadata record, metadata eşleşmesi, retrieval document ve chunk sayaçları hiçbir formülde review sayısının yerine geçmez. Reserve’den çıkarılan kullanılmamış kayıtlar final corpus dışlama oranına eklenmemelidir.

Rating dağılımında valid puanların paydası ve missing/invalid sayısı birlikte verilir. Tarih dağılımında unknown tarihler saklanır. Manuel dil örneklemiyle bulunan oran bütün corpus’un ölçülmüş dil oranı diye sunulmaz.

### 6.3. Minimal duplicate politikası

| Durum | Karar | Neden |
|---|---|---|
| Byte-eşit tam kaynak review tekrarı | Tek temsilci; alias’ları sakla | Açık tekrarı minimum ek varsayımla kaldırır |
| Aynı parsed JSON, farklı whitespace/key/numeric gösterimi | Otomatik silme yok; şüphe flag’i olabilir | Ana politikanın exact-byte sınırı; semantic eşitlik ayrı iş |
| Farklı kullanıcı/tarihte aynı metin | Tut | Aynı cümle bağımsız review’lerden gelebilir |
| Aynı user_id + parent_asin | Tut; olası sürüm/tekrar flag’i | Bu çift için native uniqueness garantisi yok |
| Tek kelimelik aynı title/body | Tut | Genel övgü metni event identity değildir |
| Near duplicate / template | Başlangıçta otomatik silme yok | Yanlış pozitif ve ek tuning maliyeti |
| Varyantlar veya aynı parent | Ayrı kaynakları koru | Product grouping, review duplication değildir |
| Aynı metadata’nın birçok review başlığına eklenmesi | Downstream repetition olarak ele al | Ham review dedup konusu değil |

Her kaldırılmış kaynak occurrence, temsilci source ID’sine ve orijinal locator’a bağlanmalı. Aynı digest’in aynı bytes’a karşılık geldiği doğrulanmadan farklı kayıtlar birleştirilmemeli. Ham tam satır saklama/karşılaştırma için gerektiğinde disk tabanlı geçici referans kullanılabilir; bütün JSON nesnelerini bellekte tutmak zorunlu değildir.

Duplicate grupları daha sonra apparent consensus ve evidence independence açısından önemli olabilir. Buna rağmen bütün benzer yorumları silmek, azınlık görüşlerinin veya gerçekten tekrarlanan müşteri deneyimlerinin yok olmasına neden olabilir. Context diversity veya repeated metadata suppression, bu aşamadaki membership kararından ayrı bir downstream tercihtir.

### 6.4. Dönüşüm sırası ve anlamı koruma

**Önerilen sıra:** Ham kaynak ve locator’ı koru; alan durumlarını belirle; metnin encoding geçerliliğini doğrula; yalnız normalize görünümde Unicode/markup/whitespace düzenle; typed optional alanları açık kurallarla oluştur; field boundaries ve dönüşüm kaydını sakla. Retrieval dokümanlarını ve chunk’ları sonraki aşamada üret.

| İçerik / işlem | Keep / normalize / retrieval dışı / quarantine | Açıklama |
|---|---|---|
| Ham title/body ve structured metadata | **Keep** | Canonical ham alanlar veya kaynak referansıyla tam içerik korunur |
| Negation, punctuation, sayı, birim, ürün/ingredient/model adı | **Keep** | Anlam ve ürün ayrımı açısından kritik; stop-word/stemming temizliği yok |
| Unicode | Normalize görünümde **NFC** önerisi | NFKC ile compatibility dönüşümü varsayılan değil; runtime Unicode sürümü kaydedilir |
| Whitespace | **Normalize** | Satır sonu ve tekrarlı boşluklar sınırlı düzenlenir; alan/paragraf sınırı korunur |
| HTML entities / açık markup | **Normalize** | Tek aşamalı entity çözümü; gerçek tag’lerin sınırlarını boşluk/satırla koru; karşılaştırma işaretlerini kör regex ile silme |
| Bozuk UTF-8 / onarılamayan metin | **Quarantine** | Sessiz replacement character ile kanıt üretme yok |
| Kontrol karakterleri | Normalize görünümde açık kural | Tab/newline ile semantik punctuation ayrılır; silinen konum/karar izlenir |
| Title-only review | **Keep** | Body uydurulmaz; field label açık |
| Çok kısa veya çok uzun review | **Keep** | Uzun canonical metin truncation’a uğramaz |
| Dil belirsizliği / non-English | **Keep + flag** | Çeviri, transliteration veya dil tahminiyle toplu eleme yok |
| LLM summary / paraphrase / translation | Canonical ve başlangıç retrieval üretiminde **yok** | Kaynak sözünü generated evidence ile değiştirmez |
| user_id ve media-user kimlikleri | Yerel provenance’da **keep**, retrieval metninin dışında | Citation için reviewer kimliğini modele göstermek gerekli değil |
| URL, email, telefon veya kişiye bağlanabilen hassas anlatı | Gelecekte ayrı exposure incelemesi | Kaynak lineage korunur; hosted görünüm politikası doğrulanır |
| Medya linkleri | **Keep in provenance**, başlangıç retrieval dışında | Görsel/video indirme ve yorumlama yok |
| Instruction-like review içeriği | Kanıt olarak **keep**, talimat olarak uygulama yok | Veri sınırı ve future prompt davranışı açık |
| Boilerplate / reklam metni | Flag; yalnız kesin ve belgelenmiş görünüm temizliği | Gerçek görüşle karışan metni topluca silme yok |

NFC ile compatibility normalization farklı işlemlerdir; seçilen yaklaşım Unicode’un resmî normalization açıklamasına dayanır. Bir normalization işlemi bytes ve offset’leri değiştirebilir; ham kaynağın saklanması gerekir. [Unicode UAX #15, rev.57](https://www.unicode.org/reports/tr15/tr15-57.html)

Title ve body ayrı alanlar olarak kalır. Sonraki metin görünümünde açık “Review title” ve “Review text” etiketleri kullanılabilir; ürün adı veya özellik eklenirse bunun metadata kökeni ayrıca gösterilir. Arrays kaynak sırasını korur; dictionaries retrieval görünümünde deterministik key sırasıyla ve okunabilir alan etiketleriyle temsil edilebilir. Orijinal object/list saklanmadan yalnız bir birleşik string tutmak yeterli değildir.

**Absent, null, empty, invalid ve conflict** durumları aynı değere indirgenmez. Normalize değer nullable olabilir; yanında durum/neden ve ham field path bulunur. Ham kayıtta bulunmayan bir alanın normalized görünümde null olması, kaynağın açıkça null verdiği iddiasını oluşturmaz.

### 6.5. Zaman, dil ve API’ye gösterilecek içerik

Zaman alanında milisaniye dokümana dayalı ön beklentidir. **13 basamak şartı koyma:** eski tarihlerde aynı birim daha kısa sayıyla gösterilebilir. Gelecekte birim, alan dağılımı ve tarih plausibility birlikte incelenmeli. Onaylanmış dönüşüm varsa ISO 8601 UTC görünümü ve kullanılan birim saklanır; çözülemeyen değer unknown/invalid kalır. Gerçek review zamanı ile metadata crawl tarihi birbirinin yerine kullanılamaz.

Dil için ağır bir yeni model zorunlu değil. İlk öneri, sabit hash sırasıyla seçilen **50 review ve 20 metadata kaydının** manuel yapısal/dil incelemesi; buna sorun türlerini anlamak için ayrı seçilmiş exception örnekleri eklenebilir. Bu sayı bir çalışma bütçesidir, tüm corpus için hassas prevalence tahmini değildir. Exception örnekleri rastgele örneklem oranlarına karıştırılmaz. Çok kısa metne güvenle dil etiketi verilemiyorsa unknown kullanılır.

Aşama 1’deki Gemini free-tier önerisi nedeniyle **hosted exposure** ayrıca önemlidir: güncel koşullar ücretsiz hizmette input/output kullanımını ve kişisel/hassas bilgi göndermeme şartını açıklıyor. Yayınlanmış bir dataset’te olmak, serbest metnin otomatik olarak anonim veya gönderime uygun olduğunu göstermez. [Gemini koşulları, 23 Mart 2026](https://ai.google.dev/gemini-api/terms)

user_id’yi çıkarmak tek başına yeterlilik garantisi değildir. İleride kişiye bağlanabilen bilgiler görülürse, kaynak kaydı yerel lineage’da korunur; gönderilecek görünüm için açık redaction/exclusion kararı verilir ve değişiklikler kaydedilir. Ürünle ilgili olumsuz deneyim, sırf olumsuz diye silinmez. Anlamı koruyan uygun bir görünüm üretilemiyorsa ilgili pasajın hosted kullanımı sınırlandırılır; bu görünüm kaybı answerability/retrieval analizinde açıklanır. Basit regex’in eksiksiz anonimleştirme sağladığı iddia edilmez.

Bu politika corpus üyeliğiyle karıştırılmaz: bir alanın API’ye gönderilmemesi review’ün corpus’tan silindiği anlamına gelmez. Sonraki değerlendirme, generator’ün gerçekten gördüğü metni saklamalı; gizlenen kanıtı görmüş gibi scoring yapmamalıdır.

## 7. Metadata ve provenance sözleşmesi

### 7.1. Ürün kimliği ve join cardinality

Resmî açıklamaya göre **asin varyant düzeyindeki**, **parent_asin ise aynı ürün ailesi altında birleştirilen varyantların ortak** kimliğidir. Review ile metadata’nın belgelenen bağlantısı parent_asin üzerinden kurulmalıdır. Bu, her metadata alanının bütün varyantlarda aynı olduğunun garantisi değildir. [Resmî alan sözlüğü](https://amazon-reviews-2023.github.io/)

**Önerilen fiziksel sözleşme:** Her selected review için tam bir canonical review satırı; her retained metadata kaynak kaydı için tam bir canonical metadata satırı. Review satırında **metadata_source_ids** referans listesi bulunur. Bu liste boş, tek elemanlı veya açıklanmış conflict nedeniyle çok elemanlı olabilir. Parent lookup tablosunda her parent anahtarı yalnız bir kez yer alır ve metadata source ID listesine çözülür.

| Durum | Gelecekte uygulanacak karar | Kabul kontrolü |
|---|---|---|
| Normal eşleşme | Çok review aynı parent metadata kaydına bağlanabilir | Her link aynı native parent_asin’i taşıyor |
| Metadata eşleşmiyor | Review tutulur; metadata_source_ids boş, match_status açık | Final review sayısı ve seçilmiş üyelik değişmez |
| Metadata’da parent eksik/invalid | Metadata kaydı karantinaya alınır; gerekçesi saklanır | Başlık benzerliği veya asin ile tahmini eşleme yok |
| Review’de parent eksik/invalid | Bölüm 5 eligibility politikası geçerli | Eksik parent, varyant asin’iyle sessiz doldurulmamış |
| Aynı metadata satırı birebir tekrarlanıyor | Exact-byte tek temsilci, bütün locator’lar alias | Byte eşitliği ve temsilci seçimi doğrulanmış |
| Aynı parent için farklı metadata kaynak kayıtları var | Bütün geçerli matching kayıtlar ayrı source ID ile korunur | Key→source listesi açık; çelişen alanlar işaretli |
| Aynı parent altında alanlar çelişiyor | Alan bazında conflict kaydı; “en yeni”, “en dolu” veya keyfi kazanan yok | Güvenilir seçim gerekçesi yoksa tek doğru değere indirgenmemiş |
| Aynı metadata birçok review’de kullanılıyor | Tek canonical metadata kaynağına çok referans | Bağımsız kaynak/evidence sayısı şişirilmemiş |

**Beklenen analitik ilişki many-to-one’dır; henüz doğrulanmış uniqueness koşulu değildir.** Bir parent için birden fazla metadata kaydı ortaya çıktığında naive relational join ile review satırları çoğaltılmamalıdır. Referans listesi bu durumu görünür biçimde taşır. Çoklu metadata kaydını korumak kabul edilebilir; çoğalmanın fark edilmemesi, sessiz factual merge veya çözülemeyen link **hard failure** olur.

Aynı parent için yalnız title’ı farklı iki kayıt varsa, title seçiminde “ilk satır”ı gerçek ürün adı diye tercih etme. Ayrı metadata dokümanları kendi source ID’leriyle temsil edilebilir. Zenginleştirilmiş review başlığında yalnız doğrulanmış ortak kimlik kullanılmalı; bu da belirsizse parent_asin ve conflict durumu yeterlidir. Factual çatışmayı veri hazırlama aşamasında icat edilmiş birleşik bir açıklamayla çözme.

Metadata taraması **final seçilmiş parent kümesinin bütün matching kaynak kayıtlarını** kapsar. Ana corpus dışındaki parent’ların metadata’sı, gerekli matching metadata diye sayılmaz. Reserve review’ler için tutulan geçici metadata varsa corpus dışında kalır; promotion gerçekleşirse final membership ve bağlantılar birlikte güncellenir.

### 7.2. Coverage paydaları

| Ölçüm | Pay | Payda |
|---|---|---|
| Review-level match coverage | En az bir geçerli metadata source ID’sine bağlı selected review | **Bütün final selected review’ler**; hedef 25.000 |
| Parent-level match coverage | En az bir geçerli metadata kaydı olan distinct selected parent | **Bütün distinct selected parent’lar** |
| Useful descriptive coverage | Önceden tanımlı kullanılabilir descriptive alanı olan matched parent | Bütün selected parent’lar; ayrıca matched-parent paydasıyla ikinci görünüm |
| Conflict prevalence | Birden fazla kaynak değeri arasında tanımlı field conflict bulunan parent | Bütün matched selected parent’lar |
| Variant identity availability | Kullanılabilir asin’i olan selected review | Bütün selected review’ler |

Her oranla birlikte numerator, denominator ve unknown/invalid sayıları saklanır. Boş veya çelişkili metadata anahtar üzerinden eşleşmiş olabilir; **key match, cevap için yeterli metadata bulunduğu anlamına gelmez**. Review ve product coverage arasındaki fark, çok review alan ürünlerde metadata bulunmasının sonucu olabilir.

Inner join, metadata’sı bulunmayan review’leri ve bunların olası farklı içerik dağılımını örneklemden çıkarır. Bu nedenle ana öneri left lookup’tır. Düşük coverage görülürse önce kaynak çifti, alan mapping’i ve parser kontrol edilir; gerçek eksiklik varsa açık sınırlama olur, sampling’i gizlice değiştirme nedeni olmaz.

### 7.3. İddiaların ait olduğu kaynak

| Kanıt | Geçerli kullanım sınırı |
|---|---|
| Review text / title | O kaynak kaydındaki kullanıcı deneyimi veya görüşü |
| Parent metadata title / description / features | Dataset’in sakladığı ürün açıklaması; bağımsız doğrulama veya klinik kanıt değil |
| Variant asin | Review’ün belgelenmiş varyant kimliği; parent’ın tüm varyantlarına aynı deneyimi atfetmez |
| store | Belgelenmiş store alanı; otomatik brand alanı değil |
| details içindeki Brand benzeri bir anahtar | Ancak gerçekten bulunduğunda, kendi field path’iyle kaynaklandırılmış bilgi |
| average_rating / rating_number | Metadata sağlayıcısının aggregate alanları; selected review hesabı değil |
| Selected review ortalaması / sayısı | Yalnız frozen örneklemde, açıklanmış missingness ve denominator ile hesap |
| price | Kaynağın crawl zamanındaki metadata değeri; güncel fiyat iddiası değil |

Metadata rating_number ile bizim review sayımızın eşit olması beklenmez. Kaynak nüfusu, kapsamı ve zaman noktası farklı olabilir. Metadata’nın review timestamp’iyle eşzamanlı olduğuna veya mevcut ürünü bugün aynı şekilde tarif ettiğine dair ek varsayım yapılmaz. [Metadata alanları ve yayımlanmış örnekler](https://amazon-reviews-2023.github.io/data_loading/jsonl.html)

### 7.4. Kimlik hiyerarşisi

Resmî review şemasında garantilenmiş native unique review ID belgelenmiyor. Dolayısıyla üretilecek kimlik **generated_source_id** olarak açıkça etiketlenmeli; orijinal Amazon review ID’siymiş gibi sunulmamalıdır. Native asin, parent_asin ve varsa user_id ayrıca aynen korunur. [Review sözlüğü](https://amazon-reviews-2023.github.io/#for-each-review)

| Düzey | Kimlik / önerilen alan | Kararlılık sınırı |
|---|---|---|
| Dataset release | Dataset adı, release etiketi, kategori, kaynak/revision kaydı | “2023” tek başına exact dosyayı tanımlamaz |
| Aktarılan arşiv | URL + archive SHA-256 + gerçek byte size | Sıkıştırma header’ı bile byte kimliğini değiştirebilir |
| Açılmış kaynak akışı | Decompressed-stream SHA-256 | Bütün orijinal bytes ve satır sonlarını içerir |
| Native ürün/kullanıcı alanları | asin, parent_asin, varsa user_id | İş anlamını taşır; tek başına review uniqueness sağlamaz |
| Raw record locator | Kaynak türü, stream digest, bir tabanlı fiziksel satır | Boş/bozuk satırlar da fiziksel konum sayımına dahildir |
| Generated source ID | Kaynak türü + tam stream digest + fiziksel satır | Aynı kaynak içindeki kesin kayda dönüş |
| Raw-record fingerprint | Bölüm 5.3’teki tam satır SHA-256 | Dedup ve sampling için; source locator’ın yerine geçmez |
| Canonical record ID | Ana öneride generated source ID ile aynı | Dönüşüm değişince kayıt kimliği kalabilir, corpus sürümü değişir |
| Retrieval-document ID | Corpus fingerprint + representation sürümü + kaynağa bağlı belge anahtarı | Aynı review farklı temsillerde farklı document ID alabilir |
| Chunk ID | Retrieval-document ID + chunking sürümü + sıra/konum | Aynı metin parçasının overlap kopyaları bağımsız review olmaz |

Generated source ID serialization’ı da belirli olmalı: kaynak türü için yalnız **review** veya **metadata**; ardından tam 64 karakter küçük harf stream SHA-256 ve başında sıfır olmayan bir tabanlı satır numarası; bu üç alan arasında iki nokta. Alanların bu sınırlı alfabeleri ayırıcı belirsizliğini önler. Digest kısaltmaları yalnız ekranda kullanılabilir; kayıtta ve collision kontrolünde tam kimlik tutulur.

Stream digest ancak tam dosya okunduğunda kesinleşir. Gelecekteki tek scan sırasında candidate kayıtları fiziksel locator ve raw fingerprint ile tutulabilir; nihai source ID’ler EOF ve integrity kontrolünden sonra atanır. Bunun için baştan ek bir dataset geçişi zorunlu değildir.

**Değişim davranışı:** Yalnız gzip header/kompresyon değişip açılmış stream aynı kalırsa kaynak kayıt kimlikleri aynı kalabilir; aktarım arşivi kimliği farklıdır. Satır sırası değişirse stream digest ve locator ID’leri değişir. Normalize retrieval text değişirse raw source ID değişmez; representation/corpus içerik sürümü değişir. Aynı raw bytes’ın tekrarları farklı locator’lara sahiptir ve alias map’te aynı retained kayda bağlanır.

### 7.5. Citation lineage ve evidence alanları

Okunabilir citation etiketi, cevap bağlamındaki kısa bir **R1** veya **M1** olabilir. **Bunlar yalnız kurmaca etiket örnekleridir; gerçek bir kaynak kaydı veya gerçek dataset ID’si verilmemektedir.** Etiket bir run/query içindeki citation map’ten tam source ID’ye çözülmelidir. Amazon ürün URL’si bir review permalink’i değildir; belgelenmeyen review permalink’i üretilmez.

İzlenebilirlik zinciri: **cevaptaki iddia → citation etiketi → gerçekten gönderilmiş context segmenti → chunk/retrieval document → canonical alan → raw locator → frozen kaynak dosyası**. Bu tasarım W3C PROV’un kaynak varlığı, dönüşüm ve türetilmiş varlık ayrımıyla uyumludur; RDF veya provenance framework kurma zorunluluğu getirmez. [W3C PROV overview](https://www.w3.org/TR/prov-overview/)

| Gelecekte saklanacak alan | Amaç |
|---|---|
| query_id, run_id, citation_label | Citation’ı doğru cevap ve bağlama bağlamak |
| source_type, full source_id, corpus_fingerprint | Review/metadata ayrımı ve exact kaynak kimliği |
| parent_asin, varsa asin | İddianın doğru ürün/varyantla bağlantısı |
| retrieval_document_id, chunk_id, representation_version | Kaynaktan gösterime hangi dönüşümle gelindiği |
| source field path | title, text veya metadata içindeki ilgili nested alan |
| quoted text / evidence span | Destekleyen gerçek metnin saklanması |
| span start/end ve offset convention | Konumun nasıl ölçüldüğünü belirtmek |
| rendered context ve context segment sırası | Generator’ün gerçekten gördüğü içeriği göstermek |
| raw locator ve transformation reference | Normalize metinden kaynağa geri dönüş |
| duplicate alias / conflict status | Kaynak bağımsızlığı ve belirsizlik incelemesi |

Metin offset’i için öneri **Unicode code point**, sıfır tabanlı başlangıç ve hariç bitiş aralığıdır. Byte offset veya tokenizer offset ile karıştırılmaz. Normalize metindeki konum, ham alandaki aynı sayıdaki konum demek değildir. Tam rendered metin, kaynak field path’i ve dönüşüm kaydı birlikte korunmalı; byte-perfect raw audit için frozen archive ve fiziksel locator kullanılmalıdır. Bu küçük çalışma için her karaktere geri dönüşlü ayrı mapping sistemi kurmak zorunlu değildir.

Metadata ile zenginleştirilmiş bir review dokümanındaki ürün başlığı **metadata kanıtıdır**; review body’sinin source ID’siyle tek başına kaynaklandırılmaz. Her kaynak segmentinin kendi source ID/field mapping’i olmalıdır. Retrieval top-k çıktısı ile context bütçesinden sonra gerçekten gönderilen parçalar ayrıca kaydedilir; modelin görmediği parçayı grounding kanıtı diye sayma.

## 8. Corpus freeze ve artefakt spesifikasyonu

### 8.1. Tek canonical kaynak biçimi

| Biçim | Bu çalışma için avantaj | Maliyet / sınır | Karar |
|---|---|---|---|
| **JSONL** | Satır bazlı inceleme, nested arrays/dictionaries, basit diff ve düşük bağımlılık | Tip sözleşmesini dosya tek başına enforce etmez; random lookup ayrıca düzenlenir | **Ana canonical biçim** |
| Parquet | Columnar analitik, tipli kolonlar, sıkıştırılmış taramalar | Karmaşık nested raw alanlar ve insan incelemesi için ek araç; ikinci master riski | Ölçülmüş ihtiyaç olmadan ekleme |
| SQLite | Yerel key lookup, uniqueness ve disk tabanlı çalışma alanı | DB şeması/kuralları ve ayrı inspect yolu gerekir | Gerekirse geçici dedup/join yardımcısı; canonical master değil |

JSON Lines dokümanı UTF-8, her satırda geçerli JSON değeri ve satır sınırı kurallarını açıklar. Bizim daha dar sözleşmemiz her satırın **JSON object** olmasıdır. Parquet’in columnar yapısı ve SQLite’ın yerel uygulama kullanımı kendi resmî belgelerinde açıklanır; burada hız veya disk üstünlüğü ölçülmüş değildir. [JSON Lines](https://jsonlines.org/), [Parquet](https://parquet.apache.org/docs/overview/), [SQLite](https://www.sqlite.org/whentouse.html)

### 8.2. Canonical record sözleşmesi

| Dosya / alan grubu | Zorunlu içerik ve anlam |
|---|---|
| reviews.jsonl — kimlik | Generated source ID, source kind, source file identity, fiziksel locator, raw fingerprint |
| reviews.jsonl — native kaynak | Orijinal asin, parent_asin, varsa user_id; ham title/text ve kaynak structured değerler |
| reviews.jsonl — typed / normalize | Normalize title/body, açık optional typed alanlar, alan başına absent/null/empty/invalid/conflict durumu |
| reviews.jsonl — provenance | Kullanılan field mapping, dönüşüm sürümü, raw source reference |
| reviews.jsonl — bağlantı | Sıralı metadata_source_ids listesi, match/conflict durumu |
| metadata.jsonl — kimlik | Ayrı generated source ID, raw locator/fingerprint, native parent_asin |
| metadata.jsonl — içerik | Ham structured metadata; seçilmiş normalize descriptive alanlar ve alan durumları |
| metadata.jsonl — provenance | Dönüşüm/field mapping sürümü, conflict group veya alias referansı |

Kaynakta bulunan diğer alanlar ham structured payload içinde kaybolmamalıdır. **Parsed raw object, orijinal raw JSON satırının byte kopyası değildir.** Boşluk, key sırası, numeric lexical gösterim ve escape biçimini kesin denetlemek için frozen kaynak arşivi, stream digest, raw fingerprint ve locator birlikte gerekir.

Canonical dosyalarda generated answer, LLM summary, gold soru, expected answer, scoring veya run timestamp bulunmaz. Dinamik çalışma alanlarının dosyaya eklenmesi canonical SHA’yı da değiştirir; bunları yalnız manifest fingerprint’inden çıkarmak yeterli değildir.

### 8.3. En küçük gerekli artefakt kümesi

Aşağıdaki adlar **önerilen gelecek teslim adlarıdır**; bu araştırmada dataset dosyaları üretilmemiştir.

| Artefakt | Amaç | Freeze kapsamı |
|---|---|---|
| reviews.jsonl | Final selected review kayıtları | Canonical üyelik ve içerik |
| metadata.jsonl | Selected parent’ların bütün geçerli matching metadata kaynakları | Canonical üyelik ve içerik |
| corpus_manifest.json | Kaynaklar, politikalar, dosya digest’leri ve corpus fingerprint | Statik sözleşme; build bilgileri ayrı bölüm |
| selected_review_ids.txt | Eksiksiz final generated review ID listesi | Üyelik kanıtı |
| selected_parent_ids.txt | Eksiksiz distinct selected native parent listesi | Ürün kapsamı |
| reserve_review_ids.txt | Varsa reserve sırası ve promotion kaydı | Denetim; corpus’a dahil değil |
| duplicate_aliases.jsonl | Kaldırılmış exact tekrar occurrence’larının retained source locator/ID eşlemesi | Dedup provenance |
| exclusions.jsonl | Excluded/quarantined locator, tek terminal reason ve ek flag’ler | Kayıp muhasebesi |
| quality_summary.json | Aşama sayaçları, paydalar, warning’ler ve kabul durumu | Freeze kanıtı |
| data_policy.md | Okunabilir seçim, dedup, field mapping, normalization, join ve exposure sözleşmesi | Politikaların açıklaması |
| build_record.json | Gerçek erişim zamanı, ortam/sürüm, config digest, çalışma sonucu | Build provenance; dinamik bilgi |

Ayrı bir üçüncü “master joined dataset” gerekli değildir. Linkler reviews.jsonl içindeki source ID listesiyle taşınır; gerektiğinde parent lookup yeniden kurulabilir. Seçilmiş metadata source ID üyeliği metadata.jsonl ve manifest sayım/digest’inden doğrulanabilir; ayrıca aynı listeyi birçok biçimde saklamak zorunlu değildir.

Global dedup alias’ları audit amacıyla saklanır; selected corpus dışında kalan temsilcilere işaret eden satırların kapsamı açık olmalıdır. Retrieval uygulaması yalnız seçilmiş canonical kayıtlara gider. Exclusions dosyasına özel/sakıncalı ham pasajları tekrar tekrar kopyalamak yerine locator ve neden yeterlidir; kaynak arşivi yetkili yerel denetim için korunur.

### 8.4. Deterministik serialization

Öneri: UTF-8, BOM yok, LF satır sonu, her kayıttan sonra son LF dahil; her satır tek JSON object. Object key’leri recursive olarak sabit sıralanır; kaynak array’lerinin sırası korunur. Metadata source ID listeleri gibi **bizim ürettiğimiz listeler** tam ID’ye göre sıralanır. Kayıtlar kaynak türü/dosya kimliği ve **sayısal fiziksel satır numarası** sırasıyla yazılır; locator’ın metin olarak sıralanması 10’u 2’nin önüne getirmemelidir.

Integer/float ve Unicode escaping davranışı, separators, null politikası, serializer/runtime sürümleri açıkça sabitlenmelidir. Nonfinite sayılar veya duplicate JSON key’ler sessiz kabul edilmez. Canonical typed değerler ile ham kaynak değerleri ayrı tutulur.

Bu sözleşme sırf “sort keys” kullanıldığı için **RFC 8785 JCS uyumludur** diye etiketlenmez; JCS’nin sayı ve string serialization kuralları ayrıca vardır. Aynı pinned üretim yolunda aynı bytes hedeflenir; runtime değişimi otomatik eşdeğer sayılmaz. [Python JSON](https://docs.python.org/3.12/library/json.html), [RFC 8785, Haziran 2020](https://www.rfc-editor.org/info/rfc8785/)

### 8.5. Freeze manifest alanları

| Alan grubu | Kaydedilecek değer | Bu araştırmadaki durum |
|---|---|---|
| Dataset / category | Amazon Reviews 2023, Health_and_Personal_Care | Belgelenmiş kaynak seçimi |
| Requested / actual source URLs | İstenen URL, redirect/fallback sonrası gerçek aktarım adresi | Requested belli; actual **pending implementation** |
| Source revision | Varsa güvenilir revision/commit/release identity; yoksa açık unknown | **pending implementation** |
| Retrieval date | Gelecekte gerçek indirme zamanı, timezone | **pending implementation**; araştırma erişim günü yerine yazılmaz |
| Archive identity | Her dosyanın gerçek compressed byte size ve SHA-256’sı | **pending implementation** |
| Stream identity | Her tam decompressed stream’in SHA-256’sı ve byte/physical-line sayısı | **pending implementation** |
| Schema / field mapping | Gerçekte bulunan key/type’lar, alias ve unit çözümü, schema version | **pending implementation** |
| Eligibility / dedup | Tam politika, precedence, exact-byte tanımı, alias kuralı | Öneri bu raporda; gerçek config digest’i bekliyor |
| Sampling | Birim, tam evren, namespace, seed, hash girdisi, order, tie-break, target/reserve/top-up | Öneri bu raporda |
| Membership | Selected review/parent listesi, matching metadata üyeliği, liste digest’leri | **pending implementation** |
| Normalization / language / exposure | Politika sürümleri ve gerçek konfigürasyon içeriği | **pending implementation** |
| Join / conflict | Parent lookup kuralı, 0/1/çok bağlantı, conflict handling sürümü | Öneri bu raporda |
| Record accounting | Encountered, parse/quarantine/exclude, eligible, duplicate, selected, reserve, promoted, final | **pending implementation** |
| Coverage / warnings | Review/parent paydaları, descriptive coverage, unresolved warning’ler ve etkisi | **pending implementation** |
| Canonical digests | reviews.jsonl, metadata.jsonl ve üyelik/provenance dosyalarının SHA-256’sı | **pending implementation** |
| Environment / config | Gerçek OS/arch, runtime, serializer, Unicode database ve dependency sürümleri; config digest | **pending implementation** |
| Corpus identity | Okunabilir corpus version + static content fingerprint | **pending implementation** |
| Acceptance | Hard gate sonuçları ve freeze karar zamanı | **pending implementation** |

NFC kuralı için referans verilen Unicode dokümanının sürümü, runtime’ın kullandığı Unicode database sürümüyle karıştırılmaz. Örneğin bir Python sürümünün Unicode 17 kullandığı bu rapordan çıkarılamaz; **gerçek ortam sürümü** kaydedilmelidir. [Unicode Normalization, revision 57](https://www.unicode.org/reports/tr15/tr15-57.html)

Corpus fingerprint için öneri, manifest’in açıkça tanımlı **statik content_contract** bölümünün deterministik bytes’ına SHA-256 uygulamaktır. Bu bölüm canonical/list/provenance digest’lerini, source stream kimliklerini ve gerçek politika/config kimliğini içerir. Fingerprint’in kendisi, freeze zamanı, absolute makine yolu, latency ve diğer build olayları hash girdisine girmez. Böylece kendi kendini hash etme döngüsü oluşmaz. Dinamik build bilgileri ayrı tutulur.

Arşiv byte digest’leri aktarım kaydında yine saklanır. Yalnız compression değişmişse ve **tam açılmış stream eşitliği doğrulanmışsa**, bu açıkça kaydedilen ayrı aktarım varyantı olabilir; frozen archive byte eşitliği sağlanmış gibi gösterilemez. Açılmış stream farklıysa aynı kaynak/corpus kimliği sessizce kullanılamaz. Gzip header’ındaki zaman bilgisi gibi unsurlar byte çıktısını etkileyebilir. [Python gzip](https://docs.python.org/3.12/library/gzip.html)

### 8.6. Freeze ve değişiklik kontrolü

Freeze zamanı: bütün kaynağın taranması, final 25.000 uygun review, metadata bağlantıları, deterministic canonical çıktılar ve hard gate’lerin tamamlanmasından sonra; **final soru seti oluşturulmadan ve performans tuning’i başlamadan önce**.

Dondurulanlar: seçilmiş üyelik, canonical ham/normalize kaynak içeriği, matching metadata kayıtları/linkleri, dedup/eligibility/normalization politikaları ve dosya kimlikleri. Source ID’nin aynı kalması tek başına corpus’un değişmediği anlamına gelmez; normalize içerik farklılaşmış olabilir.

| Sonradan bulunan durum | Zorunlu işlem |
|---|---|
| Kaynak/parse/join/dedup hatası canonical içeriği etkiliyor | Defect/change kaydı; bütün ilgili evrene tutarlı düzeltme; yeni corpus version/fingerprint |
| Seçilmiş kaydı değiştirme veya reserve promotion | Yeni membership ve corpus sürümü; sessiz replacement yok |
| Metadata düzeltmesi | Metadata/link/representation etkisini belirt; yeni corpus sürümü |
| Sadece chunking/context temsili değişiyor | Aynı canonical corpus; yeni representation ve index/run kimlikleri |
| Yanlış evaluation annotation düzeltiliyor | Ayrı annotation sürümü; etkilenen metrikleri saved outputs’tan yeniden hesapla |
| Test çıktıları görüldükten sonra veri/politika değişiyor | Değişimi post hoc diye açıkla; affected koşulları tekrar çalıştır; yeni held-out iddia için yeni holdout gerekir |

Etkilenen bütün karşılaştırmalı koşullar aynı düzeltilmiş corpus sürümüyle yeniden değerlendirilmeli. No-retrieval koşulunun mevcut çıktısı ancak soru seti, generator ayarları ve ilgili girdileri gerçekten değişmemişse yeniden kullanılabilir; reuse gerekçesi kaydedilir. Canonical defektten etkilenmeyen çıktıya sırf yeni dosya adı için generative çağrı zorunlu değildir.

### 8.7. Üç farklı yeniden üretim yolu

| Amaç | Gerekenler | Garanti sınırı |
|---|---|---|
| **Exact corpus reconstruction** | Frozen raw kaynaklar veya yetkili eşdeğer evidence paketi; tüm politikalar, selected listeler ve checksum’lar | Aynı canonical bytes ve membership doğrulanır |
| **Derived index regeneration** | Canonical corpus; representation/chunk/embedding/index config ve gerçek dependency/model revision’ları | Aynı veri temeli; sayısal/index eşitlik toleransı daha sonraki aşamada tanımlanır |
| **Metric replay** | Saved retrieval/context/answers, scoring annotation’ları, rubric ve metrik tanımları, failure kayıtları | Yeni generative çağrı olmadan raporlanan sayılar tekrar hesaplanır |

**URL + seed yeterli değildir.** Aynı URL ileride farklı bytes verebilir; loader davranışı veya kaynağın satır sırası değişebilir. Retained exact kaynaklar en doğrudan rebuild yoludur. Hukuken paylaşılabilir bir selected subset, kaynak/lineage bütünlüğü yeterliyse başka yoldur. Fresh download ise yalnız frozen kimlikler doğrulanırsa aynı rebuild sayılır; digest uyuşmazlığı açık hata veya ayrı sürüm üretir.

Fresh model çağrılarının byte-identical cevap vermesi garanti edilmez. Metric replay, gelecekte aynı cevabı yeniden üretme iddiasına değil **gerçekte alınmış cevap ve annotation’ları saklamaya** dayanır.

### 8.8. Attribution ve assessment paketleme sınırı

Varsayılan public repository içeriği: kendi kodu/politikası, kaynak atıfları, manifest ve selected ID listeleri, dependency/config, izinli değerlendirme materyali ve reproduction açıklaması. Ham dataset, model cache’i ve credentials otomatik public paylaşılmaz.

Dataset’in açık redistribution lisansı bu araştırmada doğrulanmadı. Code repository’deki MIT lisansı raw Amazon içeriği için genel izin olarak kullanılamaz. Özel assessment ZIP’i veya kısa alıntı oluşu da tek başına böyle bir izin kanıtı değildir. [Yazarın lisans açıklaması](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/discussions/1), [repository lisansı](https://github.com/hyp1231/AmazonReviews2023/blob/main/LICENSE)

Önerilen teslim tasarımı, **kaynağı checksum ile yeniden oluşturma yolu + selected source listeleri + gerekli saved outputs/annotations** üzerine kuruludur. Assessment’ın ayrıca istediği source evidence için gerekli en küçük pasajlar ve source mapping’lerin hangi kapsamda paylaşılabileceği uygulama/teslim öncesi netleştirilmelidir. İzin veya görev sahibinin beklediği kanıt erişimi belirsiz kalırsa bu bir açık teslim konusudur; source evidence’ı çıkarıp bütün gereksinimler tamamlandı deneme.

Offline metrik aritmetiği outputs ve annotations ile tekrarlanabilir. Bir değerlendiricinin annotation’ın ham kaynağa sadakatini bağımsız denetlemesi ise yetkili evidence paketine veya checksum ile doğrulanabilen upstream kaynaklara erişim gerektirir. Bu iki iddia raporda ayrı tutulmalıdır.

## 9. Sonraki aşamalara devir

### 9.1. Sabit, ertelenmiş ve dev üzerinde ayarlanabilir kararlar

| Karar / girdi | Durum | Devir sözleşmesi |
|---|---|---|
| Release, kategori, kaynak kimliği | **Şimdi önerilen; uygulamada doğrulanıp freeze’de sabit** | 2023 Health_and_Personal_Care; başka kategori veya recommendation türevi yok |
| Sampling/eligibility/dedup/seed/top-up | **Şimdi belirlenen politika** | Gerçek veri kabul kontrolünden sonra sürümle dondur |
| Selected membership, canonical içerik, metadata links | **Freeze sonrası sabit** | Bütün karşılaştırmalarda aynı corpus fingerprint |
| Kaynak field name/type/unit çözümü | **Veri görülene kadar ertelenmiş** | Belgelerdeki alias/tip farklarını gerçek kaynağa göre çöz; kaynak değerleri koru |
| Review + metadata doküman temsili | **Aşama 1 önerisiyle uyumlu, sonraki uygulamaya devir** | Aynı canonical kaynaklardan türetilir; gizli corpus seçimi yok |
| Chunk boyutu/overlap, field seçimi, enrichment biçimi | **Corpus sabitken dev üzerinde ayarlanabilir** | Representation sürümü ve source mapping korunur |
| Top-k, context bütçesi, diversity, abstention/prompt ayarı | **Dev üzerinde ayarlanabilir** | Test sonuçları tuning sinyali olmaz |
| Embedding/vector DB/generator | **Aşama 1 bağlamı; burada yeniden seçilmiyor** | Yalnız gözlenen somut uyumsuzluk yeniden karar gerektirir |
| Token uzunlukları / truncation | **Gerçek tokenizer ile ertelenmiş kontrol** | Karakter sayısından kesin token sayısı çıkarılmaz |
| Qrels/rubric/evaluation categories | **Sonraki aşama** | Corpus freeze’den sonra; final split tuning’den önce sabit |
| Product-disjoint question split | **Opsiyonel tasarım kararı** | Parent grouping ve soru kapsamı uygulanabilirliği önce incelenir |
| Corpus değişikliği | **Dev tuning seçeneği değil** | Defect/change control ve etkilenen koşulların yeniden değerlendirilmesi gerekir |

### 9.2. Canonical kaynaktan desteklenebilecek temsiller

| Temsil | Kaynak üyeliği | Dikkat edilmesi gereken |
|---|---|---|
| Review-only | Aynı selected review’ler; canonical metadata yine saklanır | Metadata gerektiren sorularda kanıt kaldırılmış olur; kontrollü ablation olarak etiketle |
| Review ve metadata ayrı dokümanlar | Her kaynak kendi source ID’siyle | Metadata reuse bağımsız review sayılmaz; kaynak türü label’ı gerekir |
| Seçilmiş metadata ile zenginleştirilmiş review | Aynı kaynaklar, yeni rendered görünüm | Review ve metadata segmentlerinin source ID’leri ayrı |
| Product-level aggregation | Aynı selected review’ler parent altında gruplanır | Tam provenance gerekir; kaynağı synthetic summary ile değiştirme yok |

Burada product aggregation ana mimari olarak seçilmiyor ve chunk ayarı optimize edilmiyor. Farklı temsil, document/chunk sayısını değiştirebilir; **25.000 review minimumunu sağlayan şey chunk sayısı değildir**.

Daha sonraki renderer her selected review için kaynak metninin nereye gittiğini açıklamalıdır. Normalize canonical metni usable olduğu halde bütün review’ü sessizce atmak representation coverage kaybıdır. “25.000 review ingest edildi” ifadesi, yalnız membership dosyasında olup gerçek ingest dışında kalan kayıtları gizlemek için kullanılmamalıdır. Hosted context’te alan sınırlaması ile yerel canonical üyelik ve retrieval kapsamı ayrıca raporlanmalıdır.

### 9.3. Soru split’i ile corpus split’inin ayrılması

Özgün assessment en az 30 soru ve tuning öncesi en az 10 dev / 20 test istiyor. Bunlar **soru düzeyindeki** ayrımlardır; RAG kaynaklarının rastgele train/test corpus’larına bölünmesi talebi değildir. [Özgün assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing)

Test sorusunu cevaplamak için gereken review/metadata, RAG corpus’unda bulunabilir ve normalde bulunmalıdır. Beklenen cevap, soru metni, annotation, scorer gerekçesi, generated output veya araştırmacının sonradan yazdığı cevaplayıcı özetler ingest edilmemelidir.

Product-disjoint soru split’i kullanılacaksa aynı parent’a ait dev/test soruları birlikte gruplanır. Birden fazla ürün içeren sorular grouping’i zorlaştırabilir. Bu tercih dev’de görülen ürünlerden farklı ürünlere soru düzeyinde genelleme ölçmeyi güçlendirir; yalnız 30 soruda kategori ve evidence çeşitliliğini daraltabilir. Assessment’ın zorunlu koşulu gibi uygulanmaz. Corpus’a ilgili test ürünlerinin kaynakları yine dahil kalır.

Corpus önce freeze edilir. Ardından evidence ve sorular hazırlanır; split/politika sabitlenir; dev üzerinde tuning yapılır. Final test sonuçları seçimi, preprocessing’i veya zor örnekleri değiştirmek için kullanılmaz.

### 9.4. Soru yazmadan evidence kapsamı planı

| Gelecekteki soru/evidence sınıfı | Korunması gereken veri | Yorum sınırı |
|---|---|---|
| Review-only | Tam title/body, source ID, parent/variant, varsa zaman | Kullanıcı deneyimi ile doğrulanmış ürün gerçeği ayrılır |
| Metadata-only | Descriptive alanlar, field path, kaynak ve conflict durumu | Tarihsel snapshot; güncel veya klinik doğrulama değil |
| Review + metadata | Açık parent link ve iki kaynak türünün ayrı span’leri | Metadata bilgisi review yazarına mal edilmez |
| Çelişen görüşler | Farklı kaynak kayıtları, olumlu/olumsuz ve azınlık görüşleri | Aynı metin veya üç kayıt bağımsız görüş sayısını kanıtlamaz |
| Insufficient evidence | Soru kapsamı, canonical evidence incelemesi ve gerçekten gönderilen context | Corpus’ta yokluk ile retrieval’ın kaçırması farklı |
| Çok ürünlü karşılaştırma | Her ürün için açık source/parent kimliği ve karşılaştırılabilir alan | Kaynakları ürünler arasında karıştırma; bilinmeyen değeri doldurma yok |

Bu tablo evaluation question set değildir; somut final sorular bu araştırmada oluşturulmadı. Sonraki annotation iki farklı durumu ayırmalıdır: **canonical kaynaklarda destek bulunması** ve **run sırasında modele gönderilen context’in yeterliliği**. Sadece top-k içinde bulunmamak, corpus’un bütünü için yokluk kanıtı değildir.

“Bu örneklemdeki yorumlar” diye kapsamlandırılmış özetler, bütün Amazon veya gerçek kullanıcı nüfusu hakkındaki prevalence iddialarına dönüşmemelidir. Sample’da olumsuz deneyim görülmemesi o deneyimin bulunmadığını kanıtlamaz. Product-level oranlar da seçilmiş kayıt sayısı ve eksik/duplicate sınırlamalarıyla verilir.

### 9.5. Daha sonra mutlaka saklanacak değerlendirme kanıtı

Her run için corpus, representation/index, soru/split/qrels, prompt ve model/config kimliği ayrı kaydedilmeli. Ayrıca retrieval rank/score/source IDs, gerçekten gönderilen context, source segment mapping, ham answer, citations, abstention, çağrı hata/eksik çıktı durumu ve varsa retry ilişkisi saklanmalıdır.

Annotation paketi source-level evidence span’lerini, kabul edilen destek alternatiflerini, rubric sürümünü ve skor bileşenlerini taşımalıdır. Aynı review’den gelen overlap chunk’ları bağımsız ilgili kaynak diye sayma. Qrels bütün ilgili kaynakları kapsamıyorsa “unjudged” kaynakları otomatik yanlış saymanın etkisi ve relevance kapsamı açıklanmalıdır; Stage 2’de ölçülmüş recall sonucu yoktur.

Offline metric replay, yalnız başarılı cevapları saklamakla tamamlanmaz. Failure, missing output ve abstention’ın her metriğin paydasına nasıl girdiği sabitlenmeli; category ve overall raporlar aynı kayıt evreninden hesaplanmalıdır. Metrik değişirse rubric/annotation sürümüyle yeniden hesap yapılabilir; yeni generative cevap istemek replay değildir.

Bunlar gelecekteki baseline ve iki bağlı deneye devredilir. En az dört hipotezin zayıflık gözleminden sonra ve müdahaleden önce kaydedilmesi; ikinci deneyin alternatif açıklamayı ayırması; belirsizlik ve başarısızlıkların raporlanması hâlâ özgün assessment’ın araştırma sorumluluklarıdır. Aşama 2 bu deneyleri yürütmüş sayılmaz.

## 10. Zaman ve kaynak planı

### 10.1. Sekiz saat içinde önerilen Stage 2 payı

**75 dakika hedef, 90 dakika karar sınırı** öneriyorum. Bunlar ölçülmüş runtime veya SLA değildir; gelecekteki indirme, tam scan, sampling, metadata, canonical üretim ve kabul kontrollerinin tümünü kapsayan çalışma bütçesidir. Kaynağa erişim gecikmesi bütün assessment süresinden ayrıca düşülmez; sekiz saat hesabında görünür kalır.

| Gelecekteki iş | Hedef pay | Öncelik |
|---|---:|---|
| Kaynak erişimi/aktarımı, actual URL ve archive identity | 15 dk | Zorunlu; ağ süresi bilinmiyor |
| Tam review scan, eligibility, exact dedup, hash aday sırası | 20 dk | Zorunlu |
| Metadata scan, selected parent lookup ve conflict kaydı | 10 dk | Zorunlu |
| Canonical görünüm, record accounting, yapısal ve sınırlı manuel audit | 20 dk | Zorunlu |
| Digest/manifest, referans kontrolü ve freeze kararı | 10 dk | Zorunlu |
| **Toplam hedef** | **75 dk** | Planlama tahmini |
| Gerektiğinde ayrılabilecek ek pay | **15 dk** | Zorunlu bir sorunu çözmek için; toplam 90 dk karar sınırı |

90. dakikada bütün hard gate’ler bitmemişse eksik corpus’u hazır ilan etme. Önce optional iş kaldırılır; kalan assessment planı açıkça yeniden bütçelenir veya uyumlu veri hazırlığının bloklandığı yazılır. Sekiz saat dolduğunda kategori/minimum/lineage koşullarını gevşeterek tamamlandı denmez.

### 10.2. Bellek ve tarama tasarımı

Ana öneri, JSON nesnelerinin tümünü belleğe yüklemek yerine **bounded-memory scan** ve en fazla 30.000 adaylık sıralı havuzdur. Ancak bu sınır yalnız aday havuzuna aittir: global dedup için görülen fingerprint’ler ve alias referansları uygun evrenle büyür. Çok uzun tek bir kayıt da ayrı bellek baskısı oluşturabilir.

| Ortam | Önerilen gelecek yaklaşım | Belirsizlik |
|---|---|---|
| Apple Silicon, **8 GB RAM** | Başlangıçtan disk tabanlı geçici fingerprint/locator deposu; aday payload’larını gerektiğinde disk üzerinden tut; tek süreç; model yükleme ile eşzamanlı çalıştırma yok | Gerçek memory pressure ve tek-kayıt boyutları **pending implementation** |
| Apple Silicon, **16+ GB RAM** | Aynı streaming sözleşmesi; kompakt fingerprint yapısı bellekte olabilir, payload’lar sınırsız biriktirilmez | “16 GB yeterlidir” benchmark sonucu yok |
| RAM bilinmiyor | 8 GB için önerilen daha tutumlu yol | Gerçek makine bilgisi uygulama öncesi kaydedilir |

SQLite burada standart yerel çalışma alanı seçeneğidir; ikinci canonical veritabanı veya yeni servis kurma gerekçesi değildir. Digest eşleşmesinde byte eşitliği doğrulaması için kaynak payload/locator erişimi korunmalıdır. Yalnız digest’i tutup gerektiğinde orijinal bytes’a dönemeyen dedup yolu sözleşmeyi tamamlamaz. [SQLite kullanım alanları](https://www.sqlite.org/whentouse.html)

Gelecekte minimum plan: **review kaynağına bir tam scan ve metadata kaynağına bir tam scan**. Raw ve stream digest’leri aynı aktarım/okuma yolunda izlenebilir; final source ID’ler scan bitince kesinleştirilir. Global kural değişimi, reserve yetersizliği veya persistence hatası ilave tam scan gerektirebilir; bu maliyet ayrıca kaydedilir. Belgelenen bütünlük için EOF’a ulaşmadan erken durmak uygun değildir.

### 10.3. Disk ve I/O bütçesi

Resmî Hugging Face dosya listesinde bu kategori için yaklaşık **227 MB review + 118 MB metadata** uncompressed JSONL mirror nesneleri gösteriliyor. Yaklaşık **345 MB toplam**, iki yayımlanmış yuvarlak listelenmiş değerin toplamıdır; UCSD gzip download size, yerelde ölçülmüş footprint veya canonical büyüklük değildir. [Review listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/review_categories), [metadata listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/meta_categories)

| Disk bileşeni | Şimdi bilinen / önerilen |
|---|---|
| İki raw gzip arşivi | Gerçek compressed byte size **pending implementation** |
| Tam açılmış dosya kopyaları | Streaming ile zorunlu değil; tercih edilirse ek alan gerekir |
| Dedup/alias/candidate geçici deposu | Kaynak hacmi, tekrarlar ve payload politikasına bağlı; ölçülmedi |
| Canonical raw + normalize selected içerik | Aynı review sayısı text uzunluğunu belirlemez; ölçülmedi |
| Manifest, ID listeleri, audit kayıtları | Veri metnine göre daha küçük olması beklenir; garanti edilmiş boyut yok |
| Veri hazırlığı için boş çalışma alanı | **Yaklaşık 2 GB başlangıç planlama payı**; mirror büyüklüğü ve birkaç geçici kopya varsayımı, kabul garantisi değil |
| Embedding model/cache, vektör/index, deney outputs | Bu 2 GB veri hazırlama payına dahil değil; Aşama 1/sonraki kaynak planına ait |

Alan yetersizse gereksiz açılmış tam kopyalar ve tamamlanmış geçici staging dosyaları kontrollü kaldırılabilir; **freeze için gereken tek raw kaynak/provenance kopyası doğrulanmadan silinmez**. Gelecekte gerçek compressed/decompressed/canonical/temporary boyutlar ayrı kaydedilir.

### 10.4. Somut fallback tetikleyicileri

| Gözlem | Uyumlu fallback / işlem | Kabul edilemeyen kısa yol |
|---|---|---|
| Ana UCSD URL erişilemiyor | Belgelenmiş resmî alternatif adresi değerlendir; actual URL ve kaynak eşdeğerliği kanıtını kaydet | Health_and_Household, 2018, rating-only veya doğrulanmamış mirror’a sessiz geçiş |
| Alternatif kaynak eşdeğerliği doğrulanamıyor | Kaynak kimliğini açık unresolved/blocker olarak kaydet; görev koşulunu netleştirmeden aynı dosya sayma | Aynı dosya adı var diye byte/semantic eşdeğerlik iddiası |
| Şema beklenenden farklı | Raw alanları koru; mapping’i yayımlanmış açıklamalarla karşılaştır; sistematik hatada tam evreni yeniden değerlendir | Loader’ın exception ile satır atlamasını normal kabul etme |
| Metadata coverage düşük | Önce join/parsing/kategori kontrolü; gerçek missing ise reviews tutulur ve kapsam sınırlanır | Inner join ile sorunu görünmez yapmak |
| Metadata kanıtı gerekli değerlendirmeyi desteklemiyor | Descriptive alanları ve conflict’leri incele; kaynak hatası varsa düzelt; gerçek yetersizliği blocker/scope konusu yap | Bilgi veya ürün özelliği üretmek |
| Eligible unique <25.000 | Kaynak bütünlüğü, parser ve eligibility kuralını incele; yalnız gerekçeli ve global politika düzeltmesi | Record çoğaltmak, chunk’ları review saymak, minimumu düşürmek |
| Reserve bitti / yeni eligibility kuralı | Aynı frozen kaynağı global kuralla yeniden tara | Model sonucuna göre “daha iyi” kayıt seçmek |
| Memory pressure veya swap sorunu | Disk tabanlı fingerprint/payload deposu; batch/buffer küçültme | Canonical metni sessiz truncate etmek |
| Preprocessing yavaş | Near-duplicate analizi, kapsamlı dil sınıflama ve dekoratif grafikler gibi optional işleri bırak | Hash/lineage/sayı uzlaştırma gate’lerini atlamak |
| Hosted görünüm koşullara uymuyor | Gerçek gerekli pasaj için versioned exposure kararı; gerekirse sonraki generator kısıtını yeniden değerlendir | user_id silindi diye bütün serbest metni otomatik uygun saymak |

İlk planda fuzzy near-dedup, çeviri, LLM cleaning, dağıtık framework, image/video indirme ve tüm kategori için embedding yoktur. Optional analizleri çıkarmak veri bütünlüğü kontrollerini çıkarmakla aynı şey değildir.

## 11. Research log ve report notları

Aşağıdaki metinler gelecekte **RESEARCH_LOG.md** ve **REPORT.md** içine uyarlanabilecek **planlanmış karar kayıtlarıdır**. Örnekleme veya audit tamamlandı şeklinde yazılmamıştır. Gerçek uygulama tarihi, config/digest ve sonuçlar daha sonra eklenmelidir.

| Planlanan log girdisi | Gerekçe / kanıt | Uygulama sonrası eklenecek |
|---|---|---|
| “Amazon Reviews 2023 Health_and_Personal_Care raw review–metadata çiftini kullanmayı planlıyoruz.” | Özgün assessment ve resmî kategori dokümanı | Actual URL, revision varsa, byte size, archive/stream SHA |
| “Final uygun review hedefini exact-byte dedup sonrasında 25.000 olarak belirlemeyi öneriyoruz.” | Kullanıcının Stage 2 operasyonel yorumu; metadata/chunk minimuma sayılmıyor | Aşama sayaçları ve final membership listesi |
| “Tam uygun evrenden seed 42 hash sırası ve en fazla 5.000 rezerv kullanmayı planlıyoruz.” | Dosya sırasından bağımsız içerik üyeliği ve açık replacement sırası | Gerçek policy/config digest, candidate/reserve/promoted sayıları |
| “Aşama 1 reservoir önerisini hash sırasıyla netleştirmeyi öneriyoruz.” | Aynı review düzeyindeki hedef; rezerv ve top-up sözleşmesi daha açık | Uygulanan karar ve varsa fallback gerekçesi |
| “Metadata’yı parent_asin üzerinden left lookup ile bağlamayı planlıyoruz.” | Review’leri missing metadata nedeniyle düşürmeme; variant/parent ayrımı | İki coverage paydası, unmatched/conflicting kaynak listesi |
| “Minimal normalization ve raw kaynak referanslarını birlikte tutmayı planlıyoruz.” | Negation, sayı, birim ve citation sadakati | Mapping/normalization sürümü, manuel QA ve dönüşüm sayaçları |
| “Exact-byte duplicate’ları alias ile tekilleştirip text/near duplicate’ları otomatik silmemeyi öneriyoruz.” | Metin eşitliği review-event uniqueness kanıtı değil | Gruplar, removal/alias sayısı ve sınırlamalar |
| “Canonical JSONL + manifest ile final soru hazırlığından önce corpus’u freeze etmeyi planlıyoruz.” | Aynı corpus üzerinde karşılaştırma; exact source lineage | Canonical digest’ler, hard gate sonuçları, freeze zamanı |
| “Metric replay’i saved outputs ve annotations üzerinden kurmayı planlıyoruz.” | Özgün assessment’ın yeni generative çağrı olmadan yeniden hesap şartı | Rubric/denominator sürümü ve replay sonucu |
| “Raw dataset redistribution iznini MIT kod lisansından türetmeyeceğiz.” | Dataset yazarının ayrı açıklaması | Yetkili evidence paylaşım kapsamı ve kaynak rebuild erişimi |

REPORT.md içinde gelecekte şu ayrım korunmalı: **kaynakta yayımlanmış bilgi → önerilen/uygulanan politika → gerçekten ölçülen sonuç → sonucun sınırı**. Örneğin resmi kategori item sayısı kendi matched metadata sayımızın yerine yazılmaz; proposed 75 dakika gerçek elapsed time gibi sunulmaz.

Araştırma log’u sonunda, kullanılan birincil kaynaklar, doküman çelişkileri, bilinmeyen actual schema/match rates ve alınan kararların nedenleri bulunmalı. Daha sonra uygulamadan sapma olursa eski plan silinmemeli; karar değişikliği, zamanı ve hangi run’ları etkilediği eklenmelidir.

Bu rapor AI destekli araştırma/karar metnidir. Özgün assessment’ın AI ve dış kaynak kullanımını açıklama koşulu için, gelecekte hangi önerilerin alındığı, hangilerinin değiştirildiği ve hangi doğrulamaların insan/uygulama tarafından yapıldığı dürüstçe kaydedilmelidir.

## 12. Açık sorular ve son checklist

### 12.1. Planı maddi olarak değiştirebilecek açık konular

Bu sorular araştırma raporunun teslimini engellemiyor; cevapları uygulamanın giriş/kabul kontrollerine aittir. Şu anda bilinmeyenleri varsayılan başarılı sonuçlarla doldurmak doğru olmaz.

| Açık konu | Neden önemli? | Gelecekte nasıl çözülecek? |
|---|---|---|
| İstenen UCSD dosya çiftine erişilebiliyor mu; actual source identity nedir? | Aynı category/release ve tekrar üretim | Gerçek erişim, bütünlük, revision varsa ve digest kaydı; eşdeğerliği bilinmeyen fallback açık kalır |
| Raw review gerçekten hangi timestamp/helpfulness key’lerini ve tipleri taşıyor? | Sessiz null veya yanlış tarih normalizasyonu riski | Actual schema/alias/units kontrolü; çelişkili değerleri birleştirmeme |
| Uygun unique evren 25.000’i karşılıyor mu? | Assessment minimumu | Tam scan ve record accounting; şimdi oran veya sayı bilinmiyor |
| Matching metadata ne kadar kullanılabilir ve ne kadar çelişkili? | Metadata/combined question evidence | Key match yanında descriptive/conflict coverage; gerekli kanıtın varlığını manuel doğrulama |
| Dil ve metin yapısı Aşama 1 temsil/encoder kapsamına uyuyor mu? | Temsil kaybı ve değerlendirme kapsamı | Sabit manuel örneklem/exception incelemesi; gerektiğinde sonraki aşamada açık karar |
| Gerçek Apple Silicon RAM/disk ve ağ koşulu nedir? | Bounded-memory çalışma ve 75/90 dakika planı | Ortam bilgisi; 8 GB temkinli varsayılanı |
| Hosted generation için gerekli metin görünümü uygun mu? | Kaynağı korurken gerçekten gönderilebilecek evidence | Gerçek pasajlara dayalı exposure kontrolü; koşullar karşılanmıyorsa generator planına devir |
| Assessment source evidence’ı hangi paylaşım kapsamıyla teslim edilecek? | Kaynak sadakatini bağımsız denetleme | Görev beklentisi ve kullanım kapsamını netleştirme; checksum rebuild ve izinli evidence yolu |

**Şimdi yeniden açılmayan konular:** Yeni vector DB benchmark’ı, alternatif embedding taraması, chunk/k tuning’i, hazır evaluation soruları ve model performansı. Mevcut veride somut bir gereksinim gösterilmeden bu aşamanın kapsamına eklenmiyorlar.

### 12.2. Araştırma teslimi kontrolü

| Kontrol | Durum |
|---|---|
| Sağlanan Stage 2 prompt’u ve erişilebilir özgün assessment okundu | **PASS — doküman incelemesi** |
| Resmî kaynaklar, yayımlanmış şema ve belgelerdeki belirsizlikler ayrıldı | **PASS — araştırma** |
| Her ana karar için öneri, trade-off, fallback ve gelecekte kabul kontrolü verildi | **PASS — spesifikasyon** |
| Arşiv/data viewer/kayıt audit’i, sampling veya RAG deneyi yapılmadı | **PASS — araştırma kapsamı korundu** |
| Ölçülmemiş sayı/digest/runtime başarı sonucu gibi sunulmadı | **PASS — durum ayrımı** |
| Kod, çalıştırma komutu veya final soru seti yerine prose/tablo sözleşmesi verildi | **PASS — istenen format** |

Bu PASS’ler **corpus hazır** demek değildir. Aşağıdaki teknik hazırlık kontrollerinin tamamı henüz uygulanmamıştır.

### 12.3. Corpus hazırlığı için pass/fail checklist

| Gelecekteki kontrol | PASS koşulu / aksi durum | Durum |
|---|---|---|
| Doğru review–metadata source pair | Release/kategori/actual URL açık; farklı kaynak sessiz kullanılmamış | **pending implementation** |
| Arşiv ve stream integrity | Tam kaynaklar EOF’a kadar okunmuş; archive ve stream kimlikleri ayrı kayıtlı | **pending implementation** |
| Kaynak drift’i | Frozen identity eşleşiyor veya değişim ayrı sürüm/transfer kaydıyla açıklanmış | **pending implementation** |
| Actual schema ve alias’lar | Zorunlu alan ve timestamp/helpfulness mapping/birim politikası doğrulanmış | **pending implementation** |
| Parse ve quarantine muhasebesi | Her nonblank satırın aşama/terminal nedeni belli; açıklanamayan kayıp 0 | **pending implementation** |
| Eligibility | Her final review’de kullanılabilir parent ve title/body metni var | **pending implementation** |
| Exact-byte dedup | Bütün retained/removed kararları aynı kurala uyuyor; farklı bytes collision 0 | **pending implementation** |
| Sampling tekrar üretimi | Aynı kaynak/politika aynı priority/membership; selected ve reserve listeleri kayıtlı | **pending implementation** |
| Top-up | Yalnız ilan edilen global kurallar; her promotion gerekçesi ve sırası kayıtlı | **pending implementation** |
| Final minimum | En az 25.000 uygun source review; metadata/doc/chunk sayılmamış | **pending implementation** |
| Join bütünlüğü | Her link mevcut source ID’ye ve aynı parent’a gidiyor; review çoğalması 0 | **pending implementation** |
| Metadata coverage | Review/parent paydaları, descriptive yetersizlik ve conflict’ler ayrı raporlu | **pending implementation** |
| Kapsam ve dağılım | Parent derinlik/yoğunlaşma ve rating/tarih/unknown dağılımları açıklanmış | **pending implementation** |
| Anlamı koruma | Dönüşüm sürümü/field mapping var; negation/sayı/birim/isim kaybı giderilmiş | **pending implementation** |
| Dil ve exposure | İncelenen kapsam/yöntem belli; hosted görünümün kaybı ve sınırları açık | **pending implementation** |
| Canonical serialization | Encoding, satır/key/array/numeric kuralları ve runtime sabit; file digest’leri kayıtlı | **pending implementation** |
| Source/citation çözümü | Bütün canonical kaynak, alias ve metadata linkleri çözülüyor; ID collision 0 | **pending implementation** |
| Static manifest fingerprint | Üyelik/içerik/policy identity kapsanmış; self-hash veya dinamik alan sorunu yok | **pending implementation** |
| Freeze kapısı | Bütün hard gate’ler PASS; kalan warning’ler gerekçeli ve kanıt kapsamına uygun | **pending implementation** |
| Paylaşım / source audit yolu | Zorunlu evidence’a yetkili erişim veya doğrulanabilir rebuild yolu açık | **pending implementation** |

Sonraki aşamalara devredilen ayrı kontroller de henüz çalıştırılmadı: her comparable run’ın aynı corpus fingerprint’i kullanması; soru/split/qrels’in ayrı sürümlenmesi; generated/gold metnin ingest dışında kalması; source span’den gerçek context’e mapping; **yeni generative çağrı olmadan metric replay**. Bunların durumu da **pending implementation** olup veri freeze sırasında yapılmış gibi raporlanmamalıdır.

## 13. Kaynaklar

**Bütün çevrimiçi kaynaklara erişim tarihi: 19 Ekim 2026.** Aşağıda yayın/revision tarihi yalnız doğrulanabildiği ölçüde veriliyor. Main URL’ler hareketli olabilir; erişim tarihi değişmez source revision yerine geçmez. Makale/standart atfı bu kategori üzerinde yapılmış performans veya kalite ölçümü değildir.

### Görev ve dataset kaynakları

| Kaynak | Otorite / tarih | Desteklediği karar |
|---|---|---|
| [Özgün AIMultiple assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) | Görev sahibi; belge revision/tarih bilgisi verilmedi, metin doğrudan okundu | Minimum veri, aynı corpus, araştırma/evaluation, saved-output replay |
| Kullanıcının aimultiple-stage2-data-research-prompt(1).md dosyası | Bu görüşmede verilen doğrudan görev metni | Araştırma kapsamı, conservative final count, zorunlu 13 bölüm |
| Bu görüşmedeki aimultiple-stage1-research-report-tr.md | Önceki karar araştırması; kabul/uygulama kanıtı değil | Mimari bağlam ve reservoir önerisinin netleştirilmesi |
| [Amazon Reviews’23 resmî dokümanı](https://amazon-reviews-2023.github.io/) | McAuley Lab; ©2024, kesin son güncelleme belirsiz | Release/kategori, yayımlanmış istatistikler, review/metadata sözlüğü |
| [Native JSONL yükleme ve şema örnekleri](https://amazon-reviews-2023.github.io/data_loading/jsonl.html) | Dataset yazarları; kesin sayfa güncellemesi belirtilmedi | Raw yapı, arrays/dictionaries, native alan tipleri |
| [Hugging Face yükleme örnekleri](https://amazon-reviews-2023.github.io/data_loading/huggingface.html) | Dataset yazarları; kesin sayfa güncellemesi belirtilmedi | Loader görünümünün raw kaynaktan ayrılması |
| [Resmî Hugging Face dataset card](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023) | McAuley-Lab organizasyonu; main, 19 Ekim 2026 görünümü | Dağıtım/provenance ve kullanım bağlamı |
| [Resmî README’nin doküman metni](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/raw/main/README.md) | McAuley-Lab; hareketli main | Config/raw dosya ayrımı; belgelenen alternatif UCSD adresleri |
| [Amazon-Reviews-2023.py loader kaynak metni](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/blob/main/Amazon-Reviews-2023.py) | Dataset yazarları; kaynak okundu, çalıştırılmadı | details/price dönüşümleri, optional alanlar, hata atlama riski |
| [Resmî review dosya listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/review_categories) | McAuley-Lab; erişim günündeki dosya metadata’sı | Kategori varlığı ve yayımlanmış yaklaşık uncompressed mirror boyutu |
| [Resmî metadata dosya listesi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/tree/main/raw/meta_categories) | McAuley-Lab; erişim günündeki dosya metadata’sı | Matching raw metadata dosya kimliği ve listelenmiş boyutu |
| [Metadata dosya geçmişi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/commits/main/raw/meta_categories) | McAuley-Lab commit geçmişi; Şubat 2024 ekleme/ad değişikliği kayıtları | Yayın geçmişi ile gerçek frozen digest’in ayrılması |
| [Loader geçmişi](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/commits/main/Amazon-Reviews-2023.py) | McAuley-Lab; 6 Mart 2024 dosya adı geçmişi | Main URL’nin revision pin olmadığı |
| [Bridging Language and Items for Retrieval and Recommendation: Benchmarking LLMs as Semantic Encoders](https://arxiv.org/abs/2403.03952v2) | Hou ve diğerleri; v1 6 Mart 2024, v2 20 Nisan 2026 | Dataset/BLaIR araştırma bağlamı; v2 seçimi açık |
| [AmazonReviews2023 resmî repository](https://github.com/hyp1231/AmazonReviews2023) | Dataset yazarları; resmî siteden bağlı repository | Kod ve işleme dokümanının provenance’ı |
| [Benchmark preprocessing açıklaması](https://github.com/hyp1231/AmazonReviews2023/blob/main/benchmark_scripts/README.md) | Dataset yazarları; hareketli main | Recommendation türevlerinin raw RAG corpus yerine geçirilmemesi |
| [Repository MIT LICENSE](https://github.com/hyp1231/AmazonReviews2023/blob/main/LICENSE) | Kod sahibinin lisans metni | Yazılım lisansı ile ham dataset izin kapsamını ayırma |
| [Dataset lisansı hakkında yazar yanıtı](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/discussions/1) | McAuley-Lab hyp1231; 8 Mart ve 8 Aralık 2024 yanıtları | Raw redistribution izni varsaymama; attribution/paylaşım belirsizliği |

### Teknik ve yöntem kaynakları

| Kaynak | Otorite / tarih | Desteklediği karar |
|---|---|---|
| [Random Sampling with a Reservoir](https://www.cs.umd.edu/~samir/498/vitter.pdf) | Jeffrey S. Vitter, 1985; akademik makalenin üniversite kopyası | Review düzeyinde reservoir fallback’in temel yöntemi |
| [Bottom-k and Priority Sampling, Set Similarity and Subset Sums with Minimal Independence](https://arxiv.org/abs/1303.5479) | Mikkel Thorup, 2013 | Küçük hash öncelikleriyle seçim bağlamı; önerilen SHA düzeninin garanti sınırı |
| [Python 3.12 random](https://docs.python.org/3.12/library/random.html) | Python resmî dokümanı; sürüm ailesi 3.12, kesin sayfa update belirtilmedi | RNG/seed/sürüm ve tekrar üretim |
| [Python 3.12 hashlib](https://docs.python.org/3.12/library/hashlib.html) | Python resmî dokümanı | SHA-256; kalıcı digest seçimi |
| [Python 3.12 json](https://docs.python.org/3.12/library/json.html) | Python resmî dokümanı | Strict parse, nonfinite/duplicate key ve serialization davranışı |
| [Python 3.12 gzip](https://docs.python.org/3.12/library/gzip.html) | Python resmî dokümanı | Compressed bytes ile decompressed stream kimliği |
| [JSON Lines](https://jsonlines.org/) | Formatın teknik dokümanı; kesin içerik update tarihi belirtilmedi | UTF-8, object-per-line için daraltılmış canonical sözleşme |
| [RFC 8785 — JSON Canonicalization Scheme](https://www.rfc-editor.org/info/rfc8785/) | RFC Editor, Haziran 2020 | Key sorting’in tek başına JCS olmadığı |
| [Unicode Standard Annex #15, revision 57](https://www.unicode.org/reports/tr15/tr15-57.html) | Unicode Consortium, 30 Temmuz 2025, Unicode 17.0.0 | NFC/NFKC ayrımı ve normalize metin provenance’ı |
| [W3C PROV Overview](https://www.w3.org/TR/prov-overview/) | W3C, 30 Nisan 2013 | Kaynak, dönüşüm ve türetilmiş varlık ayrımı |
| [Apache Parquet overview](https://parquet.apache.org/docs/overview/) | Apache projesi; erişim günündeki resmî doküman | Canonical format trade-off’u; columnar depolama |
| [Appropriate Uses For SQLite](https://www.sqlite.org/whentouse.html) | SQLite projesi; kesin sayfa update belirtilmedi | Yerel disk tabanlı dedup/lookup çalışma alanı |
| [Gemini API Additional Terms of Service](https://ai.google.dev/gemini-api/terms) | Google, yürürlük 23 Mart 2026 | Ücretsiz hosted kullanım için exposure politikası; Stage 1 bağlantısı |

### Gelecekte kullanılacak fakat bu araştırmada açılmayan arşiv girdileri

- Ana review: [Health_and_Personal_Care.jsonl.gz](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/review_categories/Health_and_Personal_Care.jsonl.gz).
- Ana metadata: [meta_Health_and_Personal_Care.jsonl.gz](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/meta_categories/meta_Health_and_Personal_Care.jsonl.gz).
- Resmî README’de belgelenen alternatif review adresi: [datarepo.eng.ucsd.edu review](https://datarepo.eng.ucsd.edu/mcauley_group/data/amazon_2023/raw/review_categories/Health_and_Personal_Care.jsonl.gz).
- Resmî README’de belgelenen alternatif metadata adresi: [datarepo.eng.ucsd.edu metadata](https://datarepo.eng.ucsd.edu/mcauley_group/data/amazon_2023/raw/meta_categories/meta_Health_and_Personal_Care.jsonl.gz).

Bu adreslerin kullanılabilirliği, redirect’leri, archive byte boyutları, checksum’ları ve birbirleriyle gerçek eşdeğerliği **pending implementation** durumundadır. Arşivler bu araştırmada indirilmedi, stream edilmedi veya kayıt örneği için açılmadı.

## Stage 2 Decision Sheet

**Statü:** Benimsenmesi önerilen varsayılanlar. Veri gerektiren kesinleştirmeler aşağıda açıkça işaretli; bu tablo bir completed audit değildir.

| Karar | Somut varsayılan | Kesinleştirme durumu |
|---|---|---|
| Dataset / kategori | **Amazon Reviews 2023 — Health_and_Personal_Care** | Kaynak seçimi önerildi; actual dosya kimliği bekliyor |
| Kaynak çifti | Kullanıcının verdiği iki UCSD raw .jsonl.gz dosyası | Erişim/bütünlük/hash: **pending implementation** |
| Final minimum / hedef | **25.000 uygun review, exact-byte dedup sonrası** | Gerçek evren ve final count: **pending implementation** |
| Örnekleme birimi | Review kaydı; bütün uygun kaynak evreni | Tam scan gerektirir |
| Ana algoritma | **SHA-256 hash sırası** | Bölüm 5.3 sözleşmesi; implementation doğrulaması bekliyor |
| Seed / namespace | **42 / aimultiple-stage2-review-sampling-v1** | Önerilen sabit |
| Ana / rezerv | İlk **25.000** + sonraki en fazla **5.000**; reserve corpus dışı | Gerçek reserve/promotion sayısı bekliyor |
| Cap / kota | Ürün cap’i, rating/tarih/helpfulness/verified kotası **yok** | Dağılım/kanıt kapsamı audit’i bekliyor |
| Minimum metin | Usable title **veya** body; keyfi minimum kelime sayısı yok | Actual usability kontrolü bekliyor |
| Duplicate | Tam ham satır bytes’ı; yalnız terminal LF/CRLF hariç; earliest locator + alias | Oran/byte collision kontrolü bekliyor |
| Metadata | parent_asin ile **left lookup**, bütün geçerli matching kaynaklar | Missing/conflict/coverage: **pending implementation** |
| Çoklu metadata | Ayrı source ID listesi; review çoğaltma veya sessiz factual merge yok | Cardinality/link audit’i bekliyor |
| Temizleme / dil | Hamı koru; minimal NFC/whitespace/markup; English filtresi/çeviri/LLM rewrite yok | Gerçek mapping, dil ve exposure uygunluğu bekliyor |
| Kimlik | Generated: source kind + **tam stream SHA-256 + fiziksel satır**; native ID’ler ayrıca | Digest/locator/collision kontrolleri bekliyor |
| Canonical | **reviews.jsonl + metadata.jsonl**, tek master sözleşme | İçerik ve deterministik byte üretimi bekliyor |
| Freeze | Üyelik + canonical içerik + linkler + policy/config identity + manifest | Bütün hard gate’ler geçmeden yapılmaz |
| Evaluation sınırı | Kaynak evidence corpus’ta; soru/gold/annotation/generated output dışında | Soru/split/qrels sonraki aşamada ayrı freeze |
| Devir | Aynı canonical corpus üzerinde versioned doküman/chunk/index deneyleri | Chunk/k/model tuning bu raporda yapılmadı |
| Zaman / RAM | **75 dk hedef, 90 dk karar sınırı**; RAM bilinmiyorsa 8 GB için disk desteği | Planlama tahmini; gerçek runtime/RAM/disk bekliyor |
| Teslim / tekrar üretim | Checksum rebuild + source lineage + izinli evidence; saved-output metric replay | Evidence paylaşım kapsamı ve replay: **pending implementation** |




