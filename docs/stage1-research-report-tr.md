# AIMultiple RAG Assessment — Aşama 1 Araştırma ve Mimari Karar Raporu

**Araştırma tarihi:** 19 Ekim 2026  
**Amaç:** Sekiz saatlik “Build and Investigate a RAG System” assessment’ı için teknoloji ve başlangıç mimarisini seçmek.  
**Kapsam:** Teknoloji araştırması ve deneylere hazırlık. Bu belge bir uygulama, tamamlanmış benchmark veya deney sonuç raporu değildir.

**Orijinal assessment:** [Build and Investigate a RAG System](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing). Belgenin içeriği doğrudan okunarak ekli araştırma promptundaki gereksinimler kontrol edildi.

## Bulguların nasıl okunacağı

Bu raporda dört farklı bilgi türü ayrılıyor:

| Bilgi türü | Anlamı |
|---|---|
| **Doğrulanmış teknik bilgi** | Araştırma tarihinde açılan resmi doküman, model kartı, kaynak kodu veya paket kaydıyla destekleniyor. |
| **Yayımlanmış benchmark** | Kaynağın kendi deneyinden geliyor; bu assessment’ın veri setinde ölçülmüş sonuç anlamına gelmiyor. |
| **Mühendislik kararı / hesap** | Verilen kısıtlara göre önerim veya açık varsayımlardan hesaplanan kaynak bütçesi. |
| **Uygulamada doğrulanacak** | Kullanıcının gerçek API kotası, Mac modeli, çalışma süresi ve bu corpus’taki kalite gibi henüz ölçülmemiş bilgiler. |

Araştırmada seçilen beş ana paketin **Python 3.12 / Apple Silicon / macOS 14 hedefinde birlikte çözülebildiği** ayrıca kontrol edildi. Paket kurulumu, fiziksel Mac üzerinde inference, gerçek API üretimi veya Amazon corpus benchmark’ı yapılmadı. Dolayısıyla aşağıdaki zaman ve kalite değerlendirmeleri ölçülmüş sonuç gibi okunmamalı.

---

# Bölüm 1 — Yönetici Özeti

## Önerdiğim başlangıç

**LanceDB üzerinde exact dense search, BGE-base embedding, Gemini 3.8 Flash ve küçük bir Python pipeline kullan.** Yorumlarla metadata’yı farklı kaynak türleri olarak tut; aynı parent_asin üzerinden ilişkilendir. Değerlendirme için kaydedilmiş kanıtlar ve açık Python metrikleri kullan.

| Katman | Seçim |
|---|---|
| Corpus | Temizlikten sonra **25.000 ayrı review kaydı** ve bunların mevcut eşleşen metadata kayıtları |
| Doküman mimarisi | **C: ayrı review ve metadata dokümanları**, ortak vektör tablosu, parent_asin bağlantısı |
| Embedding | **BAAI/bge-base-en-v1.5**, 768 boyut, normalize edilmiş float32 vektörler |
| Hafif alternatif | **BAAI/bge-small-en-v1.5**; gerekiyorsa deneyler başlamadan seçilecek |
| Vektör veritabanı | **LanceDB OSS**, yerel ve kalıcı |
| Arama algoritması | **Exhaustive / exact scan**, ANN indeksi kurulmadan |
| Benzerlik | **Cosine**, sorgu ve dokümanlarda L2 normalization |
| Başlangıç retrieval | **k = 5**, açık token bütçesi, benzerliğe göre sıralama |
| Generative model | **gemini-3.8-flash**, Gemini API Free Tier; hesap kotası kontrol edilecek |
| Bağımsız yedek | **mistral-small-2603**, Mistral Free mode; erişim ve kota ayrıca kontrol edilecek |
| Orchestration | Python standard library + SentenceTransformers + LanceDB + sağlayıcının resmi SDK’sı |
| Evaluation | Retrieval metrikleri + cevap rubriği + kaynakla desteklenme etiketleri; API’siz yeniden hesaplama |
| Ortam | Native ARM64 Python 3.12, uv, proje sanal ortamı, kilitlenmiş bağımlılıklar |

Bu seçimde embedding modelini ve veritabanını değiştirerek uzun bir model yarışması yapmaya gerek yok. Assessment’ın ağırlığı, çalışan bir baseline üzerinde **bir zayıflığın nedenini kontrollü biçimde araştırmakta**. Orijinal görev, ikinci deneyin birinci deneyin açıklamasını alternatif bir açıklamadan ayırmasını istiyor; ikinci bir sistem iyileştirmesi zorunlu değil. [Assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing)

## Kararı etkileyen beş önemli sonuç

1. **ANN bu ölçekte gerekli görünmüyor.** Sınırlı sayıda değerlendirme sorgusu için exact arama, indeks eğitimini ve yaklaşık aramanın ek hata kaynağını ortadan kaldırır. Bu tercih, FAISS’in az sayıda sorguda Flat aramayı öneren resmi rehberiyle de uyumlu. [FAISS indeks seçim rehberi](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index)
2. **FAISS’i birincil veritabanı seçmiyorum.** Performansı uygun; ancak kendi başına bir benzerlik arama kütüphanesi. Görevin “vector database” ifadesini LanceDB ile daha doğrudan karşılıyoruz. [FAISS](https://github.com/facebookresearch/faiss), [LanceDB](https://github.com/lancedb/lancedb)
3. **En yeni embedding otomatik olarak en iyi seçim değil.** Qwen3, Granite R2 ve Ekim 2026’da çıkan EmbeddingGemma 2 gerçek alternatifler. Ancak bu Amazon QA corpus’unda BGE’den daha iyi olduklarını gösteren karşılaştırmalı bir ölçüm bulunmadı. [Qwen3](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B), [EmbeddingGemma 2](https://blog.google/innovation-and-ai/technology/developers-tools/embeddinggemma-2/)
4. **Ücretsiz API kapasitesi başlangıç koşulu.** Önerilen plan 120 değerlendirme çıktısı ve paylarla 150 API denemesi içeriyor. Gemini ve Mistral için bu kapasitenin kullanıcının hesabında bulunduğu henüz doğrulanmış değil. [Gemini kotaları](https://ai.google.dev/gemini-api/docs/rate-limits), [Mistral kotaları](https://help.mistral.ai/en/articles/698531-why-am-i-hitting-api-rate-limits-and-how-do-i-increase-them)
5. **Kaynak numarası üretmek grounding değildir.** Cevaptaki iddianın atıf yapılan metin tarafından desteklenip desteklenmediğini ayrıca değerlendirmek gerekir. [ALCE: Enabling Large Language Models to Generate Text with Citations](https://aclanthology.org/2023.emnlp-main.398/)

---

# Bölüm 2 — Teknoloji Karşılaştırmaları

## 2.1 Vektör veritabanları

Tablodaki hız ve uygulama değerlendirmeleri mühendislik yargısıdır. Aynı veri, donanım ve vektörlerle yapılmış bir Mac latency benchmark’ı değildir.

| Seçenek | Lisans ve yerel çalışma | Exact / ANN, persistence | Metadata ve Python | Bu görevde değerlendirme |
|---|---|---|---|---|
| **FAISS** | MIT; C++/Python kütüphanesi | IndexFlatIP / IndexFlatL2 exact; HNSW/IVF seçenekleri; indeks dosyaya yazılabilir | Dokümanlar, kaynak eşlemeleri ve zengin filtreler için ek düzen gerekir | Güçlü arama motoru; tek başına veritabanı sayılması yorum gerektiriyor |
| **Chroma** | Apache-2.0; embedded PersistentClient | Yerel single-node yolunda HNSW ANN; kalıcı koleksiyon | Doküman ve metadata filtreleri kolay | Kullanışlı; baseline’a ANN parametreleri ve ek retrieval değişkenleri getiriyor |
| **Qdrant client local mode** | Apache-2.0; Python içinde, path veya bellek | NumPy üzerinden exact arama; yerel persistence | Güçlü payload filtreleri, kolay istemci | 20.000 nokta üzerinde ölçek uyarısı ve tek storage path kilidi var; bu corpus için ilk tercihim değil |
| **LanceDB OSS** | Apache-2.0; embedded, yerel disk | İndekssiz exact tarama; isteğe bağlı IVF/HNSW aileleri; tablo sürümleri | Vektör, metin, ID ve metadata aynı tabloda | **En uygun başlangıç** |
| **Qdrant Edge** | Apache-2.0; ayrı embedded Rust motoru ve Python binding | Yerel shard ve gerçek motor işlemleri | qdrant-client local mode’dan farklı bir ürün | Güncel bir seçenek; beta durumunun bu sekiz saatlik görevde belirgin karşılığı yok |

Kaynaklar: [FAISS](https://github.com/facebookresearch/faiss), [Chroma koleksiyon yapılandırması](https://docs.trychroma.com/docs/collections/configure), [Qdrant yerel istemci kaynak kodu](https://github.com/qdrant/qdrant-client/blob/master/qdrant_client/local/qdrant_local.py), [Qdrant dense scoring kodu](https://github.com/qdrant/qdrant-client/blob/master/qdrant_client/local/local_collection.py), [LanceDB vector search](https://docs.lancedb.com/search/vector-search), [Qdrant Edge](https://qdrant.tech/documentation/edge/).

**Qdrant ayrımı önemli:** client local mode, kendi makinenizde çalışan Qdrant server ve Qdrant Edge aynı şey değil. Yerel istemcideki 20.000 uyarısı bir kapasite yasağı değil; bu uygulamanın küçük ölçekli kullanımına ilişkin uyarı. Bu yolu kullanıp HNSW ef_search değiştirerek anlamlı bir ANN deneyi yaptığını varsaymak hatalı olur.

**Apple Silicon:** LanceDB 0.40.0 için macOS ARM64 wheel yayımlanmış durumda; aşağıdaki uyumluluk kontrolü de bu paketi kapsıyor. FAISS’in güncel faiss-cpu paketinin platform koşulları ayrıca kontrol edilmeli. Qdrant Edge’in Python paketi qdrant-edge-py; güncel beta seçeneği 0.8.0. [LanceDB PyPI](https://pypi.org/project/lancedb/), [FAISS CPU PyPI](https://pypi.org/project/faiss-cpu/), [Qdrant Edge PyPI](https://pypi.org/project/qdrant-edge-py/)

### Ağırlıklı karar matrisi

Prompttaki ağırlıkları korudum: gereksinime uygunluk %25, uygulama sadeliği %20, performans/kalite %20, deney kontrolü %20, kaynak verimliliği %15. Zorunlu koşullar ayrıca bir geçiş şartı; yüksek puan, karşılanmayan bir koşulu telafi etmiyor.

**Puanlar 1–5 arasında öznel mühendislik puanlarıdır; ölçülmüş benchmark değildir.** Buradaki performans/kalite, veritabanının bu araştırma yüküne uygunluğunu anlatır; aynı exact sıralamanın semantik doğruluğunu değiştirdiği iddia edilmiyor.

| Seçenek | Uygunluk %25 | Sadelik %20 | Performans %20 | Kontrol %20 | Kaynak %15 | Ağırlıklı sonuç |
|---|---:|---:|---:|---:|---:|---:|
| **LanceDB exact** | 5 | 5 | 4 | 5 | 5 | **4,80** |
| Chroma | 5 | 4 | 4 | 3 | 4 | 4,05 |
| Qdrant client local | 5 | 4 | 3 | 4 | 3 | 3,90 |
| Qdrant Edge | 5 | 3 | 4 | 3 | 4 | 3,85 |
| FAISS + ayrıca belge deposu | 2 | 3 | 4 | 5 | 5 | 3,65 |

FAISS’in uygunluk puanındaki düşüklük, değerlendiricinin FAISS’i kesin olarak reddedeceği anlamına gelmiyor. Entegre bir DB seçerek bu yoruma ihtiyaç bırakmamak ve ek metadata deposu yazmamak tercih ediliyor.

### Hangi indeks?

**LanceDB’de ANN vector index oluşturma; exhaustive scan kullan.** Exact yolun korunması için bypass_vector_index davranışını açık seç. Cosine mesafesini de açık belirt; indekssiz aramada varsayılan mesafe l2. [LanceDB arama dokümanı](https://docs.lancedb.com/search/vector-search)

Bu boyutta ANN’in sağlayacağı olası hız kazancı, embedding ve API süresinden daha küçük bir toplam kazanç olabilir. Bunu bir ölçüm olarak değil, sorgu sayısının azlığına dayanan kaynak önceliği olarak değerlendiriyorum. İleride gerçek arama süresi darboğaz olursa ANN ayrıca incelenebilir.

### Bellek hesabı

Float32 vektörlerin ham boyutu:

**Bellek = vektör sayısı × boyut × 4 byte.**

| Vektör sayısı | 384 boyut | 768 boyut | 1.024 boyut |
|---:|---:|---:|---:|
| 25.000 | 38,40 MB | 76,80 MB | 102,40 MB |
| 30.000 | 46,08 MB | 92,16 MB | 122,88 MB |
| 50.000 | 76,80 MB | 153,60 MB | 204,80 MB |

Bunlar ondalık MB cinsinden aritmetik sonuçlar; tüm programın RAM tüketimi değil. Metin, metadata, PyTorch, model ağırlıkları, ara tensorlar ve kopyalar eklenir. Review sayısı ile vektör sayısı da aynı değildir: ayrı metadata dokümanları ve uzun metinlerin chunk’ları sayıyı artırır.

## 2.2 Embedding modelleri

M = milyon parametre. Model boyutları yaklaşık; çalışma belleği batch boyutuna, metin uzunluğuna ve dtype’a bağlıdır. Aşağıdaki bağlam uzunluğu üretici tarafından desteklenen veya gerçek SentenceTransformers yapılandırmasında görülen sınırdır.

| Tam model kimliği | Parametre | Boyut | Bağlam / kritik varsayılan | Lisans | Bu assessment için değerlendirme |
|---|---:|---:|---:|---|---|
| [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | 22,7M | 384 | **256 wordpiece varsayılanı** | Apache-2.0 | Çok hafif; zenginleştirilmiş uzun kanıtlar daha erken kesilebilir |
| [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5) | 33,4M | 384 | 512 | MIT | **Hafif alternatif**; aynı BGE kullanım düzeni |
| [BAAI/bge-base-en-v1.5](https://huggingface.co/BAAI/bge-base-en-v1.5) | Yaklaşık 109M | 768 | 512 | MIT | **Birincil seçim**; makul boyut ve basit BERT entegrasyonu |
| [intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2) | Yaklaşık 109M | 768 | 512 | MIT | Yakın alternatif; query: ve passage: önekleri tutarlı kullanılmalı |
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | Yaklaşık 568M | 1.024 | 8.192 | MIT | Çokdillilik ve uzun bağlam avantajları var; dense-only kullanılabilir, ancak bu görevde ek ağırlık |
| [nomic-ai/nomic-embed-text-v1.5](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5) | Yaklaşık 137M | 768; daha küçük MRL boyutları | 8.192 | Apache-2.0 | Uzun bağlam; modelin kendi önek, normalization ve custom-code talimatları izlenmeli |
| [nomic-ai/nomic-embed-text-v2-moe](https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe) | 475M toplam / 305M aktif | 768; 256’ya indirilebilir | **512** | Apache-2.0 | Yeni sürümün bağlamı v1.5’ten otomatik devralınmıyor; aktif parametre RAM ihtiyacı değildir |
| [ibm-granite/granite-embedding-small-english-r2](https://huggingface.co/ibm-granite/granite-embedding-small-english-r2) | 47,7M | 384 | 8.192 | Apache-2.0 | Ağustos 2025; güçlü hafif aday, ModernBERT tabanlı |
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | Yaklaşık 0,6B | 1.024; MRL destekli | 32.768 | Apache-2.0 | Modern kalite adayı; BGE’den daha büyük, Mac süresi bu corpus için ölçülmedi |
| [google/embeddinggemma-2](https://huggingface.co/google/embeddinggemma-2) | 270M yalnız metin / 740M tüm modaliteler | 768; 512/256/128 | 8.192 | **Apache-2.0** | 6 Ekim 2026 çıkışı; güncel ve meşru alternatif, ancak bu iş için multimodal özellikler gerekmiyor |
| [jinaai/jina-embeddings-v5-text-small](https://huggingface.co/jinaai/jina-embeddings-v5-text-small) | 677M | 1.024 | 32.768 | **CC-BY-NC-4.0** | Güçlü yayımlanmış sonuçlara rağmen açık kaynak koşulunu tartışmasız karşılayan seçim olarak kullanmıyorum |

Model ailesinin adından teknik özellik türetmek özellikle yanıltıcı: Nomic v2 MoE’nin desteklenen bağlamı 512; eski Nomic v1.5’in 8K bağlamını taşımıyor. EmbeddingGemma 2 ise önceki Gemma lisansını varsaymak yerine kendi Apache-2.0 kartıyla değerlendirilmeli.

### Benchmark’lar ne söylüyor?

| Kaynak ve benchmark | Bildirilen sonuç | Geçerli yorum |
|---|---|---|
| BGE üreticisinin **legacy English MTEB** tablosu | Base retrieval **53,25**; small **51,68** | Aynı tabloda base lehine sınırlı genel retrieval kanıtı |
| Qwen üreticisinin **MTEB English v2** tablosu | 0.6B retrieval **61,83**; genel ortalama **70,70** | Modern adayın güçlü olduğunu gösterir; BGE’nin eski tablo puanından doğrudan çıkarılamaz |
| IBM’in aynı protokolle **MTEB v2 retrieval** karşılaştırması | Granite small R2 **53,9**; BGE small **53,9** | Granite’ın otomatik olarak daha iyi olduğu sonucunu desteklemez |
| EmbeddingGemma 2 **MTEB English v2** | 768 boyutta genel ortalama **68,46** | Bu genel ortalama doğrudan review QA doğruluğu değildir |

Kaynaklar: [BGE değerlendirmesi](https://huggingface.co/BAAI/bge-base-en-v1.5#evaluation), [Qwen değerlendirmesi](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B#evaluation), [Granite değerlendirmesi](https://huggingface.co/ibm-granite/granite-embedding-small-english-r2#evaluation-results), [EmbeddingGemma 2 kartı](https://huggingface.co/google/embeddinggemma-2).

**2026’dan doğrudan ilgili bulgu:** Amazon Reviews 2023’ün yazarlarının BLaIR çalışmasının 20 Nisan 2026 sürümü, kendi language–item görevlerindeki model sıralamalarıyla MTEB arasında düşük ilişki bildirdi. Bu, MTEB’in işe yaramadığı anlamına gelmez; ürün arama ve recommendation özelliklerinin genel embedding sıralamasından farklılaşabildiğini gösterir. Bu görevler de kanıta dayalı soru-cevapla tamamen aynı değildir. [BLaIR v2](https://arxiv.org/abs/2403.03952)

### Neden BGE-base?

BGE-base’in yaklaşık **438 MB’lık safetensors ağırlığı**, standart SentenceTransformers entegrasyonu ve 512 token sınırı bu küçük araştırma için yönetilebilir. Model deposunun farklı formatları içeren toplam boyutunu gerekli indirme miktarı sanmamak gerekir. [Model dosyaları](https://huggingface.co/BAAI/bge-base-en-v1.5/tree/main)

Buradaki karar, **karmaşıklık ve kaynak maliyetini sınırlarken yeterli bir retrieval baseline kurmak**. Bu veri setinde en yüksek skoru BGE’nin alacağını ileri sürmüyorum. Qwen3-Embedding-0.6B, daha sonra embedding kapasitesinin gözlenen zayıflığa neden olduğu düşünülürse incelenebilecek anlamlı bir aday.

Özellikle şunları yerel olarak kontrol etmek gerekir:

- Kısa ürün soruları ile çok koşullu uzun soruların farkı.
- Ürün adı, miktar, varyant, negation ve birimlerin doğru eşleşmesi.
- “Benzer sağlık ürünü” ile “sorulan ürün” ayrımı.
- Kısa review ile liste/dictionary yapısındaki metadata arasındaki retrieval farkı.
- Olumlu ve olumsuz yorumların birbirine karıştırılması.

Embedding skorunun yüksekliği, ürün kimliğinin doğru olduğunu veya bir metnin soruya cevap verdiğini tek başına kanıtlamaz.

### Kullanım kararı

**SentenceTransformers + PyTorch, float32, trust_remote_code kapalı, hem query hem document için L2 normalization.** Cosine kullan. Normalize edilmiş vektörlerde dot product matematiksel olarak aynı sıralamayı verir; veritabanı skorunu yorumlamayı kolaylaştırmak için burada explicit cosine seçiyorum.

BGE query öneki: `"Represent this sentence for searching relevant passages: "` — sondaki tek boşluk dahil; doküman tarafına bu önek eklenmez.

Eski model yapılandırmalarında encode_query çağrısının gerekli öneki kendiliğinden bulduğunu varsayma; seçilen önek açıkça kaydedilmeli. [BGE kullanım talimatları](https://huggingface.co/BAAI/bge-base-en-v1.5), [SentenceTransformer API](https://sbert.net/docs/package_reference/sentence_transformer/model.html)

**Çalışma süresi konusunda kesin dakika vermiyorum.** 30.000 gerçek chunk için ölçülen hız r chunk/s ise yalnız embedding süresi yaklaşık 30.000 / (60r) dakika olur. Donanım pilotu ve RAM senaryoları Bölüm 7’de.

## 2.3 Generative LLM ve ücretsiz API seçenekleri

### Güncel karşılaştırma

Aşağıdaki ücretsiz koşullar resmi sayfalarda doğrulandı; **kullanıcının gerçek hesabındaki erişim ve kalan haklar doğrulanmadı**. Kamuya açık olmayan limitler için eski blog değerleri kullanılmadı.

| Sağlayıcı / model | Ücretsiz koşul | Kota | Context / maksimum output | Structured output ve karar |
|---|---|---|---|---|
| **Gemini — gemini-3.8-flash** | Standard API input/output ücretsiz | Aktif RPM, input TPM, RPD ve varsa diğer sınırlar hesap/proje üzerinden görülebiliyor | Input 1.048.576 / output 65.536 | JSON schema destekli; **birincil seçim, kota kontrolü şart** |
| Gemini — gemini-3.5-flash-lite | Input/output ücretsiz | Hesaba bağlı; evrensel sayı doğrulanmadı | Input 1.048.576 / output 65.536 | JSON schema; aynı sağlayıcı içinde alternatif |
| **Mistral — mistral-small-2603** | Free mode, kredi kartı gerektirmiyor | RPS, toplam TPM ve aylık token sınırı hesaba bağlı | 256K context; ayrı azami output sınırı açılan kartta belirtilmiyor | JSON/custom schema; **bağımsız yedek** |
| Groq — openai/gpt-oss-120b | Free plan | **30 RPM / 1.000 RPD / 8.000 TPM / 200.000 TPD**; hesap istisnaları olabilir | 131.072 / 65.536 | Strict schema; önerilen üst bütçeyi karşılamıyor, tam koşu için kota riski yüksek |
| Groq — qwen/qwen3.8-27b | Free kota tablosunda mevcut | Aynı 30 / 1.000 / 8.000 / 200.000 | 131.072 / 16.384 | Strict schema; preview ve aynı token kısıtı |
| OpenRouter — nvidia/nemotron-3-ultra-550b-a55b:free | Token fiyatı sıfır | Sıfır ödemeli hesapta **20 RPM / 50 RPD**; 1.000 RPD için en az 10 USD kredi satın alımı | 1.000.000 / 65.536 | Bu endpoint response_format desteklemiyor; tam koşuya uygun değil |
| Hugging Face Inference Providers | Free kullanıcı için dahil aylık kredi **yok** | Kredi alımı veya abonelik gerekiyor | Modele bağlı | Sıfır ödeme planı olarak seçilmiyor |
| Cerebras — gpt-oss-120b | **Kart doğrulaması sonrası 5 USD / 30 gün deneme**; sürekli free tier değil | Deneme: 5 RPM; 30K uncached TPM; 90K total TPM; 1M TPD | Model bazında ayrıca kontrol gerekir | Kalıcı ücretsiz API gibi sunulmamalı |

Bu tablonun kaynakları: [Gemini fiyatlandırma](https://ai.google.dev/gemini-api/docs/pricing), [Gemini model kartı](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash), [Flash-Lite kartı](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite), [Mistral Free mode](https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key), [Mistral Small 4](https://docs.mistral.ai/models/mistral-small-4-0-26-03), [Groq kotaları](https://console.groq.com/docs/rate-limits), [Groq modelleri](https://console.groq.com/docs/models), [Groq JSON schema](https://console.groq.com/docs/structured-outputs), [OpenRouter fiyatlandırma](https://openrouter.ai/pricing), [Nemotron endpoint](https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b:free), [HF fiyatlandırma](https://huggingface.co/docs/inference-providers/pricing), [Cerebras koşulları](https://inference-docs.cerebras.ai/support/rate-limits).

### Erişim, kart, coğrafya ve kararlılık

**Google:** Türkiye resmi erişim listesinde açıkça yer alıyor. Yeni hesaplar Free Tier’dan başlayabiliyor; ücretli billing açılması ayrı bir geçiş. Gemini 3.8 Flash stable olarak listeleniyor ve model sayfasında Eylül 2026 güncellemesi görünüyor. Buna rağmen hesabın mevcut kotası ve gerçek bir isteğin başarılı olması ayrıca kontrol edilmeli. [Bölgeler](https://ai.google.dev/gemini-api/docs/available-regions), [Billing](https://ai.google.dev/gemini-api/docs/billing), [Model durumu](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash)

**Mistral:** Kartsız Free mode resmi olarak mevcut. Türkiye’den bu kullanıcının hesap/model erişimi için açık bir ülke uygunluk kaydı doğrulanamadı; bu, erişimin yasak olduğu anlamına gelmiyor. Free mode model listesinde mistral-small-2603’ün kullanılabildiği ve kota alanlarının yeterli olduğu görülmeden yedek hazır sayılmamalı. [Aktivasyon](https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key), [Kota açıklaması](https://help.mistral.ai/en/articles/698531-why-am-i-hitting-api-rate-limits-and-how-do-i-increase-them)

**Groq ve OpenRouter:** Bu araştırmada Türkiye için açık bir güncel ülke uygunluk teyidi bulunmadı. Kart/ödeme gerektiren upgrade ile ücretsiz erişimi ayırmak gerekiyor. Groq model kataloğundaki eski Llama 3.1 8B ve Llama 3.3 70B kayıtları artık Enterprise / Contact Sales olarak göründüğü için geçmiş ücretsiz-model önerilerini aynen taşımıyorum. [Groq katalog](https://console.groq.com/docs/models), [Groq billing](https://console.groq.com/docs/billing-faqs)

**Latency:** Groq, GPT-OSS 120B için 500 token/s yayımlıyor; bu sağlayıcı ölçüsü end-to-end ücretsiz API gecikmesi veya bir SLA değil. Gemini/Mistral için bu görevle karşılaştırılabilir yayımlanmış ortalama latency doğrulanmadı. Gerçek koşuda p50/p95, hata oranı ve toplam bekleme süresi kaydedilmeli.

Doğruluk, citation doğruluğu, grounding ve doğru abstention bakımından bu corpus üzerinde bu modelleri karşılaştıran ölçülmüş sonuç yok. Model seçimi; resmi erişim, şema desteği, kota, kararlılık ve entegrasyon üzerinden yapılıyor. Küçük dev kontrolü kaliteyi daha sonra sınayacak.

### Birincil modelin doğru ayarları

| Ayar | Öneri |
|---|---|
| Model | **gemini-3.8-flash** |
| SDK | **google-genai 2.31.0** |
| API | Standard, tek turlu **Interactions API** |
| Thinking | **low** |
| Temperature | **Gönderme; sağlayıcı varsayılanı** |
| top_p / sampling top_k | Gönderme |
| Max output | Başlangıçta **2.048 toplam üretim tokenı** |
| Cevap uzunluğu | Promptta en fazla yaklaşık 150–200 kelime ve üç temel bulgu |
| Response format | JSON schema; answer, source citations ve insufficient_evidence alanları |
| Durum | Her soru bağımsız; store=False; geçmiş interaction bağlantısı ve ek araç yok |

**Güncel API değişikliği:** Gemini 3.8 için “temperature = 0, dolayısıyla deterministic” önerisi doğru değil. Güncel migration belgeleri sampling parametrelerinin kaldırılmasını istiyor; text-generation belgesi bu özel değerlerin görmezden gelindiğini açıklıyor. Ayrıca minimal thinking bu modelde hata veriyor. **Retrieval k = 5**, burada kaldırılan **LLM sampling top_k** parametresiyle farklı şeylerdir. [3.8 migration](https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.8), [Text generation](https://ai.google.dev/gemini-api/docs/text-generation)

**2.048 sınırı yalnız görünen cevabı kapsamaz:** reasoning tokenları da bu sınıra dahildir. 512 tokenlık toplam limit koyup yalnız 512 token görünür cevap beklemek hatalı olabilir. Beş başlangıç kontrolünde boş, yarım veya limitte kesilmiş yanıt varsa üretim sınırı ve bütçe birlikte yeniden kararlaştırılmalı; test başladıktan sonra seçici biçimde değiştirilmemeli. [Thinking rehberi](https://ai.google.dev/gemini-api/docs/thinking)

Interactions arayüzünde generation_config ve response_format açıkça kaydedilmeli; yanıtın output_text, status ve usage bilgileri saklanmalı. Yalnız yerel kaydedilmiş retrieval kanıtı verilecek. Ücretsiz standard kullanımın ücretsiz Batch API anlamına geldiği varsayılmayacak. [Interactions](https://ai.google.dev/gemini-api/docs/interactions-overview), [Structured outputs](https://ai.google.dev/gemini-api/docs/structured-output)

**Yedek ayarlar:** mistral-small-2603 + resmi mistralai 3.2.0 SDK; reasoning_effort = none, temperature = 0, completion cap = 2.048. Bunlar kısa kanıt temelli cevap için başlangıç tercihleridir. Yedek SDK’nın paket kaydı doğrulandı; ana beşliyle yapılan ortak çözümleme kontrolüne dahil edilmedi. [Mistral SDK](https://pypi.org/project/mistralai/), [Mistral model talimatları](https://huggingface.co/mistralai/Mistral-Small-4-119B-2603)

### Gerçekçi API çağrı bütçesi

En az 10 dev ve 20 test sorusu için dört çıktı koşulunu bütçeliyorum. İkinci deney yalnız dev üzerinde anlamlı bir teşhis deneyi olursa test çağrıları azalabilir; burada kapasiteyi eksik hesaplamamak için dördüncü koşula da pay ayrıldı.

| Aşama | Yeni generative çağrı |
|---|---:|
| Dev: no-retrieval, 10 soru | 10 |
| Dev: dense RAG baseline, 10 soru | 10 |
| Dev: deney 1, 10 soru | 10 |
| Dev: deney 2 / diagnostic, 10 soru | 10 |
| Final test: iki baseline + uygulanabilir iki deney koşulu, 4 × 20 | 80 |
| API/şema/bağlantı başlangıç kontrolleri | 5 |
| Yeniden deneme payı: 125’in %20’si | 25 |
| **Toplam deneme tavanı** | **150** |

**Temel değerlendirme çıktısı 120’dir.** Dev’de k = 3/5/10 retrieval taraması generative çağrı gerektirmez. Testin 80 çağrısını tabloya ekledikten sonra bir de “final evaluation” diye yeniden 80 çağrı saymıyoruz. Prompt optimizasyonu için ilave turlar yapılırsa bunlar ayrıca bütçeye eklenmeli; retry payı sınırsız deneme bütçesi değildir.

### Token bütçesi: görünen cevap ve reasoning birlikte

Başlangıç planı:

- RAG’in **tüm input’u en fazla 4.096 generator tokenı**: system instruction, soru, schema maliyeti, kaynak başlıkları ve kanıt dahil.
- Bunun içinde kanıt bloklarının hedef tavanı **3.000 token**.
- No-retrieval input’u en fazla **512 token**.
- Her istekte toplam üretim tavanı **2.048 token**.
- Böylece bir RAG isteğinin input + output üst sınırı **6.144 token**. Buradaki 4.096, input sınırıdır; output bunun dışındadır.

30 no-retrieval + 90 RAG değerlendirme çağrısı için:

**30 × 512 + 90 × 4.096 + 120 × 2.048 = 629.760 token.**

Beş kontrolün ve 25 retry’ın hepsini en pahalı RAG girdisiyle varsayarsak:

**30 × 512 + 120 × 4.096 + 150 × 2.048 = 814.080 token.**

Bu bir planlama üst sınırıdır; gerçek token ölçümü değil. Örneğin no-retrieval input 400, RAG input 3.600 ve toplam üretim 1.000 token olsaydı, tüm retry payı kullanıldığında 594.000 token harcanırdı. Bu örnekteki reasoning uzunluğu bir varsayımdır.

### Başlamadan önce aranacak kota

| Kontrol | Gemini birincil | Mistral yedek |
|---|---|---|
| Ücretsiz erişim | Seçilen model ve proje Free Tier’da erişilebilir | Model Free mode listesinde erişilebilir |
| İstek hakkı | RPD uygulanıyorsa en az **150 kalan istek** | Uygulanıyorsa aynı kontrol |
| 2 istek/dakika için token kapasitesi | En az **10.000 input TPM** | En az **15.000 input + output TPM** |
| Günlük/aylık toplam | İlgili toplam token sınırı varsa bu muhafazakâr plan için **850.000 kalan token** kapasitesi | Aylık **850.000** plan kapasitesi; varsa günlük sınır da uygun |
| Başlangıç doğrulaması | Beş tamamlanmış, boş olmayan, şemaya uyan cevap | Aynı |
| Coğrafi/hesap erişimi | Gerçek hesaptan doğrulanacak | Gerçek hesaptan doğrulanacak |

Bunlar sağlayıcıların herkese verdiği kotalar değil, **önerdiğim koşunun ihtiyaç eşikleri**.

İki istek/dakika hızıyla 150 istek slotu yaklaşık **75 dakika** eder; servis gecikmesi ve retry beklemesi süreyi artırabilir. Hesap izin verirse beş istek/dakikada slot süresi yaklaşık 30 dakika olur; bunun için daha yüksek TPM gerekir. Google’da limitlerin proje düzeyinde uygulanması nedeniyle ikinci API key açmak kota çözümü değildir. [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)

Groq’un 200.000 TPD sınırı, bu planın yalnız temel input üst hesabı olan 384.000 tokenın bile altında. Üst hesabın kotayı aşması, gerçek tüketimin kesin aşılacağını kanıtlamaz; daha kısa gerçekleşen cevaplar ve bağlamlar sığabilir. Ancak **önerilen üst bütçeyi güvenle karşılayan yedek** olarak zayıftır. Benzer biçimde 850.000 token, bu planın muhafazakâr kapasite hedefidir; her geçerli uygulamanın zorunlu asgari tüketimi değildir. OpenRouter’ın 50 RPD’si ise bir günlük tahsisle 120 temel cevabı karşılamaz. [Groq](https://console.groq.com/docs/rate-limits), [OpenRouter](https://openrouter.ai/pricing)

**İki hesap da ihtiyaç eşiğini geçmiyorsa sekiz saatte sıfır ödemeyle tamamlamayı garanti edemeyiz.** Bu araştırma, kamuya açık olmayan bir kullanıcı kotasını varsayarak ortadan kaldıramaz.

### Retry ve response cache

Başlangıçta tek worker kullan. RPM ve token kapasitesini birlikte gözet. Network hataları, geçici 5xx ve uygun 429 durumlarında Retry-After’a uy; aksi durumda sınırlı exponential backoff + jitter uygula. Örnek bekleme dizisi 1, 2, 4, 8 saniye olabilir; günlük/aylık kota tükenmişse bekleyip sonsuza kadar tekrar denemek yerine checkpoint al.

Yanlış bir içerik cevabını “doğru cevap gelene kadar” yeniden üretme. Bu bir deney çıktısıdır. Geçersiz credentials, kaldırılmış model veya sürekli schema uyumsuzluğu da rastgele retry ile çözülmez.

Cache anahtarını yalnız soru metninden oluşturma. **Provider + endpoint/API sürümü + model + tam prompt + sıralı kanıt metni/ID’leri + schema + etkin generation ayarları + corpus/config sürümü** birlikte belirlesin. Dönen model sürümünü de kaydet; önceden bilinmeyen response sürümü, istek öncesi cache anahtarının zorunlu bileşeni olamaz, ancak kayıt doğrulamasında kullanılmalı.

Başarılı cevabı, parse sonucunu, ham response’u, usage’ı ve tüm başarısız denemeleri sakla. Yerel response cache ile sağlayıcının prompt-cache ürününü karıştırma.

Yedek sağlayıcıya geçiş, bütün karşılaştırılabilir koşulların yeni modelle tekrar üretilmesini gerektirir. Başarısız birkaç hücreyi farklı modelle doldurup tek deney tablosunda birleştirme.

### Yerel generative model seçeneği

[mistralai/Ministral-3-3B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512) gibi küçük açık modeller bir geliştirme yedeği olabilir. Ancak başka bir runtime/quantization yolu ekler ve 8 GB VRAM iddiası 8 GB birleşik belleğe sahip Mac’te bütün pipeline’ın rahat çalışacağı anlamına gelmez.

Görev özellikle free-tier generative model istediği için yerel modeli bu koşulun otomatik eşdeğeri saymıyorum. Seçilen ana çözüm API tabanlı kalıyor.

## 2.4 RAG framework karşılaştırması

| Yaklaşım | Avantaj | Bu işte ek maliyet / sınır | Karar |
|---|---|---|---|
| **Küçük custom Python pipeline** | Her adım görünür; deney değişkenleri açık; tek LLM çağrısı kolay izlenir | Sampling, kanıt biçimi ve kayıt şemasını sen yazarsın | **Önerilen** |
| LangChain | Hazır retriever/model/vector-store arayüzleri ve entegrasyonlar | Bu dar kapsamda ek adaptörler ve varsayılan davranışlar açıklanmalı | Önceden güçlü deneyim varsa makul; zorunlu değil |
| LlamaIndex | Document/Node, ingestion, retrieval ve response synthesis araçları | Özel parent join, citation ve değerlendirme kayıtları yine tasarlanmalı | Veri kaynakları çok çeşitli olsaydı daha değerli |
| Doğrudan SDK bileşimi | Standard library + resmi model/DB/API araçları | Ayrı bir büyük framework’ün özellikleri yok | Custom pipeline’ın somut uygulama biçimi |

Framework kullanmak sistemi kendiliğinden güvenilmez veya yavaş yapmaz. Tercihim, tek veri formatı ve tek retrieval yolu için **ek orchestration katmanının getirisi sınırlı** olduğu için custom Python. [LangChain retrieval](https://docs.langchain.com/oss/python/deepagents/retrieval), [LlamaIndex RAG](https://developers.llamaindex.ai/python/framework/understanding/rag/)

Yeniden yazılmaması gerekenler: tokenizer, transformer inference, vektör arama motoru, kalıcı DB ve API transport. Established library’ler bunları karşılar. Custom kod yalnız göreve özel veri hazırlama, context oluşturma, koşu yönetimi ve scoring tarafında kalır.

## 2.5 Evaluation framework karşılaştırması

| Seçenek | Retrieval | Cevap ve grounding | API’siz yeniden hesaplama |
|---|---|---|---|
| **Custom Python** | Kaydedilmiş ID/sıralamadan Recall, MRR ve evidence coverage | Deterministic alan kontrolü + kaydedilmiş insan rubriği ve claim etiketleri | **En açık ve kolay yol** |
| ir_measures | Standart qrels/run metrikleri | Semantik cevap/grounding değerlendirmez | Offline; gerekirse IR hesaplarını kontrol etmek için |
| Ragas | Çeşitli context precision/recall ölçümleri | Yaygın faithfulness yolu LLM ile claim çıkarımı ve destek kontrolü yapar | Judge ara çıktıları saklanmadan yeniden çalıştırmak yeni çağrı gerektirebilir |
| DeepEval | Contextual ve diğer metrikler | Yaygın faithfulness modu LLM tabanlı | Cache yararlı; şeffaf yeniden hesaplama için düşük seviyeli verdict’ler de gerekir |

Kaynaklar: [ir_measures](https://github.com/terrierteam/ir_measures), [Ragas faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/), [Ragas context recall](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/), [DeepEval faithfulness](https://deepeval.com/docs/metrics-faithfulness), [DeepEval cache/config](https://deepeval.com/docs/evaluation-flags-and-configs).

**Önerim:** Üç ana kalite boyutunu doğrudan Python ile hesapla; anlam değerlendirmesi gereken yerde açık rubriğe göre verilen etiketleri sakla. Ragas/DeepEval zorunlu bağımlılık olmasın. Canlı LLM-as-a-judge eklenirse onun çağrıları ayrıca bütçelenmeli ve claim çıkarımı/verdict çıktıları da teslim edilmelidir.

Bu seçim “insan etiketi otomatik doğru sayılır” iddiası değildir. Tek değerlendirici, öznellik ve rubric sınırlamaları raporda belirtilir. Offline yeniden hesaplama ile etiketlerin bağımsız geçerliliği farklı konulardır.


---

# Bölüm 3 — Önerilen Başlangıç Mimarisi

## 3.1 Veri akışı

```mermaid
flowchart TD
    A["Reviews ve metadata"] --> B["Örnekleme ve kaynak kayıtları"]
    B --> C["Review ve metadata dokümanları"]
    C --> D["BGE embedding"]
    D --> E["LanceDB exact arama"]
    Q["Değerlendirme sorusu"] --> E
    E --> F["Sıralı ve sınırlı kanıt bağlamı"]
    F --> G["Seçilen generative model"]
    Q --> H["No-retrieval istemi"]
    H --> G
    G --> I["Cevap, atıflar ve koşu kaydı"]
    I --> J["API'siz scoring"]
```

İki baseline aynı generative modelin bağımsız çağrılarıdır. Diyagramdaki birleşme, sorular arasında sohbet geçmişi paylaşılacağı anlamına gelmez.

## 3.2 Corpus: önce neyi sabitlemek gerekiyor?

**Seçim:** Geçerli ve ayrı kaynak kaydı olarak tutulabilen **25.000 review**; bunların mevcut matching metadata’sı. Büyük kategorinin tümünü RAM’e yükleme.

Resmi kategori tablosu Health_and_Personal_Care için yaklaşık 494,1 bin review ve 60,3 bin ürün bildiriyor. Bu kategori, çok daha büyük Health_and_Household kategorisinden farklı. Kaynaklar metadata’sı eksik ürünlerin bulunabileceğini de belirtiyor. [Amazon Reviews 2023](https://amazon-reviews-2023.github.io/)

Kaynak dosyalar:

- [Health_and_Personal_Care.jsonl.gz](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/review_categories/Health_and_Personal_Care.jsonl.gz)
- [meta_Health_and_Personal_Care.jsonl.gz](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/meta_categories/meta_Health_and_Personal_Care.jsonl.gz)

### Örnekleme kararı

1. Kaynak dosyaların URL, boyut ve SHA-256 değerlerini kaydet.
2. JSONL’yi gzip üzerinden stream ederek oku; parse edilemeyen veya kullanılabilir review metni/başlığı olmayan kayıtları say ve nedenleri kaydet.
3. Tamamen aynı kaynak kaydının tekrarlarını belirle. Farklı kullanıcıların aynı kısa cümleyi yazmasını otomatik duplicate sayma.
4. Geçerli benzersiz kayıtlar içinden **seed = 42 ile reservoir sampling** kullanarak 25.000 review seç.
5. Seçilen kayıtları sabit source ID’ye göre sırala, canonical corpus’u yaz ve hash’ini al.
6. Seçilen parent_asin kümesinin mevcut metadata’sını ayrı bir streaming geçişinde al.
7. Review sayısı, tekil parent sayısı, metadata eşleşme oranı, boş alanlar ve uzunluk özetlerini kaydet; temsilî örneklerle corpus’un ve değerlendirmede kullanılacak kanıtların dilini kontrol et.
8. Corpus’u değerlendirme sorularını yazmadan önce dondur.

Bu, doküman sırasının rastgele olduğunu varsayıp “ilk 25.000 satırı al” yaklaşımından daha savunulabilir. Ancak **review düzeyinde** örnekleme popüler ürünlere daha çok temsil verebilir. Sonuçların tüm Amazon ürünlerine veya bütün kategoriye genelleneceği iddia edilmemeli.

Ürün başına asgari review sayısı koyup yalnız zengin ürünleri seçmek başlangıçta önerilmiyor; bu farklı bir örnekleme dağılımı yaratır. Karma soruları mevcut örnekte yeterli kanıt bulunan ürünlerden hazırlayabilirsin, fakat bunun değerlendirme kümesinin seçimine etkisini açıkla. “Sorular kolay cevaplanabilsin” diye corpus’u tekrar tekrar değiştirme.

**25.000 koşulu review sayısıyla kontrol edilmeli.** Örneğin 20.000 review’ün 30.000 chunk üretmesi bu şartı karşılamaz.

### Metadata join: doğru anahtar

Doğru eşleme:

**review.parent_asin = metadata.parent_asin**

Review içindeki asin tekil ürün/varyant kimliği olabilir; parent_asin farklı varyantları aynı aileye bağlar. Resmi veri açıklaması metadata aramak için parent ID kullanılmasını söylüyor. Her iki alanı da koru; aynı parent altında farklı varyantlar bulunması, o varyantlar hakkındaki tüm iddiaların birbirine aktarılabileceği anlamına gelmez. [Resmi schema](https://amazon-reviews-2023.github.io/#data-fields)

**Join kontrolü:**

- Review tarafında bir parent için çok sayıda review olması normaldir.
- Metadata tarafında aynı parent için birden fazla farklı kayıt varsa satır sayısını çoğaltan join yapma; bunu raporla ve açık bir tekilleştirme kuralı uygula.
- Eşleşmeyen review’leri otomatik silme; missing_metadata olarak işaretle.
- Meta kaydı olmayan ürüne başka bir ürünün bilgisini ekleme.
- Yanıtların tarih kapsamını veri snapshot’ına bağla; metadata fiyatı güncel mağaza fiyatı değildir.
- Metadata average_rating / rating_number ile senin 25.000 review alt kümesindeki ortalama ve kayıt sayısını birbirinin yerine kullanma.

Kaynak site örnekleri ile Hugging Face loader çıktıları bazı alanların temsilinde farklılık gösterebiliyor: örneğin details dict veya JSON string; price eksik değer veya “None” string olabilir. Timestamp/helpful_vote adlarını ve timestamp birimini dosyanın gerçek satırlarından doğrula; örnek sayfadaki bütün alan adlarını varsayılan kabul etme. [Hugging Face veri kartı ve loader örnekleri](https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023)

Bu nedenle başlangıçta remote-code dataset loader’ı yerine standard-library gzip + json yolunu öneriyorum. Ham değerleri sakla; türetilmiş alanların dönüşüm kuralını ayrıca kaydet.

### Kaynak kimliği

Veri açıklamasında ayrı bir evrensel review_id alanı garanti edilmiyor. Yapay olarak bir “Amazon review ID” uydurma. Bunun yerine:

- Kaynak dosya kimliği/hash’i ve orijinal satır numarasından deterministik bir local source ID üret.
- asin, parent_asin, user_id ve timestamp gibi orijinal alanları ham kayıtta koru.
- Chunk ID’yi source ID + chunk sırası üzerinden üret.
- Tamamen aynı ham kayıt tekilleştirilirse diğer kaynak konumlarını provenance listesinde tut.

Metadata’nın source ID’si kendi kaynak kaydına bağlı olsun. Bir review’e ürün başlığı eklendiğinde bu başlığın metadata’dan geldiği ayrıca bilinsin. Böylece review’ün söylediği şeyle ürün sayfasının söylediği şey birbirine karışmaz.

## 3.3 Dört doküman mimarisinin karşılaştırması

| Mimari | Güçlü taraf | Sorun | Başlangıç kararı |
|---|---|---|---|
| **A — Yalnız review düzeyi** | Kısa doküman, hassas review atfı | Metadata gerektiren soruların kanıtı eksik kalabilir | Tek başına yetersiz |
| **B — Tüm ürünü tek dokümana toplama** | Ürün bütünlüğü kolay görünür | Uzunluk/truncation, popüler ürün baskınlığı, çelişkilerin tek vektörde bulanıklaşması, hassas citation zorluğu | Seçilmiyor |
| **C — Ayrı review ve metadata dokümanları** | Kaynak türü ve atıf açık; temsil ve retrieval deneylerine uygun | İki tür kanıtın birlikte getirilmesi gerekir | **Seçiliyor** |
| **D — Her review’e geniş metadata ekleme** | Ürün kimliği ve özelliklerine erişim kolaylaşabilir | Aynı metadata çok tekrarlanır, context kotası dolar; review ile metadata kanıtı karışabilir | Sonradan kontrollü temsil deneyi olabilir |

**C mimarisini tek LanceDB tablosunda kur:** source_type alanı review veya metadata olsun; ikisi aynı embedding uzayında aranabilir. İki ayrı sunucu, iki ayrı database veya karmaşık query router gerekmiyor.

Review dokümanına **kısa ürün kimliği başlığı** eklemek makul: mevcut ürün adı ve gerekirse açıkça etiketlenmiş kısa store bilgisi veya mevcut brand alanı. **Store ile brand eşdeğer değildir; store’dan marka türetme.** Bu, bütün metadata’yı her review’e kopyalamak anlamına gelmez. Geniş özellikler ve açıklama ayrı metadata kaynaklarında kalır. Kimlik başlığının metadata kökeni provenance’da belirtilir.

Bu başlangıç, karma soruların her zaman çözüleceğini garanti etmez. Metadata ile review kanıtının birlikte bulunamaması gerçek bir baseline zayıflığı olabilir ve ölçülmeye uygundur.

## 3.4 Chunking ve metin temsili

Aşağıdaki sayılar ilk mühendislik ayarlarıdır; bu corpus için optimize edilmiş değerler değildir.

| Konu | İlk seçim | Gerekçe |
|---|---|---|
| Kısa review | Tek kaynak dokümanı; gereksiz split yok | Kısa doğal kanıt birimini korur |
| Uzun review | Cümle sınırlarını gözeten, tokenizer ile sınırlanan chunk’lar | Sessiz truncation yerine kanıtı korur |
| Chunk body hedefi | **320 embedding tokenı** | Kısa kanıt, makul bağlam bütçesi |
| Kimlik başlığı | En fazla **64 embedding tokenı** | Review içeriğini tekrar eden metadata altında bırakmaz |
| Overlap | Yalnız bölünen uzun metinlerde **40 token** | Sınırdaki bağlam kaybını azaltır |
| Kesin model üst sınırı | Başlık, etiket ve özel tokenlar dahil **512** | Encoder’ın gerçek kapasitesine uyar |
| Metadata | Önce title, mevcut brand ve store ayrı etiketlerle, features; sonra description ve seçili details | Alan anlamlarını koruyarak okunabilir metne çevirir |
| Uzun metadata | Alan/cümle sınırlarıyla aynı sınırlar içinde birden fazla chunk | Tek büyük vektörde kaybolmasını önler |
| Kısa “Great” türü review | Yeterli kaynak kimliğiyle tutulabilir | Belirli kalite hükmüyle keyfi eleme yapılmaz |
| Boş metin | Başlık kullanılabilir mi kontrol et; ikisi de boşsa eleme sayısını kaydet | Kullanılabilir metin koşulu |
| HTML/whitespace | Sınırlı, açık normalization | Sayılar, birimler, negation ve anlam korunmalı |
| LLM ile özetleme | Başlangıçta yok | Yeni hata, maliyet ve kaynak dönüşümü eklememek için |

Metadata’daki bütün orijinal alanlar canonical kaynak kaydında kalır. Embedding metnine hangi alanların alındığını ayrıca listele. Görsel ve video içeriklerini indirmek/encode etmek bu text-only başlangıcın parçası değil.

**Chunk sınırını kelime veya karakterle sayma.** BGE tokenizer’ı ile hesapla. Generator context bütçesini ise generator token sayımıyla kontrol et; iki tokenizer’ın sayıları aynı kabul edilemez.

Citation için chunk’ın canonical metindeki başlangıç/bitiş konumunu ve tam metnini sakla. Normalization sonrası offset kullanıyorsan bunu belirt; orijinal JSONL satırı ayrıca erişilebilir olsun. Bu, temizlenmiş metindeki offset’i yanlışlıkla ham dosya offset’i sanmayı önler.

## 3.5 İlk dense retrieval davranışı

1. Sorguda ürün isimlerini, ASIN’leri, birimleri, sayıları ve olumsuzlukları koru. Yalnız sınırlı whitespace/Unicode normalization yap.
2. BGE’nin sabit query önekiyle embedding üret; L2-normalize et.
3. LanceDB tablosunda **exact cosine arama** yap.
4. Başlangıçta **ilk 5 chunk**’ı al.
5. Aynı chunk ID yanlışlıkla tekrarlanmışsa tekilleştir. Aynı ürünün farklı review’lerini tek doküman sayma.
6. Kanıtları benzerlik sırasıyla, eşitliklerde sabit ID sırasını gözeterek yerleştir.
7. Kanıt başlıkları dahil 3.000 generator tokenına sığan tam blokları pack et; bütün input 4.096 sınırında kalsın.
8. Getirilenler ile gerçekten modele gönderilenleri ayrı kaydet.
9. Cevap üret ve çıktı/atıf/usage kaydını tamamla.

Cosine similarity ve cosine distance ayrımı açık olsun: similarity yüksek oldukça yakın; distance düşük oldukça yakın. Seçilen cosine distance için similarity = 1 − distance dönüşümü kullanılabilir. Bu skor bir olasılık değil.

**Score normalization:** Sorgu başına min-max veya softmax, relevance olasılığı üretmez. Başlangıçta bir “0,7 üzerindeyse güvenilir” kuralı koyma. BGE skor dağılımına ilişkin üretici uyarıları da sabit bir eşik taşımamayı destekliyor. [BGE skor açıklaması](https://huggingface.co/BAAI/bge-base-en-v1.5#frequently-asked-questions)

**Metadata filtering:** İlk baseline’da kapalı. Kullanıcı sorgusunda açık ürün ID’si varsa, ileride yalnız sorgudan türeyen bir filter uygulanabilir. Gold annotation’dan alınan parent_asin’i retriever’a vermek leakage olur. Filtre kullanılacaksa prefilter/postfilter davranışını açık kaydet; postfilter daha az sonuç döndürebilir. [LanceDB filtering](https://docs.lancedb.com/search/filtering)

### k = 3, 5 veya 10?

**Başlangıç kararım k = 5.** Dev için top-10 sıralamasını bir kere kaydedip ilk 3/5/10 üzerinden retrieval metriklerini hesaplamak düşük maliyetli bir kontrol.

Ancak yalnız Recall@k’yi maksimize ederek k seçme: sabit sıralamada k büyüdükçe recall mekanik olarak düşmez. Bu nedenle “k = 10 en yüksek recall, o halde en iyi sistem” sonucu çıkmaz.

Dev’de birlikte bakılacaklar:

- Gerekli kanıt gruplarının tamamı bulunuyor mu?
- Ek dokümanlar yeni kanıt mı, tekrar mı getiriyor?
- Metadata ve review birlikte modele ulaşıyor mu?
- Precision ve context token maliyeti nasıl değişiyor?
- Daha büyük k’nin getirdikleri context bütçesinde kesiliyor mu?

Bu inceleme bir ayar değişikliğini gerekçelendirirse, hipotez deneylerinden önce baseline’ı yeni değeriyle dondur. Generative kalite ölçülmeden yalnız retrieval taramasına “cevap kalitesi için optimal k” deme.

### Başlangıca eklenmeyecekler

Hybrid BM25, cross-encoder reranker, query rewriting, MMR, graph retrieval, agent döngüleri, fine-tuning, vektör quantization ve ANN tuning baseline’da yok. Bunlardan biri gözlenen zayıflık için anlamlı bir hipotez testi olursa, yalnız gerekli değişiklik sonradan eklenir.

## 3.6 Bileşenlerin arayüzleri

| Bileşen | Aldığı bilgi | Ürettiği bilgi |
|---|---|---|
| Ingestion | Kaynak gzip dosyaları ve sampling config | Canonical kaynaklar, seçilmiş ID’ler, veri manifesti |
| Document builder | Review + eşleşen metadata | Chunk ID, source ID, source_type, parent_asin, metin, offset, field provenance |
| Embedder | Doküman metni veya sorgu | Vektör, model/revision, dtype, normalization bilgisi |
| Vector store | Vektörler ve alanlar | Kalıcı tablo, sürüm bilgisi |
| Retriever | Yalnız soru ve izin verilen query bilgisi | Sıralı aday chunk’lar ve skorlar |
| Context builder | Adaylar ve token bütçesi | Gerçek gönderilecek context, included/dropped ID’ler, token sayısı |
| Generator | Soru, task instruction, varsa context, schema | Raw/parsed cevap, atıflar, abstention, status, usage |
| Evaluator | Kaydedilmiş çıktılar + ayrı gold/rubric | Soru bazlı ve toplam metrikler |

Gold cevaplar, supporting evidence listeleri ve kategori etiketleri generation/retrieval girişine otomatik taşınmamalı. Evaluation tablosundaki bazı alanların runtime için görünmez kalacağı şimdi tasarlanmalı.

## 3.7 Evaluation altyapısı: şimdi kurulacak teknik sözleşme

Henüz 30 soruyu yazmıyoruz. Fakat ileride hesaplanacak metrikler için hangi verinin saklanacağına şimdi karar veriyoruz.

### Boyut 1: Retrieval

**Ana metrikler:**

- **Known-gold evidence Recall@5:** Etiketlenmiş destek kanıtlarının ne kadarı getirildi?
- **MRR@5:** İlk destekleyici kanıt sıralamada nerede?
- **Evidence completeness:** Birden çok kanıt türü gerektiren soruda gerekli grupların hepsi mevcut mu?

Tek başına “ilgili bir review geldi” karma sorunun çözülmesi için yeterli olmayabilir. Gerekli gruplar örneğin “ürün özelliğini belirten metadata” ve “kullanım deneyimini anlatan review” olabilir.

Qrels’i yalnız değişebilir chunk numarasına bağlama. Original source ID ve destekleyici span/grup bilgisini koru. Bir chunk aynı review’e ait olsa bile işaretlenen kanıtı içermiyorsa o olgu için destek sayılmamalı. **Örtüşen chunk’lar aynı source-span veya evidence unit’i içeriyorsa bu kanıtı recall/completeness hesabında yalnız bir kez say.**

Bütün corpus’un eksiksiz relevance annotation’ı yapılmış gibi davranma. Alternatif geçerli review’ler varsa ve altın listede yoksa metrik yanıltabilir. Dev’de kanıt havuzunu kontrol et, rubric’i dondur ve known-gold sınırlamasını raporla. Tam judged corpus olmadan “gerçek tüm relevant doküman recall’ı” iddiası kurma.

**Exact aramanın kendi vektör komşularını bulması, semantik relevance recall’ın %100 olduğu anlamına gelmez.**

### Boyut 2: Answer quality

Önceden tanımlanan bilgi birimleri ve beklenen davranış üzerinden scoring öneriyorum:

| Durum | Örnek scoring yaklaşımı |
|---|---|
| Yapılandırılmış sayısal/kategorik cevap | Normalize exact match; birim ve tolerans kuralları açık |
| Birkaç olgudan oluşan cevap | Olgular için 0 = yanlış/eksik, 1 = kısmen doğru, 2 = doğru/tam rubriği |
| Çelişkili review’ler | Çelişkiyi doğru aktarmak ve genelleme yapmamak beklenen davranış olabilir |
| Corpus/snapshot kapsamındaki sorunun corpus’ta yanıtı yok | Uygun insufficient-evidence davranışı |
| Corpus’ta yanıt var ama model susuyor | False abstention olarak ayrıca sayılır |

**Answerable etiketi frozen canonical review ve metadata kaynaklarına göre verilmeli.** Gerekli alan embedding metnine alınmadıysa veya doğru kanıt retrieval/packing sırasında kaybolduysa, kaynakta bulunan cevap “cevaplanamaz” olarak yeniden etiketlenmez. Bu durum temsil veya retrieval zayıflığıdır.

Abstention rubriği sorunun kapsamını açık tutmalıdır. Soru “bu seçilmiş corpus/snapshot ne söylüyor?” diye soruyorsa kanıt yokluğunda susmak uygundur. Genel bir ürün olgusu sorulmuşsa, no-retrieval’ın corpus dışında bildiği gerçekten doğru cevap sırf corpus’ta yok diye otomatik yanlış sayılmamalı; **corpus answerability ile dış dünyadaki factual correctness ayrı kavramlardır**. İki baseline aynı soru kapsamı ve doğruluk rubriğiyle değerlendirilir.

Salt ROUGE, kelime örtüşmesi veya token F1; yanlış ürün, ters anlam ve eksik birimleri güvenilir biçimde ayıramaz. Kullanılabilirler ama ana doğruluk ölçüsü olmamalılar.

No-retrieval ve RAG için **aynı cevap doğruluğu rubriği** kullanılmalı. Çok küçük bir küme için olgu puanlarının soru başına normalize edilip macro ortalanması, uzun cevap/soru gruplarının tüm skoru ele geçirmesini önler. Kesin rubric ve toleranslar Aşama 2’de sonuçlara bakılmadan dondurulacak.

### Boyut 3: Grounding ve citations

Üç kontrolü ayır:

1. **Citation validity:** Atıf verilen ID gerçekten modele verilen kanıtta var mı?
2. **Claim support:** Cevaptaki iddia, gerçekten verilen kaynak metinleriyle destekleniyor mu?
3. **Citation coverage:** İddia, onu destekleyen kaynak veya kaynak kümesine bağlanmış mı?

Bir claim’i birlikte destekleyen iki kaynak olabilir. Her kaynağın tek başına bütün çok parçalı iddiayı ispatlamasını beklemek yerine claim’i atomik olgulara ayır veya gerekli kaynak kümesini beraber değerlendir.

Kaydedilecek annotation; claim metni, cited source ID’ler, supporting span, supported / unsupported / contradicted durumu ve kısa gerekçe içersin. Ana grounded-claim oranı, desteklenen factual claim sayısının toplam factual claim sayısına oranı olarak tekrar hesaplanabilir. İddianın kaynakta bir kullanıcının görüşü mü, metadata beyanı mı olduğu da korunmalı.

Örneğin “bir reviewer ambalajın sızdırdığını yazmış” ifadesini, “bu ürünün bütün ambalajları sızdırır” hükmüne dönüştürmek grounding kaybıdır. Sağlık kategorisinde müşteri deneyimini kanıtlanmış klinik sonuç gibi sunmak da aynı problemdir.

Atıfların doğruluğunu ayrı ölçmek, citation literatürünün cevap doğruluğu ile kaynak desteğini ayıran yaklaşımıyla uyumludur. Hazır framework’lerin faithfulness ölçümleri de claim desteğini hedefler; sadece ID regex kontrolünü değil. [ALCE](https://aclanthology.org/2023.emnlp-main.398/), [Ragas faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)

**Boş cevapta destek oranını otomatik %100 yapma.** Factual claim yoksa bu oran N/A olsun; susmanın doğru olup olmadığı answer/abstention ölçümünde değerlendirilsin.

### No-retrieval baseline’ın adil kurulması

RAG’e “yalnız verilen kanıtı kullan” deyip aynı istemi boş context ile no-retrieval’a vermek, ikinci modeli zorunlu abstention’a iter. Bu, modelin retrieval olmadan ne yapabildiğini ölçmez.

İki koşulda ortak olanlar: soru, model/provider, generation sınırları, cevap uzunluğu ve dürüstlük kuralları. Farklı olan gerekli talimat:

- RAG: Verilen kanıtları kullan, olgusal iddialarını kaynaklandır, eksik kanıtı belirt.
- No-retrieval: Kendi bilgine göre cevap ver; emin olmadığın ürün ayrıntılarını uydurma, yetersiz bilgin varsa belirt.

No-retrieval için **supplied-context grounding = N/A**; context verilmediği için sahte bir pozitif/negatif grounding skoru üretme. Cevap doğruluğu ve uygun abstention iki baseline arasında karşılaştırılır. Public Amazon verisinin model pretraining’inde bulunmadığını da garanti edemeyiz; bu sınırlama açıklanmalı.

### Offline yeniden hesaplama

Teslimatta yalnız final score CSV’si bulunması yetmez. Şunlar olmalı:

- Sorular, split, beklenen bilgi birimleri, answerable bilgisi, qrels ve rubric sürümü.
- Kaydedilmiş retrieval adayları ve gerçekten gönderilmiş context.
- Ham cevaplar, parsed yanıtlar, atıflar ve failures.
- İnsan veya judge tarafından verilen düşük seviyeli claim/olgu etiketleri.
- Metric kodu ve kullanılan config.

**Offline scoring**, bu girdilerden soru bazlı skorları yeniden çıkarmalı ve aggregate etmelidir. Daha önce yazılmış final skoru okuyup tekrar yazmak yeniden hesaplama değildir. İnsan etiketleri ölçüm girdisidir; oranların yeniden hesaplanması o etiketlerin bağımsız olarak yeniden doğrulandığı anlamına gelmez.

Metrik yeniden hesaplama yolu API key istememeli, LLM yüklememeli, embedding modelini indirmemeli veya yeniden retrieval yapmak zorunda kalmamalı. Full regeneration ayrı bir moddur ve yeni API erişimi gerektirebilir.

### Küçük test kümesinin istatistiksel sınırı

20 test sorusunda tek bir binary sonucu değiştirmek **5 yüzde puan** fark yaratır. Sadece ortalama puan yerine soru bazlı eşleşmiş sonuçları, kaç soruda iyileşme/gerileme olduğunu ve kategori sayılarını göster. Aynı ürüne ait sorular bağımsız örnekler gibi sayılmamalı.

Yanlış cevaplar ve altyapı failures’ı sakla. Önceden belirlenen end-to-end scoring’de başarısız cevabı başarısızlık say; yalnız başarıyla dönen isteklerdeki kaliteyi ayrıca veriyorsan completion oranını da göster. Düşük örneklemle küçük farkları kesin üstünlük diye yorumlama.

Belirsizlik için önerim, eşleşmiş soru bazlı skor farklarının dağılımını ve iyileşen/gerileyen/değişmeyen soru sayılarını temel almak. Ek aralık üretilecekse yöntem ve seed sonuçlardan önce belirlenmeli; örneğin aynı soru çiftlerini birlikte yeniden örnekleyen bootstrap kullanılabilir. Ortak ürüne bağlı sorular varsa örnekleme birimi ürün grubu olarak ele alınmalı; az sayıda grup olduğunda aralıkların kendisi de kararsız olabilir. Tekrarlanan bootstrap örnekleri yeni bağımsız test soruları oluşturmaz. Bu hesap için yeni LLM çağrısı gerekmez.

## 3.8 Araştırma mantığını destekleyecek kaynaklar

Assessment en az üç birincil kaynak istiyor. Aşağıdakiler doğrudan tasarım/hipotez bağlantısı kurmaya uygun:

| Birincil kaynak | Bu projeye katkısı | Aktarım sınırı |
|---|---|---|
| [BLaIR, 2026 sürümü](https://arxiv.org/abs/2403.03952) | Genel embedding benchmark’ı ile ürün görevlerinin aynı olmayabileceği | Item search/recommendation, bizim QA görevimizle aynı değil |
| [BGE model kartı](https://huggingface.co/BAAI/bge-base-en-v1.5) | Query öneki, normalization, bağlam ve skor kullanımı | Corpus üzerindeki kaliteyi kanıtlamaz |
| [FAISS indeks rehberi](https://github.com/facebookresearch/faiss/wiki/Guidelines-to-choose-an-index) | Az sayıda aramada exact yol seçiminin gerekçesi | LanceDB için ölçülmüş Mac latency sonucu değil |
| [Lost in the Middle](https://arxiv.org/abs/2307.03172) | Kanıt konumu ve context kullanımını hipotez olarak incelemek | Eski modeller/uzun bağlam deneyleri; Gemini 3.8’de aynı etkinin olduğunu varsayamayız |
| [ALCE](https://aclanthology.org/2023.emnlp-main.398/) | Doğruluk ile citation desteğini ayrı değerlendirmek | Hazır otomatik değerlendirici bizim küçük benchmark’ın ground truth’u değildir |

Bu kaynakları yalnız RESEARCH_LOG.md’ye listelemek yerine hangi kararı veya hangi test edilebilir beklentiyi etkilediklerini yaz.

---

# Bölüm 4 — Yapılandırma Kararları

“Güven” sütunu, seçimin doğruluk/uygunluk güvenidir; herhangi bir modelin bu corpus’ta ölçülmüş başarısı değildir.

| Bileşen | Önerilen seçim | Alternatif | Neden | Güven |
|---|---|---|---|---|
| Review sayısı | Temizlik sonrası 25.000 | 30–50 bin | Zorunlu eşiği karşılar, annotation/index süresini sınırlı tutar | Yüksek |
| Sampling | Review düzeyinde reservoir, seed 42 | Ürün bazlı stratified sample | Basit ve açık; bias açıklanabilir | Orta |
| Join | parent_asin ↔ parent_asin | asin üzerinden join | Resmi schema | Yüksek |
| Eksik metadata | Review korunur, eksik işaretlenir | Tam eşleşenleri seçmek | Corpus’u gereksiz değiştirmemek | Yüksek |
| Doküman düzeni | Ayrı review/metadata, tek tablo | Geniş metadata enrichment | Kaynak türü ve deney kontrolü açık | Orta–yüksek |
| Embedding | BGE-base-en-v1.5 | BGE-small; Qwen3 0.6B | Sadelik ve yeterli genel retrieval kanıtı | Orta |
| Model revision | a5beb1e3e68b9ab74eb54cfd186867f64f240e1a | Hareketli main | Sabit model/tokenizer/config snapshot’ı | Yüksek |
| Dtype | Float32 | FP16/BF16/quantization | İlk karşılaştırmada sayısal sadeleşme | Yüksek |
| Normalization | Query ve document L2 | Normalize etmeden cosine | Açık ve her aşamada tutarlı | Yüksek |
| Similarity | Cosine | Normalized dot product | Eşdeğer sıralama, kolay skor yorumu | Yüksek |
| DB | LanceDB 0.40.0 | Chroma; Qdrant | Local DB + exact yol + persistence | Yüksek |
| Search | Exhaustive; ANN kapalı | HNSW/IVF | Ek approximate recall değişkeni yok | Yüksek |
| Chunk body | 320 encoder tokenı | Dev gerekçeli farklı sınır | Kanıt birimini kısa tutar | Orta |
| Kimlik başlığı | En fazla 64 encoder tokenı | Yalnız parent ID | İsim/ürün semantiği ekler | Orta |
| Uzun metin overlap | 40 token | 0 veya farklı sınır | Sınır bağlamını koruma | Orta |
| Retrieval k | 5 | Dev’de 3/10 incelemesi | Sınırlı context içinde makul başlangıç | Orta |
| Similarity threshold | Yok | Dev’de kalibre edilen eşik | Skoru olasılık sanmamak | Yüksek |
| Metadata filter | İlk baseline’da yok | Sorgudan türetilen filtre | Basit dense baseline, gold leakage yok | Orta–yüksek |
| Evidence context | En fazla 3.000 generator tokenı | Gerekçeli bütçe değişikliği | API/annotation yükünü sınırlar | Orta |
| Toplam input sınırı | RAG 4.096; no-retrieval 512 | Kota/çıktı testine göre | Çağrı bütçesini hesaplanabilir yapar | Orta |
| Generator | Gemini 3.8 Flash Free | Mistral Small 4 Free | Erişim/schema/SDK dengesi | **Hesap kotasına bağlı** |
| Gemini sampling | Temperature/top_p/top_k gönderilmez | Eski temperature=0 şablonu | Güncel API davranışı | Yüksek |
| Thinking | low | medium | Kısa kanıt cevapları için kaynak tercihi | Orta |
| Output cap | 2.048 toplam token | Smoke sonrası gerekçeli artış | Reasoning dahil bütçe kontrolü | Orta |
| API concurrency | 1 worker; başlangıç 2 RPM | Kota uygunsa 5 RPM | Şeffaf rate limiting | Orta |
| Evaluation dili | İngilizce sorular ve İngilizce kanıt odaklı değerlendirme | Çokdilli değerlendirme | BGE-English ile uyum hedefi; corpus dil dağılımı Aşama 2’de kontrol edilecek | Orta |
| Evaluation altyapısı | Custom Python + kayıtlı rubric | Ragas/DeepEval | Offline hesaplama ve kontrol | Yüksek |
| Paket yönetimi | uv + pyproject.toml + uv.lock | venv + pinned pip export | Tekrarlanabilir çözümleme | Yüksek |

**Revision kaynağı:** [Doğrulanmış BGE commit’i](https://huggingface.co/BAAI/bge-base-en-v1.5/commit/a5beb1e3e68b9ab74eb54cfd186867f64f240e1a). Bu commit’i seçmek, modelin en son yayımlanan tarihe sahip olmasını gerektirmez; yeniden üretilecek snapshot’ın açık olmasını sağlar.

---

# Bölüm 5 — Başlangıçta Seçmediğim Alternatifler

| Alternatif | Neden seçmiyorum? | Ne zaman yeniden düşünülür? |
|---|---|---|
| Bare FAISS | Ayrı doküman/metadata yönetimi ve “database” yorumu | Çalışan bir FAISS çözümü varsa ve requirement yorumu açık ise |
| ANN indeksi | Bu ölçekte araştırma sorusuna katkı göstermeden yeni parametreler ekliyor | Ölçülen search latency darboğaz olursa |
| Qdrant client local | Bu corpus, resmi kodun küçük ölçek uyarı bölgesini geçiyor | Tek süreçte ölçülen performansı yeterliyse savunulabilir |
| Qdrant Edge beta | Shard/motor ayrıntıları ve beta lifecycle | Gerçek embedded deployment ihtiyacı olursa |
| MiniLM’i otomatik varsayılan yapmak | 256-token sınırı ve sırf popülerlik gerekçesi | Çok sıkı kaynak bütçesi ve yerel kalite kontrolü varsa |
| Büyük/uzun-context embedding’i otomatik seçmek | Daha fazla ağırlık ve inference süresi; bu görevde kalite artışı ölçülmemiş | Embedding kapasitesi seçilmiş hipotezse |
| Jina v5 small | NC lisansı ve custom-code bağımlılıkları | Görevin lisans kapsamı buna açıkça uygunsa; yine birincil tercihim değil |
| Bütün ürün review’lerini tek vektöre sıkıştırmak | Kanıt, çelişki ve citation hassasiyeti kaybolabilir | Kontrollü product representation deneyi olarak |
| Her review’e tam metadata kopyalamak | Tekrar, kaynak karışması ve context maliyeti | Kimlik/metadata erişimi hipotezini sınamak için |
| Hybrid + reranker + rewriting’i birlikte eklemek | Hangi değişikliğin neyi düzelttiği ayrılamaz | Seçilen mekanizmayı test eden tek bileşen olarak |
| LLM ile ingestion özetleri | Ek çağrı ve kaynak dönüşümü hatası | Sıkıştırmanın kendisi araştırma konusuysa |
| Canlı LLM-judge’ı ana metrik yapmak | Ek kota, judge bias ve replay kayıt yükü | Bütçesi/ara çıktıları açık ek kontrol olarak |
| Gemini 4 Argon | Doğrulanan fiyatlandırmada Free Tier’da yok | Bu assessment’ın ücretsiz koşulu değişirse |
| Groq’u tam koşu yedeği saymak | Önerilen token üst bütçesi yayımlanan günlük sınırı aşıyor; gerçek tüketimin sığacağı güvence altında değil | Baştan daha küçük, bütün kollarda aynı ayarlı bir koşu bütçesi tasarlanırsa |
| OpenRouter free router / latest alias | Düşük günlük hak ve model kimliğinin hareketli olması | Açık sabit endpoint ve yeterli kota varsa |
| HF free-credit varsayımı | Güncel free kullanıcı kredi tahsisi yok | Ücretli kullanım kapsamı değişirse |
| Docker, servis kümesi veya web UI | Bu yerel research pipeline için öncelik değil | Somut execution/arayüz gereksinimi ortaya çıkarsa |

“Seçilmedi” demek teknik olarak kötü oldukları anlamına gelmiyor. Bu assessment’ın sekiz saatlik sınırında ek maliyetlerini gerekçelendiren bir ihtiyaç bulunmuyor.

---

# Bölüm 6 — Riskler ve Önlemler

| Risk | Sonuca etkisi | Önerilen önlem |
|---|---|---|
| Free-tier quota’nın yetersiz olması | Deney/test çıktıları tamamlanamaz | 150 deneme ve 850K token ihtiyaç kontrolü; baştan bağımsız yedek; checkpoint |
| Yanlış API varsayımları | Parametre hatası, boş/yarım cevap | Güncel SDK/Interactions; thinking/output smoke; eski temperature şablonunu taşımama |
| Bağımlılık veya macOS uyumsuzluğu | Clean environment’da çalışmama | Native ARM64, macOS 14 koşulu, kilit dosyası ve fiziksel cihaz smoke’u |
| Yerel embedding’in yavaş olması | Araştırma/rapor için süre kalmama | Temsilî hız ölçümü; batch seçimi; gerekirse baseline/deney config freeze öncesi BGE-small; corpus aynı kalır |
| Yanlış parent join | Başka ürünün bilgisini cevapta kullanma | parent_asin eşleşmesi; join cardinality ve örnek kaynak kontrolü |
| Review/chunk sayısını karıştırma | Minimum review şartını karşılamama | Ayrı raw review, product, metadata ve chunk sayaçları |
| Metadata’nın kaynağının kaybolması | Review’de olmayan iddialara review atfı | source_type ve field provenance; ayrı metadata citation |
| Tokenizer sınırlarını karıştırma | Embedding veya generation’da sessiz kanıt kaybı | Encoder ve generator tokenlarını ayrı sayma; dropped context kaydı |
| Test leakage | İyileşme sonucunun geçersizleşmesi | En az 10/20 split tuning’den önce; mümkünse parent düzeyinde ayrım |
| Kaynak ID var diye doğru sanmak | Grounding metriğinin yanıltması | Claim + cited span desteği ve coverage |
| Çok susan modelin yüksek faithfulness alması | Faydasız sistemin başarılı görünmesi | Answer quality, false abstention ve N/A kuralları |
| Aynı seed ile aynı API cevabını beklemek | Tam rerun’da sonuç farkı | Saved-output replay; istek/yanıt sürümleri; değişmez kanıt ve embedding |
| Failover’da model karıştırmak | Deney farkının kaynağı belirsizleşir | Yeni run altında tüm karşılaştırılabilir koşulları aynı yedekle üretmek |
| Yanlış cevapları/failures’ı elemek | Seçim yanlılığı | Tüm sonuçlar; sabit retry politikası; failure rate ve end-to-end score |
| 20 test sorusundan aşırı genelleme | Küçük farkları gerçek üstünlük sanma | Sayılar, eşleşmiş örnekler, kategoriler ve belirsizlik |
| Kaynak yorumlarını talimat gibi kullanmak | Modelin görevi bırakması veya dış iddia eklemesi | Kanıt bloklarını veri olarak sınırla; review içindeki yönergeleri uygulamamasını iste |
| Sağlayıcı/model sürümü değişmesi | Yeni koşu karşılaştırılabilirliğinin azalması | İstenen ve dönen model ID/sürümü, tarihler ve saved responses |

### Dev/test ayrımı

En az 30 soruyu tuning başlamadan **en az 10 dev / 20 test** olarak ayır. Aynı ürüne ait neredeyse aynı soruları iki tarafa koymamaya çalış. Mümkünse parent_asin gruplarını ayır; çok ürünlü soruların bağladığı gruplar için örtüşmeyi ayrıca kontrol et. Bütün ürünleri ayırmak küçük kümede mümkün olmazsa bunu açıkça raporla.

Test sorusunun cevap kanıtının retrieval corpus’unda bulunması normaldir; bu RAG’in çalışması için gereklidir. Leakage olan, beklenen cevabın veya gizli kanıt ID’lerinin query/prompt/tuning kararına taşınmasıdır.

### Reproducibility’nin iki seviyesi

**1. Kaydedilmiş sonuçlardan metrik üretimi:** Aynı cevaplar, sıralamalar ve annotation’lar üzerinde aynı sayıların elde edilmesi. Bu, assessment için kesin desteklenmesi gereken mod.

**2. Baştan inference koşusu:** Aynı corpus/model/config ile yeni embedding ve yeni API cevapları üretmek. Fiziksel backend veya uzak serving değiştiğinde bit düzeyinde eşit sonuç garantisi yok. PyTorch da farklı sürüm/platformlar arasında aynı seed’in tam eşitlik sağlamayabileceğini açıklıyor. [PyTorch reproducibility](https://docs.pytorch.org/docs/2.14/notes/randomness.html)

Sabit source sırası, model revision’ı ve tie-break kuralı retrieval değişkenliğini azaltır. Yayınlanan sonuçların esas kanıtı olarak vektörleri, retrieved context’i ve cevapları saklamak gerekir. LanceDB tablo sürümünü kaydetmek de yardımcı olur. [LanceDB versioning](https://docs.lancedb.com/tables/versioning)

# Bölüm 7 — Sekiz Saatte Uygulanabilirlik

## 7.1. Uygulanabilirlik hükmü

Bu mimari, **API kotası baştan doğrulanırsa, yerel embedding pilotu makul süre gösterirse ve kapsam 30 soru / iki bağlı deneyle sınırlanırsa** sekiz saate sığabilecek bir araştırma baseline’ıdır. Sekiz saat garantisi verilemez: cihazın RAM’i, macOS sürümü, internet hızı ve hesaba özel free-tier kapasitesi henüz bilinmiyor.

En fazla zaman kazandıran seçimler; tek encoder, tek yerel tablo, ANN eğitimi olmaması, az sayıda açık Python bileşeni, hazır SDK kullanımı ve inference sonuçlarının hemen kaydedilmesidir. İnsan tarafından soru hazırlama ve cevap etiketleme süresi, embedding süresi kadar ciddiye alınmalıdır.

Bu rapor Stage 1 planıdır. Değerlendirme kuralları araştırmayı sekiz saatlik toplamın içine sayıyorsa, bu planlama için harcanan süre de o toplamdan düşülmelidir; uygulamaya geçerken assessment saatinin yeniden başladığı varsayılmamalıdır.

## 7.2. 480 dakikalık çalışma bütçesi

Aşağıdaki süreler ölçülmüş performans veya kesin bitiş vaadi değil, **mühendislik zaman tahminidir**. İndirme, embedding veya API çağrıları çalışırken bağımsız belge ve annotation işleri yapılabilir.

| Zaman aralığı | Süre | Çalışma | Somut çıkış / geçiş koşulu |
|---|---:|---|---|
| 00:00–00:25 | 25 dk | Ortam, model erişimi, quota ve birkaç smoke isteği | Kullanılacak provider/model ve cihaz yolu doğrulanmış |
| 00:25–01:10 | 45 dk | Streaming ingest, sampling, metadata join, temizlik | En az 25.000 farklı review, eşleşen metadata, manifest ve hash |
| 01:10–01:40 | 30 dk | Temsilî embedding pilotu, tamamının embedding’i, yerel tablo | Gerçek document/chunk sayısı, süre ve persistent vector table |
| 01:40–02:30 | 50 dk | Retrieval, context, iki generator yolu, cache ve logging | Citation’lı RAG ve aynı generator ile no-retrieval uçtan uca çalışıyor |
| 02:30–03:40 | 70 dk | Soru/kanıt/expected answer, kategori ve split hazırlığı | En az 10 dev / 20 test; rubric ve test kullanım kuralı kilitli |
| 03:40–04:15 | 35 dk | Dev baseline, hata inceleme, dört hipotezi kaydetme | Gözlenen zayıflık ve önceden yazılmış tahmin/test/falsifier |
| 04:15–05:00 | 45 dk | Deney 1, dev çıktıları ve ilk annotation | Seçili hipotez için kontrollü müdahale ve ölçüm |
| 05:00–05:40 | 40 dk | Deney 2, açıklayıcı kontrol ve dev inceleme | Alternatif açıklamayı ayırmaya çalışan ikinci sonuç |
| 05:40–06:20 | 40 dk | Son config freeze ve test koşusu | Önceden belirlenmiş uygulanabilir koşulların test çıktıları |
| 06:20–07:10 | 50 dk | Kalan annotation, offline metrikler, belirsizlik ve örnekler | Üç boyutun skorları, failure analizi, üç açıklayıcı vaka |
| 07:10–08:00 | 50 dk | REPORT, RESEARCH_LOG, ZIP, temiz ortam/replay kontrolü | Teslim edilebilir ve API çağırmadan sonucu yeniden hesaplayan paket |
| **Toplam** | **480 dk** |  |  |

**Bu planın en sıkışık tarafı annotation’dır.** 120 çıktı ve çıktı başına yaklaşık üç ana factual claim, yaklaşık 360 claim incelemesi demektir. Soru kanıtlarını bulma, beklenen cevapları yazma ve cevapları değerlendirme birlikte kabaca 1,5–2,5 saat insan emeği gerektirebilir; bu tahmin görev zorluğuna bağlıdır. Dev/deney bloklarında annotation yapılmalı, tüm cevaplar son 50 dakikaya bırakılmamalıdır. Kısa ve odaklı cevap istemek hem etiketleme işini hem output token tüketimini azaltır.

2 RPM pacing ile 150 denemenin istek başlatma aralıkları yaklaşık 75 dakika kaplar; yanıt gecikmesi ve backoff bu süreyi uzatabilir. Bunlar dev, deney ve test bloklarına dağılır. Yaklaşık 80 test cevabını 40 dakikaya sığdırmak da 2 RPM’de zaten sınırdadır. Gerçek kota 5 RPM ve gerekli TPM’yi destekliyorsa süre azalır; aksi durumda saat planı yeniden hesaplanmalıdır. Gerekirse test çağrılarını daha erken başlatmak için bütün kararlar daha erken dondurulur; **testi görerek tuning yapılmaz**.

Süre baskısında önce dashboard, ikinci embedding yarışı, ANN, framework entegrasyonu ve otomatik LLM judge gibi ekleri bırak. Minimum 25.000 review, 30 soru, dev/test ayrımı, üç değerlendirme boyutu, iki bağlı deney ve yeniden hesaplanabilir sonuçlar korunması gereken çekirdektir.

## 7.3. RAM’e göre uygulanabilir ayarlar

| Cihaz | Başlangıç yaklaşımı | Somut dikkat noktası | Karar |
|---|---|---|---|
| **8 GB RAM** | BGE-base, float32, batch 8; CPU ve MPS için küçük pilot | macOS, Python nesneleri ve MPS aynı unified memory’yi paylaşır; tüm raw veriyi RAM’e alma | Swap/bellek baskısı veya süre sorunu görülürse baseline/deney config freeze öncesi BGE-small seç; corpus sabit |
| **16 GB RAM** | BGE-base, batch 16–32; önce 16 | Batch artırmayı gerçek throughput ve bellek ölçümüyle doğrula | Önerilen rahat başlangıç |
| **24–32 GB RAM** | Aynı BGE-base baseline, ölçüme göre daha büyük batch | Daha çok RAM, bilimsel gerekçe olmadan daha büyük encoder gerektirmez | Aynı araştırma tasarımını koru; süreyi değerlendirmeye ayır |

Bu batch sayıları ölçülmüş optimumlar değil başlangıç adaylarıdır. MPS mevcutsa otomatik olarak daha hızlı olduğu kabul edilmemeli: model yükleme/warm-up sonrası temsilî 200–500 chunk üzerinde CPU ve MPS’nin süre, throughput ve bellek davranışını karşılaştır. Seçilen backend’i kaydet. MPS için seçilen PyTorch sürümünün macOS koşulunu kontrol et; CPU’ya geçmek, o sürümün wheel’inin asgari macOS koşulunu ortadan kaldırmaz. [PyTorch MPS](https://docs.pytorch.org/docs/2.14/notes/mps.html)

8 GB Mac’te uzak generative API kullanırken yerel 109M encoder’ın fizibilitesi ile birkaç milyar parametreli yerel generator’ın fizibilitesi aynı soru değildir. Yerel generator yedeğini 8 GB için garantili veya assessment’ın free-tier şartına eşdeğer saymıyorum.

## 7.4. İndeksleme süresi nasıl tahmin edilmeli?

Gerçek ölçüm olmadan “Mac’te 30.000 doküman 5 dakika sürer” gibi bir sonuç yazmak savunulamaz. Önce gerçek chunk sayısı ve temsilî throughput ölçülmelidir:

**Tahminî embedding süresi (dakika) = chunk sayısı / (ölçülen chunk/s × 60).**

30.000 chunk için aşağıdakiler yalnız aritmetik senaryolardır:

| Varsayımsal throughput | 30.000 chunk için saf embedding |
|---:|---:|
| 5 chunk/s | 100 dk |
| 10 chunk/s | 50 dk |
| 20 chunk/s | 25 dk |
| 50 chunk/s | 10 dk |
| 100 chunk/s | 5 dk |

Bu tablo model veya donanım benchmark’ı değildir. Token uzunluğu dağılımı, tokenizer, batching, warm-up ve depolama maliyeti sonucu değiştirir. Tabloya indirme, preprocessing ve DB yazımı dahil değildir. Örneğin 45.000 gerçek chunk varsa süreler 1,5 ile çarpılır. Pilot 30 dakikalık embedding bloğunu karşılamıyorsa, encoder/batch kararı araştırma koşulları başlamadan değiştirilir.

Disk için başlangıçta **yaklaşık 10 GB boş alan ayırmak** pratik bir planlama payıdır; ölçülmüş minimum gereksinim değildir. Bu pay raw gzip, sanal ortam, tek model snapshot’ı, vektör tablosu ve kayıtlar içindir. Gzip dosyalarını tamamen açılmış kopyalar halinde tutmak zorunlu değil. Aynı encoder’ın birden çok revision’ını veya ayrı cache kopyalarını indirmemek disk kullanımını azaltır. BGE-base’in tek safetensors ağırlık dosyası yaklaşık 438 MB; tüm çalışma ortamının RAM/disk tüketimi bundan daha büyüktür. [BGE dosyaları](https://huggingface.co/BAAI/bge-base-en-v1.5/tree/main)

# Bölüm 8 — Nihai Önerilen Stack

## 8.1. Tek tercih

**Python 3.12 + uv + LanceDB OSS exact cosine + BAAI/bge-base-en-v1.5 + Gemini gemini-3.8-flash + küçük custom Python pipeline + kayıtlı insan etiketlerinden deterministic değerlendirme.**

Yerel vector database olarak LanceDB, encoder olarak BGE-base ve generative API olarak Gemini bu raporun tek ana önerisidir. BGE-small ve Mistral, yalnız tanımlanmış fizibilite/erişim koşulları başarısız olursa başlangıçtan önce seçilecek yedeklerdir; dört farklı stack’i aynı anda uygulama önerisi değildir.

## 8.2. Sürüm ve uyumluluk tablosu

| Bileşen | Sabitlenecek seçim | 19 Ekim 2026 itibarıyla kanıt / durum |
|---|---|---|
| Python | **3.12**, native ARM64 | Çözümleyici bu minor sürümü hedefledi; gerçek patch sürümü ortam manifest’ine yazılmalı |
| Paket yöneticisi | **uv 0.13.1** | 14 Ekim 2026 yayını; [PyPI](https://pypi.org/project/uv/) |
| Embedding arayüzü | **sentence-transformers==6.1.0** | 18 Eylül 2026; [PyPI](https://pypi.org/project/sentence-transformers/) |
| Tensor runtime | **torch==2.14.1** | 30 Eylül 2026; seçilen ARM64 wheel için macOS 14+; [PyPI](https://pypi.org/project/torch/) |
| Model altyapısı | **transformers==5.20.1** | 16 Ekim 2026; [PyPI](https://pypi.org/project/transformers/) |
| Vector database | **lancedb==0.40.0** | 7 Ekim 2026; yerel ARM64 wheel mevcut; [PyPI](https://pypi.org/project/lancedb/) |
| Generative SDK | **google-genai==2.31.0** | 14 Ekim 2026; [PyPI](https://pypi.org/project/google-genai/) |
| Encoder | **BAAI/bge-base-en-v1.5** | 768 boyut, 512 token, MIT; [model kartı](https://huggingface.co/BAAI/bge-base-en-v1.5) |
| Encoder snapshot | **a5beb1e3e68b9ab74eb54cfd186867f64f240e1a** | Mevcut, doğrulanmış sabit revision; “en yeni commit” iddiası değil; [commit](https://huggingface.co/BAAI/bge-base-en-v1.5/commit/a5beb1e3e68b9ab74eb54cfd186867f64f240e1a) |
| Generator | **gemini-3.8-flash** | Standard synchronous free tier; Interactions API; hesap kotası ayrıca doğrulanmalı |
| Vector arama | Exact exhaustive cosine | ANN index yok; vector-index bypass açık; model/table değişmez |
| Evaluation | Python standard library ağırlıklı custom metrikler | Kayıtlı qrels, cevaplar, claim/support etiketleri; yeni API isteği gerektirmez |
| Yedek generative SDK | **mistralai==3.2.0** | Yalnız yedek seçilirse; [PyPI](https://pypi.org/project/mistralai/) |
| Yedek generator | **mistral-small-2603** | Free mode ve hesap kotası uygunsa; aynı modelle bütün kollar yeniden |

**Bu araştırmada yapılan uyumluluk kontrolü:** Python 3.12, aarch64-apple-darwin ve macOS 14 hedefiyle; yukarıdaki ana Python paketleri sabitlenerek, 19 Ekim 2026 05:32:41 UTC yayın kesimi altında dependency resolution çalıştırıldı. **66 paket 708 ms’de çözüldü.** Varsayılan macOS 13 hedefi seçilen Torch wheel’i yüzünden çözülmedi; macOS 14 hedefi çözüldü. Bu, önemli ve somut bir uyumluluk bulgusudur.

**Kontrolün sınırı:** Paketler fiziksel kullanıcının Mac’ine kurulmadı; import, MPS inference, LanceDB round-trip veya generative API çağrısı bu araştırmada yürütülmedi. Başarılı dependency resolution, runtime testi değildir. Linux clean-environment kurulumu da henüz doğrulanmış değildir. Bu nedenle “bileşenler kesin uçtan uca çalıştı” sonucu çıkarılamaz.

Çözülen transitif sürümler arasında numpy 2.5.4, pyarrow 26.0.0, pydantic 2.14.1 ve httpx 0.28.1 bulunuyor. Bunları elle tek tek yönetmek yerine gerçek uygulama ortamında oluşturulacak **uv.lock** ile tamamını kilitle. Ana sürüm listesini kısa tutmak, transitif bağımlılıkları serbest bırakmak anlamına gelmemeli.

## 8.3. pip, uv, Poetry ve Docker kararı

| Seçenek | Bu görev için değerlendirme |
|---|---|
| **uv + pyproject.toml + uv.lock** | Tercih. Sanal ortam, bağımlılık çözümü ve lock birlikte; değerlendiren kişi için kilitli kurulum |
| pip + venv | Kullanışlı fallback. Lock’tan üretilmiş tam pinned requirements gerekir; yalnız birkaç top-level sürüm yeterli değil |
| Poetry | Geçerli seçenek; sıfırdan başlanıyorsa bu assessment’a belirgin ek fayda sağlamıyor. Mevcut repo zaten Poetry kullanıyorsa gereksiz göç yapma |
| Docker | Başlangıçta gerekli değil. MPS yolunu ve native Mac geliştirmeyi basitleştirmiyor; ayrıca container bakım işi yaratıyor |

Kurulum yolu **uv sync --locked** olmalı: lock değişmesi gerekiyorsa sessizce yeniden çözmek yerine hata versin. Gerekirse pip kullanan değerlendiriciye lock’tan export edilmiş requirements sağlanır. Projede Docker zorunluluğu koymadan CPU ile retrieval/embedding ve API’siz metric replay belgelenir. uv’nin locked sync davranışı resmi belgede açıklanıyor. [uv lock/sync](https://docs.astral.sh/uv/concepts/projects/sync/)

## 8.4. Stage 2’de kurulacak dosya ve kayıt düzeni

Aşağıdaki düzen bir uygulama sözleşmesidir; bu aşamada bu pipeline’ın veya dosyaların oluşturulduğu iddia edilmiyor.

| Grup | İçerik | Tekrar üretim amacı |
|---|---|---|
| Ortam | pyproject.toml, uv.lock, gerekirse pinned requirements | Aynı bağımlılık çözümü |
| Config | baseline config, küçük experiment override’ları, her run için fully resolved config | Gizli veya unutulmuş default olmadan koşul karşılaştırması |
| Kaynak veri | İndirme URL’leri, raw dosya SHA-256, seçilen satır/ID listesi, sampling manifest | Aynı corpus’u yeniden seçmek |
| Canonical corpus | Temiz review/meta kayıtları, provenance, parent_asin, source/chunk ID’leri | API’siz kanıt doğrulama ve preprocessing denetimi |
| Eval tanımı | question ID, split, kategori, expected answer, answerability, evidence units, qrels | Deneylerden önce belirlenmiş değerlendirme |
| Retrieval çıktıları | Query embedding kimliği, sıralı candidate ID/skorları, kullanılan context ve atılan kanıt | Retrieval ile context packing kaybını ayırmak |
| Generation kayıtları | Tam istek, raw response, parse sonucu, requested/returned model, usage, latency, hata/retry | Aynı koşunun bütün cevaplarını denetlenebilir tutmak |
| Annotation | Atomik claim, cite edilen ID/span, support label, answer rubric, annotator notu | Yeni generative çağrı yapmadan bütün skorları hesaplamak |
| Sonuçlar | Soru düzeyinde score tablosu, aggregate ve kategori tabloları, belirsizlik | Metrikten tekil örneğe geriye izleme |
| Araştırma | RESEARCH_LOG.md, REPORT.md, README | Kronoloji, hipotezler, deney bağlantısı, kararlar ve çalıştırma adımları |

Config dosyaları tek bir başlangıçtan türesin, fakat her run klasörüne **tüm default ve override’ları çözülmüş son config** yazılsın. Cache anahtarı Bölüm 2’de tanımlanan etkin request/corpus/config kimliğinden üretilsin. Herhangi bir güncel dosyayı üzerine yazarak eski deney konfigürasyonunu kaybetme.

Seed olarak 42 başlangıç seçimi yeterlidir; random, NumPy ve Torch seed’lerini ve sampling algoritmasını kaydet. Seed değeri bilimsel üstünlük sağlamaz; örnekleme kararını tekrar kurmaya yarar. Kaynakların sabit sırası ve hash’leri olmadan tek başına seed yeterli değildir.

GitHub’da raw dataset, model cache, büyük vector table, .env, token ve credentials tutulmamalı. **Büyük dosyaların Git dışında olması ile assessment ZIP’inden kanıtların eksik olması birbirine karıştırılmamalı.** ZIP; seçilen corpus’u veya kanıtı yeniden kurmaya yeterli manifest/indirme yolu ile bütün raporlanan retrieval/context/answer/annotation çıktılarını içermeli. API’siz metric replay dış indirme veya model ağırlığı istememeli; skor için gereken evidence metni pakette bulunmalıdır.

İki yeniden üretim yolu açıkça ayrılmalıdır:

1. **Offline metric replay:** ZIP’teki sabit çıktıları ve annotation’ları okuyup rapor tablolarını üretir. API anahtarı, internet veya yeni encoder/model indirmesi istemez. Bu yol mümkün olduğunca standard library ile çalışır.
2. **Yeni inference koşusu:** Sabit corpus/model/config üzerinden yeniden retrieval ve generation yapar. Model download/API key/quota ve cihaz koşulları gerekir; uzak modelin yeni cevabı eski cevabın birebir aynısı olmayabilir.

Stage 2 sonunda temiz bir ortamda özellikle birinci yol doğrulanmalı; README’nin varsayımları fiilen denenmelidir. API anahtarı olmayan bir değerlendirici raporlanan sayıları yine hesaplayabilmelidir.

# Bölüm 9 — Şimdi, Geliştirmede ve Baseline Sonrasında Verilecek Kararlar

## 9.1. Karar zamanlaması

| Karar sınıfı | Şimdi bu sınıfa giren kararlar | Neden |
|---|---|---|
| **Decide now** | Dense-only baseline, LanceDB exact, BGE-base, source/provenance şeması, ayrı review/meta tipleri, custom pipeline, replay sözleşmesi, generator quota gate | Uygulama arayüzleri ve maliyet bunlara bağlı |
| **Decide during development** | Fiziksel Mac’te CPU/MPS ve batch; schema edge case’leri; soru kategorileri ve rubric; dev üzerinde k/packing ölçümleri | Donanım/veri ölçümü veya dev kanıtı gerekir |
| **Decide after baseline** | Hangi zayıflığın araştırılacağı; dört somut hipotez; seçilen müdahale; açıklayıcı deney 2 | Bunlar gözlenen baseline davranışından türemeli |
| **Keep fixed** | Seçilmiş corpus ve raw IDs; test split; generator/provider; prompt/schema; encoder revision; normalization; scoring rubric; input/output sınırları; deneyin hedeflemediği diğer değişkenler | Koşullar arasındaki farkın nedenini yorumlayabilmek için |

“Geliştirmede karar ver” test verisi üzerinde karar vermek anlamına gelmez. Eval soruları ve rubric hazırlanıp split kaydedildikten sonra tuning yalnız dev üzerinde yapılır. Değerlendirme setinin tamamını şimdi tasarlamak bu araştırmanın kapsamı değildir.

k için başlangıç **5**. Dev üzerinde 3/5/10 retrieval çıktılarının incelemesi mümkündür ve yeni generative API çağrısı gerektirmez. Recall@10’un Recall@5’ten yüksek çıkması tek başına k=10 seçmek için yeterli değildir; daha büyük k, aynı gold setinde recall’ı zaten düşürmez. Evidence completeness, yanlış ürün/tekrar oranı ve **gerçekte prompt’a sığan** kanıt maliyeti birlikte değerlendirilir. Sekiz saat içinde güvenilir seçim verisi yoksa önceden belirtilmiş k=5 korunur.

Corpus bütün deneylerde sabittir. Eğer araştırılan müdahale document representation ise, aynı raw review/meta kayıtlarından farklı türetilmiş dokümanlar üretilebilir; bunu açıkça müdahale olarak kaydetmek ve source-level gold eşlemesini korumak gerekir. Corpus’u değiştirerek sonucu iyileştirmek aynı kontrollü deneye karşılık gelmez.

## 9.2. Dört hipotez için başlangıç şablonu

Aşağıdakiler **gözlenmiş bulgu veya şimdiden seçilmiş deneyler değildir**. Dev baseline’dan sonra araştırma günlüğüne yazılacak hipotezlerin test edilebilirlik düzeyini örnekler. Gerçek zayıflık başka çıkarsa gerçek kanıta uygun dört hipotez yazılmalıdır.

| Olası hipotez | Beklenen etki | Ayırt edici test fikri | Hipotezi zayıflatan bulgu |
|---|---|---|---|
| **H1 — Ürün kimliği yeterince korunmuyor** | Benzer ürünlerin yorumları yüksek skorla geliyor; doğru parent’ın Recall’ı düşük | Hatalarda parent eşleşmesi; query’de açık kimlik varsa kimliği koruyan müdahale | Hatalı cevaplarda doğru ürünün yeterli kanıtı zaten prompt’ta |
| **H2 — Review yoğunluğu metadata kanıtını geri plana itiyor** | Review soruları iyi, metadata+review birleşik soruları zayıf | Aynı k/token sınırında top candidate parent’larına bağlı metadata ekleme/değiştirme | Metadata gerekli sorularda metadata zaten mevcut veya eklense de ilgili alt cevap düzelmiyor |
| **H3 — Retrieval doğru, context packing kanıtı kaybediyor** | Gold candidate listesinde ama packed context’te yok | Retrieved ve packed evidence ayrımı; aynı kaynaklarla sıra/packing kontrolü | Altın kanıt zaten prompt’ta ve kesilmemiş |
| **H4 — Generator yeterli kanıtı yanlış kullanıyor** | Doğru kanıta rağmen aşırı genelleme, çelişkiyi yok sayma veya yanlış atıf | Sabit evidence ile odaklı instruction kontrolü; gerektiğinde açıkça işaretli oracle-context tanısı | Kanıt verilince cevap düzenli düzeliyor ve asıl kayıp retrieval’de |

Her hipotezin kaydı şu beş unsuru içermeli: gözlenen hata, önerilen mekanizma, müdahalenin beklenen yönü, ölçülecek sonuç, hipotezi zayıflatacak karşı bulgu. Dört hipotez yazmak dört ayrı tam model benchmark’ı yapmak anlamına gelmez.

## 9.3. İki bağlı deney için açıklayıcı örnek

**Koşullu örnek:** Dev baseline gerçekten H2 ile uyumlu bir zayıflık gösterirse aşağıdaki çift düşünülebilir.

**Deney 1 — Metadata erişimini düzeltme.** Dense retrieval’ın bulduğu adayların parent_asin değerlerini kullanarak aynı corpus’taki ilişkili metadata kanıtını getir. Toplam context kaynak sayısını ve token tavanını korumak için düşük sıralı bir review chunk’ının yerine ilgili metadata chunk’ını koy. Altın cevap veya gold evidence ID’sini retrieval algoritmasına verme. Birleşik sorularda packed-evidence completeness ve answer rubric değişimini ölç; review-only sorulardaki kaybı da göster.

**Deney 2 — Artışın bilgiye mi, bağlam biçimine mi bağlı olduğunu ayırma.** İlk müdahaledeki kaynak tipi, konumu, sayısı ve yaklaşık gerçek token uzunluğunu koruyan bir kontrol kur; ilgili metadata yerine farklı ürüne ait, kimliği açıkça doğru etiketlenmiş metadata koy. Böylece yalnız “bir metadata bloğu eklenmesi” veya “bağlam düzeni değişmesi” açıklamaları ile gerçekten doğru ürün kanıtına erişim açıklaması ayrılmaya çalışılır. Gerçek token farkını raporla; iki kolda yalnız aynı maksimum tavanı kullanmak gerçek uzunluğu eşleştirmek değildir.

İkinci kol bir araştırma kontrolüdür; kullanıcıya sunulacak iyileştirme olarak önerilmez. Yanlış ürüne ait kanıtın dikkat dağıtma etkisi de olabileceği için tek küçük deneyden kesin mekanizma kanıtı çıkarılmaz. Kontrol önceden tanımlanır, sonuçlar bütün dev sorularında gösterilir ve açıklamanın sınırı yazılır.

İkinci deneyin skoru yükseltmesi şart değildir. İlk artışın alternatif açıklamasını sınaması, hatta ilk yorumu zayıflatması araştırma açısından değerlidir. Oracle-context kullanılırsa bu yalnız tanısal koşul diye etiketlenmeli; gold bilgisiyle çalışan bir kol normal deployable retrieval sonucu gibi sunulmamalıdır.

## 9.4. Freeze sınırı

Test başlamadan şu kayıt tamamlanmalıdır:

- Hangi koşullar testte değerlendirilecek ve neden?
- Deney 2 uygulanabilir bir yöntem mi, yalnız dev tanısı mı?
- Prompt, generator, embedding, k, packing ve scoring’in son değerleri neler?
- API hatası, eksik/parse edilemeyen cevap ve abstention nasıl sayılacak?
- Kategori tabloları, aggregate, belirsizlik ve vaka seçimi nasıl üretilecek?

Ardından ilgili koşullar testte bir kez değerlendirilir. Önceden yazılmış sınırlı teknik retry politikası uygulanabilir; cevabı beğenmediğin için yeniden üretim yapılmaz. Test sonucundan sonra yeni müdahale veya k ayarı seçilmez. İleri çalışma fikri sonuç raporunda **sonraki deney** olarak yazılır.

Sonuç raporundaki en az üç vaka; yalnız başarılı örneklerden oluşmamalı. Tipik bir başarıyı, temsilî bir başarısızlığı ve **tercih ettiğin açıklamaya ters düşen en az bir örneği** kaynak, retrieval/context ve cevaplarıyla birlikte incele. Vaka anlatımı toplu ve kategori bazlı metriklerin yerine geçmez.

# Bölüm 10 — Stage 2’ye Hazırlık Kontrol Listesi

## Bu araştırmada tamamlananlar

- [x] Özgün assessment ve sağlanan araştırma prompt’u karşılaştırıldı.
- [x] Vector database, embedding, free API, framework ve evaluation seçenekleri güncel birincil kaynaklarla incelendi.
- [x] Tek ana stack, gerekçeleri ve koşullu yedekler seçildi.
- [x] Review–metadata parent_asin ilişkisi, provenance ve immutable corpus yaklaşımı belirlendi.
- [x] Exact dense baseline, başlangıç chunk/k/context değerleri ve kontrollü deney sınırı tanımlandı.
- [x] 120 temel çıktı, 150 azami deneme ve muhafazakâr token/kota bütçesi hesaplandı.
- [x] Önerilen ana Python sürümleri için macOS 14 ARM64 dependency resolution başarıyla kontrol edildi.
- [x] Retrieval, answer quality ve grounding’in saved-output replay ile nasıl hesaplanacağı belirlendi.
- [x] Sekiz saatlik zaman planı, RAM senaryoları ve kritik belirsizlikler açıklandı.

## Stage 2 başlangıcında doğrulanacaklar

- [ ] Mac’in RAM’i, çip/CPU mimarisi, macOS sürümü ve boş diski kaydedilsin.
- [ ] Native Python 3.12 ortamı kurulsun; gerçek import, küçük embedding ve LanceDB persist/reopen araması doğrulansın.
- [ ] Gemini hesabında exact model erişimi, free tier, kalan kota ve Türkiye erişimi kontrol edilsin.
- [ ] Birkaç kısa smoke ile Interactions isteği, schema, citation ID, thinking/output sınırı ve incomplete response davranışı görülsün.
- [ ] Kota yetmiyorsa baseline üretmeden önce yedek provider kararı verilsin; hiçbir hesap için ücretsiz kapasite uydurulmasın.
- [ ] Temsilî encoder pilotuyla CPU/MPS ve batch seçilsin; gerekiyorsa BGE-small’a geçiş deneylerden önce yapılsın.
- [ ] En az 25.000 farklı review, matching metadata ve gerçek chunk sayıları ayrı ayrı doğrulansın; corpus hash’i dondurulsun.
- [ ] Model snapshot’ı, tokenizer/prompt ayarları, lock dosyası ve bütün çalışma konfigürasyonu kaydedilsin.

## İlk değerlendirmeden ve teslimden önce korunacak geçiş koşulları

- [ ] En az 30 soru, expected answer ve evidence units hazırlansın; en az 10/20 split tuning’den önce kaydedilsin.
- [ ] Answerability ve citation/support rubric sabitlensin; no-retrieval karşılaştırmasının adil prompt’u doğrulansın.
- [ ] Her dev baseline çıktısı kaydedilsin; zayıflık görüldükten sonra dört hipotez müdahaleden önce yazılsın.
- [ ] Deney 1 ve açıklayıcı deney 2’nin değişen/sabit değişkenleri açıkça kaydedilsin.
- [ ] Teste uygulanacak koşullar dondurulsun; test sonucu yeni tuning’e girdi yapılmasın.
- [ ] Bütün cevaplar, retrieval/context ve annotation kayıtları paketlensin; başarısız istekler kaybolmasın.
- [ ] Rapor sayıları temiz ortamda, API key ve generative çağrı olmadan yeniden hesaplansın.
- [ ] REPORT.md, RESEARCH_LOG.md, reproduction talimatları, en az üç primary source ve AI/reused-code açıklaması ZIP’e eklensin.

**Bir sonraki somut adım:** Gerçek Mac üzerinde ortam + kota + küçük encoder/API pilotunu tamamlamak; bu geçiş koşulları sağlandıktan sonra sabit corpus’u üretmek ve değerlendirme sözleşmesini kilitlemek. Bu rapor teknoloji seçimini tamamlar; henüz uygulama, gerçek baseline sonucu veya deneysel başarı iddiası içermez.


