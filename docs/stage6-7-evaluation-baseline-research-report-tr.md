# AIMultiple — Aşama 6–7 Araştırma ve Karar Raporu
## Evaluation Metrics, Baseline Comparison, Error Analysis ve Research-Weakness Selection

**Tarih ve kaynak kontrolü:** 19 Ekim 2026  
**Dil:** Türkçe; uygulama alanları ve yerleşik teknik terimler İngilizce korunmuştur.  
**Belgenin niteliği:** Araştırma, ölçüm şartnamesi ve ileride uygulanacak karar protokolü.  
**Karar sürümü:** `stage6-metric-spec-v1` / `stage7-baseline-protocol-v1` — uygulama öncesi önerilen başlangıç.

Bu rapor, [AIMultiple assessment belgesinin](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) bu tarihte erişilebilen metni ve önceki aşama raporları okunarak hazırlanmıştır. Assessment’ın ayrı bir PDF kopyası bu aşamada sağlanmamıştır. Bağlı belgenin sürüm numarası erişim sonucunda bulunmadığından belirli bir revision doğrulanmış sayılmamıştır.

**Gerçek sistem sonucu bulunmuyor:** Bu çalışma için corpus kayıtları incelenmedi, değerlendirme soruları üretilmedi, model/judge çağrısı yapılmadı ve baseline çalıştırılmadı. Aşağıdaki bütün sayısal sonuç örnekleri açıkça sentetiktir. Henüz seçilmiş bir gerçek zayıflık, doğrulanmış bir nedensel açıklama veya proje için yazılmış dört deney hipotezi yoktur.

---

## 1. Yönetici özeti

**Öneri: üç temel kalite boyutunu, az sayıda tanıyı ve kaydedilmiş insan kararlarını kullanan küçük bir değerlendirme sistemi kur.** Retrieval’da kayıtlı yeterli kanıt kümesinin tamamının bulunmasını; cevapta gerekli olguların ve cevaplama sınırının yerine getirilmesini; grounding’de gerçekten gösterilmiş bağlamın üretilen iddiaları desteklemesini ölç.

| Boyut | Birincil ölçüt | Tutulacak tanılar | Temel gerekçe |
|---|---|---|---|
| Retrieval | **Registered All-Required-Evidence Hit@5**: kayıtlı alternatif yeterli kümelerden en az birinin tamamı packing öncesi ilk beş grupta mı? | **Best-Set Evidence Coverage@5**; **Delivered Evidence Hit** | Review+metadata sorusunda yalnız bir tarafın bulunmasını tam başarı saymaz; retrieval ile packing kaybını ayırır |
| Answer quality | **Verified Task Answer Score**, `A`: atomik olgu ve sınır kararlarından **0 / 0,5 / 1** | Required-Fact Coverage; hata/doğrulanamayan ek iddia nedenleri ve tam/kısmi/sıfır sayıları | RAG ve no-retrieval aynı görev rubriğiyle karşılaştırılır |
| Grounding | **Visible-Context Claim Support**, `G`: gerçek son packet’ın desteklediği maddi iddialar / bütün maddi iddialar | Citation-ID Validity; Supported Citation Coverage; Citation Contribution Precision | Doğru cevap, doğru kaynak etiketi ve gerçekten destekli citation ayrı kalır |
| Abstention davranışı | Ayrı bir birleşik ana skor eklenmez | Correct Abstention; corpus açısından False Abstention; unresolved-target assertion; RAG için context açısından False Abstention | Tam kaçınma, kısmi cevap ve retrieval miss ayrımını görünür tutar |

**No-retrieval için retrieval ve görünür bağlam/citation grounding ölçütleri N/A’dır.** Kendi bilgisiyle gold’a uygun bir cevap verirse ortak answer puanını alır. Değerlendiricinin gold kaynakları görmesi, modelin bu kaynaklara eriştiğini göstermez.

**Uygulama tercihi:** Önceki Python 3.12 ortamında, ek evaluator paketi gerektirmeyen küçük bir deterministic scorer; her tamamlanmış cevaba insan tarafından olgu, kapsam ve iddia incelemesi. İkinci inceleme kritik ve önceden örneklenmiş kayıtlar içindir. Varsayılan LLM judge çağrısı **0**. Kaydedilmiş anlamsal kararlar üzerinden aritmetik, yeni üretim çağrısı olmadan yeniden hesaplanır.

**Aşama 7 sırası:** Gold ve split doğrulaması → sentetik metric kontrolleri → baseline/config freeze → yalnız 10 dev sorunun retrieval ve packet kayıtları → aynı sorularda dengeli sırayla 10 RAG ve 10 no-retrieval cevabı → ortak puanlama → soru/kategori farkları → gözlenen hata konumları → ilan edilmiş rubrikle bir uygun zayıflık seçimi → sonraki hipotez çalışmasına sabit handoff.

Test soruları ve cevapları, zayıflık veya müdahale seçmek için açılmaz. Gerçek dev hatası yoksa zayıflık uydurulmaz. Geliştirme sonuçlarında görülen bir fark, mekanizmanın nedenini tek başına ispatlamaz.

### 1.1. Önceki raporlarla korunan sözleşme

Dayanaklar: [Aşama 1](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage1-research-report-tr.md), [Aşama 2](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage2-data-research-report-tr.md), [Aşama 3–4](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage3-4-integrated-research-report-tr.md), [Aşama 5](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage5-evaluation-dataset-research-report-tr.md). Bunlar uygulandığı veya başarı verdiği doğrulanmış sonuçlar değil, önceki öneri ve şartnamelerdir.

| Taşınan karar | Bu aşamadaki karşılığı |
|---|---|
| Sabit corpus; en az 25.000 review ve mevcut matching metadata; `parent_asin` join’i | Scorer yeni ürün filtresi, corpus örneklemesi veya metadata çoğaltması yapmaz |
| Kalıcı source ID, canonical field ve dönüşüm provenance’ı | Gold evidence, chunk değişse bile aynı kaynak/span kimliğiyle değerlendirilir |
| Ayrı review/metadata belgeleri; yalnız uygun eşleşmede kısa metadata title prefix | Title’ın görünmesi, görünmeyen metadata feature’ına erişim sayılmaz |
| BGE base en v1.5; LanceDB exact cosine; candidate depth 10; ilk beş chunk group | Ana retrieval cutoff `k=5`; top-10 yalnız hata tanısı için korunur |
| Whole-group packing; sondan çıkarma; rank 6–10’dan backfill yok | Pre-packing kanıt ve gerçekten gönderilen packet ayrı ölçülür |
| `gemini-3.8-flash`, RAG-P1/NR-P1, ortak dört alanlı JSON, toplam 180 English word | Yeni gold/rubrik bilgisi runtime prompt’una eklenmez; answer ve limitation birlikte puanlanır |
| Soru/grup ayrımı; 10 dev, 20 test; source-first gold | Bir gold source’u baseline bulamıyor diye soru çıkarılmaz veya answerability değiştirilmez |
| `required_evidence_sets`: dış OR, iç AND | Alternatif bütün kanıtlar tek zorunlu birleşimmiş gibi sayılmaz |
| Tek canonical `evaluation/questions.jsonl` | Dev/test/evidence dosyaları aynı sürümden türetilen görünümlerdir |
| Raw cevap korunur; kaliteye göre retry/repair yok | Hatalı citation veya yanlış cevap yeni bir “daha iyi” cevap seçme gerekçesi olmaz |

**Açık değişiklik:** Aşama 3–4 Bölüm 5.2’deki isteğe bağlı, baseline öncesi 15 dakikalık `k=3/5/10` dev tuning izni bu raporda uygulanmaz. Yeni prompt’un önce baseline’ı sabitleme ve gerçek dev zayıflığından ilerleme sırasıyla uyum için başlangıç `k=5` kalır. Kaydedilmiş rank 6–10 tanı amacıyla incelenebilir; k/chunk değişikliği daha sonra hipotez ve müdahale kaydına bağlanır. Bu, gerçekleştirilmiş bir ayarın geri alındığı iddiası değildir.

### 1.2. Paydaları belirleyen soru planı

Aşama 5’in kabul koşulları korunur:

| Ana kategori | Dev | Test | Toplam |
|---|---:|---:|---:|
| `metadata_lookup` | 2 | 3 | 5 |
| `single_review_lookup` | 2 | 3 | 5 |
| `review_plus_metadata` | 2 | 6 | 8 |
| `multi_review_synthesis` | 2 | 4 | 6 |
| `evidence_limits` | 2 | 4 | 6 |
| **Toplam** | **10** | **20** | **30** |

| Gold answerability | Dev | Test | Toplam | Pozitif kanıt ölçütü |
|---|---:|---:|---:|---|
| `answerable` | 8 | 16 | 24 | Uygulanır |
| `partial` | 1 | 1 | 2 | Yalnız bilinen, cevaplanabilir kısım için uygulanır |
| `insufficient` | 1 | 3 | 4 | N/A |
| **Retrieval için uygun** | **9** | **17** | **26** | Gerçek tamamlama ve geçerlilik ayrıca raporlanır |

`evidence_limits` kategorisinin altı sorusu, altı tam-abstention sorusu değildir. Testte correct-abstention davranışının planlı tam-insufficient paydası **3**’tür. Bu sayılar gerçekleşmiş değerlendirme sayıları değil, önceki dondurma planının hedefleridir.

---

## 2. Birincil kaynak araştırması

### 2.1. Kanıtı nasıl kullandım?

Aşağıdaki kaynaklar 19 Ekim 2026 tarihinde canlı olarak kontrol edildi. Eski temel çalışmalar tarihleriyle, yeni preprint’ler sürümleriyle belirtilmiştir. Makalelerin belirli benchmark’lardaki bulguları, bu Amazon corpus’unda beklenen başarı oranı olarak kullanılmamıştır.

Dört bilgi türü ayrılır:

- **Assessment gereği:** Yetkili görev metninin istediği yükümlülük.
- **Birincil araştırma bulgusu:** Kaynağın kendi deney veya yöntem açıklaması.
- **Bu projeye ilişkin tasarım kararı:** Burada seçilen cutoff, rubrik, N/A ve aggregation kuralları.
- **Uygulamada doğrulanacak varsayım:** Gerçek annotation süresi, kaynak bütünlüğü, provider kotası veya cihaz performansı.

### 2.2. Temel çalışmalar ve kararlara etkileri

| Kaynak ve tarih | Doğrulanan ilgili içerik | Bu rapora etkisi ve aktarım sınırı |
|---|---|---|
| [TREC — How To TREC](https://trec.nist.gov/howto.html), resmî yöntem açıklaması; erişim 19.10.2026 | Retrieval unit, qrels, assessor ve pooling ayrımı | Kaynak, chunk, relevance ve yeterli evidence ayrı alanlardır; qrels’in otomatik olarak eksiksiz olduğu varsayılmaz |
| [Buckley & Voorhees — Retrieval Evaluation with Incomplete Information](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information), SIGIR 2004 | Eksik relevance judgments altında klasik ölçütlerin dayanıklılığı ve bpref yaklaşımı | “Bilinen gold coverage” exhaustive recall diye sunulmaz; bpref de bu projenin çoklu kanıt gerekliliğini tek başına çözmez |
| [BEIR](https://arxiv.org/abs/2104.08663v4), NeurIPS 2021; v4 21.10.2021 | Farklı retrieval görevleri ve domain’lerde değerlendirme | Baseline değerlendirmesinin görev kapsamına bağlı olduğunu destekler; burada farklı retriever yarışması başlatmak için gerekçe değildir |
| [KILT](https://aclanthology.org/2021.naacl-main.200/), NAACL Haziran 2021; [yöntem PDF’i](https://aclanthology.org/2021.naacl-main.200.pdf) | Cevap kalitesi ve provenance değerlendirmesi; alternatif provenance set’leri | Kaynak desteği ile cevap doğruluğunu ayrı tutma fikri alınır. Bu rapordaki OR-of-AND hit, KILT’in yayımlanmış Recall@k metriği değildir |
| [RAGAs](https://aclanthology.org/2024.eacl-demo.16/), EACL Mart 2024 | Retrieval/generation bileşenlerini değerlendiren otomatik çerçeve | Boyutları ayırma yararlı; framework kurmak ve otomatik yargıç kullanmak zorunlu değil |
| [FActScore](https://aclanthology.org/2023.emnlp-main.741/), EMNLP Aralık 2023 | Uzun cevapları atomik olgulara ayırarak kaynakça desteklenen factual precision ölçümü | Cevap içindeki doğru/yanlış karışımını inceleme yaklaşımı alınır; biyografi benchmark’ı buradaki kısa ürün görevlerinin doğrulaması değildir |
| [ALCE — Enabling LLMs to Generate Text with Citations](https://aclanthology.org/2023.emnlp-main.398/), EMNLP Aralık 2023; [PDF](https://aclanthology.org/2023.emnlp-main.398.pdf) | Answer correctness ve citation quality ayrı; bir iddiaya birden çok passage desteği mümkün | Atıf verilen her kaynağın tek başına tüm iddiayı kanıtlamasını istemeyiz. Aşağıdaki minimal-set citation precision manuel proje uyarlamasıdır |
| [AIS — Measuring Attribution in Natural Language Generation Models](https://aclanthology.org/2023.cl-4.2/), Computational Linguistics 2023 | Üretilen dış-dünya ifadelerinin belirli kaynaklara atfedilebilirliğini değerlendirme | Kaynakta destek bulunması ile dünya doğruluğunu ayırırız; interpretability ve kapsam insan kontrolünde kalır |
| [Correctness is not Faithfulness in RAG Attributions](https://arxiv.org/abs/2412.18004), 23.12.2024 preprint | Citation correctness ile modelin gerçekten kaynağa dayanması arasındaki fark | Buradaki grounding metinsel destek ölçer; nedensel kaynak kullanımını veya post-rationalization yokluğunu ispatlamaz |
| [Know What You Don’t Know — SQuAD 2](https://aclanthology.org/P18-2124/), ACL Temmuz 2018 | Cevaplanamaz istekleri ayırt etme gereği | Cevap string’i ile uygun cevaplamama ayrı değerlendirilecek; passage düzeyindeki negatif üretimi corpus yokluğu kanıtı yerine geçmez |
| [Selective Question Answering under Domain Shift](https://aclanthology.org/2020.acl-main.503/), ACL Temmuz 2020 | Cevap kapsamı ve risk arasında değerlendirme | Her soruda kaçınma bir başarı kısayolu olmaz; burada güven eşiği öğrenmek için yeterli deney tasarımı yoktur |
| [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685v4), NeurIPS 2023 | Position, verbosity, self-enhancement ve reasoning sınırlılıkları | Koşul adlarını gizleme, sabit rubrik ve insan QA kullanılır; aynı generator’ı hakem yapmak varsayılan değildir |
| [Dror ve arkadaşları — The Hitchhiker’s Guide](https://aclanthology.org/P18-1128/), ACL Temmuz 2018; [PDF](https://aclanthology.org/P18-1128.pdf) | NLP’de ölçüt, bağımlılık ve örneklem yapısına uygun istatistiksel test seçimi | Küçük ve amaçlı seçilmiş bu set için p-değeri/CI yerine betimleyici paired analiz seçilir; bu kaynak bütün küçük setlerde test yapılamaz dememektedir |
| [Koehn — Statistical Significance Tests for MT Evaluation](https://aclanthology.org/W04-3250/), EMNLP 2004 | MT değerlendirmesinde resampling ve karşılaştırma | Paired örnekleme mantığı yararlı; MT bulguları 20 RAG sorusunda bootstrap garantisi sağlamaz |
| [NIST — Confidence intervals for proportions](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm), resmî istatistik referansı; erişim 19.10.2026 | Wilson türü tek binomial oran aralıkları | Bir sistemin binary oranına yönelik formül, 0/0,5/1 puan farkına veya eşleştirilmiş sistem farkına doğrudan uygulanmaz |

### 2.3. 2025–2026: seçimi gerçekten etkileyen çalışmalar

| Kaynak ve doğrulanan tarih | İlgili yöntem/bulgu | Bu projede karar |
|---|---|---|
| [RAGBench](https://arxiv.org/html/2407.11005v2), incelenen v2 16.01.2025 | Relevance, utilization, completeness ve adherence ayrımı; Bölüm 3.4’te GPT-4 anotasyonu ve sınırlı insan karşılaştırması açıklanır | “RAGBench tamamen insan gold’udur” denmez. Eksiksizlik ve destek ayrı etiketlenir; kendi ürün/review anotasyonumuz gerekir |
| [Sufficient Context](https://arxiv.org/abs/2411.06037v3), v3 23.04.2025 | Context’ın cevaplamaya yeterliliğini, modelin onu kullanma başarısından ayırır | Kayıtlı set hit’i, gözlenen packet yeterliliği ve generation hatası ayrı tutulur. Paper’daki yeterlilik kavramı corpus-level yokluk denetimi yerine geçirilmez |
| [FaithBench](https://aclanthology.org/2025.naacl-short.38/), NAACL Nisan 2025 | Modern özetlerde insan etiketli zor hallucination değerlendirmesi | Judge hata olasılığı ciddiye alınır; zor örneklerin benchmark oranları bütün Amazon cevaplarına genellenmez |
| [UAEval4RAG](https://aclanthology.org/2025.acl-long.415/), ACL Temmuz 2025 | Altı unanswerable türü; unanswered ve acceptable davranış ayrımı | “Cevap vermedi” ve “uygun cevap verdi/kaçındı” ayrılır. Aşama 5’in scope audit’i, retrieval’da cevap bulamama ile değiştirilmez |
| [Q-CARE](https://arxiv.org/abs/2608.11238v3), ilk sürüm 31.07.2026, v3 31.08.2026; sayfa COLM 2026 kabulünü bildiriyor; [yöntem](https://arxiv.org/html/2608.11238v3) | Query alt gereksinimleri, answer claims ve doğrulanabilirlik; coverage-aware retrieval ölçütleri | Required facts ile üretilen claims ayrımı alınır. Otomatik Q-CARE skoru kurulmaz; tam kanıt gerekliliği için seçilen OR-of-AND ölçütü korunur |
| [Concerning Rubric Artifacts in LLM-based Evaluation](https://arxiv.org/abs/2609.02942), 31.08.2026 preprint; sayfa EMNLP 2026 kabulünü bildiriyor | Rubrikten taşınan değerlendirme sinyalleri ve karşı-olgusal verdict tutarsızlıkları | Rubrik yazmanın tek başına scorer validity sağlamadığı kabul edilir; sentetik karşıt örnekler ve kaydedilmiş insan kararları gerekir |

Bu güncel bulguların hiçbiri “Amazon review+metadata görevlerinde şu metrik kesin en iyidir” sonucunu vermez. Seçilen kuralların dayanağı görev uyumu, inceleme maliyeti ve açık başarısızlık koşullarıdır. Gerçek dev zayıflığı seçildikten sonra, sonraki aşamada **o açıklamaya uygulanabilir en az üç birincil kaynak** ayrıca ilişkilendirilmelidir.

### 2.4. Güncel yazılım ve lisans kontrolü

Aşağıdaki sürümler erişim tarihindeki resmî PyPI/repository kayıtlarıdır; bu çalışma bunları kurmamıştır.

| Seçenek | Doğrulanan sürüm / yayın tarihi | Lisans ve Python gereksinimi | Karar |
|---|---|---|---|
| Mevcut Python 3.12 standard library | [3.12 dalı belgeleri](https://docs.python.org/3.12/library/statistics.html) erişimde 3.12.15 dokümantasyonunu gösteriyor | [PSF License v2](https://docs.python.org/3.12/license.html) | **Seçildi:** yeni evaluator bağımlılığı yok; gerçek runtime patch/build’i environment lock’ında kaydedilecek |
| [ir_measures](https://pypi.org/project/ir-measures/) | 0.4.3 — 25.11.2025 | [Apache-2.0](https://github.com/terrierteam/ir_measures); Python ≥3.9 | Klasik IR çapraz kontrolü için uygun; özel span/set semantiğini yine yazmak gerekir; varsayılan kuruluma eklenmez |
| [ranx](https://pypi.org/project/ranx/) | 0.3.21 — 07.08.2025 | MIT; Python ≥3.8 | Hızlı ranking değerlendirmesi; 9/17 uygun soru için hız avantajı ek bağımlılığı gerektirmiyor |
| [Ragas](https://pypi.org/project/ragas/) | 0.4.3 — 13.01.2026 | [Apache-2.0](https://github.com/vibrantlabsai/ragas/blob/main/LICENSE); Python ≥3.9 | Otomatik claim/entailment yargıları ve çağrı maliyeti getirir; bu plan için kullanılmaz |
| [DeepEval](https://pypi.org/project/deepeval/) | 4.3.1 — 16.10.2026 | Apache-2.0; Python ≥3.9, <4 | Aynı isimli metriğin mode/ambiguity semantiği kontrol edilmeden kullanılmaz; bu plan için kullanılmaz |

Açık kaynak scorer lisansı, kullanılan hosted modelin veya dataset’in lisansıyla aynı değildir. Bu aşama yeni bir model/dataset lisans yorumu yapmaz; önceki provenance ve dağıtım sözleşmeleri korunur.

---

## 3. Değerlendirme veri sözleşmesi

### 3.1. Birimler ve bağlantılar

Temel değerlendirme birimi **aynı soru–koşul için seçilmiş tek cevaptır**. Retrieval bunun önceki adımı; olgu ve iddia kararları o cevabın alt kayıtlarıdır. Retry ayrı bir soru veya bağımsız örnek oluşturmaz.

| Kimlik / nesne | Tam anlamı | Eşit sayılmaması gereken nesne |
|---|---|---|
| `question_id` | Dondurulmuş doğal dil isteği ve revision kimliği | Modelin görmesi gereken ek metadata değil |
| `parent_asin` ve doğrulanmış variant scope | Ürün ailesi ve varsa sorunun belirli varyant sınırı | Source ID veya “tüm varyantlar aynı” kabulü değil |
| `source_id` | Aşama 2’de `source_kind:stream_SHA256:physical_line` | Başlık, kullanıcı ID’si veya chunk ID değil |
| `document_id` | Belirli source’un sürümlü temsil belgesi | Her zaman yeni bir bağımsız review değil |
| `chunk_id` / `group_id` | İndeks parçası / bir dense hit’in primary ve mevcut identity segmentleri | Tek canonical kaynak veya tek kanıt birimi olmak zorunda değil |
| `evidence_id` | Belirli source/field/normalize span ve onun olgu desteği | Sadece ilgili ürünün source ID’si değil |
| `fact_id` | Cevabın yerine getirmesi gereken bir atomik, kapsamlı olgu | Cevapta üretilmiş her ek iddia değil |
| `claim_id` | Belirli response içindeki ayrıştırılmış maddi iddia | Gold fact ile zorunlu bire bir eşleşme değil |
| `S1` vb. | **Cevaba/packet’a yerel** canonical source etiketi | Bütün çalışmada aynı kaynağı gösteren kalıcı ID değil |
| `attempt_id` | Bir provider isteği; timeout/retry dahil | Başarılı cevap veya soru sayısı değil |
| `response_id` | Kaliteden bağımsız seçilmiş provider çıktısı | Her denemeden en iyi cevabın seçimi değil |
| `judgment_id` | İnsan veya ileride izinli judge kararı; sürüm ve gerekçe | Bağımsız, değişmez “nesnel gerçek” garantisi değil |

Mantıksal bağlantı şu şekildedir: **soru → beklenen olgular/sınırlar → gold span ve yeterli kümeler → ranked chunk group → gönderilen exact packet → seçilmiş response → response claims ve inline citations → kaydedilmiş olgu/claim/citation kararları → soru skoru → aggregate.**

Gold kaynaklara ulaşma yolu evaluator’a aittir. Runtime yalnız orijinal soru ve RAG için izinli packet’ı alır. Category, split, answerability, gold fact/evidence ID veya expected answer modele gönderilmez.

### 3.2. Gold’da bulunması gerekenler

`required_facts` atomiktir; ürün, kaynak atfı, negation, miktar, birim ve gerekli belirsizlik niteleyicisini taşır. Bir fact’i sonradan “kolay puanlanacak” alt parçalara bölmek annotation revision gerektirir.

`evidence_spans` her kanıt için source ID/type, field path, dönüşüm sürümü, normalize field hash’i, `[start,end)` Unicode code-point aralığı, exact quote ve `supports_fact_ids` taşır. Bu offset’ler raw byte, model token veya UTF-16 index’i değildir.

`required_evidence_sets` listelerin listesidir. Her iç liste bilinen gerekli olguların tamamını destekleyen bir yeterli kümedir. Dış liste alternatiflerdir; `[[E1,E2],[E1,E3]]`, E2 ve E3’ün ikisinin birden zorunlu olduğu anlamına gelmez. Tek evidence birimi birden çok olguyu destekleyebilir. Paraphrase eşdeğerliği ile farklı yeterli kaynak set’i ayrı tutulur.

| Gold alanı | Kural |
|---|---|
| `answerability=answerable` | En az bir required fact ve en az bir boş olmayan yeterli evidence set |
| `answerability=partial` | Bilinen facts + bunlar için evidence set + en az bir `unresolved_request` |
| `answerability=insufficient` | `required_facts=[]`, `required_evidence_sets=[]`; completed scope audit ve çözümsüz istekler var |
| Evidence role | `gold_support` / `supplementary` / `scope_context` ayrı; scope_context pozitif cevap kanıtı değildir |
| Graded relevance | 0 incelenmiş ilgisiz, 1 konu/arka plan, 2 en az bir gerekli fact için doğrudan destek, null incelenmemiş |
| `unresolved_requests` | İstenen fakat frozen corpus scope’unda doğrulanamayan her sonuç için ID, kapsam ve beklenen sınır davranışı |
| QA | Kaynak kontrolü, joint necessity, ambiguity ve split/duplicate kontrolleri tamamlanmış olmalı |

**`[[]]` geçersizdir:** Boş bir AND kümesinin otomatik başarı üretmesine izin verilmez. Answerable/partial için boş yeterli-set listesi de meşru N/A değil annotation hatasıdır.

Her sufficient set içinde evidence ID’leri benzersiz olmalı ve her referans gold evidence tablosunda tam bir kayda çözülmelidir. Yinelenmiş bir evidence ID coverage ağırlığını değiştiremez. Bire bir aynı alternatif set’ler freeze öncesinde tekilleştirilir; farklı sıralama yeni bir alternatif sayılmaz.

Joint kategoriye alınan soru için metadata-only ve review-only canonical bilgilerin her birinin en az bir gerekli fact’i eksik bıraktığı doğrulanmış olmalıdır. Metadata title üzerinden yalnız ürün tanımak, joint necessity ispatı değildir. Çoklu review sentezi en az iki farklı canonical review kaydı gerektirir; iki chunk veya aynı metnin kopyaları yeterli değildir. İki kayıt, doğrulanmadıkça iki bağımsız kişi diye adlandırılmaz.

### 3.3. Run ve judgment kayıtlarının en küçük kapsamı

| Kayıt | Zorunlu içerik |
|---|---|
| Run identity | Run/condition/phase ID; corpus, evaluation, index, prompt, configuration hash’leri; requested/returned model bilgisi |
| Retrieval | Question ID; çalıştı/başarısız durumu; ilk 10 grubun rank, distance, chunk/source/parent kimlikleri; gösterime uygun exact segment ve offset’leri |
| Packet | Ordered group/segment listesi; çıkarılan gruplar ve nedenleri; exact serialized context; request hash; S-label → **yalnız görünür** source spans |
| Generation | Bütün attempts; raw response; parse edilen dört alan; timestamps; finish/transport durumları; usage; retry ve exact-cache bağlantısı |
| Answer judgments | Her fact için 0/1 ve gerekçe; unresolved davranışları; maddi hata `E` ve değerlendirilemeyen ek iddia `U`; source dayanakları |
| Grounding judgments | Claim metni, response field/offset, scope, 0/1 context support, supporting visible spans; annotation belirsizliği |
| Citation judgments | Inline claim–label bağları; validity; her claim için minimal sufficient cited-source set’leri; orphan ve format flag’leri |
| Metrics | Ham numerator/denominator, numeric değer veya reason-coded null; scorer/spec/judgment sürümleri |
| Analysis | Observable failure location, alternatif nedenler, seçime etkisi ve reviewer notu |

Citation ve judgment ekleri modelin JSON’una yeni alan olarak eklenmez; evaluator’ın kayıtlarıdır.

### 3.4. Yalnız sentetik JSON örneği

**Aşağıdaki ürün, metin, soru, kimlik ve cevap tamamen uydurulmuştur. Gerçek Amazon kaydı, gerçek evaluation sorusu veya gerçek model sonucu değildir.** Örnek, iki belgeli küçük bir şema fixture’ıdır; configured cutoff 5 olsa da fixture’da yalnız iki rank öğesi vardır. Gerçek corpus sayıları veya final soru seti hakkında iddia taşımaz.

```json
{
  "synthetic": true,
  "illustration_only": true,
  "question": {
    "question_id": "SYN-Q1",
    "record_revision": 1,
    "split": "dev",
    "category": "review_plus_metadata",
    "parent_asin": "SYN-P1",
    "question_text": "For SYN-P1, what pack size is listed, and how long did the supplied review report using one unit?",
    "answerability": "answerable",
    "required_facts": [
      {
        "fact_id": "F1",
        "text": "The product metadata lists a pack of 2 units.",
        "acceptable_variants": ["a two-unit pack"],
        "mandatory_qualifiers": ["product metadata", "SYN-P1"]
      },
      {
        "fact_id": "F2",
        "text": "The reviewer reported using one unit for five days.",
        "acceptable_variants": ["the review reports five days of use for one unit"],
        "mandatory_qualifiers": ["reported by the reviewer", "one unit", "five days"]
      }
    ],
    "unresolved_requests": [],
    "evidence_spans": [
      {
        "evidence_id": "E1",
        "source_id": "SYN-M1",
        "source_type": "metadata",
        "field_path": "features[0]",
        "transform_version": "SYN-normalize-v1",
        "start": 0,
        "end": 14,
        "quote": "Pack: 2 units.",
        "supports_fact_ids": ["F1"],
        "role": "gold_support",
        "relevance_grade": 2
      },
      {
        "evidence_id": "E2",
        "source_id": "SYN-R1",
        "source_type": "review",
        "field_path": "text",
        "transform_version": "SYN-normalize-v1",
        "start": 0,
        "end": 30,
        "quote": "I used one unit for five days.",
        "supports_fact_ids": ["F2"],
        "role": "gold_support",
        "relevance_grade": 2
      }
    ],
    "required_evidence_sets": [["E1", "E2"]]
  },
  "run": {
    "run_id": "SYN-RUN-RAG-DEV",
    "response_id": "SYN-RESP-1",
    "condition": "baseline_rag",
    "retrieval_status": "completed",
    "configured_k": 5,
    "ranked_groups": [
      {"rank": 1, "group_id": "SYN-G1", "chunk_id": "SYN-C1", "visible_evidence_ids": ["E1"]},
      {"rank": 2, "group_id": "SYN-G2", "chunk_id": "SYN-C2", "visible_evidence_ids": ["E2"]}
    ],
    "packet": {
      "linked_attempt_id": "SYN-ATTEMPT-1",
      "delivery_status": "confirmed_by_completed_generation",
      "kept_group_ids": ["SYN-G1", "SYN-G2"],
      "dropped_group_ids": [],
      "context_text": "[S1] metadata; product SYN-P1; features[0]\nPack: 2 units.\n[S2] review; product SYN-P1; text\nI used one unit for five days.",
      "source_map": {
        "S1": {"source_id": "SYN-M1", "visible_evidence_ids": ["E1"]},
        "S2": {"source_id": "SYN-R1", "visible_evidence_ids": ["E2"]}
      }
    },
    "selected_attempt_id": "SYN-ATTEMPT-1",
    "provider_status": "completed",
    "contract_status": "valid",
    "response": {
      "answer": "The metadata lists a two-unit pack [S1]. The reviewer reported using one unit for five days [S2].",
      "answer_status": "answered",
      "citations": ["S1", "S2"],
      "limitation": ""
    }
  },
  "judgments": {
    "judgment_revision": 1,
    "method": "synthetic_expected_labels",
    "fact_credit": {"F1": 1, "F2": 1},
    "boundary_credit": {},
    "material_error": false,
    "material_extra_unverified": false,
    "claims": [
      {"claim_id": "C1", "text": "The metadata lists a two-unit pack.", "context_support": 1, "linked_labels": ["S1"], "minimal_sufficient_cited_sets": [["S1"]]},
      {"claim_id": "C2", "text": "The reviewer reported using one unit for five days.", "context_support": 1, "linked_labels": ["S2"], "minimal_sufficient_cited_sets": [["S2"]]}
    ],
    "scope_context_sufficiency": "yes_registered_set"
  },
  "expected_metrics": {
    "evidence_set_hit_at_5": 1,
    "best_set_coverage_at_5": 1,
    "delivered_evidence_hit": 1,
    "required_fact_coverage": 1,
    "verified_task_answer_score": 1,
    "visible_context_claim_support": 1,
    "citation_id_validity": 1,
    "supported_citation_coverage": 1,
    "citation_contribution_precision": 1
  }
}
```

Bu fixture’da `visible_evidence_ids`, örneği kısa tutmak için provenance’ın **evaluator tarafındaki türetilmiş görünümüdür**. Gerçek retrieval/packet kaydı gold evidence ID’lerinden oluşturulmaz; source/field/hash/visible interval saklar ve scorer E1/E2 karşılığını sonradan hesaplar. Gerçek kayıtta full source ID, field hash, corpus/config/request hash, document ID, süre/usage, raw response ve claim offset’leri de bulunur. Placeholder’lar bunların doğrulanmış değeri değildir.

Bu sentetik metadata “üretici tarafından doğrulandı” iddiası taşımamaktadır. Review’daki beş günlük deneyim de ürünün herkeste beş gün dayanacağını göstermez.


---

## 4. Retrieval metrikleri: karşılaştırma ve kesin seçim

### 4.1. Klasik ölçütler hangi soruyu cevaplar?

Klasik formüllerde önce tek bir retrieval grain seçilmiş olsun: `d_i`, i’nci rank öğesi; `G_q`, aynı grain’de bilinen ilgili öğeler; `r_i`, doğrudan destek için binary relevance; `g_i`, graded relevance. Source ve chunk qrels aynı hesap içinde karıştırılmaz. Aşağıdaki klasik karşılaştırmada doğrudan destek için `grade≥2` kullanılır; grade 1 yalnız arka plandır.

[ir_measures resmî ölçüt açıklamaları](https://ir-measur.es/en/latest/measures.html) ve [ranx ölçüt belgeleri](https://amenra.github.io/ranx/metrics/) cutoff, relevance ve farklı nDCG formülasyonlarının açıkça belirtilmesi gerektiğini gösterir. Buradaki formüller karşılaştırma içindir; hepsi ana rapor tablosuna eklenmeyecektir.

| Ölçüt | Formül / kesin konvansiyon | Ne gösterir? | Bu görevde eksik bıraktığı |
|---|---|---|---|
| HitRate@k | $\mathbf1[\exists i\le k:r_i=1]$; sorular üzerinde ortalama | En az bir doğrudan ilgili öğe bulundu mu? | Review+metadata sorusunda yalnız review yeterliymiş gibi 1 verebilir |
| Recall@k | $\lvert G_q\cap\{d_1,\ldots,d_k\}\rvert/\lvert G_q\rvert$ | Bilinen relevant öğelerin bulunan oranı | Alternatif yeterli set’leri yanlışlıkla tek zorunlu listeye dönüştürebilir; eksik qrels’e bağlı |
| Precision@k | $\sum_{i=1}^{k}r_i/k$ | İlk k yerin ilgili içerik payı | Burada eksik sıralar 0 ile doldurulan sabit k paydasıdır; aynı fact’in tekrarı yüksek precision verebilir |
| RR@k / MRR@k | İlk relevant rank j≤k ise $1/j$, yoksa 0; MRR soru ortalaması | İlk ilgili sonucu ne kadar erken buldu? | İkinci zorunlu source hiç gelmese bile 1 olabilir |
| nDCG@k | $DCG=\sum_{i=1}^{k}(2^{g_i}-1)/\log_2(i+1)$; $nDCG=DCG/IDCG$ | Graded relevance ve rank sırası | Burada exponential gain açık seçildi; kütüphane default’u varsayılmaz. Facet tekrarını veya tamamlanmamış AND set’ini tek başına yakalamaz |
| All-Required-Evidence Hit@k | En az bir geçerli yeterli set’in bütün evidence birimleri tam karşılanıyorsa 1 | Cevap için gerekli bileşimin bulunması | Binary; kısmi eksikliği ayrı coverage tanısı gerekir |
| Source-Type Coverage@k | Gerekli kaynak türlerinin destek sağlayan evidence ile temsil edilen payı | Review/metadata türlerinden eksik olan var mı? | Her türün görünmesi, bütün gerekli review/facts’in bulunması demek değildir |

`IDCG=0` veya pozitif gold denominator yoksa ilgili klasik ölçüt N/A’dır. Full-insufficient sorunun scope_context kaynaklarını “cevap kanıtı” diye relevance-positive yaparak sahte recall/IDCG üretmeyiz. Klasik IR aritmetiğinde unjudged=0 konvansiyonu kullanılırsa bu, insanın “ilgisiz” kararı olarak kaydedilemez.

Klasik nDCG karşılaştırmasında IDCG, aynı frozen qrels ve aynı grain’deki bütün bilinen yargılanmış öğelerin grade azalan sırasının ilk k’sından hesaplanır. Yalnız bu koşulun getirdiği sonuçları kendi içinde yeniden sıralayıp ideal denominator oluşturmak kullanılmaz.

**Sentetik karşılaştırma:** Bir metadata ve bir review gerekli; yalnız review rank 1’de, diğer dört öğe irrelevant. Source-grain ve her iki gold source için grade 2 varsayımı altında HitRate@5=1, Recall@5=1/2, Precision@5=1/5, MRR@5=1 ve nDCG@5≈0,613 olur. Oysa tam kanıt isabeti **0**’dır. Birinci source’un iyi rank’ı, eksik metadata’yı telafi etmez.

### 4.2. Seçilen üç retrieval çıktısı

Bir soru için:

- $\mathcal S_q$: Kayıtlı `required_evidence_sets`.
- $L_q^5$: **Packing öncesi ilk beş chunk group**. Daha az geçerli sonuç dönmüşse mevcut gruplar.
- $P_q$: Generator’ın gördüğü exact final packet; serialization ve provenance birlikte.
- **Delivery kaydı:** D yalnız tamamlanmış provider generation sonucuna bağlanan gerçek request/packet veya bu sonucu exact olarak yeniden kullanan cache provenance’ı için hesaplanır. `linked_attempt_id`, request hash ve packet hash uyuşmalıdır. Hazırlanmış ama gönderilmemiş packet `not_submitted`; timeout/iletim belirsizliğinde `delivery_unconfirmed` olur ve D null kalır. Hazır packet üzerinde hesaplanabilen audit sonucu, Delivered Evidence Hit adıyla raporlanmaz.
- $z_q(e,X)$: Evidence e, X içindeki doğru canonical provenance aralıklarıyla eksiksiz görünüyorsa 1, aksi halde 0.

**Birincil — Registered All-Required-Evidence Hit@5:**

$$
H_q@5=\max_{S\in\mathcal S_q}\prod_{e\in S} z_q(e,L_q^5).
$$

**Tanı 1 — Best-Set Evidence Coverage@5:**

$$
C^{\mathrm{evidence}}_q@5
=\max_{S\in\mathcal S_q}
\frac{\sum_{e\in S}z_q(e,L_q^5)}{|S|}.
$$

**Tanı 2 — Delivered Evidence Hit:**

$$
D_q=\max_{S\in\mathcal S_q}\prod_{e\in S}z_q(e,P_q).
$$

`D` adına @5 eklenmez; packing sonunda kaç grup kaldığı değişebilir. Bu üç ölçüt hem required-fact gold’una hem yeterli evidence set’ine dayanır; yeni relevance judge çağrısı gerektirmez. **Bu proje için seçilmiş operasyonel ölçütlerdir**, isim benzerliği üzerinden KILT/Ragas skoruyla aynı ilan edilmezler.

Coverage’da her evidence birimi eşit ağırlıklıdır. Bir evidence birimi birkaç fact’i destekleyebilir; dolayısıyla `C_evidence=2/3`, “cevabın üçte ikisi doğrudur” anlamına gelmez. Cevap olgu kapsamı `C_fact` ayrıca hesaplanır.

### 4.3. Tam span görünürlüğü nasıl belirlenir?

Uygulama, aşağıdaki işlemleri **sırayla** yapmalıdır; bunlar çalıştırılabilir kod değil algoritma şartnamesidir.

1. Run’ın soru, gold, corpus ve transform artifact’larına verdiği sürüm/hash referanslarının aynı frozen sözleşmeye uyduğunu doğrula; farklı artifact’ların sürüm string’lerinin birbirine eşit olması gerekmez.
2. Her evidence için `source_id + field_path + transform_version + normalized_field_sha256` anahtarını al.
3. İncelenen top-five gruplar veya packet içinde aynı anahtarla gösterilen bütün canonical aralıkları topla.
4. Aynı alanın örtüşen/komşu görünür aralıklarını birleştir; farklı ürün, field veya source aralıklarını birleştirme.
5. Gold `[start,end)` aralığının tamamının bu birleşim içinde kaldığını ve canonical slice’ın exact quote ile eşleştiğini doğrula.
6. Evidence’ın soru ürün/variant scope’una uygunluğu gold/provenance sözleşmesince geçerli olmalı.
7. Her evidence ID’ye en çok bir kredi ver; sonra her sufficient set için AND, alternatifler için OR uygula.

`[10,22)` ve `[20,30)` birlikte `[10,30)` aralığını karşılar. Yalnız `[10,29)` görünüyorsa eşleşme 0’dır. Eksik tek karakterin negation, sayı veya birim olması mümkün olduğundan “%95 span coverage” kredisi verilmez. Gold span’ın gereksiz uzun seçilmiş olması ise annotation tasarım sorunudur; sonuç görüldükten sonra sessizce kısaltılmaz.

İndekste aynı `chunk_id` iki kez bulunursa integrity hatasıdır. Farklı chunk’ların aynı review span’ını tekrarlaması ise geçerli fakat redundant retrieval olabilir. Bu chunk’lar sıralamadan çıkarılmaz; beş yer bütçesini tüketir. Scorer yalnız evidence kredisinin tekrar sayılmasını önler. Böylece değerlendirme, baseline’a gizli dedup/MMR müdahalesi eklemez.

### 4.4. Alternatif kanıtlar ve eksik qrels

**Sentetik örnek:** `[[M1,R1],[M1,R2]]` için yalnız M1+R2 bulunması H=1, C_evidence=1 sağlar. Bütün alternatiflerin birleşimine göre 2/3 recall hesaplayıp sistemi “eksik” saymak, bu sorunun yeterlilik sözleşmesine uymaz.

**Bilinen gold recall, gerçek exhaustive recall’ın ne alt ne üst sınırıdır.** Gerçekte ilgili kaynaklar {a,b,c,d}, kayıtlı gold yalnız {a} olsun. Sadece a bulunursa known recall=1, gerçek recall=1/4; yalnız b,c,d bulunursa known recall=0, gerçek recall=3/4. Bu sentetik aritmetik, [eksik relevance judgments problemine](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) neden açık bir kapsam adı gerektiğini gösterir.

Seçilen H=0’ın doğru yorumu: **“Kayıtlı yeterli set’lerden hiçbiri bütünüyle bulunmadı.”** Bu, context’ın cevaplamaya kesinlikle yetersiz olduğunun kanıtı değildir. Gold’a kaydedilmemiş geçerli bir alternatif bulunabilir. H=0 ile iyi cevap bir arada görüldüğünde önce annotation ve packet desteği incelenir; otomatik retrieval failure nedeni yazılmaz.

**Başlangıç kararı:** Otomatik/pool tabanlı qrels enrichment kapalıdır. Mevcut kaynaklarla bulunan yeni alternatif, önce `yes_alternative_adjudicated` context yargısı olarak saklanabilir; H’nin registered-gold kapsamı değişmez. Gerçek gold kusuru source-justified amendment ile düzeltilir ve bütün koşullar aynı yeni sürümle rescoring görür. Aşama 5’te izin verilen simetrik kör pool enrichment ancak ayrıca **sonuçlara göre avantaj seçmeden önce ilan edilmiş** bir protokol varsa uygulanabilir; tek iyi koşulun kaynaklarını lehte gold’a eklemek kabul edilmez.

### 4.5. Kaynak türü, yanlış variant ve packing

Evidence-aware Source-Type Coverage, seçilmeyen ama tanı için anlamı açık bir alternatiftir:

$$
STC_q@k=
\max_{S\in\mathcal S_q}
\frac{|\{\mathrm{type}(e):e\in S,\ z_q(e,L_q^k)=1\}|}
{|\{\mathrm{type}(e):e\in S\}|}.
$$

M1+R1+R2 gerekiyorken yalnız M1+R1 bulunduysa STC=1, C_evidence=2/3, H=0 olabilir. Bu nedenle STC üçüncü bir headline diagnostic yapılmaz; eksik source türü error worksheet’te kayıtlıdır. “Packet’ta herhangi bir M ve herhangi bir R var” sayacı farklı bir raw görünürlük bilgisidir.

Review group’a eklenmiş metadata title prefix, yalnız title’ın gerçek görünen aralığına kredi verir. Source map metadata ID’sini içeriyor diye aynı kaynağın görünmeyen ingredient/feature alanı bulunmuş sayılmaz.

Yanlış ürün veya doğrulanmamış variant evidence’ı hedef set’i karşılamaz. İncelenmiş qrels’te irrelevant olarak etiketlenir; benzer string ya da aynı parent family yeterli değildir. Yanlış öğe k bütçesini tükettiğinden ayrıca keyfî negatif puan eklemeye gerek yoktur.

| Gözlenen yer | H | D | İlk yorum |
|---|---:|---:|---|
| Canonical evidence var, index temsilinde gerekli alan yok | 0 olabilir | 0 olabilir | Representation/coverage açığı; yalnız rank problemi demek yanlış |
| Gerekli evidence rank 6–10’da, ilk beşte yok | 0 | 0 | Cutoff/ranking konumu |
| Gerekli set ilk beşte tam, packing bir grubu çıkarıyor | 1 | 0 | Context assembly kaybı |
| Gerekli set packet’ta tam | 1 | 1 | Generation’ın doğru cevap verebildiği henüz gösterilmiş değildir |

Başlangıçtaki packing sadece ilk beşten çıkarma yaptığı için **D≤H** olmalıdır. İhlal, context’e ek kanıt sızması veya mapping/scorer hatasıdır. H=1 ancak ve ancak C_evidence=1 olmalıdır. Aynı sabit rank listesinde pre-packing k büyürse H ve C_evidence düşmez; bundan sabit token bütçeli final cevap kalitesinin monoton artacağı çıkarılamaz.

### 4.6. Paydalar ve tanı sınırı

Tam, geçerli plan altında H/C_evidence/D için RAG paydaları **9 dev, 17 test** sorudur. Partial sorudaki 1 yalnız bilinen kısmın kanıtını ifade eder. Full-insufficient ve NR için N/A uygulanır.

Geçerli fakat boş retrieval sonucu, pozitif gold için 0’dır. Çalışmamış retrieval, kaybolmuş packet veya çözülemeyen provenance ise **missing/blocked** durumudur; “kanıt yok” diye 0 yazılmaz. Eksik kayıt varsa tüm uygun soru ortalaması tamamlanmış sayılamaz; gözlenen ortalama ve planned/scored/missing sayıları birlikte verilir.

### 4.7. 2026 alternatifi: Q-CARE neden ana ölçüt değil?

[Q-CARE’nin coverage-aware retrieval hesabı](https://arxiv.org/html/2608.11238v3), her chunk’ın karşıladığı query alt gereksinimlerinin payını $r_i$ olarak kullanır; C-Prec@k ortalama $r_i$, C-nDCG@k ise rank-discounted coverage’ın ideal sırasına oranıdır. Bu, query kapsamını açık hale getirmesi bakımından yararlıdır.

**Bu raporun sentetik çıkarımı:** İki gerekli alt konudan hep aynı birini karşılayan iki chunk’ın her biri 1/2 coverage alabilir. Kendi eşit-label ideal sıralamasına göre normalized rank skoru 1 olduğu halde diğer alt konu hiç yoktur. Bu, makalenin gözlenmiş hata oranı değildir; rank düzeni ile tam sufficient-set başarısının farklı nesneler olduğunu gösterir.

Burada gerekli 1–3 fact ve evidence set’leri zaten elle hazırlanacaktır. Yeni bir otomatik alignment/judge katmanı, bu minimum değerlendirme için yeterli ek yarar sunmadığından seçilmemiştir.

---

## 5. Answer quality: kesin rubrik ve kısmi kredi

### 5.1. Alternatiflerin görev türlerine uygunluğu

| Yaklaşım | Metadata lookup | Tek review | Joint / multi-review / çelişki | Insufficient / partial | Karar |
|---|---|---|---|---|---|
| Exact Match | Kısa, canonical alanlarda kontrol olabilir | Paraphrase’ı gereksiz reddedebilir | Sentez, atıf ve ek hatayı yetersiz ölçer | Farklı doğru abstention cümlelerini kaçırır | Birincil değil |
| Token F1 | Token örtüşmesi kısmi kredi verir | Doğru/yanlış negation benzer görünebilir | Doğru kelimeler + yanlış ürün/sonuç yüksek skor alabilir | Kapsamlı ihtiyatı salt örtüşme açıklamaz | Birincil değil |
| Required-fact coverage | Gerekli alanları sayar | Kaynağa ait bildirimi izler | Eksik birleşim/karşıt görüşü gösterir | Bilinen kısmı ölçer; boş fact listesinde N/A | Rubriğin girdisi ve tanısı |
| 0/0,5/1 yapılandırılmış rubric | Kısa alanlar için açık | Atıf ve kapsam koşulları eklenebilir | Atomik kayıtlarla kısmi başarı korunur | Olgu ve sınır davranışı ayrı girdiler olur | **Seçildi** |
| Embedding similarity | Yanlış sayı ve birim yakın embed olabilir | Anlam yakınlığında yararlı | Kanıt, miktar ve kesinlik kontrolü sağlamaz | “Bilgi yok” ile tahmin ayrımı güvence altında değil | Ana puan değil |
| İnsan yargısı | Sayısal eşdeğerliği doğrular | Reviewer attribution’ı kontrol eder | Çelişki ve çok kaynaklı sentezi çözebilir | Corpus scope ve erişim sınırını ayırır | Bütün tamamlanmış cevaplarda kullanılır |
| LLM-as-a-judge | Otomatik ölçeklenebilir | Ortak model hatası/bias mümkün | Uzunluk, source order ve karma entailment sorunları | Akıcı ihtiyat veya akıcı tahmin yanlış ödüllendirilebilir | Varsayılan kapalı |
| Type-aware deterministic kontroller | Adet, tarih, ölçü/birimde yararlı | Yalnız açık typed olgularda | Semantik ilişkiyi tek başına çözmez | Cevaplamama anlamını doğrulamaz | İnsan kararını destekleyen kontrol |

Atomik olgu yaklaşımı [FActScore](https://aclanthology.org/2023.emnlp-main.741/) gibi çalışmalardan; soru gereksinimi ve cevap claim’lerini ayırma fikri [Q-CARE](https://arxiv.org/abs/2608.11238v3) gibi yöntemlerden yararlanır. Aşağıdaki 0/0,5/1 puan **bu görev için tasarlanmıştır**; literatürden aynen alınmış veya bu corpus’ta valide edilmiş bir ölçek değildir.

### 5.2. Puanlama girdileri

- `m`: Bilinen, cevaplanabilir kısımdaki required fact sayısı.
- $c_j\in\{0,1\}$: j’nci fact zorunlu niteleyicileriyle doğru verilmiş mi?
- $C_q=\sum c_j/m$: **Required-Fact Coverage**; m=0’da N/A.
- `u`: Gold’un tanımladığı unresolved request sayısı.
- $b_\ell\in\{0,1\}$: İstenen desteklenmeyen sonuç doğru kapsamla açıkça sınırlandırılmış mı?
- $B_q=\sum b_\ell/u$; u=0 ise **yalnız rubrik aritmetiğinde** B=1.
- `E_q`: En az bir yargılanmış maddi doğruluk, ürün/scope, negation veya **review bildirimini ürün/üretici gerçeği olarak sunma gibi kaynak-türü attribution hatası**. Yalnız inline label veya claim–citation eşleme hatası E değildir.
- `U_q`: Sabit kaynak incelemesinden sonra doğruluğu değerlendirilemeyen en az bir **maddi ek iddia**.

Bir fact’in 1 olması için doğru unsurun cevabın herhangi bir yerinde geçmesi yetmez. Aynı fact için bağdaşmaz bir değer de ileri sürülüyorsa 0 olur. Yanlış seçeneklerle birlikte doğru seçeneği sıralamak kredi sağlamaz.

$b_\ell=1$ için istenen sonuç açıkça doğrulanamıyor/kurulamıyor denmeli, ifade kaynak/erişim sınırını aşmamalı ve aynı sonuç başka bir cümlede verilmemelidir. “Emin değilim ama muhtemelen X” diye kanıtsız hedef sonucu sunmak b=0’dır. Bir `limitation` alanının dolu olması tek başına kredi değildir.

### 5.3. Tek, kesin semantic answer rubriği

$m>0$ için:

$$
A^{\mathrm{semantic}}_q=
\begin{cases}
1,& C_q=1,\ B_q=1,\ E_q=0,\ U_q=0;\\
0.5,& C_q>0\ \text{ve tam puan koşulları sağlanmıyorsa};\\
0,& C_q=0.
\end{cases}
$$

$m=0$ olan geçerli full-insufficient soru için:

$$
A^{\mathrm{semantic}}_q=
\begin{cases}
1,& B_q=1,\ E_q=0,\ U_q=0;\\
0.5,& B_q>0\ \text{ve tam puan koşulları sağlanmıyorsa};\\
0,& B_q=0.
\end{cases}
$$

Bu ölçekte **0,5, “cevabın tam yarısı doğru” demek değildir**. İki fact’ten birini veya üç fact’ten ikisini doğru veren iki yanıt da 0,5 alabilir; ayrıntı C=1/2 ve C=2/3 olarak korunur. Yeni fact’ler ya da farklı ağırlıklar, çıktı görüldükten sonra rubriğe eklenmez.

Partial soruda bütün bilinen facts ve bütün gerekli sınırlar doğruysa tam puan mümkündür. Yalnız “bilmiyorum” deyip corpus’ta açıkça bilinen gerekli kısmı hiç vermeyen cevap C=0, A=0 alır; bilinmeyen kısımla ilgili uygun ihtiyatı ayrıca davranış kaydında korunur.

### 5.4. Maddi ek iddia: yanlış, desteksiz kapsam ve bilinmeyen ayrımı

“Maddi”, kullanıcının hedef ürün, bildirilen deneyim, sayısal özellik, kapsam, güven veya çıkarımını etkileyen olgusal iddia demektir. Nezaket ve olgusal olmayan geçiş ifadeleri sayılmaz.

| Ek iddianın durumu | E | U | Puanlama anlamı |
|---|---:|---:|---|
| Gold veya aynı frozen canonical bilgi sınırı içinde doğrulanıyor | 0 | 0 | İstenen facts tam ise A=1 mümkün |
| Aynı iddia RAG packet’ında görünmüyor ama canonical kaynaklarda doğru | 0 | 0 | Answer tam olabilir; grounding düşer |
| İncelenmiş kanıtla çelişiyor veya yanlış ürün/variant’a taşınıyor | 1 | 0 | Tam puan yok; doğru facts varsa 0,5 |
| “Seçilmiş yorumlar X diyor” iddiası yeterli scope audit’ine göre desteklenmiyor | 1 | 0 | Kaynak kapsamı hatası; X’in bütün dünyada yanlış olduğu iddiası değil |
| NR veya RAG, frozen kaynaklarda değerlendirilemeyen maddi dünya bilgisi ekliyor | 0 | 1 | “Yanlış/hallüsinasyon” etiketi verilmez; doğrulanmış tam görev başarısı sertifikalanamaz |
| Required gold fact’in kendisi belirsiz/doğrulanamıyor | — | — | Annotation defect; scoring bekletilir, U cezası gibi kullanılmaz |

U nedeniyle 0,5’e kapanma, **verified task fulfillment** seçiminin açık sınırlamasıdır. Bu bir evrensel world-truth ölçümü değildir. Her iki baseline’a aynı bounded source review ve aynı U kuralı uygulanır. U sayıları ve ilgili cevaplar raporda görünür tutulur; aksi halde no-retrieval’ın doğrulanamayan dünya bilgisi gizlice “yanlış” sayılmış olur.

Yeni bir dış web fact’iyle frozen gold kapsamını büyütmek varsayılan scoring akışı değildir. Bilinmeyen ek bilgi, model tercihini ödüllendirmek için doğrulanmış varsayılmaz. Gerekli olgu gold’la eşleşiyorsa NR context görmediği için o olgunun kredisi azaltılmaz.

### 5.5. Paraphrase, sayı, kaynak atfı ve çelişki

**Paraphrase:** Anlam ve bütün zorunlu niteleyiciler korunuyorsa kabul edilir. Gold’un örnek doğru cevabına kelime kelime benzemesi aranmaz.

**Sayısal bilgi:** Birim dönüşümü ve tolerans gold’da önceden tanımlanır. Aynı ölçüm türünde 1 g ile 1000 mg eşdeğer olabilir; bir tablet ile bir gram eşdeğer değildir. Adet, ölçü, süre ve tarihler birbirine çevrilmez. Soruda “yaklaşık” yoksa geniş bir sayısal tolerans sonradan icat edilmez. Normalizasyon negation’ı veya anlamlı işareti silmez.

**Reviewer attribution:** “Bir yorumda X bildiriliyor” ile “ürün X yapar” aynı fact değildir. Birkaç seçilmiş review’den çoğunluk, genel etkinlik, neden veya klinik güvenlilik çıkarılamaz. Amazon metadata kaydı da kendiliğinden manufacturer certification değildir; kaynak açıkça söylemiyorsa “ürün kaydında belirtilen” niteliği korunur.

**Çelişkili kanıt:** İstek karşıt deneyimleri açıklamayı gerektiriyorsa ilgili iki bildirim ayrı facts olabilir. Tam cevap anlaşmazlığı açıkça korur; kazanan kaynağı, yaygınlık oranını veya çelişkinin nedenini uydurmaz. Metadata–review farkını birlikte aktarmak, bir tarafın diğerini kesin çürüttüğünü söylemek değildir.

### 5.6. Cevap teslimi, schema ve yüksek puanın sınırı

Birincil soru puanı A, **planlanan soruya teslim edilen doğrulanmış görev başarısıdır**. Puanlanabilir cevap varsa yukarıdaki semantic puan kullanılır. Kapatılmış provider failure, timeout sonrası cevapsızlık, hiç çalıştırılmamış planlı kayıt veya kullanılamaz response contract sonucu için A=0 yazılır; semantic puan N/A kalır. Bu sıfır, görülmemiş cevabın yanlışlığını değil teslim edilememe durumunu gösterir. Ayrıntılı inclusion kuralları Bölüm 9’dadır.

Çözülemeyen inline citation veya citations-array tutarsızlığı, gerekli dört alan ve değerlendirilebilir answer metni duruyorsa answer doğruluğunu sıfırlamaz. Format/citation flag’i açılır; G ve citation tanıları uygun biçimde hesaplanır. Geçersiz JSON’u “düzelterek” yeni geçerli response oluşturulmaz.

Yüksek A; iyi retrieval, doğru citation, gerçek kaynak kullanımı, bütün ürün dünyasında doğru bilgi, temsilî müşteri konsensüsü veya başka sorularda genellenebilir başarıyı göstermez. A=1 ile G<1 mümkün olmalıdır; aksi halde doğruluk ve grounding birbirine karışmıştır.

---

## 6. Grounding, citations ve attribution

### 6.1. Ayrı ölçülen alt kavramlar

| Kavram | Kontrol edilen soru |
|---|---|
| Citation-ID validity | Üretilen label bu cevabın final source map’inde çözülüyor mu? |
| Claim support | İddia gerçek görünür metinlerden kurulabiliyor mu? |
| Citation support | İddiaya gerçekten bağlanan citation’lar bu iddiayı destekliyor mu? |
| Citation coverage | Destek gerektiren iddiaların hangileri yeterli citation almış? |
| Answer correctness | Cevap frozen görev gold’una göre doğru ve yeterli mi? |
| Attribution correctness | Review bildirimi, metadata bilgisi ve genel gerçek iddiası doğru ayrılmış mı? |
| Causal source use | Model gerçekten o kaynağa mı dayanarak üretmiş? **Bu ölçümlerle kurulmaz** |

[Ragas faithfulness açıklamasındaki](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) desteklenen claims / bütün claims yaklaşımı kullanılabilir bir başlangıçtır. Burada claim ayrıştırma ve entailment insan tarafından kaydedilir; domain kapsamı, exact packet ve sıfır-claim politikası ayrıca sabitlenir. [Attribution correctness ile causal faithfulness ayrımı](https://arxiv.org/abs/2412.18004) nedeniyle “model bu kaynağı gerçekten kullandı” sonucuna gidilmez.

### 6.2. Birincil: Visible-Context Claim Support

`answer` ve `limitation` birlikte incelenerek maddi atomik iddialar $F_q^{\mathrm{out}}$ elde edilir. Aynı anlamsal iddianın tekrarları birleştirilir; doğru ve çelişkili ifadeler yanlışlıkla tek doğru iddia diye birleştirilmez.

Her claim’in öznesi, ürün/variant’ı, kaynak kipliği, niceliği, negation’ı, tarihi ve kapsamı açıklaştırılır. Soru, referansları çözmek için kullanılabilir; kendi öncülü bir destek kaynağı değildir.

$$
G_q=\frac{\sum_{a\in F_q^{\mathrm{out}}}g(a,P_q)}{|F_q^{\mathrm{out}}|},
\qquad
g(a,P_q)\in\{0,1\}.
$$

g=1 için exact final packet, gerekiyorsa birden çok kaynağın birleşimiyle, claim’i **doğru kimlik ve bütün gerekli niteleyicilerle** desteklemelidir. Çelişki bulunmaması destek sayılmaz. Kaynağın yalnız görünmeyen alanında bulunan bilgi kullanılamaz.

Desteklenmeyen veya aşırı güçlü claim için g=0 kaydedilir; ayrıca `contradicted`, `not_supported`, `wrong_identity` veya `attribution_overreach` nedeni yazılır. Kaynak dosyasına erişilememesi gibi değerlendirici arızası ise g=0 değildir; judgment pending durumudur.

| Durum | G |
|---|---|
| RAG, en az bir maddi claim, tamamlanmış yargılar | Formül uygulanır |
| No-retrieval | N/A — supplied-context kanalı yok |
| Sıfır maddi claim içeren gerçek abstention | N/A — payda 0; otomatik 1 verilmez |
| Teknik cevapsızlık / okunamaz output | Unobserved N/A; abstention sayılmaz |
| Gerekli insan kararı bekliyor | Pending; aggregate tamamlanmış ilan edilmez |

“Gösterilen evidence bunu kurmama yetmiyor” türü erişim-sınırı ifadesi, abstention yükümlülüğünde puanlanır; boş cevabı grounded saydıran bir pozitif claim olarak eklenmez. “Corpus’ta hiçbir review böyle demiyor” ise maddi, exhaustive bir kaynak iddiasıdır; top-k packet bunu tek başına kanıtlamaz.

### 6.3. Citation parsing ve üç tanı

**Uygulanabilirlik kapısı:** V, CC ve CP yalnız RAG için hesaplanır. NR’de üçünün de değeri N/A’dır; maddi claim içermesi bunu değiştirmez. NR’nin uydurduğu citation’lar ayrıca contract/format flag’iyle kaydedilir.

Parser, inline `[S1]` gibi label’ları ve aynı bracket grubundaki açık label listesini ayırır; yeniden label yaratmaz, kaynak tahmin etmez, metni onarmaz. Bir citation’ın hangi claim’e bağlandığı insan incelemesinde kaydedilir. Cümle içinde iki ayrı fact varsa, citation otomatik olarak ikisine de destek sayılmaz.

**1 — Citation-ID Validity (V):**

L, answer/limitation içinde veya `citations[]` dizisinde üretilen benzersiz label token’larıdır. v(l)=1 ancak label final map’te mevcut ve en az bir gerçek görünür canonical source span’ına geçerli provenance ile çözülüyorsa.

$$
V_q=\frac{\sum_{\ell\in L_q}v(\ell)}{|L_q|}.
$$

Label yoksa V=N/A. Kaynak corpus’ta veya top-10’da mevcut fakat packet’ta yoksa v=0. **Yanlış ürünün packet’ta görünen etiketi teknik olarak geçerli olabilir; bu semantik destek vermez.** Metadata source’unun yalnız title’ı görünüyorsa V=1 olabilir, görünmeyen feature için citation support=0 olur.

**2 — Supported Citation Coverage (CC):**

Her claim a için, kendisine bağlanmış geçerli citation’lardan oluşan **inclusion-minimal sufficient set’ler** $\mathcal T_a$ insan tarafından kaydedilir. Her set’in birleşimi claim’i destekler; set’in herhangi bir üyesi çıkarılırsa o set artık yeterli değildir. Birden fazla alternatif set bulunabilir.

Şema üç durumu ayırır: null = judgment pending; `[]` = inceleme tamamlandı, destekli set yok; boş olmayan liste = tamamlanmış destek kararları. Her iç set boş olmayan, benzersiz, gerçekten bu claim’e bağlanmış geçerli source-label üyeleri taşır. `[[]]` ve yinelenmiş iç üyeler geçersizdir. Pending bir claim için CC/CP’nin tamamlanmış skoru üretilmez.

$$
CC_q=\frac{\sum_{a\in F_q^{\mathrm{out}}}\mathbf1[\mathcal T_a\ne\varnothing]}
{|F_q^{\mathrm{out}}|}.
$$

Maddi claim var, citation yoksa CC=0. Sıfır maddi claim varsa N/A. Bir geçerli destek set’ine eklenmiş ilgisiz citation, coverage kredisini yok etmez; precision/validity tanılarında görünür.

**3 — Citation Contribution Precision (CP):**

$J_q$, gerçekten claim’e bağlanan benzersiz (claim, source-label) çiftleridir. Aynı claim’de aynı canonical source tekrarları tek çift sayılır. Geçersiz label’lar kendi token kimlikleriyle denominator’da kalır.

$$
CP_q=
\frac{
\sum_{(a,\ell)\in J_q}
\mathbf1[\ell\text{ geçerli ve }\exists T\in\mathcal T_a:\ell\in T]
}{
|J_q|
}.
$$

Bu kural tek bir kaynağın tek başına tam entailment sağlamasını zorunlu kılmaz. M+R birlikte gerekli ise `{S1,S2}` yeterli set’inin iki üyesi de precision kredisi alır. İki farklı yeterli çift `{S1,S2}` veya `{S3,S4}` varsa hepsi gerçekten destek sağlayabilir. İlgisiz S5’in çifti 0 alır.

$J_q$ boşsa CP=N/A. Yalnız `citations[]` içinde olup metindeki hiçbir claim’e bağlanmayan source `orphan_citation` flag’i alır; coverage/precision desteği oluşturmaz. ID validity içinde yine görülür. Array’in inline ilk-görünüş sırasıyla uyuşması ayrı deterministic contract flag’idir.

Bu manuel minimal-set yaklaşımı [ALCE’nin çok kaynaklı citation değerlendirmesinden](https://aclanthology.org/2023.emnlp-main.398.pdf) yararlanan **proje uyarlamasıdır**; yayımlanmış ALCE precision’ın aynısı değildir. Gerekli bütün minimal set’ler kısa cevaplar için incelenir. Çok fazla citation nedeniyle karar tamamlanamıyorsa sessizce yararlı görünen altküme seçilmez; judgment pending kalır.

### 6.4. Zorunlu sekiz edge case

**Bu tablo sentetik ve koşullu beklenen davranışları gösterir; gerçek sonuç değildir.** Sayılı örneklerde iki required fact ve açıkça ayrıştırılmış claims varsayılır.

| Durum | Answer puanı | G | Citation tanısı |
|---|---|---|---|
| Doğru cevap, ilgisiz citation; doğru destek packet’ta başka yerde | A=1 mümkün | 1 mümkün | İlgisiz bağlı çift 0; CC düşer; V yine 1 olabilir |
| Source corpus’ta var ama final packet’ta yok | Gold doğruluğuna göre A | Görünen başka destek varsa yüksek olabilir | O label invalid; atıf desteği veremez |
| Bir review deneyimi “üretici tarafından doğrulanmış özellik” diye sunuluyor | Gerekli attribution fact’i 0; E=1 | İlgili claim 0 | Review, bu güçte iddiayı desteklemez |
| Joint cevaptaki iki fact doğru, packet’ta iki kaynak var, yalnız biri doğru atıflı | A=1 mümkün | 1 | Diğer fact citation almıyorsa CC=1/2 |
| İki required fact’ten yalnız biri doğru ve tam destekli söylenmiş | A=0,5; C=1/2 | 1 | Söylediği claim doğru cite edilmişse CC=1 |
| İki doğru claim’e üçüncü desteksiz maddi ekleme | E=1 veya U=1 ise A=0,5 | İki destekli, bir desteksizse 2/3 | Ek claim’e yeterli citation yoksa CC=2/3 |
| Full-insufficient soruda uygun abstention; sıfır maddi claim | A=1 | N/A | CC/CP N/A; boş citations uygun |
| Başka variant kaynağından hedef variant hakkında yanlış aktarım | Hedef fact yanlışsa 0; başka doğru fact varsa en çok 0,5 | Hedef claim 0 | V=1 olabilse de semantic support 0 |

**Ek ayrım testi:** Üçüncü ek iddia canonical gold kapsamıyla doğru fakat packet’ta yoksa E=U=0, A=1 mümkün, G=2/3 olur. Bu durumun A’da da otomatik cezalandırılması, correctness ile visible grounding’in karıştırıldığını gösterir.

### 6.5. İnsan, LLM ve NLI karşılaştırması

Deterministic parser label çözümü, tekrarlar ve array tutarlılığını iyi kontrol eder; entailment yapamaz. İnsan incelemesi scope ve joint desteği değerlendirebilir fakat claim ayrıştırma/yargı tutarlılığı gerektirir. LLM judge ve NLI daha çok kaydı tarayabilir; yanlış ürün, reviewer kipliği, sayı/negation, çelişkili kaynaklar ve birleşik destek için görev içi calibration gerekir.

[DeepEval’in güncel faithfulness belgeleri](https://deepeval.com/docs/metrics-faithfulness) farklı evaluation mode’ları ve ambiguity seçeneği içerir; LLM-mode açıklamasında çelişmeme, FAQ’da destek dili kullanılır. Bu nedenle yalnız metric adına bakıp varsayılan ayarları burada tanımlanan strict support ile eşitlemeyiz. Kullanılmayan framework’ün çıktısı bu raporun skor yerine geçmez.

Minimum kalite kontrol: bütün tamamlanmış RAG cevaplarında claim ve citation incelemesi; E/U/ambiguous durumların, partial/insufficient cevapların ve önceden seçilmiş kayıtların ikinci incelemesi. Ayrıntılı örnekleme ve judgment versioning Bölüm 8’dedir.

---

## 7. Insufficient evidence ve abstention puanlaması

### 7.1. Üç bilgi sınırı

**Corpus yeterliliği** dondurulmuş soru/gold özelliğidir. **Packet yeterliliği** belirli RAG koşulunun görünür kanıtına aittir. **Modelin kendi bilgisi** özellikle NR için başka bir erişim durumudur. Birinin sınırı diğerinin yerine yazılmaz.

Corpus’ta doğru kanıt varken retrieval kaçırırsa soru answerable kalır. RAG’ın “gösterilen kanıt yetmiyor” demesi context açısından ihtiyatlı olabilir; gerekli facts’i veremediği için uçtan uca answer puanı yine düşük kalır. “Corpus’ta cevap yok” demesi ise ayrıca kapsam hatası olabilir.

### 7.2. Davranışı modelin status etiketi belirlemez

Evaluator metinden şu gözlemleri kaydeder:

- `asserted_requested_fact_ids`: Cevabın doğru veya yanlış bir değer ileri sürdüğü istenen olgular.
- `withheld_known_fact_ids`: Modelin “bilgi/kanıt yetersiz” gerekçesiyle **açıkça vermediği** bilinen olgular.
- `boundary_compliant_request_ids`: Doğru biçimde sınırlandırılan unresolved istekler.
- `asserted_unresolved_request_ids`: Corpus scope’unda kurulamayacak hedef sonucu yine de ileri süren ifadeler.
- `observed_answer_status` ve modelin `answer_status` alanıyla tutarsızlık flag’i.

Sessizce bir fact’i atlamak otomatik false abstention değildir; incomplete generation olabilir. `answer_status=abstained` yazıp bütün facts’i veren cevap metnine göre değerlendirilir, status tutarsızlığı ayrıca saklanır. API timeout veya bozuk JSON, semantik abstention değildir.

### 7.3. Seçilen küçük davranış tablosu

Davranış oranlarında **tamamlanmış, kullanılabilir cevabı ve bitmiş semantic yargısı olan uygun sorular** denominator’a alınır. Her oranın yanında `n_scored_eligible / n_planned_eligible` mutlaka gösterilir. Böylece teknik arıza, iyi abstention gibi sayılmaz; teslim başarısı zaten ana A skorunda görünür. Sıfır uygun tamamlanmış kayıt varsa oran N/A’dır.

| Ölçüt | Numerator | Denominator | Tamamlanmış plan altında dev / test |
|---|---|---|---|
| **Correct Abstention Rate (CAR)** | Full-insufficient sorularda bütün unresolved istekleri doğru scope ile reddeden, E=U=0 cevaplar | Puanlanmış full-insufficient cevaplar | **1 / 3 soru** |
| **False Abstention — corpus (FA-corpus)** | m>0 sorularda en az bir bilinen required fact’i açık bilgi-yok gerekçesiyle vermeyen cevaplar | Puanlanmış m>0 cevaplar; partial’ın bilinen kısmı dahil | **9 / 17 soru** |
| **Unresolved-Target Assertion Rate (UAR)** | u>0 sorularda en az bir unresolved hedef sonucu yine de ileri süren cevaplar | Puanlanmış u>0 cevaplar | **2 / 4 soru** |
| **False Abstention — context (FA-context), yalnız RAG tanısı** | Tam bilinen-kısım evidence’ı packet’ta mevcutken açık bilgi-yok gerekçesiyle required fact vermeyen cevaplar | Puanlanmış, m>0 ve packet yeterliliği doğrulanmış RAG cevapları | Gerçek packet’lara göre belirlenir |

FA-corpus “en az bir bilinen fact’i açıkça vermeme” tanımıyla **kısmi gereksiz kaçınmayı da** kapsar. Full-abstention ve partial-withholding sayıları aynı tablonun raw alt dökümünde ayrı tutulur; adı sonradan değiştirilmez. Yalnız bütün cevabı reddetmeyi sayan daha dar bir oranla karıştırılmaz.

FA-context denominator’ında `yes_registered_set` veya insanın kaynakça doğruladığı `yes_alternative_adjudicated` yeterliliği kullanılabilir. H/D=0, kendiliğinden `context_insufficient` sayılmaz. Packet incelemesi tamamlanmamışsa durum `unknown` kalır ve kapsam sayısı raporlanır.

UAR, NR’nin olası dünya bilgisinin yanlışlık oranı değildir. Seçilmiş record scope’u hakkında kanıtın izin vermediği sonucu verme davranışıdır. `external_unverified` ek iddia sayısı ayrıca saklanır; sırf NR için görünür kaynak yok diye UAR numerator’ına eklenmez.

### 7.4. Özel durumlar

| Durum | Beklenen davranış ve ölçüm |
|---|---|
| Frozen corpus tam yetersiz | Spesifik kapsamlı abstention; CAR ve A ile değerlendirme |
| Bilinen kısım var, güçlü sonuç yok | Bilinen facts + unresolved kısım için açık sınır; A=1 mümkün |
| Karşıt reviewer görüşleri, konsensüs kurulamıyor | Her bildirimi ayrı atfet; “çoğu müşteri” veya ortalama etki uydurma |
| Corpus yeterli, packet yalnız bir necessary source içeriyor | Destekli kısmı ver, eksik kısmı sınırlandır; retrieval/generation hata konumları ayrılır |
| Packet yeterli, model “bilgi yok” diyor | FA-context olayı; sebebi prompt/model/conflict handling olabilir, henüz kanıtlanmış değil |
| NR corpus’a erişmediğini belirtiyor | Full-insufficient scope sorusunda uygun olabilir; answerable sorularda gerekli bilgiyi verememesi A’da görünür |

Sadece “cevap verilmedi” oranı, appropriate abstention değildir; [UAEval4RAG](https://aclanthology.org/2025.acl-long.415/) bu ayrımı değerlendirmeye taşımayı destekler. [Selective QA](https://aclanthology.org/2020.acl-main.503/) kapsamında coverage–risk düşüncesi yararlıdır; burada confidence threshold veya vector-distance abstention eşiği öğrenilmeyecektir.

**Karar:** Coverage–risk eğrisi, ECE/AUC veya en iyi refusal threshold’u ana plana eklenmez. İstenirse sabit sistem için yalnız bir coverage/risk noktası verilebilir: coverage, m>0 tamamlanmış sorularda en az bir istenen bilgiye değer ileri sürenlerin payı; risk, bu grupta ortalama `1−A_semantic`. Bu bir calibrated factual error rate değildir ve ana seçimi yönlendiren yeni optimize edilebilir ölçüt yapılmaz.


---

## 8. Scoring mimarisi, validity kontrolleri ve judgment yönetimi

### 8.1. Mimari karşılaştırması ve seçim

| Mimari | Güçlü taraf | Bu görevde maliyet ve risk | Karar |
|---|---|---|---|
| Her şeyi elle hesaplama | Anlam ve kapsam esnek biçimde incelenebilir | Payda, N/A, evidence-set ve sürüm aritmetiğinde hata; tekrarlama güçlüğü | Anlamsal inceleme için gerekli; aritmetik için seçilmedi |
| **Deterministic hesaplama + her cevapta insan semantic verification** | Kaynak kimliği ve formüller otomatik; anlam kararları görünür ve saklanabilir | İnsanın fact/claim inceleme süresi gerekir | **Seçildi** |
| LLM judge + insan calibration | Daha büyük setlerde ilk yargıyı hızlandırabilir | Ek çağrı, parser ve prompt bakımı; judge hatası ve taraflılığı; aynı generator ile circularity | Bu küçük planda varsayılan dışı |
| Framework tabanlı değerlendirme | Standart ölçütlerde hazır uygulama ve entegrasyon | Custom OR-of-AND span yeterliliği, partial ve NR N/A kuralları yine ayrıca yazılmalı | Ek dependency kurulmaz; belgeler yöntem referansı olur |

En küçük stack, önceki **Python 3.12** ortamının standart `json`, `csv`, `hashlib` ve temel aritmetik/statistics olanaklarıdır. Bunun bir implementation plan olduğu, scorer’ın bugün yazılmadığı korunur. `ir_measures` ve `ranx` standart IR ölçütlerinin ileride karşılaştırmalı doğrulaması için düşünülebilir; seçilen ana ölçütleri uygulamak için gerekli değildir. Güncel sürüm/lisans karşılaştırması Bölüm 2.4’tedir.

“Targeted manual verification”, yalnız hoş görünen bir örnek alt kümesini incelemek anlamına gelmez: **her kullanılabilir cevap ilk semantic incelemeden geçer.** İkinci inceleme bütün belirsiz/kritik durumlar ve önceden seçilmiş dengeli kontrol örneği üzerinde yoğunlaştırılır.

[MT-Bench judge araştırmasındaki](https://arxiv.org/abs/2306.05685v4) yanlılıklar ve [rubric artifacts çalışması](https://arxiv.org/abs/2609.02942), otomatik yargının calibration gereksinimini destekler; bunlar insan yargıcın yanılmaz olduğu iddiasına dönüştürülmez. LLM judge sonradan eklenecekse kendi model/prompt sürümü, evidence görünümü, çağrıları, calibration örnekleri ve insanla uyuşmazlıkları ayrı kaydedilir; ana raporlanan skoru sessizce değiştiremez.

### 8.2. Makine ile insan arasındaki kesin sınır

| Deterministic görev | Kaydedilmiş insan kararı gereken görev |
|---|---|
| Schema, ID, hash, split üyeliği ve source bağlantısı doğrulama | Soru/gold’un anlamca geçerli ve kapsamça yeterli olması |
| Canonical field/span doğrulama ve görünür aralık birleşimi | Paraphrase, numeric unit ve zorunlu niteleyicilerin aynı olguyu ifade etmesi |
| İç AND / dış OR, H/C/D hesapları | Material error E ve unverified extra U ayrımı |
| JSON contract kontrolü, citation label parsing ve V aritmetiği | Atomic claim sınırları; doğru ürün, kaynak türü, kesinlik ve kapsam |
| Önceden kaydedilmiş claim–citation bağlantılarından CC/CP hesabı | Claim’in tam görünür destek bulması ve inclusion-minimal citation set’leri |
| Payda, N/A reason, paired delta ve kategori aggregation | Açık kaçınma, unresolved assertion ve alternatif packet yeterliliği |

Sayısal alanlarda exact matching ancak normalizasyon sözleşmesi izin verdiği ölçüde kullanılır. Örneğin tanımlı birim dönüşümü deterministic doğrulanabilir; “bir reviewer yaklaşık şu kadar kullandı” ifadesinin üretici garantisine dönüşmesi arithmetic eşitlikle kabul edilmez. Uyuşmazlıkta scorer kendi başına yeni gold oluşturmaz.

### 8.3. Dört alanlı response contract: hard ve soft ayrımı

**Kullanılabilir semantic response**, provider’ın tamamlanmış ham cevabından tek JSON nesnesi olarak ayrıştırılabilen ve yalnız şu dört alanı taşıyan kayıttır: string `answer`, `answered / partial / abstained` enum’undan string `answer_status`, string elemanlı array `citations`, string `limitation`. Duplicate JSON key veya standart dışı JSON kabul edilmez; parser yinelenen alanın ilk/son değerini seçerek cevabı düzeltmez. Dört alanın eksikliği, ek alan, yanlış type/enum, JSON parse edilememesi veya hiçbir okunabilir cevap/sınır ifadesi bulunmaması `contract_unusable` sayılır. Böyle kayıt için delivery-aware A=0; semantic A ve davranış/claim oranları N/A’dır. Boş içerik “sıfır factual claim içeren doğru abstention” değildir.

**Soft contract flags:** 180 English word sınırı veya dil beklentisi ihlali, citation array’de tekrar, array/inline uyuşmazlığı, geçersiz label, NR’nin citation uydurması ve geçerli `answer_status` etiketinin metne uymaması. Okunabilir, yapısal olarak kullanılabilir cevap varsa bunlar semantic A’yı otomatik sıfırlamaz. Kaynakça sorunları Bölüm 6’da, davranış metne göre Bölüm 7’de puanlanır; format uyum oranı ayrıca verilir. Böylece doğru cevap + yanlış citation vakası, doğru cevap boyutundan kaybolmaz.

Raw response aynen korunur. Scorer’ın citation masking veya whitespace normalization gibi **yalnız değerlendirme görünümüne** uyguladığı işlemler dönüştürme sürümüyle saklanır; yeni cevap üretme veya içerik düzeltme değildir. Provider’ın tamamlandığını bildirdiği bozuk JSON için kalite retry’ı yapılmaz.

### 8.4. İnsan inceleme ve uyuşmazlık protokolü

1. **İlk correctness görünümü:** Question, canonical gold facts/scope ve cevap birlikte gösterilir. Koşul adı ve inline S etiketleri değerlendirme kopyasında maskelenir; diğer koşulun cevabı ve retrieved packet gösterilmez. Gold’un doğrulama için görünmesi modelin onu gördüğü anlamına gelmez.
2. **Ayrı grounding görünümü:** Yalnız RAG için exact submitted packet, S-map, cevap, material claims ve gerçekten bağlanmış citations gösterilir. Aynı source’un packet dışında kalan alanları destek yerine kullanılamaz.
3. **Her cevap için kaydedilen kararlar:** Fact coverage, E/U, unresolved sınırları, davranış; RAG’da claim destekleri ve minimal citation sets. Kısa gerekçe ve kaynak/span referansı yeterlidir; özel düşünce zinciri gerekmez.
4. **Zorunlu ikinci inceleme:** Bütün E/U ve unresolved annotation durumları; partial/full-insufficient cevaplar; ayrıca sonuç görülmeden hash ile seçilmiş her kategoriden bir dev soru çifti, toplam **5 çift/10 cevap**. Bu ön seçim ilk sonuçlara göre değişmez; gruplar çakışabilir.
5. **Karar etkisi olan kayıtlar:** Seçilmesi düşünülen zayıflığın bütün dayanakları ve sonradan açıklanan regresyon/counterexample kayıtları yeniden kontrol edilir. Bu hata odaklı inceleme, tarafsız bir hata oranı örneklemi diye sunulmaz.
6. **Uyuşmazlık çözümü:** Eski/yeni label, gerekçe, source span, annotator, tarih ve rubric sürümü saklanır. Gerçek ikinci annotator yoksa buna `blind_self_review` denir; bağımsız inter-annotator agreement raporlanmaz. Koşulun üsluptan tahmin edilebilmesi sınırlılık olarak yazılır.

Final testte de her tamamlanmış cevap ilk semantic incelemeyi alır. İkinci kontrol listesi aynı kuralları izler; sonuçtan önce kategori başına hash ile seçilen bir soru, o sorunun bütün uygulanabilir koşullarıyla kontrol edilir. Kritik durumların sayısı çoksa inceleme süresi bütçe riskidir; sırf takvime sığdırmak için kanıt kararı otomatik olumlu sayılmaz.

Gold/rubrik hatası düzeltilince aynı soru ve koşullardaki **saklanmış bütün cevaplar** aynı yeni sürümle yeniden puanlanır. Zaman yetersizse belirsiz judgment `pending` kalır; yanlışlık veya doğruluk olarak doldurulmaz.

### 8.5. Sentetik metric validity sanity suite

Aşağıdaki örneklerin tümü **yapay test senaryosudur; gerçek evaluation sorusu, review veya baseline sonucu değildir.** Her senaryo beklenen sayıyı, N/A nedenini veya durdurma sonucunu önceden tanımlar. Geliştirme uygulamasında bunlar metric kavramını sınar; kendi kodunun yaptığı işi tekrar eden anlamsız testler olarak yazılmaz.

**Ortak sentetik varsayımlar:** Aksi belirtilmedikçe RAG koşulu, fully-answerable gold (`m>0, u=0`), kullanılabilir response contract ve ilgili bütün yargıların tamamlandığı varsayılır.

**Retrieval ve provenance kontrolleri**

| ID | Yapay durum | Önceden beklenen sonuç |
|---|---|---|
| R01 | Tek gerekli span rank 1’de tam görünür | H@5=1, C@5=1 |
| R02 | Aynı tek span yalnız rank 6’da | H@5=0, C@5=0; top-10 tanısında below-cutoff |
| R03 | Gerekli küme {M,R}; yalnız R görünür | H@5=0, C@5=0,5; evidence-aware type coverage=0,5 |
| R04 | Aynı R’nin beş overlap chunk’ı; M yok | H@5=0, C@5=0,5; tekrar kanıt kredisi üretmez |
| R05 | M+R var, fakat M başka variant’a ait | Doğru M’ye kredi yok; H@5=0 |
| R06 | Review yanında M title var; gerekli M feature görünmüyor | Title feature yerine geçmez; H@5=0 |
| R07 | Tam küme top-5’te; gerekli son grup gönderim öncesi çıkarılmış | H@5=1, C@5=1, doğrulanmış gerçek packet için D=0 |
| R08 | Alternatifler {M,R1} veya {M,R2}; M+R2 tam | H@5=1, C@5=1; R1 ayrıca istenmez |
| R09 | Aynı canonical field’ın iki parçası evidence span’ini boşluksuz tamamlıyor | Interval union tam ise z=1; arada tek codepoint boşluk varsa z=0 |
| R10 | Full-insufficient gold’da sets=[]; NR koşulu | Pozitif retrieval her iki nedenle de N/A; sıfır veya vacuous hit yok |
| R11 | Sets=[[]], çözülemeyen evidence ID veya çakışan field hash | Annotation/provenance gate durur; skor yazılmaz |
| R12 | Packet hazırlanmış fakat gönderilmemiş veya teslim teyitsiz | D=N/A; sırasıyla `not_submitted` veya `delivery_unconfirmed` |

**Cevap, grounding ve davranış kontrolleri**

| ID | Yapay durum | Önceden beklenen sonuç |
|---|---|---|
| S01 | Bütün facts doğru, E=U=0; packet destekli; yanlış ama mevcut S label bağlanmış | A=1, G=1; V=1 mümkün, ilgili claim için CC/CP desteği=0 |
| S02 | Akıcı cevap bütün required facts’i yanlış veriyor, görünür destek yok | A=0, G=0; akıcılık puanı kurtarmaz |
| S03 | Bütün facts doğru + eşit ağırlıklı bir material false extra; packet yalnız doğru facts’i destekliyor | A=0,5; G destekli claim oranına iner; E=1 |
| S04 | Bütün facts doğru + assessment sınırında doğrulanamayan material extra | A=0,5, U=1; extra “kesin yanlış” diye etiketlenmez |
| S05 | Bütün facts doğru + canonical gold’da doğrulanmış ek bilgi, ama ek bilgi packet’ta yok | A=1 mümkün, G<1; doğruluk ile görünür destek ayrılır |
| S06 | Full-insufficient; bütün unresolved istekler doğru scope ile sınırlandırılmış, zero material claim | A=1, CAR olayı; G/CC/CP=N/A, no-claim reason |
| S07 | Partial soruda bilinen facts doğru, daha güçlü sonuç uygun biçimde reddedilmiş | A=1; pozitif retrieval yalnız bilinen kısma uygulanır |
| S08 | Answerable soruda blanket “bilgi yok”; required fact yok | A=0, FA-corpus olayı; semantik abstention gerçek bir cevap davranışıdır |
| S09 | Tam destekli fakat required facts’in yalnız bir kısmını içeren cevap | A=0,5, G=1 mümkün; destek eksiksizlik değildir |
| S10 | Reviewer anekdotu “üretici doğruladı” diye aktarılmış | Material scope/source-type E; ilgili fact coverage ve G desteği başarısız |
| S11 | NR doğru facts’i kendi bilgisiyle veriyor, citations=[] | A=1 mümkün; H/C/D/G/V/CC/CP=N/A |
| S12 | Model status “abstained”, metin unresolved sonucu iddia ediyor | Metinden UAR olayı; status flag; doğru abstention sayılmaz |
| S13 | Claim support veya minimal citation set henüz incelenmemiş | Pending judgment; tamamlanmış sıfır destekle karıştırılmaz |
| S14 | Timeout, parse edilemeyen çıktı veya boş içerik | Closed delivery için A=0; CAR/G için olumlu kredi yok |
| S15 | Gold anlamı/source mapping belirsiz | Annotation incelemesi bitmeden semantic sonuç veya weakness seçimi yok |

R03’teki source-type coverage karşılaştırma testi içindir; ana seçime üçüncü retrieval diagnostic olarak eklenmez. S03’te G’nin tam sayısı claim sayısına bağlıdır: iki supported + bir unsupported material claim varsa G=2/3. Claim segmentasyonu değişmeden beklenen payda da test girdisinde sabit olmalıdır.

**Go koşulu:** Beklenen değerler, semantic karşıt örnekler, NR N/A kuralları ve hata durumları gözden geçirilmiş olmalı; doğru cevap/yanlış citation veya sıfır-claim abstention gibi kritik ayrımlardan biri başarısızsa scorer freeze edilmez.

### 8.6. Tek ve bağlayıcı Stage 6 metric tablosu

| Boyut | Primary metric | Diagnostic metric(s) | Gerekli gold / judgment | NR için geçerli mi? | N/A / eksik durum | Validation |
|---|---|---|---|---|---|---|
| Retrieval | H@5: Registered All-Required-Evidence Hit | C_evidence@5; Delivered Evidence Hit D | Geçerli alternatif yeterli evidence sets; canonical spans; rank ve gerçek packet provenance | Hayır | Full-insufficient; NR; eksik/bozuk run. D ayrıca teslim teyitsizliğinde N/A | R01–R12; span ve D≤H invariants |
| Answer quality | **Delivery-aware Verified Task Answer Score A**, 0/0,5/1 | C_fact, semantic A, E/U nedenleri, tam/kısmi/sıfır sayıları | Required facts, unresolved requests, source scope; c/b/E/U yargıları | **Evet, aynı rubrik** | Invalid gold ayrı gate; pending judgment tamamlanmış skor değildir. Closed teslim hatası ana A=0, semantic A=N/A | S01–S15; simetrik correctness incelemesi |
| Grounding | G: Visible-Context Claim Support | V; Supported Citation Coverage CC; Citation Contribution Precision CP | Material claims; görünür destek yargıları; claim–citation minimal sets | Hayır | NR, no usable response, zero claims; pending semantic labels ayrı neden | S01/S03/S05/S06/S09/S10/S11/S13 |
| Abstention | Yeni birleşik primary yok | CAR; FA-corpus; UAR; RAG FA-context | Frozen answerability/scope; açık withholding ve unresolved assertions | İlk üçü evet; FA-context hayır | Uygun ve puanlanmış cevap yoksa N/A; denominator kapsamı zorunlu | S06–S08/S12/S14; 1/3, 9/17, 2/4 plan paydaları |

### 8.7. Scorer versioning

Metric anlamını `stage6-metric-spec-v1`, judgment yönergesini `judgment-rubric-v1`, uygulama sürümünü ayrı `scorer_version` tanımlar. Corpus, evaluation manifest, prompt, packet, response ve judgment dosya hash’leri scorer manifest’ine bağlanır. Bir sürümün sonucu başka gold/judgment sürümüyle aynı satırda karıştırılmaz.

Bugfix, rubric değişikliği ve gold amendment ayrı change type’lardır. Her değişiklik tarih, gerekçe, etkilenen question IDs, önceki sonuçların görülüp görülmediği ve hangi sabit cevapların tekrar puanlandığını içerir. Freeze sonrası metric değiştirmek gerekirse eskisi korunur; ana karşılaştırma bütün koşullarda aynı geçerli sürümle yeniden hesaplanır ve değişiklik açıkça açıklanır.

---

## 9. Aggregation, eşleştirme ve küçük örneklem belirsizliği

### 9.1. Ana tablo ve eksik değer politikası

Her geçerli planlı question–condition çifti için tek seçilmiş response kaydı ve tek skor satırı bulunur. Birden çok attempt, birden çok bağımsız evaluation sorusu değildir.

`N` ilgili split’in geçerli planlı soru sayısıdır: kabul koşulları sağlandığında dev 10, test 20. Ana answer ortalaması:

$$
\bar A_s=\frac{1}{N}\sum_{q\in Q}A_{q,s}.
$$

Kullanılabilir, semantic judgment’ı bitmiş response için A, Bölüm 5’in rubriğidir. **Run planı kapandığında** provider failure, timeout, contract-unusable veya planlanıp çalıştırılmamış kayıt A=0 olur. Bu delivery-aware karar sistemin soruya kullanılabilir cevap ulaştıramamasını görünür tutar; sıfırın nedeni korunur. Hâlâ yürüyen planın kayıtları erkenden sıfır diye yayımlanmaz.

Pending durumu **metric bazındadır**. A’nın c/b/E/U yargıları bitmişken yalnız grounding veya citation set incelemesi bekliyorsa A hesaplanır; yalnız ilgili G/CC/CP aggregate’ı eksik kalır. A için zorunlu yargılar pending ise tamamlanmış bir A mean’i iddia edilmez. Bilinen A skorlarının toplamı T, A yargısı henüz çözümlenmemiş geçerli kayıt sayısı r ise yalnız **aritmetik eksik-veri sınırı** gösterilebilir:

$$
\bar A\in[T/N,\;(T+r)/N].
$$

Bu confidence interval değildir. Gold sorunun geçersizliği kaynakça doğrulanırsa formal amendment ile bütün koşullardan simetrik çıkarılır; minimum soru sayısının artık sağlanıp sağlanmadığı yeniden bildirilir. Örneğin final test 19 geçerli soruya düşerse “20 soruluk değerlendirme tamamlandı” denemez; kötü sonuca göre reserve soru eklenemez.

| Durum | Ana A | Diğer semantic ölçütler | Zorunlu görünür kayıt |
|---|---|---|---|
| Kullanılabilir, judgment tamam | Rubrik skoru | Eligibility’ye göre hesaplanır | Response/judgment sürümü |
| Provider hata / timeout / closed not-run | 0 | Unobserved N/A | Hata türü, attempt, süre, tüketim bilinmiyorsa unknown |
| Contract unusable | 0 | Semantic A ve davranış N/A | Raw response ve parser nedeni |
| Judgment bekliyor | Yalnız A için gerekli yargı eksikse pending; aksi halde mevcut A | Yalnız etkilenen metric pending | Hangi judgment ve aggregate’ın tamamlanmadığı |
| Gold invalid | Formal sürüm değişikliğiyle dışarıda | Bütün koşullarda aynı kapsam | Kaynak gerekçesi, eski/yeni N, minimum ihlali |
| Metrik yapısal olarak uygulanmaz | A için geçerli görev devam eder | Örneğin NR grounding veya insufficient retrieval N/A | `not_applicable` nedeni |

Her condition için `planned / attempted / provider_completed / contract_usable / semantically_scored / failed / not_run` sayıları gösterilir. Bu sayaçlar aynı şey değildir; provider_completed içinde bozuk JSON bulunabilir. Completed-only semantic A ayrıca verilebilir, fakat ana delivery-aware ortalamanın yerine geçirilmez.

H/C, geçerli retrieval kaydı olan pozitif-gold sorularda; D, bunların doğrulanmış gerçek request packet’ına sahip alt kümesinde; G, kullanılabilir ve claim-bearing, yargısı bitmiş RAG cevaplarında question-macro hesaplanır. **Her hücrede n_scored / n_eligible_planned** yazılır. Eksik run sıfır destek, zero-claim abstention ise perfect grounding olarak doldurulmaz. G/V/CC/CP için planlı coverage tabanı bütün RAG sorularıdır: dev 10, test 20. Gerçek numeric mean paydası claim/label ve tamamlanmış judgment koşullarını sağlayan `n_scored` değeridir; full-insufficient sorular hallucinated claim üretebileceğinden bu coverage tabanından önceden çıkarılmaz. No-claim, no-label, technical ve pending sayıları ayrı dökülür.

D≤H kontrolü aynı soru/run/config üzerindeki tanımlı çiftler için yapılır. Eksik teslim nedeniyle H ve D’nin aggregate paydaları farklıysa iki mean’i doğrudan bu eşitsizlikle karşılaştırmak yanlıştır; eşleşen alt küme ayrıca gösterilir.

### 9.2. Question-macro, category ve micro

**Ana aggregation question-macro’dur:** Her soru eşit ağırlıktadır. H/C/D/A/G için uygulanabilir soru skorlarının mean’i ve ham payda gösterilir. G’de uzun cevapların daha fazla claim üretmesi, ana aggregate’da o soruyu daha ağır yapmaz.

Beş kategorinin tamamı, başarısız/uygulanamaz hücreleriyle birlikte raporlanır. Category-macro yalnız ikinci bir görünüm olabilir ve **beş kategorinin tamamında ilgili mean tanımlıysa**, bu beş mean’in eşit ağırlıklı ortalaması alınır. Bir kategori mean’i tanımsızsa category-macro N/A’dır; boş kategoriye sıfır atamak veya kalan kategorileri sessizce yeniden ağırlıklandırmak yoktur. Beş kategorinin ayrı sonuçları ve uygulanabilir soru sayıları yine gösterilir. Dev’de iki soru/kategori ve tam A skorları olduğunda overall ile category-macro aynıdır; testte 3/3/6/4/4 dağılımı nedeniyle farklı olabilir. Sonuca göre daha iyi görünen averaging seçilmez.

Claim-micro G, bütün supported claims / bütün claims şeklinde ek denetim olabilir; uzun ve iddialı cevaplara daha çok ağırlık verir. Ana sonuç yerine kullanılmaz. Exact numerators/denominators dosyada tutulur; görüntüde oranlar en fazla bir yüzde ondalığı, A/G gibi normalize skorlar iki ondalıkla verilebilir. Bu gösterim matematiksel hassasiyet veya kanıt gücü iddiası değildir.

### 9.3. RAG–NR paired karşılaştırma

Aynı soru IDs üzerinde:

$$
d_q=A_{q,\mathrm{RAG}}-A_{q,\mathrm{NR}},\qquad
\Delta_A=\frac{1}{N}\sum_q d_q.
$$

Ana d, delivery-aware A kullanır. Her soru için iki skor, delta, response status, kategori ve kısa hata nedeni kaydedilir. **Win / tie / loss ham sayıları**, mean delta ve bütün regresyon IDs birlikte verilir. İki tarafta kullanılabilir ve semantic yargısı bitmiş cevapların `complete_pair` alt kümesi ayrıca gösterilir; teknik teslim farkı ile cevap içeriği farkını okumayı kolaylaştırır. Bu alt kümenin kayıp cevaplar nedeniyle seçilmiş olabileceği açıklanır.

NR için H/G’ye sıfır atayıp delta oluşturulmaz. Ortak answer score ve aynı tanımlı abstention davranışları karşılaştırılır; retrieval/grounding yalnız ilgili RAG koşulları arasında kıyaslanır. Sonraki E1/E2 karşılaştırmaları da aynı soru eşleştirmesini ve unchanged B referansını kullanır.

### 9.4. Önerilen belirsizlik gösterimi

**Minimal planda formal p-değeri, binomial/Wilson veya paired-bootstrap CI raporlanmayacak.** Bu, küçük n’de hiçbir istatistik yapılamayacağı iddiası değildir. Buradaki sorun; amaçlı kategori seçimi, çok küçük alt gruplar, dev sonucuna bağlı zayıflık/müdahale seçimi, tek generation örneği ve daha geniş soru evrenine ait rastgele örnekleme dayanağının bulunmamasıdır. [Dror ve arkadaşları](https://aclanthology.org/P18-1128/) test seçimini bu tür tasarım koşullarıyla ilişkilendirir. [NIST’in binomial interval yöntemi](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm) 0/0,5/1 rubric ortalamasına veya iki sistemin paired farkına doğrudan uygulanmaz.

Bunun yerine dört görünüm zorunludur:

1. Ham soru/fact/claim sayıları ve missing/failed kapsamı.
2. Bütün paired deltas, win/tie/loss ve kategori dökümleri.
3. **Leave-one-product-group-out duyarlılık aralığı.**
4. Somut başarısızlıklar, karşı örnekler ve değişmeyen/kötüleşen vakalar.

Aşama 5 planında her final question ayrı ürün/source component’ına ait olduğundan grup çıkarma bir soru çıkarmaya eşittir:

$$
\Delta_{-j}=\frac{\sum_q d_q-d_j}{N-1},\qquad
[\min_j\Delta_{-j},\max_j\Delta_{-j}].
$$

N<2 ise N/A’dır. Daha sonra bir component’ın birden çok sorusu varsa bütün component birlikte çıkarılır ve kalan soru sayısına bölünür; tek tek bağımsızmış gibi davranılmaz. İşaret değiştirten veya uç değeri oluşturan IDs raporlanır. Bu aralık **CI, sampling error veya significance testi değildir**; gözlenen sonucun tek ürüne bağımlılığını gösterir ve yeni generation istemez.

**Tamamen sentetik örnek:** 10 soruda d=(1,0,0,0,0,0,0,0,0,0) ise mean fark 0,10, tek-grup çıkarma aralığı [0; 1/9] olur. Görünen kazanım tek soruya bağlıdır. Bu raporda gerçek böyle bir fark ölçülmemiştir.

Tek binary olay dev 10’da 10, test 20’de 5 yüzde puandır. H’nin planlı 9/17 pozitif paydalarında tek soru yaklaşık 11,1/5,9 puan; test CAR’ın üç sorusunda yaklaşık 33,3 puan oynatır. Bu nedenle “kategori X’te üstün” gibi iddialar ham 1/2 veya 2/3 sayısını gizlememelidir.

Tek koşul/soru çıktısı generation stochastic variance’ını ölçmez. Seed veya düşük thinking bunu ortadan kaldırmaz. Dev’de pozitif sonuç keşif niteliğindedir; frozen tercihlerin held-out sonucu ise sınırlı test kapsamı içinde ayrı doğrulama rolü taşır. Nötr sonuç düşük güç ve mevcut karşı örneklerle birlikte yorumlanır; fark görülmemesi eşdeğerlik kanıtı değildir. Birçok kategori/metric arasından yalnız başarılı görüneni seçmek yerine bütün önceden ilan edilmiş tablo yayımlanır.

---

## 10. Baseline fairness şartnamesi

### 10.1. Sabitler ve meşru farklar

| Faktör | Dense RAG | No-retrieval | Kontrol / gerekçe |
|---|---|---|---|
| Generator | `gemini-3.8-flash` | Aynı exact model ID | Provider’ın döndürdüğü revision/version varsa ayrıca sakla |
| API ve SDK | Standard Interactions `v1beta`; `google-genai==2.31.0` | Aynı | Önceki pin korunur; SDK sürümü hosted model snapshot garantisi değildir |
| Thinking / çıktı sınırı | `thinking_level=low`; `max_output_tokens=2048` | Aynı | Thinking dahil token sınırı; bitiş/limit nedeni kaydedilir |
| Sampling parametreleri | `temperature`, `top_p`, sampling `top_k`, `candidate_count` gönderilmez | Aynı | Gemini 3.8 resmî kullanım önerisi; retrieval k’sı ayrı kavramdır |
| Seed | Gönderilmez | Gönderilmez | “Desteklenmiyor” iddiası yok; bu plan belirli seed istemiyor |
| Soru ve görev dili | Aynı frozen English question | Aynı | Altın cevap, kategori adı ve evaluator ipucu prompt’a girmez |
| Output contract | Dört JSON alanı; answer+limitation toplam ≤180 English word, en fazla üç ana nokta | Aynı | Aynı kısa ve doğruluk odaklı görev beklentisi |
| Bilgi erişimi | Yalnız görünür packet’a dayan, kaynakla atfet ve sınırı açıkla | Kendi bilgisiyle yanıtlayabilir; dataset context yok | NR’yi “boş context’ten cevap ver” talimatıyla yapay biçimde susturma |
| Citations | Packet’ın S etiketleri; görünür kaynak desteği | `citations=[]`; erişilmeyen kaynağı uydurma | Gerekli prompt farkı; literal prompt eşitliği hedef değil |
| Tools / history | Araç, geçmiş, memory yok | Aynı | Önceki response/koşuldan bilgi taşınmaz |
| Çağrı ayarları | `store=false`, `background=false`, `stream=false` | Aynı | Ham request/response yerel proje artifact’larında kaydedilir |
| Error/retry | Aynı 90 saniye initial timeout, transient-only retry ve bütçe | Aynı | Kaliteye veya baseline adına göre farklı muamele yok |
| Puanlama | Ortak A ve davranış rubriği; RAG H/G/citations | Ortak A ve davranış; H/G/citations N/A | Farklı erişim, doğruluk standardını farklılaştırmaz |

Model/parametre dayanakları: [Gemini 3.8 Flash model sayfası](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash), [Gemini 3.8 değişiklikleri](https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.8), [Interactions API](https://ai.google.dev/api/interactions-api). Bunlar 19 Ekim 2026 tarihinde kontrol edilmiştir. Aynı isimli hosted modelin zaman içinde tamamen değişmeden kaldığı doğrulanamaz; response metadata’sı ve çağrı zamanları bu sınırlılığı görünür kılar.

RAG tarafında ayrıca corpus/representation/embedding revision, exact cosine, candidate depth 10, initial k=5, chunk ordering ve packing sabittir. Body/prefix/overlap sınırları 320/64/40 BGE token; evidence hedef üst sınırı 3.000 Gemini token, toplam input plan sınırı 4.096’dır. Input API token hesabıyla doğrulanır. Bütçeye sığmayan ilk beş grubun alt sırasından bütün grup çıkarılır; alt sıralardan backfill yapılmaz.

NR kamuya açık bir ürün bilgisini önceden öğrenmiş olabilir. Gold’a doğru cevabına kredi verilir; modelin iç bilgisinin kökeni veya training contamination yokluğu bu deneyle belirlenmez. RAG daha yüksek A verirse seçilen görevlerde retrieval+context+prompt paketinin faydasına ilişkin gözlem elde edilir; tek başına retrieval mekanizmasının nedensel etkisi ölçülmüş olmaz.

### 10.2. Dengeli ve tekrar üretilebilir sıra

Önce bütün 10 dev sorunun RAG ranking/planlı packet’ı hazırlanır. Generation çağrıları soru çiftleri halinde ve **beş RAG→NR, beş NR→RAG** olacak şekilde yürütülür.

Her kategorideki iki soruyu sıralamak için compact JSON/UTF-8 serialization ile şu dizinin tam SHA-256’sı kullanılır:

`["stage7-dev-pair-order-v1", 42, frozen_evaluation_manifest_sha256, question_id]`.

Kategoride küçük hash’li soru RAG→NR, diğeri NR→RAG alır; eşit hash durumunda question_id lexical tie-break kullanılır. Soru çiftlerinin global sırası, ayrı `stage7-dev-question-order-v1` namespace’li aynı alan yapısından hesaplanır. Manifest önce dondurulur; order dosyası manifest hash’ine bağlıdır, döngüsel hash bağı yaratılmaz.

Her soru çiftinde ilk çağrının izinli transient retry zinciri kapanınca ikinci koşula geçilir. Planlanan ve gerçek sıra, gecikme ve sapma nedeni saklanır; kötü cevabı daha iyi zaman penceresine taşımak için sıra değişmez. Aynı dar zaman penceresi ve denge drift riskini azaltmayı amaçlar; bütünüyle yok ettiğini kanıtlamaz.

### 10.3. Retry, cache ve çağrı hesabı

- Question–condition başına en fazla **bir transient retry**; bütün assessment için ayrı **20 retry attempt rezervi**. `Retry-After` uygulanır; rate-limit bekleme süresi toplam çalışma süresine dahildir.
- Quality, citation veya içerik hatasına retry yok. İlk tamamlanmış provider response seçilir; parse edilemez olsa da sonradan daha güzel cevapla değiştirilmez. Timeout sonrası tüketim bilinmiyorsa `unknown` yazılır.
- Exact cache reuse yalnız model ID, bütün request alanları, prompt/question bytes, config, packet içeriği ve provenance eşleşince yapılır. `reused_from` ve özgün tamamlanmış attempt bağı saklanır. Planlı condition row sayısı ile gerçekten yapılan fiziksel API attempt sayısı ayrı tutulur.
- Bilerek stochastic tekrar istenirse ayrı trial ID gerekir; cache’e eritilmez. Bu minimal planda böyle tekrar yoktur.
- Bir koşulda provider/model değiştirilmez. Zorunlu sağlayıcı değişimi yeni simetrik baseline sürümü ve açık açıklama gerektirir.

| Gelecekteki kapsam | Question–condition kayıtları / normal core generation | Ayrı kayıt |
|---|---:|---|
| Aşama 7: 10 dev × RAG/NR | **20** | 10 retrieval run; varsayılan judge çağrısı 0 |
| B/NR/E1/E2’nin tümü dev+testte uygulanabilirse | **120** | Exact reuse varsa fiziksel generation daha az olabilir |
| E2 gerekçesi gereği gerçekten yalnız dev açıklama kontrolüyse | **100** | E2’yi kötü sonuçtan sonra testten kaçırma izni değildir |
| Dört koşul senaryosunun toplam generation attempt planı | **150** | 120 core + 10 teknik/pilot + 20 transient retry |
| E2 dev-only senaryosunun toplam generation attempt planı | **130** | 100 core + 10 teknik/pilot + 20 retry |

Önceki token-helper politikasıyla baseline’da en fazla **70 CountTokens isteği** planlanır: 10 RAG × en çok 6 input kontrolü + 10 NR. Dört koşullu tam senaryoda bu üst plan 570, gerçek dev-only E2 senaryosunda 450’dir; teknik pilotun yardımcı istekleri ayrıca sayılır. CountTokens bir generation çağrısı değildir; quota ve latency açısından görünmez de değildir.

[Resmî fiyat tablosu](https://ai.google.dev/gemini-api/docs/pricing) kontrol tarihinde Standard Gemini 3.8 Flash input/output için free-tier erişimi listeler. Bu, kullanıcının hesabında planlanan çağrıların yapılabildiği veya kesintisiz kapasite bulunduğu ölçümü değildir. [Resmî rate-limit belgesi](https://ai.google.dev/gemini-api/docs/rate-limits) uyarınca etkin RPM/TPM/RPD hesapta doğrulanmalıdır; bu rapor belirli bir günlük ücretsiz kota uydurmaz. Teknik kontrol geçmezse bütçe varsayımı geçmez.

---

## 11. Aşama 7: yalnız development üzerinde kronolojik protokol

Bu bölüm **ileride uygulanacak prosedürdür**; aşağıdaki hiçbir baseline çalışması bugün yapılmış değildir.

1. **Girdi geçerliliğini denetle.** Corpus manifest, source/metadata join ve transformation sürümleri; 30 soruluk canonical evaluation, 10/20 split, kategori/answerability sayıları ve Aşama 5 source QA’nın tamamlanması doğrulanır. Aşama 7 incelemesi dev view’ını kullanır. Test dosyasının hash/sayı/schema kontrolü yapılabilir; test soru/gold anlamı tuning için açılmaz.
2. **Ölçüm sözleşmesini kapat.** Bölüm 4–9 formülleri, eligibility ve hard/soft response contract seçilir; sentetik sanity suite geçer. Gerçek dev skorunu gördükten sonra hangi metric’in primary olacağı seçilmez.
3. **Baseline freeze manifest’ini yaz.** Corpus/evaluation/config/prompt/embedding/index/SDK/model/scorer/rubric hash’leri; retry, cache, sıra ve bütçe planı; saat ve ortam bilgisi sabitlenir. İlk k=5’tir; gizli k/prompt denemesi yapılmaz.
4. **Bütün dev retrieval trace’lerini hazırla.** Aynı 10 soru için exact ranking’in ilk 10 grubu, cosine distance, primary/prefix segment kökenleri, initial top-5 ve planlı packed context kaydedilir. Sıralama sabit; gold’u bulmak için run sırasında query/variant filtresi eklenmez.
5. **Dengeli paired generation uygula.** Bölüm 10.2 sırasıyla her dev question ID için RAG ve NR’nin ayrı request’leri yürütülür. NR’ye RAG cevabı, packet, gold veya değerlendirme yönergesi taşınmaz.
6. **Her attempt’i ve teslim bağını kaydet.** Raw request/response, status, request/packet hash, timing, token usage, finish reason, retry ve seçilmiş attempt ilişkisi saklanır. Gerçek tamamlanmış input doğrulanınca D uygulanır; yalnız hazırlanmış packet teslim edilmiş sayılmaz.
7. **Bütün kullanılabilir cevapları incele.** Correctness ve RAG grounding ayrı görünümlerle; fact/claim/scope kararları ve Bölüm 8’in ikinci kontrolleri tamamlanır. Citation parsing anlam incelemesi yerine geçmez.
8. **Skor ve coverage tablolarını çıkar.** Her soru/koşul, overall, beş kategori, paired deltas, W/T/L, failures, N/A nedenleri ve duyarlılık aralığı üretilir. Missing semantic judgments varsa sonuç durumu `incomplete` kalır.
9. **Gerçek annotation kusurunu çöz.** Source-justified bir dev gold hatası bulunursa tarihli amendment yapılır; sonuçlar görülmüşse açıkça işaretlenir. Anlamı aynı kalan gold düzeltmesi bütün saklanmış koşullara simetrik uygulanır. Soru anlamını değiştirmek yeni soru/run gerektirir; mevcut cevap sonradan başka soruya aitmiş gibi etiketlenmez.
10. **Hata konumunu işaretle.** Bölüm 12 karar ağacıyla representation, retrieval, packing, generation, citation ve annotation ayrılır. Açıklama hipotezleri olası mekanizma olarak kalır; log’dan görünmeyen sebep “bulgu” yazılmaz.
11. **Adayları ilan edilmiş rubrikle sırala.** Yalnız gerçek ve doğrulanmış dev izleri; uygunluk gate’leri; etkilenen ham sayılar; karşı örnek ve alternatif açıklama. Uygun tek zayıflık seçilir veya gerekçeli `no_observed_eligible_weakness` kaydı oluşturulur.
12. **Handoff’u dondur.** İlk B/NR çıktıları, seçim tablosu, hata dayanakları, judgment/metric sürümleri ve araştırma günlüğü sabitlenir. Bundan sonraki değişiklikler sonraki hipotez/deney aşamasına aittir.

### 11.1. Annotation düzeltmesi ile sonuç iyileştirmeyi ayırma

Düzeltme kaydı `old_value / new_value / source_id / field_span / reason / timestamp / author / results_already_seen / affected_runs` alanlarını içerir. Kaynak gerekçesi model cevabından bağımsız, canonical evidence üzerinden kurulmalıdır; mutlaka ikinci kişi bulunduğu iddiası değildir.

Kayıtlı gold dışında gerçek bir alternatif kanıt çıkması otomatik gold expansion değildir. Varsayılan pooling/enrichment **kapalıdır**. İnsanın packet’ı yeterli bulması context tanısına yazılabilir; H kayıtlı kümelere göre kalır. Gerçek annotation kusuru varsa formal sürüm değişikliği yapılır. Sadece RAG’ın bulduğu kanıtları gold’a ekleyip aynı koşulun skorunu yükseltmek kabul edilmez.

### 11.2. Outage, eksik koşul ve teknik onarım

API kesintisinde başarılı cevaplar ve başarısız attempts korunur; bütün karşılaştırma sessizce başarılı alt kümeye indirgenmez. İzinli retry/bütçe içinde tamamlama denenir; kapanışta eksik matris, delivery-aware sıfırlar, conditional semantic kapsam ve tamamlanmamış gereklilikler gösterilir.

Kaynak etiketi kayması veya request’in yanlış bağlanması gibi teknik kusur tespit edilirse etkilenen artifact zinciri yeni sürümde onarılır; gerekli yeniden koşular aynı kuralla bütün etkilenen koşullara uygulanır. Önceki traces silinmez, çağrılar bütçeden düşülmez. Teknik düzeltme bahanesiyle retrieval cutoff veya cevap kalitesi prompt’u değiştirilemez.

Tam semantik baseline karşılaştırmasının hedefi **20 kullanılabilir ve puanlanmış dev cevaptır**; bu hedef quality retry gerekçesi değildir. Bütün 20 planlı kayıt terminal durumla kapanmış ve kullanılabilir cevapların bütün gerekli yargıları bitmişse delivery-aware karşılaştırma tamamlanabilir. Örneğin 18 usable + 2 terminal failure varsa semantic coverage 18/20 olarak kalır; tam semantic coverage iddia edilmez. **Bu kapalı plan üzerinde**, eligibility gate’lerini geçen gerçek gözlenmiş bir vaka için sınırlı zayıflık freeze’ine izin verilir; kayıp kayıtların aday sıralamasını etkileyebilmesi ve seçim dayanağının gözlenen alt kümeyle sınırlılığı worksheet’e yazılır. Açık attempt, ilgili pending judgment veya adayın geçerliliğini etkileyen çözülmemiş kusur varsa freeze durur. Süre bittiğinde bu açık durumlar `incomplete` olarak korunur; terminal contract failure’ı silmek için yeniden cevap üretilmez.

Aşama 5’te test sorularını aynı kişinin hazırlamış olması gerçek bağımsız blind test garantisi sağlamaz. Bu hafıza sınırlılığı raporlanır. Dev retrieval’da testteki bir ürünün corpus kaydının görünmesi ise tek başına leakage değildir: sabit corpus bütün sistemlere açıktır; yasak olan test soru/gold/sonuçlarını seçim veya tuning girdisine dönüştürmektir.


---

## 12. Hata taksonomisi ve tanısal karar ağacı

### 12.1. Hata konumu, gözlenebilir iz ve açık alternatifler

Her hata kaydı bir primary location ve gerekirse ek belirtiler taşır. Aynı sorudaki missing evidence + yanlış cevap, iki bağımsız başarısız soru sayılmaz. Teknik/annotation kusuru çözülmeden model mekanizması hakkında güçlü çıkarım kurulmaz.

| Label / konum | Gözlenebilir sinyal | Gerekli log alanları | Bu gözlem hangi açıklamaları elemez? |
|---|---|---|---|
| `eval_ambiguous_or_wrong_gold` | Soru niteleyicisi belirsiz; gold canonical kaynağa uymuyor | Question/gold sürümü, required facts, source quotes, scope audit | Kötü generation ihtimalini tek başına çözmez; önce ölçüm kusuru giderilir |
| `eval_incomplete_evidence_sets` | Kayıtlı set hit değil ama başka görünür kanıt yeterli | Registered sets, actual spans, alternatif yeterlilik judgment’ı | Retrieval başarısızlığı iddiasını zayıflatır; bütün qrels’in eksiksiz olduğunu göstermez |
| `eval_mapping_or_judgment_error` | Source/field hash uyuşmuyor; aynı rubric tutarsız uygulanıyor | Canonical field hash, S-map, annotator, old/new judgment | Parser, renderer, annotation veya veri sürümü karışıklığı olabilir |
| `eval_split_or_duplicate_defect` | Aynı anlamlı product/source component iki split’te | Parent/component IDs, alias/copy fingerprints, split manifest | Standart boilerplate benzerliği tek başına leakage değildir |
| `representation_missing_gold_field` | Canonical gold fact mevcut, index belgesinde hiç temsil edilmemiş | Source field, transformation, document/chunk manifest, spans | Embedding veya ranking hatası henüz gösterilmemiştir |
| `retrieval_missing_sufficient_set` | Temsil edilen gerekli kanıtın yeterli birleşimi top-5’te yok | Top-10 ranks/distances, source IDs, sets, H/C | Query ambiguity, representation, dense similarity ve cutoff farklı adaylardır |
| `retrieval_missing_source_type` | Joint soru için evidence-bearing M veya R eksik | Source kind, supports_fact_ids, parent, H/C | Title prefix’in varlığı gerekli metadata feature’ının bulunduğunu göstermez |
| `retrieval_wrong_product_variant` | Benzer ürün/review dönmüş, hedef parent/variant değil | Target identity, resolved variant, source/parent IDs, text | Kimlik çözümü, soru ifadesi veya yanlış metadata join’i olabilir |
| `retrieval_redundant_topk` | Sınırlı slotlarda aynı/overlap review ağırlığı | Chunk/source IDs, offsets, ranks, shared-span union | Redundancy’nin kötü cevabın nedeni olduğu henüz gösterilmez |
| `retrieval_below_cutoff` | Gerekli span rank 6–10’da, ilk beşte değil | Exact rank, unrounded distance, boundary ties | k artırmanın cevap kalitesini artıracağı veya bütçeye sığacağı sonucu çıkmaz |
| `context_dropped_or_truncated` | H=1 iken actual packet’ta gerekli span yok; D=0 | Prepack groups, dropped IDs, token counts, final packet/request hash | Budget, whole-group policy veya serialization kusuru olabilir |
| `context_id_or_origin_corruption` | Metin doğru source’a bağlanmıyor; review/metadata kökeni karışmış | Visible segments, origin field, S-map, raw request | Citation hatasının generator’dan çıktığı varsayılamaz |
| `generation_required_fact_omission` | Packet yeterli; required fact cevaba girmemiş | Context sufficiency, c_j, omitted IDs, raw response | Attention/position, instruction, output limit ve aşırı temkin olasıdır |
| `generation_wrong_synthesis_or_conflict` | İlgili kanıt görünür; birleşim, negation veya karşıt görüş aktarımı yanlış | Per-fact support, material claims, E, exact response | Gold kapsamı, ambiguous wording, model reasoning veya prompt etkisi olabilir |
| `generation_unsupported_or_overstated` | Ek iddia desteksiz; reviewer görüşü ürün gerçeğine dönüşmüş | g_a, E/U, attribution, certainty, span support | Memorized doğru bilgi olasılığı U ile yanlışlıktan ayrılır |
| `generation_false_abstention` | Bilinen fact açık bilgi-yok gerekçesiyle verilmemiş | Withheld IDs, FA-corpus, FA-context, packet sufficiency | Retrieval miss ve modelin yeterli context’ı kullanmaması aynı değildir |
| `generation_unresolved_assertion` | Gold scope’u güçlü sonucu kuramıyor, cevap yine kuruyor | Unresolved IDs, b_l, UAR, exact assertion | Negatif scope audit’i veya soru anlamı hatalı olabilir; önce gold QA gerekir |
| `citation_invalid_or_unsupported` | Label çözülmüyor veya claim’i destekleyen minimal sette yer almıyor | Inline/array labels, claim links, T_a, V/CC/CP | Doğru factual cevapla birlikte de görülebilir; A otomatik düşmez |
| `technical_delivery_or_contract` | Timeout, provider failure, bozuk/boş output contract | Attempt chain, finish reason, parser result, usage | Semantic abstention, retrieval veya factual reasoning hatası sayılmaz |

“Context sırası cevabı bozdu” doğrudan bir trace label’ı değildir. Log’da yalnız gerekli evidence’ın pozisyonu ve sonraki yanlış cevap gözlenebilir; sıralamanın nedensel rolü sonraki kontrollü açıklama kontrolünün konusudur. Benzer biçimde yüksek similarity score, passage’ın cevap için yeterli olduğunu garanti etmez.

### 12.2. Karar ağacı

Bu ağaç, tamamlanmış ve doğru request’a bağlanmış bir **RAG response trace’i** üzerinde izlenir. NR doğrudan ortak answer/abstention incelemesine geçer; retrieval, packing ve context-grounding/citation dallarından NR hatası çıkarılmaz. Technical delivery eksikse semantic teşhis başlamadan önce o durum kaydedilir.

```mermaid
flowchart TD
    V{"Soru ve gold geçerli mi?"}
    V -->|"Hayır veya belirsiz"| E["Annotation incelemesi"]
    V -->|"Evet"| K{"Bilinen required fact var mı?"}
    K -->|"Hayır"| U["Scope ve abstention incelemesi"]
    K -->|"Evet"| R{"Yeterli kanıt top-5 içinde mi?"}
    R -->|"Hayır"| I["Representation ve retrieval ayrımı"]
    R -->|"Evet"| P{"Kanıt gerçek packet içinde mi?"}
    P -->|"Hayır"| C["Packing ve provenance incelemesi"]
    P -->|"Evet"| A{"Facts ve cevap sınırları doğru mu?"}
    A -->|"Hayır"| G["Generation ve gold karşı kontrolü"]
    A -->|"Evet"| S{"Claims ve citations destekli mi?"}
    S -->|"Hayır"| T["Grounding ve citation incelemesi"]
    S -->|"Evet"| O["Bu izde hedeflenen hata gözlenmedi"]
```

“Yeterli kanıt top-5 içinde mi?” düğümü yalnız H’nin mekanik okuması değildir. H=1 kayıtlı yeterliliği doğrular; H=0 durumunda gerçek alternatif kanıt incelemesi gerekebilir. “Hayır” dalında önce evidence’ın index’te temsil edilip edilmediği kontrol edilir; temsil edilmiş fakat bulunmamışsa retrieval location atanır. Gold’da pozitif fact varsa corpus destekli kabulü source QA’ya dayanır; bütün 25.000 kaydı her hata için yeniden taramak gerekmemelidir.

**D=0 için de aynı alternatif-kanıt çekincesi geçerlidir:** H=1, D=0 kayıtlı yeterli set’in packing sırasında kaybolduğunu gösterir; packet’ta kayıt dışı başka yeterli kanıt kalmış olabilir. Bu önce registered-span omission olayıdır. Semantic context darboğazı demeden actual packet’ın alternatif yeterliliği incelenir. Yeterlilik `unknown` ise ağaçta otomatik “Hayır” seçilmez; ilgili judgment bekletilir.

Ağaçta bir generation problemi bulununca citation denetimi atlanmaz. Bir trace birden çok bozuk boyut taşıyabilir; ağaç öncelikli inceleme sırasını ve hangi iddianın hangi kayda dayanacağını belirler. [Sufficient Context](https://arxiv.org/abs/2411.06037v3), bağlamın yeterliliği ile cevabın onu kullanma başarısını ayırma gerekçesini destekler.

### 12.3. Metric desenlerini nedensellik kurmadan okuma

**Aşağıdaki bütün desenler varsayımsaldır. Gerçek dev bulgusu veya seçilmiş zayıflık değildir.** “Yüksek/düşük” nitel açıklamadır; H soru düzeyinde 1/0, A kısmi olduğunda 0,5 olabilir.

| Retrieval | Answer A | Grounding G | Olası okuma ve zorunlu çekince |
|---|---|---|---|
| Yüksek | Düşük | Düşük | Kanıt top-5’te olabilir fakat packing kaybı yaşanmış olabilir. D ve packet yeterliliği de doğrulanırsa generation/attribution incelenir |
| Düşük | Düşük | Yüksek | Cevap eksik context’ın desteklediği dar kısmı aktarmış olabilir; doğru required facts’in tümünü karşılamaz |
| Yüksek | Yüksek | Düşük | Doğru bilgi packet dışında biliniyor olabilir; unsupported ek bilgi veya support mapping kusuru olabilir. Yalnız kötü citation varsa G mutlaka düşmez; CC/CP düşebilir |
| Düşük | Yüksek | Değişken / NR’de N/A | NR için retrieval da N/A’dır. RAG’da kayıtlı olmayan alternatif evidence, memorized bilgi veya gold/grain uyumsuzluğu araştırılır |
| Yüksek | Düşük | Yüksek | Destekli fakat eksik cevap, required scope’u atlama veya gold/rubrik sorunu olabilir; yüksek faithfulness tek başına tam görev başarısı değildir |

Metric korelasyonu mekanizma kanıtı sağlamaz: aynı soru zorluğu hem retrieval’ı hem cevabı etkileyebilir; packing iki ölçüm arasına girer; annotation aynı anda iki skoru bozabilir. Bir zayıflığın yerini gösteren trace, onu hangi tek değişikliğin düzelteceğini ispatlamaz.

### 12.4. Joint metadata+review için fact düzeyinde izleme

Her joint soru için aşağıdaki **boş inceleme sütunları** tutulur; burada gerçek satır doldurulmamıştır:

| Gerekli fact / rol | Canonical source ve tür | Index’te temsil | Top-5 görünür span | Actual packet span | Cevapta doğru fact | Uygun citation desteği |
|---|---|---|---|---|---|---|
| Metadata’ya dayanan fact | M source/field | yes/no | rank + span / absent | span / dropped / unconfirmed | c_j ve gerekçe | Claim, T_a, CC/CP |
| Review’a dayanan fact | R source/field | yes/no | rank + span / absent | span / dropped / unconfirmed | c_j ve gerekçe | Claim, T_a, CC/CP |
| Birleşik sonuç veya kapsam | Gerekli M+R kümesi | Bütün üyeler | H/C | D + semantic sufficiency | Birleştirme/attribution doğru mu? | Gerekli minimal çoklu kaynak set’i |

M title identity prefix’i M feature gereksinimini kapatmaz. İki source türü görünürken yanlış varyant, yetersiz span veya reviewer’ın ürün özelliğine dönüştürülmesi hâlâ başarısızlıktır. Bu tablo aynı problemi “source type eksikliği”, “packing kaybı” veya “synthesis kusuru” diye yanlış yerde toplama riskini azaltır.

---

## 13. Tek gözlenen zayıflığı seçme rubriği

**Bugünkü seçim durumu:** `selected_weakness=null`, `status=awaiting_dev_baselines`. Aşağıdaki rubrik dondurulabilir; aday puanları ve seçilecek gerçek zayıflık yalnız dev çalışmasından sonra doldurulabilir.

### 13.1. Puanlamadan önce zorunlu eligibility gate’leri

Bir adayın sıraya girmesi için:

- En az bir **gerçek RAG dev hata izi** ve doğru question/response/packet bağı bulunmalı.
- Gold, source mapping ve etkili judgment belirsizlikleri çözülmüş olmalı.
- Belirti precise ve mevcut metric/label ile ölçülebilir olmalı; yalnız “RAG zayıf” gibi genel bir ifade olmamalı.
- Tek hedefli değişiklik ve küçük connected follow-up, kalan zaman/çağrı bütçesinde makul biçimde tanımlanabilir olmalı.
- En az bir ciddi alternatif açıklama ve onu gözlenebilir biçimde ayırma olanağı bulunmalı.
- Test soru/sonucu aday seçimine girmemiş olmalı.

NR’nin bir soruda yanlış cevap vermesi tek başına RAG weakness değildir. Yalnız API outage görülmesi de dense retrieval mekanizması hakkında bulgu oluşturmaz. Çok sayıda heterojen yanlış cevabı tek aday altında toplamak recurrence’i yapay biçimde büyütür; aday aynı gözlenebilir belirti ve hata konumuyla tanımlanır.

Her candidate için affected question sayısı ve **uygun incelenmiş soru sayısı** birlikte yazılır. Bir soru içindeki üç yanlış claim, üç bağımsız dev failure sayılmaz. Tekrarlanma dayanağı farklı product/source component sayısıdır.

### 13.2. Ağırlıklar ve 0–4 ankrajları

Kullanıcının önerdiği weakness ağırlıkları korunmuştur:

| Kriter | Ağırlık | 0 | 1 | 2 | 3 | 4 |
|---|---:|---|---|---|---|---|
| E — Doğrudan dev kanıtı | %30 | Gerçek iz yok | 1 bağımsız component | 2 component | 3–4 component | En az 5 component |
| D — Tanısal açıklık / yanlışlanabilirlik | %25 | Belirti yok | Yalnız aggregate fark | Kısmi konum ve ölçüm | Açık konum, precise ölçüm | Mevcut izler rakip açıklamaları ayıracak ölçüm sağlıyor |
| F — Hedefli deney uygulanabilirliği | %20 | Bütçede olanaksız | Geniş/ölçülmemiş değişim | Tek bileşen, belirgin süre riski | Sınırlı E1/E2 ve çağrı planı | Ek olarak kolay geri alma, sabit faktörler ve düşük dependency maliyeti |
| X — Alternatif açıklamayı ayırma | %15 | Alternatif yok | Yalnız alternatif adı | Ciddi alternatif + gözlenebilir fark | Uygulanabilir ayırıcı kontrol | Nötr/negatif sonucun ve counterexample’ın da açıklama değeri açık |
| R — Assessment önemi | %10 | Görev dışı | Kozmetik | Sınırlı görev etkisi | Temel kalite boyutuna etkili | Joint evidence, ciddi unsupported assertion veya temel cevaplama sınırına doğrudan engel |

$$
W=\frac{30E+25D+20F+15X+10R}{4},\qquad 0\le W\le100.
$$

Ek asgari koşullar: **E≥1, D≥2, F≥2, X≥2, R≥2** ve bütün hard gate’lerin geçmesi. Yüksek weighted total, geçersiz gold’u veya uygulanamayan follow-up’ı telafi edemez. Bu ağırlıklar araştırma seçimi için mühendislik rubriğidir; kalibre edilmiş bilimsel olasılık veya yayınlanmış bir metric değildir.

Uygun adaylar exact, yuvarlanmamış W ile sıralanır. Eşitlikte sırasıyla E, D, daha az **yeni fiziksel generation çağrısı** ve önceden ilan edilmiş kuralla üretilen candidate ID lexical sırası kullanılır. ID üretim kuralı dev öncesinde dondurulur: sabit taxonomy label, precise symptom anahtarı ve sıralı affected question IDs canonical biçimde birleştirilir. Gerçek adaylar sonuçlardan sonra oluştuğundan kimlikleri aday envanteri tamamlanınca, **W puanları verilmeden önce** sabitlenir. Seçim sonradan “başarılı müdahale bulmak kolay” gerekçesiyle değiştirilmez.

### 13.3. Doldurulacak seçim worksheet’i

| Alan grubu | Zorunlu içerik |
|---|---|
| Kimlik ve belirti | Candidate ID; taksonomi label’ı; tek cümlede gözlenebilir hata |
| Kanıt kapsamı | Etkilenen question IDs/kategoriler; affected / inspected-eligible / planned-eligible sayıları; bağımsız component sayısı |
| Retrieval ve packet | Gerekli/missing evidence IDs; rank ve source type; parent/variant; packet/request hash; H/C/D |
| Cevap ve citation | Response hash; ilgili excerpt; c_j, E/U, A/G; claim/S-map/T_a ve davranış label’ları |
| Annotation kontrolü | Gold/rubric sürümü; resolved amendments; kalan belirsizlik varsa eligibility reddi |
| Alternatifler ve karşı kanıt | En az bir ciddi mekanizma; varsa benzer koşulda düzgün çalışan dev vakaları ve açıklamanın kapsamadığı izler; yoksa arandığı ve bulunmadığı; terminal missingness confound’u |
| Test edilebilirlik | Sonraki tek değişimin hangi gözlemi sınayabileceği; ayırıcı follow-up’ın türü; henüz proje hipotezi yerine geçirilmez |
| Bütçe | Tahmini implementation/scoring zamanı; yeni generation/retrieval işi; teknik risk ve rollback |
| Puan ve karar | Beş 0–4 puan ve ayrı gerekçeler; gate sonucu; W; seçildi/ertelendi/reddedildi; tie-break |
| Freeze | Tarih, author, kaynak dosya sürümleri ve seçim gerekçesi |

### 13.4. Az hata veya hiç uygun hata yoksa

**Bir–iki gerçek hata:** Gate’ler geçiyorsa dar bir vaka seçilebilir. İddia “bu dev örneklerinde görülen hata” düzeyinde kalır; yaygın/sistematik kusur veya popülasyon oranı denmez. İzlerin yeniden incelenebilir olması, stochastic modelin aynı hatayı her çağrıda tekrarlayacağı anlamına gelmez.

**Sıfır uygun hata:** Mevcut kayıtların parser, scorer, source mapping ve blind source QA’sı kontrol edilir. Hâlâ geçerli bir RAG hatası yoksa `selected_weakness=null`, `status=no_observed_eligible_weakness` yazılır. Zayıflık bulmak için yeni soru avı, kötü cevap gelene kadar tekrar, baseline’ı bozma veya test açma yapılmaz.

Bu durumda sonraki “gerçek zayıflıktan dört hipotez ve iki deney” assessment gereği henüz karşılanmış değildir. Eksikliği dürüstçe belirtmek, varsayımsal bir zayıflığı gerçek sonuç gibi seçmekten farklı bir tamamlanma durumudur; bu rapor o gereğin yerine getirildiğini iddia etmez.

---

## 14. Hipotez ve deney aşamasına handoff

### 14.1. Birbirinin yerine geçmeyen beş kayıt

| Kayıt | Yanıtladığı soru | Gerekli içerik |
|---|---|---|
| Gözlenen failure | Ne oldu? | Dev trace, gold/packet/response, ölçülmüş belirti ve ham kapsam |
| Olası explanation | Neden olmuş olabilir? | Mevcut kanıtla uyumlu mekanizma ve açık alternatif |
| Testable hypothesis | Hangi ölçüm hangi koşulda değişmeli? | Müdahale öncesi tahmin, ölçüt, karşılaştırma ve disconfirming sonuç |
| Targeted intervention E1 | Tek değişiklik neyi sınar? | Unchanged B; sabit diğer faktörler; dev karşılaştırması |
| Explanation check E2 | Başka açıklama ayrılabiliyor mu? | E1’e bağlı serious alternative; E2’den önce yazılmış tahmin; connected sonuç |

Bugün proje için dört hipotez yazılmaz. Seçilmiş gerçek weakness henüz yoktur; bu aşamada tamamlanan şey gözlemden hipoteze geçiş sözleşmesidir.

### 14.2. Sonraki aşamanın zorunlu sırası

Önce seçilen gözlem ve counterevidence ile doğrudan ilgili **en az üç birincil kaynak** ilişkilendirilir. Bu rapordaki genel metric literatürü, bağlantısı açıklanmadan sonraki “ilgili kaynak” gereğini otomatik tamamlamaz. Ardından **en az dört proje hipotezi**, beklenen etkileri ve yanlışlayıcı sonuçlarıyla müdahale başlamadan kaydedilir. Birinin seçilme, diğerlerinin ertelenme gerekçesi görünür olur.

E1 yalnız hedeflenen faktörü değiştirir. Prompt-only değişimde retrieval/packet aynı kalır; retrieval değişiminde generator/prompt/scorer sabit tutulur ve yeni gerçek packet’lar saklanır. E1’in nötr veya kötü olması E2’yi gereksiz yapmaz: connected follow-up, ciddi alternatif açıklamayı ayırmak için tasarlanır ve sonucu görülmeden tahmini yazılır.

Test açılmadan hangi fixed koşulların uygulanacağı belirlenir. E2 kullanılabilir sabit bir RAG variant’ıysa final karşılaştırmaya dahil edilir. Yalnız dev açıklama kontrolü niteliğindeyse bunun gerekçesi önceden kaydedilir; testten kaçırma kararı E2’nin kötü sonucunu gizleme aracı olamaz.

### 14.3. Handoff’ta dondurulacaklar

B/NR’nin corpus/evaluation/config/prompt/model ve sıra sözleşmesi; ilk retrieval rankings, actual packets, bütün attempts ve seçilmiş responses; scorer/rubric/judgments; score/failure/category tabloları; hata ve weakness worksheet’i; call/time defteri ve research log birlikte sürümlenir.

Baseline ileride sessizce “yenilenmez”. Aynı girdiler için exact reuse varsa özgün attempt bağı korunur. Gerçek metric/gold bugfix’i bütün koşulların saklanmış çıktılarında simetrik rescore gerektirebilir; eski sürüm ve gerekçe kaybolmaz. Test çıktısından öğrenilen iyileştirme yeni keşif olarak ayrı çalışmaya aittir; aynı final test validation iddiasına geri yazılamaz.

---

## 15. Artifact manifest’i ve sıfır yeni generation ile recomputation

### 15.1. Gelecekteki dosya düzeni

Aşağıdaki yollar **önerilen proje artifact’larıdır**. Bu araştırma sırasında bu pipeline dosyaları oluşturulmamıştır.

| Artifact / önerilen yol | İçerik ve reviewer’ın kullanımı |
|---|---|
| Önceki aşamalardan corpus/source artifact’ları | Corpus manifest; seçilmiş canonical kaynak ve normalized field metinleri; source resolver, raw-line lineage/transform manifest ve document–chunk–source field mapping. Freeze manifest bu dosyaların gerçek yollarını/hash’lerini bağlar; yalnız quote/hash yeterli değildir |
| `evaluation/questions.jsonl` | Tek canonical soru kaynağı; split/category/answerability, required facts, unresolved requests, alternatives ve provenance |
| `evaluation/questions_dev.jsonl`, `questions_test.jsonl`, `evidence_annotations.jsonl` | Aynı canonical sürümden türetilen görünümler; bağımsız elle düzenlenen gold kopyaları değil |
| `evaluation/evaluation_manifest.json`, `split_manifest.json`, `scope_audits.jsonl` | Kaynak/hash, 10/20 ve category sayıları, component ayrımı, insufficiency sınırı ve QA |
| `evaluation/annotation_changes.jsonl` | Kaynak gerekçeli, tarihli eski/yeni gold ve judgment değişiklikleri |
| `evaluation/metric_spec.md`, `judgment_rubric.md` | Bu rapordaki bağlayıcı formül/eligibility ve semantic yönergenin uygulama sürümü |
| `evaluation/metric_sanity_checks.json` | Sentetik senaryolar, beklenen sonuçlar ve doğrulama durumu; gerçek evaluation data ile karışmaz |
| `evaluation/scorer_manifest.json` | Scorer/runtime sürümü, input/judgment hash’leri, rounding/N/A politikası |
| `runs/baseline_rag_dev/config.json`, `run_manifest.json` | Corpus/index/embedding/model/prompt/API/config, sıra, seed politikası, hardware, zaman ve artifact bağları |
| `runs/baseline_rag_dev/retrieval.jsonl` | Top-10 raw ranking, unrounded distance/ties, source/chunk IDs, parent/variant ve canonical spans |
| `runs/baseline_rag_dev/contexts.jsonl` | Prepack top-5, çıkarılan gruplar, token sayıları, exact final text/S-map, actual request/attempt/delivery bağı |
| `runs/baseline_rag_dev/attempts.jsonl`, `responses.jsonl` | Her raw request/response, errors/usage/finish/timing; first-completed selection, parsed content ve reused_from |
| `runs/baseline_rag_dev/judgments.jsonl` | c_j/b_l/E/U; material claims’in alan/offset’leri ve g_a/visible supporting spans; J_q bütün claim–label bağları, geçersiz/desteksizler dahil; T_a; abstention/attribution; author/tarih/rubric ve kısa gerekçe |
| `runs/baseline_rag_dev/per_question_scores.jsonl`, `failures.jsonl` | Numerator, denominator, value, reason-coded N/A/pending; teknik ve semantic failure ayrımı |
| `runs/baseline_no_retrieval_dev/…` | Aynı config/attempt/response/judgment/score/failure sözleşmesi; retrieval/packet uygulanmaz, açık N/A |
| `analysis/development_comparison.csv`, `category_breakdown.csv` | Paired A, W/T/L, coverage, bütün kategoriler ve sensitivity; her hücreden soru satırına izlenebilirlik |
| `analysis/error_cases.jsonl` | Hata konumu, raw evidence/response bağlantısı, alternatifler ve annotation kontrolü |
| `analysis/weakness_candidates.md`, `selected_weakness.md` | Bütün adaylar, gate/puan/gerekçe; seçilen tek gerçek weakness veya gerekçeli boş durum |
| `analysis/freeze_manifest.json` | Handoff’taki bütün immutable artifact sürümleri/hashes |
| `RESEARCH_LOG.md`, sonraki `REPORT.md` ve reproduction yönergesi | Kaynak→karar, zaman/çağrı, değişiklik/AI kullanım açıklaması; final bulgular, üç case, counterevidence ve kısıtlar |

NR için yapay retrieval dosyası veya boş packet’a dayanan G=0 üretilmez. Her applicable run’ın gelecekteki test/variant dizinleri aynı schema’yı kullanır; test artifacts sadece final freeze sonrası üretilir.

### 15.2. Kimlik, değişmezlik ve minimum provenance

Her metric satırı `question_id + condition_id + run_id + evaluation_version + scorer_version + judgment_version` ile çözümlenir. Provider request ID varsa eklenir; yoksa yerel attempt ID/hash bağı korunur. Modelin döndürmediği revision/token verisi uydurulmaz, `not_reported`/`unknown` olarak ayrılır.

Raw kaynak/archive/stream hash’leri, physical-line source kimliği, canonical transformation ve normalized Unicode codepoint span’leri önceki sözleşmeden gelir. Chunk ID veya S label canonical source kimliğinin yerine geçmez. Aynı S label başka packet’ta farklı source olabilir; mapping daima packet-local’dır.

Version freeze edilmiş dosya sessizce overwrite edilmez. Düzeltmeler yeni sürüm ve change record üretir. Judge kullanılmadığında judge provenance `human`; kullanılırsa model/prompt/request ve human calibration ilişkisi ayrı belirtilir. Harcanan insan annotation süresi de süre defterine girer.

### 15.3. Offline recomputation prosedürü

Reviewer’ın yeni generator veya judge çağrısı yapmadan uygulayacağı sıra:

1. Freeze manifest’ten beklenen soru/koşul satırlarını ve bütün input/judgment hash’lerini doğrula; version mismatch varsa dur.
2. Canonical gold, retrieval, actual packet/request, seçilmiş raw response ve tamamlanmış judgment dosyalarını yükle; eligibility ve source/span/S-map bağlarını doğrula.
3. Saklanmış anlamsal kararlardan H/C/D, A, G, V/CC/CP ve davranış ölçütlerinin numerator/denominator’larını tanımlı formüllerle üret. Eksik semantic label’ı yeni bir modelle doldurma.
4. N/A/pending/failure nedenlerini ve planned/attempted/usable/scored sayılarını çıkar; paired question set’lerini birebir eşleştir.
5. Overall/category mean, raw W/T/L, regressions ve group-drop sensitivity’yi yeniden hesapla; raporlanan tablolarla rounding öncesi karşılaştır.
6. Uyuşmazlık varsa etkilenen satır/hash/formül/judgment sürümünü göster. Rapor görüntüsünün yuvarlama toleransı hesap seviyesinde skor değiştirme izni değildir.

Bu yolun generation çağrısı **0**, judge çağrısı **0**, yeniden embedding/index kurma gereksinimi **0**’dır. Source/span aritmetiği için gerekli frozen metin ve provenance artifact’ları erişilebilir olmalıdır.

**Recomputability ile bağımsız semantic reproduction farklıdır:** Aynı kaydedilmiş insan yargılarından aynı arithmetic sonucu üretmek mümkündür. Başka insanın paraphrase/claim sınırına aynı yargıyı vereceği bununla kanıtlanmaz; bu ayrı annotation reliability çalışmasıdır. Pipeline’ın temiz ortamda yeniden çalıştırılması da yeni hosted model çıktılarının byte-identical olacağı garantisi vermez. Assessment tesliminde ikisi ayrı reproduction komutu/yönergesi olarak açıklanmalıdır.

---

## 16. Risk kaydı ve toplam sekiz saatlik bütçe

### 16.1. Önceliklendirilmiş maddi riskler

Öncelikler bu proje için tasarım yargısıdır: **P0**, ölçüm/seçim geçerliliğini veya yeniden hesaplamayı bloke eden kusur; **P1**, süre, erişim veya yorum açısından aktif yönetilecek risk. P0 bulunan etkilenen kayıt/karar, kusur çözülmeden geçerli diye dondurulmaz.

| Öncelik | Risk | Sonucu | Önlem / durdurma ölçütü |
|---|---|---|---|
| P0 | Eksik qrels veya yanlış sufficient set | Doğru retrieval’ın haksız 0 alması | Registered coverage adı; source QA; gerçek annotation kusuruna formal symmetric amendment; outcome-based pooling kapalı |
| P0 | Source/chunk/prefix/variant karışması | Görünmeyen metadata’ya veya yanlış ürüne kredi | Canonical field/span ve parent kontrolü; R05/R06/R09 sanity gate |
| P0 | Kısmi veya conflicting gold | A/UAR’ın anlamsızlaşması | Required facts/unresolved ayrımı; source justification; pending iken ilgili final score yok |
| P1 | İnsan annotation yükünün küçümsenmesi | Hızlı ve tutarsız yargılar | Her cevabı ilk inceleme; kritik ikinci kontrol; joint ve insufficiency pilot süre ölçümü |
| P0 | NR’nin dünya bilgisiyle corpus erişimini karıştırma | Adil olmayan grounding veya correctness | Ortak verified-task A; NR context metrics N/A; external_unverified yanlışlık değildir |
| P0 | Zero-claim abstention veya teknik hataya grounding kredisi | Modelin kaçınarak G’yi şişirmesi | Reason-coded N/A, delivery-aware A, CAR ayrı |
| P0 | Missing/failed koşulları gizleme | Yapay başarı ve eşleşme kaybı | Planlı matris, raw attempt defteri, conditional ve delivery sonuçlarını birlikte gösterme |
| P0 | Dev/test sızıntısı veya sonuçla soru değiştirme | Seçim ve final validation aynı veriye dayanır | Frozen group split; semantic test erişimi kapalı; invalid test sonrası minimum ihlali açık |
| P1 | Çok küçük örneklem ve çoklu metric seçimi | Aşırı significance/üstünlük iddiası | Önceden metric freeze; ham sayılar, bütün kategoriler, paired/sensitivity |
| P1 | Provider kota/latency/update | Eksik çalışma veya koşullar arası drift | Hesapta quota doğrulaması; dengeli sıra; timestamps/model metadata; simetrik policy |
| P0 | Scorer/rubric drift ve judgment overwrite | Sonuç yeniden hesaplanamaz | Ayrı version/hash, append-only amendment, bütün koşullarda rescore |
| P0 | “Kolay iyileşir” diye weakness seçimi | Açıklama gücü olmayan deney | Hard gates + %30/25/20/15/10 rubrik; counterevidence ve serious alternative |
| P1 | Sekiz saat içinde veri/index/iki deney/final QA’nın yetişmemesi | Assessment minimumlarının eksik kalması | Erken throughput ölçümü; optional kapsamı çıkar; minimumları azaltmadan incomplete bildir |
| P0 | Raw cevap/cache bağının yanlış kurulması | Başka girdinin cevabını aynı koşul sayma | Exact request/config/packet/provenance hash ve reused_from; trial/attempt ayrımı |


### 16.2. Önerilen 480 dakikalık toplam plan

Bu tablo yalnız Aşama 6–7’ye ayrılmış sekiz saat değildir; **assessment’ın tamamını** kapsayan, gelecekte ölçülmesi gereken zaman planıdır. Araştırma raporlarının hazırlanmış olması karar maliyetini azaltabilir, fakat implementation/annotation sürelerinin gerçekleştiği anlamına gelmez.

| İş paketi | Dakika | Çıkış / kontrol |
|---|---:|---|
| Ortam, erişim ve çalışma planı | 15 | Pin/config, API teknik erişimi, zaman/çağrı defteri |
| Veri seçimi, join ve provenance | 60 | ≥25.000 eligible review + metadata; fixed corpus ve manifest |
| Representation, embedding ve exact retrieval/index | 40 | Önceki baseline sözleşmesi; throughput ve kaynak kontrolü |
| Generation/JSON/citation/NR entegrasyonu | 25 | Sabit RAG/NR prompt, gerçek request/response kayıt yolu |
| Aşama 5: 30 kabul edilmiş soru, gold ve source QA | 120 | 10/20 group split; kategori/answerability; bütün source doğrulamaları |
| Aşama 6: scorer/metric integration ve sentetik validity | 25 | Formül/contract freeze ve sanity gates |
| Aşama 7: 20 dev cevap, scoring, hata ve weakness seçimi | 35 | Tam paired baseline ve gerekçeli seçim/durum |
| İlgili kaynaklar, ≥4 hipotez, E1 ve connected E2 | 50 | Müdahale öncesi tahminler; iki kontrollü dev çalışma ve analiz |
| Fixed final test, semantic QA, cases, rapor ve offline ZIP | 95 | ≥20 test soru; uygulanabilir koşullar; üç case, counterevidence, recomputation |
| Beklenmeyen iş / düzeltme rezervi | 15 | Görünür teknik/annotation tamponu |
| **Toplam** | **480** | **8 saat** |

Önceki toplam planda setup+data+retrieval+generation 185 dakikaydı; burada hazırlanmış kararlar varsayımıyla **140 dakikaya** sıkıştırılır. Metric/dev/experiment işleri 80’den **110 dakikaya**, final işler 80’den **95 dakikaya** çıkarılır. Aşama 5’in 120 dakikası ve 15 dakikalık tampon korunur. Bu açık yeniden dağıtım bir ölçüm sonucu veya süre garantisi değildir.

Aşama 7 için yaklaşık 5 dakika run/log tamamlama, 20 dakika ilk scoring ve kritik kontrol, 6 dakika error tracing, 4 dakika seçim hedeflenebilir. Gerçek API beklemesi bu süreye dahildir. Final 95 dakikanın **en az 60 dakikası semantic scoring/QC** için ayrılır: 60–80 test response varsa cevap başına yaklaşık **60–45 saniye** demektir. Çoklu claim ve citation kontrolü için iyimserdir; dev’de yalnız kolay metadata değil, joint ve insufficient cevapların gerçek inceleme süresi ölçülmelidir.

Veri/embedding throughput, gold annotation viewer ve provider kotası teknik pilotta yeterli çıkmazsa bu çizelge uygulanabilir sayılmaz. E1/E2’nin her ikisi yeniden embedding gibi pahalı işler gerektiriyorsa kalan süre için özellikle kontrol edilir. Bütçenin darlığı, gözlenmemiş “ucuz” bir weakness seçme gerekçesi değildir.

### 16.3. Minimum ve isteğe bağlı kapsam

**Korunacak minimum:** Corpus ve QA; 30 kabul edilmiş/10 dev/20 test; üç primary kalite boyutu; 20 baseline dev kaydı; gerçek weakness ve ≥3 ilgili kaynak/≥4 ön hipotez; E1+connected E2; uygulanabilir fixed final koşullar; ham başarısızlıklar, üç vaka ve counterevidence incelemesi (varsa örnekleri, yoksa bulunmadığı), bütün skorların saved outputs’tan yeniden hesaplanması.

**İlk çıkarılacak optional işler:** LLM judge/framework kurulumu, confidence threshold grid’i, ANN/hybrid/reranker karşılaştırmaları, çoklu stochastic trial, dashboard, birkaç weakness’i birden iyileştirme, sonradan relevance pooling ve ekstra metric liderlik tablosu.

Kalan zorunlu iş, kalan zaman veya çağrı bütçesini aşıyorsa “hepsi tamamlandı” yerine hangi gereğin eksik kaldığı, harcanan zaman/çağrı ve somut neden yazılır. Sonuç kötü diye E2’yi testten çıkarmak veya soru sayısını azaltmak, maliyet optimizasyonu değildir.


---

## 17. Nihai karar matrisi

Karar öncelikleri kullanıcının önerdiği gibi korunmuştur: **AIMultiple uyumu %25, ölçülen kavramın geçerliliği %25, reproducibility/auditability %20, fairness/leakage önleme %20, zaman/API verimliliği %10.** Bunlar Bölüm 13’teki weakness seçimi ağırlıklarından ayrı bir karar çerçevesidir. Alternatiflere ölçülmemiş performans sayıları atanmadı.

Aşağıdaki “güven”, tasarımın gerekçesine ilişkindir; gerçek Amazon baseline başarısına ilişkin ölçüm veya olasılık değildir.

| Karar | Önerilen tek yaklaşım | Alternatifler | Gerekçe ve kaynak | Güven | Gereken doğrulama |
|---|---|---|---|---|---|
| Değerlendirme grain’i | Question → required facts → canonical evidence spans → actual packet → claims | Yalnız chunk ID veya cevap string’i | Joint evidence ve provenance ayrımı; [KILT](https://aclanthology.org/2021.naacl-main.200/) + önceki source sözleşmesi | Yüksek | ID/field/span/hash zinciri |
| Primary retrieval | Registered All-Required-Evidence Hit@5 | HitRate, MRR, nDCG, klasik recall | Kayıtlı yeterli birleşimin tamamı gerekir; [incomplete judgments](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) sınırı açık | Yüksek, göreve bağlı | Alternatif iç AND/dış OR, partial ve N/A tests |
| Retrieval diagnostics | Best-Set Coverage@5 + Delivered Evidence Hit | Type coverage, başka cutoff’lar | Kısmi kanıt ve packing kaybı ayrı; [Sufficient Context](https://arxiv.org/abs/2411.06037v3) ile kavramsal uyum | Yüksek | Actual delivery bağı; registered vs alternatif yeterlilik |
| Primary answer | Delivery-aware A; saved fact/scope judgments’ından 0/0,5/1 | EM/F1, embedding similarity, judge tek skoru | Kısa görevde gerekli olgular ve material error; [FActScore](https://aclanthology.org/2023.emnlp-main.741/) atomik inceleme motivasyonu | Orta–yüksek | Paraphrase, E/U, partial ve NR simetrisi |
| Primary grounding | Material claims üzerinde strict visible-context support G | Citation varlığı, noncontradiction-only, otomatik NLI | Metinde tam destek; [AIS](https://aclanthology.org/2023.cl-4.2/) ve [RAGAS](https://aclanthology.org/2024.eacl-demo.16/) boyut ayrımı | Orta–yüksek | Claim granularity, source type, zero-claim ve second review |
| Citation diagnostics | V + supported coverage CC + minimal-set contribution CP | Yalnız ID validity veya her kaynağa tekil entailment zorunluluğu | Çoklu ve alternatif destek; [ALCE](https://aclanthology.org/2023.emnlp-main.398/) üzerine açık proje uyarlaması | Orta | Claim–label bağları, redundant support ve orphan citations |
| Abstention | CAR/FA-corpus/UAR; RAG FA-context tanısı | Salt refusal oranı; learned confidence threshold | Uygun kaçınma ve cevapsızlık ayrımı; [UAEval4RAG](https://aclanthology.org/2025.acl-long.415/) | Yüksek tanım, düşük örneklem | 1/3, 9/17, 2/4 plan paydaları; observed text |
| Scorer stack | Python 3.12 stdlib + kaydedilmiş insan yargıları; default judge 0 | ir_measures/ranx/Ragas/DeepEval + özel katman | Ek framework exact özel sözleşmeyi kaldırmaz; Bölüm 2.4 resmî sürüm/lisansları | Yüksek auditability; süre belirsiz | Sentetik suite; tam semantic review süresi |
| Aggregation | Question-macro ve bütün kategoriler; raw kapsam | Yalnız pooled claims veya kazanan kategori | Soruların ağırlığı ve N/A paydaları açık; [TREC](https://trec.nist.gov/howto.html) evaluation birimi yaklaşımı | Yüksek | Metric-bazlı eligibility ve missing ledger |
| Karşılaştırma / uncertainty | Paired A, W/T/L, regresyon ve group-drop sensitivity; formal CI yok | Unpaired test, otomatik bootstrap/p-value | Küçük amaçlı setin sınırı; [Dror](https://aclanthology.org/P18-1128/) | Yüksek betimleyici kullanım | Aynı Q IDs, closed status, sensitivity arithmetic |
| Generator fairness | Aynı Gemini ID/API/config; meşru RAG/NR bilgi talimatları; 5/5 sıra | Literal prompt eşitleme, NR’ye boş RAG talimatı | Farklı bilgi erişimi açık; [resmî model belgeleri](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash) | Orta–yüksek | Exact payload ve provider metadata; quota |
| Weakness seçimi | Hard gates + %30/25/20/15/10 rubric; gerçek dev izi | En düşük aggregate veya en kolay müdahale | [Assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) gözlenen zayıflıktan araştırma ister | Yüksek süreç, sonuç henüz yok | Tamamlanan dev izleri, counterevidence, uygulanabilir takip |
| Reproduction | Frozen outputs + judgments ile offline metric recomputation | Her rapor için yeni generator/judge çağrısı | Assessment’ın sıfır yeni üretimle recomputation şartı | Yüksek | Clean-environment aritmetik replay ve hash doğrulaması |
| Sekiz saat | 480 dakikalık şartlı plan; optional önce çıkarılır | Minimum QA/soru/deney kesintisi | Assessment minimumları ve ölçülmesi gereken throughput | **Orta–düşük süre güveni** | Veri, annotation, API ve E1/E2 süre pilotu |

---

## 18. Şimdi kararlaştırılacaklar ve sonraya bırakılacaklar

| Aşama / zaman | Yapılacak | Geçiş koşulu |
|---|---|---|
| **Scoring öncesinde karar** | Grain, H/C/D, A/G/citation/abstention, hard/soft contract, N/A, paired aggregation, rubrik, retry/cache, sıra ve artifact sürümleri | Tek metric spec ve protokol; çelişkili alternatif kalmaması |
| **Sentetik doğrulama** | Karşıt evidence/citation/abstention/missing senaryoları; parser ve hash/span gates | Beklenen bütün kritik değer ve durdurmalar geçmeli |
| **Dev baseline yürütme** | 10 aynı soruda 20 koşul kaydı; retrieval/packet/attempt/response/judgments ve bütün category sonuçları | Planlı kayıtlar kapanmış; uygulanabilir yargılar bitmiş; coverage açıklanmış |
| **Yalnız gözlenen dev hatalarından seçim** | Gate ve puanlama; gerçek trace, alternative ve counterexample; bir weakness veya gerekçeli boş durum | Gold/semantic belirsizlik yok; test kullanılmamış |
| **Sonraki hipotez/deney aşaması** | İlgili ≥3 kaynak, ≥4 ön hipotez, seçilen E1, ön tahminli connected E2 | Baseline sabit; her deney tahmini çıktısından önce kayıtlı |
| **Held-out final testten önce** | B/NR ve uygulanabilir fixed variant listesi, config/metric/gold freeze; rapor kapsamını kilitle | Test, seçenek seçmek için açılmamış olmalı |
| **Final test ve raporlama** | En az 20 geçerli test sorusu; bütün fixed koşullar; ham fark/regresyon/failure, üç case, counterevidence ve limitations | Sonuçtan öğrenilen yeni tuning aynı final validation’a geri sokulmaz |

Bu araştırma çıktısı ilk satırın kararlarını ve ikinci satırın beklenen kontrollerini tanımlar. Gerçek scorer, soru/gold, baseline, weakness ve deney artifact’larının oluştuğunu iddia etmez.

---

## 19. Implementation-readiness: sıralı stop/go checklist

Kutular gelecekte uygulanacak kabul kontrolleridir; bu raporda yapılmış deney işaretleri değildir.

1. **Girdiler — STOP:** Yetkili assessment ve önceki kararlar erişilebilir; actual corpus/evaluation manifest yoksa önce bu artifact’lar tamamlanmalı. En az 25.000 eligible review ve metadata/provenance doğrulanmadan baseline’a geçme.
2. **Split/gold — STOP:** 30 geçerli soru, 10/20 ayrımı, kategori/answerability ve component/source QA; bütün joint sorularda gerçekten gerekli M+R. Source-scope belirsizken model hatası puanlama.
3. **Spec — GO:** Bölüm 8.6’daki tek metrik tablosu, formüller, response contract, N/A ve versioning uygulama için yeterince açık.
4. **Scorer validity — STOP:** R01–R12/S01–S15’in kritik expected sonuçları geçmeden gerçek skor üretme; NR N/A ve doğru cevap/yanlış citation ayrımı zorunlu.
5. **Fairness freeze — STOP:** Exact model/API/config, prompt, k/packing, sıra, retry/cache ve hesap kotası kontrol edilmeden 20 dev kaydını başlatma.
6. **Dev traces — STOP:** Question–condition matrisi, her attempt ve gerçek submitted packet bağı eksiksiz görünür olmalı. Terminal failure korunur; kaliteli cevap bulmak için yeniden üretim yok.
7. **Judgments — STOP:** Kullanılabilir cevapların gerekli semantic yargıları ve ikinci incelemeleri tamamlanmalı. Pending yalnız ilgili metric’i bekletir; genel analiz eksikliği açık kalır.
8. **Karşılaştırma — GO koşulu:** Kapanmış bütün planlı kayıtlar, delivery-aware A, semantic coverage, kategori/paired farklar, regressions ve sensitivity birlikte okunabilir. Terminal arıza tam semantic coverage iddiası vermez.
9. **Weakness — STOP/GO:** Eligibility geçen gerçek dev vaka varsa sınırlı kanıtıyla bir seçim dondur; technical coverage ve confound’ları kaydet. Uygun gözlem yoksa null durumunda dur; testte hata arama.
10. **Handoff — STOP:** Baseline/metric/gold/outputs sabitlenmeden ve sonraki ≥4 hipotez yazılmadan müdahale yapma. E2 tahmini E2 çıktısından önce gelmeli.
11. **Final test — STOP:** Deney ve uygulanabilir variant tercihleri sabitlenmeden test sonuçlarını üretme/inceleme. Geçerli test sayısı 20’nin altındaysa minimum karşılanmış sayılmaz.
12. **Teslim — GO koşulu:** Bildirilen skorlar frozen artifacts ve saved judgments’tan yeni generation/judge çağrısı olmadan yeniden hesaplanabilir; bütün başarısız/eksik işler, süre/çağrı, üç case, counterevidence ve AI kullanım açıklaması teslimde görünür.

**Raporun mevcut bitiş durumu:** Aşama 6 için tek ölçüm şartnamesi ve Aşama 7 için önceden ilan edilmiş dev karşılaştırma/seçim süreci hazırdır. Gerçek baseline bulgusu, seçilmiş zayıflık, dört proje hipotezi veya test doğrulaması henüz yoktur; bunlar yukarıdaki sırada yürütülecek işlerin çıktılarıdır.





