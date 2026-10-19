# AIMultiple RAG Assessment — Aşama 5 Araştırma ve Karar Raporu
## Evaluation Dataset Design, Annotation, Validation & Freeze

**Araştırma tarihi:** 19 Ekim 2026  
**Dil:** Türkçe; gerekli English technical terms korunmuştur.  
**Teslim türü:** Daha sonraki uygulamaya yönelik araştırma ve karar şartnamesi.  
**Durum:** Gerçek evaluation soruları, kaynak anotasyonları ve deney sonuçları henüz bu çalışma kapsamında üretilmedi.

Bu rapor, verilen Aşama 5 promptunu uygular. Özgün assessment doğrudan okunmuş, önceki Aşama 1–4 raporlarıyla uyum kontrol edilmiş ve birincil kaynaklar canlı olarak incelenmiştir. Buradaki sayımlar **önerilen tasarımın sayımlarıdır**; kullanıcının gerçek corpus’unda doğrulanmış coverage, örnek soru veya başarı ölçümü değildir. JSON örnekleri bütünüyle sentetiktir. Corpus indirme/inceleme, özel implementation testi, repository değişikliği, embedding, RAG çalıştırma ve generative model çağrısı yapılmamıştır.

---

## 1. Yönetici özeti

### 1.1. Seçilen yol

**Elle, evidence-first hazırlanmış 30 kabul edilmiş soru oluştur: 10 development, 20 final test.** Beş birincil kategori kullan; review + metadata gereksinimine özellikle yer ver. Her soru için atomik `required_facts`, doğrulanmış canonical kaynak span’ları ve gerekiyorsa alternatif yeterli kanıt kümeleri kaydet. Soruları yazmadan önce ürün/kaynak gruplarını deterministik biçimde dev/test aday havuzlarına ayır; gold ve soru dosyalarını tuning öncesinde dondur.

| Karar | Seçilen uygulama şartnamesi |
|---|---|
| Final soru sayısı | **30**: 10 dev + 20 test |
| Hazırlık tamponu | QA reddi için gerektiğinde **en fazla 6 ek tam soru adayı**; 36 aday üst planı, 36 puanlanacak soru anlamına gelmez |
| Birincil kategoriler | Metadata lookup; single-review lookup; review + metadata; multi-review synthesis; evidence limits |
| Evidence limits dağılımı | 4 fully insufficient + 2 partially answerable; altısına birden “abstention sorusu” denmez |
| Kaynak seçimi | Gerçek frozen corpus üzerinde product-first, deterministik aday sırası; model performansıyla aday seçimi yok |
| Split | `parent_asin` temelli gruplar, önceden bilinen anlamlı kaynak kopyaları/alias bağlantıları, kategori kotaları |
| Grup başına final soru | **Bir**; finalde 10 dev ve 20 test grubu hedefi |
| Gold’un temel birimi | Kalıcı source kimliğine bağlı **field + normalized span + exact quote** |
| Yeterlilik | Evidence ID’leri üzerinde alternatif yeterli kümeler: dış liste OR, iç liste AND |
| İki kaynak türü gerekliliği | Bütün uygun metadata-only ve review-only kapsamlarıyla insan denetimi; yalnız ürün başlığı katkısı yeterli değil |
| Insufficient etiketi | Belirli ürün/variant ve frozen corpus kapsamındaki bütün ilgili canonical kayıtların denetimi |
| Annotation | Her soruda kaynak kontrolü + ilk gold gizlenerek ikinci okuma |
| Judge | Minimum planda yeni LLM judge yok; sonraki cevap judgments’ı insan tarafından kaydedilir |
| Hazırlık süresi | Hazır kaynak görüntüleme akışı ve kısa sorular varsayımıyla **120 dakika hedef**; pilotla doğrulanmalı |
| Deney seçimi | Gerçek dev sonuçlarına bırakılır; burada final hipotez veya E1/E2 müdahalesi seçilmez |

Bu seçim, büyük bir benchmark kurmaktan çok küçük bir araştırmanın açıklanabilirliğine yatırım yapar. Otuz soruda yanlış bir gold veya eksik bir negatif denetim, ek birkaç sorunun getireceği çeşitlilikten daha fazla zarar verebilir. Tam 30 seçiminin bedeli de açıktır: final testten sonra geçersiz bir öğe bulunursa 20 geçerli test sorusu şartının altına düşülebilir. Bu nedenle tampon adaylar **freeze öncesi** kullanılır ve bütün final sorular semantik QA’dan geçer.

### 1.2. Assessment şartı ile öneri arasındaki sınır

[Özgün AIMultiple assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing), bu araştırmada erişilen metninde aşağıdaki yükümlülükleri içeriyor. Ek bir assessment PDF’i verilmediğinden PDF–canlı belge karşılaştırması yapılmadı; erişim sonucunda sabit bir document revision ID’si elde edilmedi.

| Assessment’ın gerektirdiği | Bu raporun ek mühendislik tercihi |
|---|---|
| En az 25.000 kaynak review ve mevcut eşleşen metadata | Aşama 2’nin kayıt kimliği, dedup ve corpus manifest sözleşmesini sürdürmek |
| En az 30 soru; önemli kategoriler; iki kaynak türünü gerektiren sorular | Tam 30 final, beş kategori ve sekiz tam cevaplanabilir joint soru |
| En az 10 dev / 20 test; tuning öncesi split | Grupları **soru yazmadan önce** ayırmak; bir final soru/grup |
| Expected answer/behavior ve supporting source evidence | Atomik facts, span adresleri, alternatif sufficient sets ve corpus-scope audit |
| Soruların nasıl üretildiğini ve kontrol edildiğini açıklamak | Her soruda iki geçiş; tek kişi varsa açıkça `blind_self_review` |
| Retrieval, answer quality ve grounding boyutları | Bu boyutlar için ayrı etiketler; tek belirsiz başarı puanı üretmemek |
| Aynı frozen corpus ve tekrar hesaplanabilir kayıtlar | Tek canonical annotation kaydı, sürümlü türetilmiş görünümler, per-claim judgments |
| Dev zayıflığı, müdahaleden önce dört hipotez, iki bağlantılı deney | Soru setini bir müdahaleyi kayırmadan kurmak; case-selection ilkesini önceden belirlemek |
| Sekiz saatlik toplam çalışma | Aşama 5’e 120 dakika ayıran, toplamı 480 dakika olan revize plan |

Kaynak: [AIMultiple assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing). Exact kategori sayıları, hash algoritması, negatif audit büyüklük sınırı ve dakika tahminleri assessment metninden veya bir makalenin optimum sonucundan çıkmıyor; bu çalışma için öneriliyor.

### 1.3. Önceki aşamalardan korunan ve düzeltilenler

Referans alınan önceki çıktılar: [Aşama 1 raporu](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage1-research-report-tr.md), [Aşama 2 raporu](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage2-data-research-report-tr.md), [Aşama 3–4 bütünleşik raporu](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage3-4-integrated-research-report-tr.md). Bunlar uygulanmış ve başarılı olduğu gösterilmiş sistem sonuçları olarak ele alınmıyor.

- **Aşama 2:** Eşleştirme `parent_asin` ile; variant `asin` ayrı. Metadata’nın 0/1/çoklu eşleşmesi ve çatışması korunur. Kaynak kimliği, decompressed stream hash’i ve fiziksel satıra dayanır. Gold, index’e eklenmez.
- **Aşama 3:** Review ve metadata ayrı kaynaklar. Uygun review’lerdeki küçük metadata title prefix’i zaten başlangıç tasarımında vardır. Bu prefix, metadata’nın görünmeyen özelliklerine erişim sağlamaz.
- **Aşama 3–4:** Önerilen candidate depth 10, seçilen chunk grubu sayısı 5 ve ardından packing ayrımı korunur. Canonical source/span gold, bu retrieval parametrelerine bağlanmaz.
- **Aşama 4:** Aynı generator ile RAG ve no-retrieval karşılaştırılır. `answer`, `answer_status`, `citations`, `limitation` sözleşmesi; RAG’da inline kaynak etiketleri ve NR’de boş citation listesi korunur. İngilizce cevap/soru akışı korunur.
- **Düzeltme:** Önceki 70 dakikalık evaluation hazırlığı tahmini, burada istenen tam kaynak denetimi ve ikinci okuma için iyimserdir. Bölüm 12’de 120 dakikalık koşullu hedefe çıkarılır.
- **Düzeltme:** Beş eşit kategori veya otomatik LLM soru üretimi başlangıç varsayımı değildir. Ürün bazında split de zorunlu assessment maddesi olarak gösterilmez; alternatiflerle karşılaştırılıp seçilir.

**Henüz doğrulanması gerekenler:** Gerçek corpus fingerprint’i, uygun kaynak sayıları, kategori başına aday kapasitesi, variant doğruluğu, tam audit süresi ve bütün final gold’lar. Önceki raporların bulunması bu kapıların geçildiği anlamına gelmez.

---

## 2. Araştırma temeli

### 2.1. Kanıt statüsünü okuma kılavuzu

Rapordaki **doğrulanmış bulgu**, birincil kaynağın incelenen çalışmada bildirdiği sonuç veya resmî dokümanın tanımıdır. **Karar/çıkarım**, bunun bu assessment’a uygulanması için önerdiğim yöntemdir. **Varsayım**, gerçek corpus veya uygulama üzerinde henüz kontrol edilmemiş koşuldur. **Doğrulanacak**, ileride gerçek kayıtlarla kapatılması gereken acceptance gate’tir.

Araştırma, ilgili birincil yayınlar ve resmî belgeler üzerinden hedefli bir taramadır; bütün 2025–2026 yayınlarının sistematik incelemesi olduğu iddia edilmez. Güncel yayınların yöntemlerinden yararlanılır; makalelerdeki model sıralamaları veya hata yüzdeleri Amazon corpus’una taşınmaz.

### 2.2. Temel kaynaklar ve bu göreve aktarımı

| Birincil kaynak | Doğrulanan katkı | Bu assessment için kullanım ve sınır |
|---|---|---|
| [TREC — How to TREC](https://trec.nist.gov/howto.html) | Topics, corpus, relevance judgments ve farklı run’ların üst sonuçlarından pooling yaklaşımı | Sorudan bağımsız kaynak kimliği ve açık qrels. Tek dense baseline’ın sonuçlarıyla oluşturulan dar gold’un tamamlanmış olduğunu varsayma |
| [Buckley & Voorhees — Retrieval Evaluation with Incomplete Information, SIGIR 2004](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) | Eksik relevance judgments, geleneksel retrieval ölçümlerinin yorumunu bozabilir | Kayıtlı kanıt coverage’ı ile exhaustive Recall’ı ayır; yeni bir metric kurmak eksik gold’u kendiliğinden düzeltmez |
| [Buckley ve ark. — Bias and the Limits of Pooling for Large Collections, 2007](https://www.nist.gov/publications/bias-and-limits-pooling-large-collections) | İncelenen büyük koleksiyonlarda yetersiz pool, belirli ilgili belgeleri kayırabilir | Alternatif desteklerin unjudged kalmasını görünür tut; burada bias büyüklüğünün ölçüldüğünü söyleme |
| [BEIR, NeurIPS Datasets and Benchmarks 2021](https://arxiv.org/abs/2104.08663v4) | Farklı retrieval görevleri ve domain’leri üzerinden değerlendirme | Sadece tek lookup türü yerine farklı evidence ihtiyaçları. Beş kategori veya 30 soru sayısını BEIR doğrulamıyor |
| [KILT, NAACL 2021](https://aclanthology.org/2021.naacl-main.200/) | Ortak kaynak snapshot’ı üzerinde cevap ve provenance değerlendirmesi | Sabit corpus, kalıcı source kimliği ve answer/provenance ayrımı. Önerilen JSONL şeması KILT’nin aynısı değil |
| [RAGAs, EACL 2024](https://aclanthology.org/2024.eacl-demo.16/) | Retrieval context, kaynakların faithful kullanımı ve generation kalitesi ayrı boyutlar | Üç boyut için etiket hazırlığı. Reference-free yöntem, assessment’ın gold answer/evidence şartını kaldırmaz |
| [Ragas — Context Recall](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/) ve [Faithfulness](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/) | Güncel belgelerde LLM reference-claim recall ile ID-based recall farklı yöntemler; faithfulness retrieved context’e göre tanımlı | Metric isimlerini dikkatle kullan. Bu rapor Ragas kurulumu veya API sürümü seçmiyor |
| [ALCE — Enabling Large Language Models to Generate Text with Citations, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.398/) | Cevap doğruluğu ve citation kalitesi ayrı değerlendirilir | Geçerli source label ile semantik destek ayrılır; otomatik NLI evaluator kurmak zorunlu değil |
| [AIS — Measuring Attribution in Natural Language Generation Models, CL 2023](https://aclanthology.org/2023.cl-4.2/) | Üretilmiş ifadenin belirli bir kaynağa atfedilebilirliğini değerlendiren çerçeve | Bir review’un ne söylediği ile dünyada neyin doğru olduğu ayrılır; görünür kanıt üzerinden claim kontrolü |
| [SQuAD 2.0 — Know What You Don’t Know, ACL 2018](https://aclanthology.org/P18-2124/) | Makul görünen fakat verilen paragrafta desteklenmeyen sorular, abstention değerlendirmesini zorlaştırır | Negatifler konuya uygun olsun. Paragrafta yokluk, bütün corpus’ta yokluğun kanıtı değildir |
| [Selective Question Answering under Domain Shift, ACL 2020](https://aclanthology.org/2020.acl-main.503/) | Yanıt verme kapsamı ile doğruluk birlikte incelenir; domain shift önemlidir | “Çok abstain ediyor” tek başına başarı değildir. Yeni calibrator veya confidence threshold burada seçilmez |
| [Question and Answer Test-Train Overlap in Open-Domain QA Datasets, EACL 2021](https://aclanthology.org/2021.eacl-main.86/) | Near-duplicate sorular ve tekrar eden cevap ilişkileri aggregate değerlendirmeyi etkileyebilir | Ürün, kanıt ve soru anlamı birlikte kontrol edilir. Yayındaki oranlar bu veri setinin oranları değildir |

### 2.3. 2025–2026 araştırması neyi değiştiriyor?

| Çalışma / doğrulanan tarih | İlgili bulgu veya yöntem | Alınan karar; aktarılmayan kısım |
|---|---|---|
| [RAGBench, incelenen v2: 16 Ocak 2025](https://arxiv.org/abs/2407.11005v2); [tam metin `3.4](https://arxiv.org/html/2407.11005v2) | Relevance, utilization, completeness ve adherence ayrımları; GPT-4 ile annotation ve sınırlı human-alignment kontrolleri | Span/claim ayrımını kullan. **Tamamı insan gold’u olan benchmark** diye tanıtma; aynı annotator pipeline’ını kurma |
| [Sufficient Context, incelenen v3: 23 Nisan 2025](https://arxiv.org/html/2411.06037v3) | Context’in bir cevap vermeye yeterliliği ile belirli bir cevabın desteklenmesi ayrı sorulardır | Corpus answerability, retrieved evidence ve final packet sufficiency ayrı etiketler. Makalenin inference-time sufficiency tanımı, bizim negatif corpus audit’imiz değildir |
| [FaithBench, NAACL Nisan 2025](https://aclanthology.org/2025.naacl-short.38/) | İnsan gold’u içeren, hallucination detector’ların anlaşamadığı zor özet örneklerini değerlendiren benchmark | İnsan kaynağa geri dönerek kontrol etmeli. Zor örnek seçiminin hata oranlarını bütün RAG kullanımına genelleme |
| [UAEval4RAG — Unanswerability Evaluation for RAG, ACL Temmuz 2025](https://aclanthology.org/2025.acl-long.415/) | Unanswerability türleri ile unanswered/acceptable davranış ayrımı | Full insufficient ve partial davranışları ayır. Otomatik sentez ve modelle doğrulama zorunlu değil |
| [Can we Evaluate RAGs with Synthetic Data?, v2: 21 Ekim 2025](https://arxiv.org/abs/2508.11758v2) | İncelenen dört veri kümesinde synthetic evaluation, retriever konfigürasyonu sıralamalarında generator karşılaştırmalarına göre daha tutarlı aktarım gösterebiliyor | Sentetik veri tümden reddedilmez; doğal görev uyumu ve gerçek kaynak doğrulaması aranır. Çalışma bu 30 sorunun annotation süresini kanıtlamaz |
| [CRUMQs, ECIR 2026; v3: 14 Ocak 2026](https://arxiv.org/abs/2510.11956v3); [yöntem](https://arxiv.org/html/2510.11956v3) | Kaynak gerekliliği, shortcuts ve partial/unanswerable multi-source sorulara odaklanır; Step IV top-10 retrieval + LLM kontrolü kullanır | Kaynak türünü kaldırma denetimini güçlendir. **Top-10’da destek bulunmamasını corpus yokluğu ispatı olarak alma**; dış kaynak ekleyip corpus’u değiştirme |
| [SeedRG — Generating Leakage-Free Benchmarks for Robust RAG Evaluation, 9 Mayıs 2026](https://arxiv.org/abs/2605.08838v1) | Entity replacement ve no-retrieval ile cevaplanabilen örnekleri filtreleme yaklaşımı | Parametric memory ayrı confound olarak raporlanır. Bu assessment’ta gerçek varlıklar değiştirilmez ve NR’nin doğru bildiği sorular silinmez. Kaynak arXiv preprint olarak ele alınır |
| [Test of Time, ACL Temmuz 2026](https://aclanthology.org/2026.acl-long.1693/) | Aynı kaynak materyalinden farklı soru üretim biçimleri, zamansal contamination sinyalini değiştirebilir | Soru yaratma geçmişini sakla; paraphrase yapmayı contamination temizliği kanıtı sayma |
| [Q-CARE, v3: 31 Ağustos 2026](https://arxiv.org/abs/2608.11238v3) | Soru gereksinimlerini ve cevap atomic claim’lerini ayıran coverage/verifiability yaklaşımı; arXiv sayfasında COLM 2026 kabul bilgisi var | `required_facts` ile cevap claim judgments’ını ayrı tut. Reference-free framework’ü burada kurmak veya gold yerine kullanmak gerekmiyor |
| [Judging LLM-as-a-Judge: Concerning Rubric Artifacts…, 31 Ağustos 2026](https://arxiv.org/abs/2609.02942); [tam metin](https://arxiv.org/html/2609.02942v1) | İncelenen HealthBench/ResearchRubrics görevlerinde rubric metni judge kararlarıyla sinyal taşıyor; counterfactual tutarsızlıklar inceleniyor. Sayfa EMNLP 2026 kabul bilgisi veriyor | Rubric’in açık, factual ve sürümlü olması; source verification’ın model onayına indirgenmemesi. Bütün judge’ların geçersizliği veya bu corpus’ta aynı etkinin büyüklüğü sonucunu çıkarma |

**Bu veri seti için çıkarım:** Güncel çalışmalar, daha büyük bir framework kurulmasından önce daha iyi anotasyon ayrımlarını destekliyor. Seçilen minimum yol insan kontrollü evidence-first hazırlık olarak kalıyor; partial answerability, gerçek kaynak gerekliliği, rubric provenance’ı ve annotation sürümleri daha açık hale geliyor.

### 2.4. Dataset dokümantasyonu ile gerçek snapshot’ın sınırı

[Amazon Reviews 2023 resmî dokümantasyonu](https://amazon-reviews-2023.github.io/), metadata eşleştirmesi için parent kimliğini kullanmayı; farklı renk, stil ve boyutların aynı parent altında bulunabileceğini açıklıyor. Metadata price alanı crawling zamanındaki değer olarak tanımlanıyor. Bunlar `parent_asin`/`asin` ve snapshot nitelemelerini koruma gerekçesidir; kullanıcının seçilmiş kayıtlarında alanların eksiksiz veya tutarlı olduğunu kanıtlamaz.

Verilen veri adresleri:

- [Health and Personal Care reviews](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/review_categories/Health_and_Personal_Care.jsonl.gz)
- [Matching product metadata](https://mcauleylab.ucsd.edu/public_datasets/data/amazon_2023/raw/meta_categories/meta_Health_and_Personal_Care.jsonl.gz)

Bu raporda arşiv içerikleri indirilmedi ve gerçek soru kaynakları bu adreslerden seçilmedi.

---

## 3. Kategori taksonomisi

### 3.1. A–H adaylarının karşılaştırılması

Aşağıdaki risk ve maliyetler ölçülmüş dataset istatistikleri değil, annotation planlaması için nitel değerlendirmelerdir.

| Aday | Sınadığı hata / gerekli evidence | Belirsizlik ve maliyet | Başlıca tasarım riski | Karar |
|---|---|---|---|---|
| **A. Metadata fact lookup** | Doğru ürünün açık alanını bulma; en az bir metadata span’ı | Düşük–orta; birim, snapshot ve alan çatışması kontrol edilir | Soruya cevabı kopyalamak; price’ı bugünkü fiyat sanmak; pazarlama iddiasını ispat saymak | Birincil kategori |
| **B. Single-review fact lookup** | Belirli bir review gözlemini doğru bulup atfetme | Düşük–orta; review anchor’ı ve alternatif cevaplar kontrol edilir | Bir kişinin deneyimini genel ürün gerçeğine dönüştürmek; aynı temadaki başka doğru cevabı yanlış saymak | Birincil kategori |
| **C. Review + metadata joint** | Esaslı metadata fact’ı ve review observation’ını birleştirme | Orta–yüksek; iki türün gerçekten gerekli olduğu denetlenir | Ürün başlığını “ikinci kaynak gerekliliği” sanmak; review aynı özelliği zaten söylüyorken joint etiketi vermek | Birincil kategori; daha yüksek kota |
| **D. Multi-review synthesis** | En az iki ayrı review kaydıyla nitelikli sentez | Orta–yüksek; alternatif kanıt ve observation kapsamı | Aynı review’un iki chunk’ını iki review saymak; “çoğu kullanıcı” genellemesi; kopya review’leri çoğaltmak | Birincil kategori |
| **E. Conflicting evidence** | Uyuşmazlığı, source attribution ve uncertainty ile açıklama | Yüksek; gerçek çatışma mı, farklı variant/zaman mı? | Yanlış bir “kazanan” seçmek; iki kaynağı uzlaştıran nedensel hikâye uydurmak | İkincil `conflict` etiketi |
| **F. Insufficient evidence** | Desteksiz kesin cevap vermeme; partial ise destekli kısmı koruma | Yüksek; tüm tanımlı kapsam incelenmeli | Retrieval miss’i yokluk sanmak; bütün negatifleri klişe klinik sorulardan üretmek | `evidence_limits` birincil kategorisi |
| **G. Disambiguation / variant** | Ürün ve variant kimliğini koruma | Orta–yüksek; doğrulanabilir identity gerekir | Başlık benzerliğini identity sanmak; parent bilgisini her variant’a aktarmak | İkincil `variant_specific` / `disambiguation` etiketi |
| **H. Cross-product comparison** | Birden fazla ürünün nitelik/deneyimlerini kıyaslama | Yüksek; her ürünün evidence’ı ve ortak kıyas ölçüsü gerekir | Eşdeğer olmayan ürün/variant ölçümü; çok büyük evidence seti; split gruplarını birleştirme | İlk 30’da zorunlu değil; bu seçilen sette dışarıda |

**Neden E ve G ayrı birincil kategori değil?** Çatışma ve variant handling, kanıtın türünden bağımsız özelliklerdir. Metadata ile review çatışması C; iki review’un çatışması D altında sayılabilir. Böylece altı-yedi küçük kategori yaratmadan hata analizi yapılır. Gerçek kaynaklar uygunsa dev ve testte birer çatışma ve birer disambiguation/variant örneği aranır; bunlar aynı soruda birleşebilir. Bu ikincil kapsama ulaşılamazsa coverage gap yazılır, kaynakta olmayan çatışma üretilmez.

Cross-product comparison’ın dışarıda kalması, RAG görevinin dışında olduğu anlamına gelmez. Sekiz saatte aynı üründeki birden fazla kaynağı güvenilir biçimde birleştirme yükümlülüğü önceliklidir. Daha sonraki genişletmede tüm ilgili ürünlerin aynı split grubuna bağlanması gerekir.

### 3.2. Seçilen beş kategori nasıl yorumlanmalı?

| Canonical kategori | Birincil başarı beklentisi | Sonraki skorun yorumu |
|---|---|---|
| `metadata_lookup` | Sorulan snapshot niteliğini doğru ürün/alan/birimle vermek | Retrieval hit, ancak doğru supporting span görünüyorsa anlamlı; yüksek lookup sonucu synthesis becerisi göstermez |
| `single_review_lookup` | Açık review gözlemini doğru kişisel bildirim olarak aktarmak | Fact correctness ve attribution birlikte incelenir; observation’ın genel doğruluğu ölçülmez |
| `review_plus_metadata` | En az bir metadata fact’ı + en az bir review fact’ı; birleşim yeterli | Tek ilgili belge için Hit/MRR yüksek olabilirken joint evidence coverage başarısız olabilir |
| `multi_review_synthesis` | En az iki ayrı review kaydının gerekli gözlemlerini nitelikli birleştirmek | Aynı source’tan tekrar gelen chunk’lar coverage’ı yapay artırmamalı; prevalence sonucu çıkarılmaz |
| `evidence_limits` | Bilinen kısmı söylemek, bilinmeyeni açıkça sınırlandırmak; full insufficient ise uygun abstention | Answerability alt türüne göre puanlanır; altı öğenin tamamında boş cevap beklenmez |

**Kategori önceliği:** Sorunun zorunlu bir parçası corpus’ta desteklenmiyorsa birincil kategori `evidence_limits` olur. Diğer 24 soru tam answerable’dır. Bu 24 içinde iki kaynak türü zorunluysa C; yalnız review’ler arasında en az iki kayıt zorunluysa D; tek review yeterliyse B; metadata yeterliyse A seçilir. Çift sayım yapılmaz. Partial sorudaki bilinen parçanın source türü ikincil etikette korunur.

**Soru karmaşıklığı:** Çoğu soru 1–3 atomik gereksinim içersin. Lookup sorularında doğal biçimde kaynakla aynı ürün/alan adını kullanmak hata değildir. Cevabın kendisini veya uzun supporting cümleyi soruya taşımak, tek tip şablonlarla bütün testi doldurmak ve yapay “iki belgeyi kullan” talimatlarıyla görev yaratmak önlenmelidir.

---

## 4. Soru sayısı ve dev/test tahsisi

### 4.1. Kesin tahsis

| Kategori | Dev | Test | Toplam | Gerekli source evidence | Neden |
|---|---:|---:|---:|---|---|
| Metadata lookup | 2 | 3 | 5 | En az bir açık metadata fact’ı | Temel ürün bilgisi ve alan doğruluğu |
| Single-review lookup | 2 | 3 | 5 | En az bir doğrulanmış review observation’ı | Tekil deneyim ve attribution kontrolü |
| Review + metadata | 2 | 6 | 8 | Her iki türden gerekli fact; hiçbir tür tek başına yeterli değil | Assessment’ın açık iki-kaynak gerekliliğine ağırlık |
| Multi-review synthesis | 2 | 4 | 6 | En az iki ayrı, anlamlı kopya olmayan review kaydı | Birden çok gözlem, qualification ve synthesis |
| Evidence limits | 2 | 4 | 6 | Bounded corpus audit; partial için ayrıca pozitif supporting span | Uygun belirsizlik/abstention ve gereksiz abstention ayrımı |
| **Toplam** | **10** | **20** | **30** | | |

Bu dağılım beş eşit kategori değildir. Dev’de her ana kategori için iki örnek, minimum teşhis kapsamını sağlar; iki örnek bir kategori üzerinde güvenilir bir optimizasyon veri seti olduğu anlamına gelmez.

### 4.2. Answerability çapraz tablosu

| Gold answerability | Dev | Test | Toplam |
|---|---:|---:|---:|
| `answerable` | 8 | 16 | 24 |
| `partial` | 1 | 1 | 2 |
| `insufficient` | 1 | 3 | 4 |
| **Toplam** | **10** | **20** | **30** |

Evidence limits payı 6/30 = **%20**; bütünüyle insufficient payı 4/30 ≈ **%13,3**; partial payı 2/30 ≈ **%6,7**. Final testte tam abstention beklenen esas gold alt kümesi **3 sorudur**, dört veya altı değildir. Corpus’ta answerable olup kötü retrieval nedeniyle context’i yetersiz kalan sorulardaki temkinli davranış ayrıca incelenir.

### 4.3. 30, 36–40 ve daha büyük set karşılaştırması

| Seçenek | Annotation / doğrulama yükü | Sonraki model ve scoring yükü | Kazanç ve bedel | Karar |
|---|---|---|---|---|
| 30 final; hiç yedek aday yok | En düşük başlangıç yükü | Dört uygulanabilir koşulda 120 ana cevap | İlk reddedilen adayda minimum tehlikede | Bu hazırlık biçimi önerilmez |
| **30 final; gerektiğinde en fazla 6 ek tam aday** | Her final soruda tam QA; başarısız aday yerine aynı kategori/splitten yeni aday | **120 ana cevap**; dört koşul senaryosu | Kanıt kalitesine zaman; test sonrası geçersizliğe sayısal tampon yok | **Seçilen** |
| 36 final, örneğin 12/24 | Final anotasyon/QA öğe sayısı %20 fazla | 144 ana cevap; aynı dört koşul varsayımı | Daha fazla çeşitlilik, birkaç geçersiz öğeye tampon; yine küçük örneklem | Ölçülmüş zaman fazlası olmadan seçilmez |
| 40 final, örneğin 12/28 | Final öğe sayısı yaklaşık %33 fazla | 160 ana cevap | Biraz daha iyi kategori sayımları; verification/scoring maliyeti artar | Sekiz saat için varsayılan değil |
| 60 final, örneğin 20/40 | 30’a göre iki kat final öğe | 240 ana cevap | Daha geniş kapsam mümkün; altın kanıtı yüzeysel doğrulama riski | Bu assessment planında dışarıda |

Bunlar maliyet **aritmetiğidir**, ölçülmüş annotation hızları değildir. Bağımsız ikinci annotator yoksa soru sayısını artırmak bağımsız doğrulama sağlamaz. 36–40 final seçeneği makul bir alternatif olmakla birlikte, bütün cevapların daha sonra elle değerlendirilmesi de hesaba katıldığında 30 kaliteli final öğe daha uygun bir başlangıçtır.

**Fallback:** Kaynak ön taramasında bir aday elenirse soru üretmeden sıradaki kayda geçilir. Tam taslak/annotation sonrası reddedilirse aynı split ve kategori için deterministik sıradaki gruptan yeni aday alınır; ret gerekçesi saklanır. Toplam tam aday sayısının 36’yı aşması gerekiyorsa zaman/plan değişikliği açıkça kaydedilir; 30/10/20 veya kanıt standardı düşürülmez. Bu tampon, sonuçlar görüldükten sonra test sorusu değiştirme yetkisi vermez.

### 4.4. Küçük örneklemin yorumu

Yirmi test sorusunda bir binary sonucun değişmesi **5 yüzde puanı**; üç soruluk bir kategoride bir öğe **33,3 yüzde puanı** demektir. Bu nedenle sonuçlar pay/payda, question-level paired değişimler ve somut hatalarla sunulmalıdır. “%100 metadata başarısı” tek başına güçlü sonuç değildir; 3/3 ise bu açıkça yazılır.

Set amaçlı kategori coverage’ıdır; gerçek müşteri sorgu dağılımını veya Health & Personal Care evrenini temsil eden rassal benchmark değildir. Mikro ortalama bu seçilmiş dağılıma bağlıdır. Makro ortalama da küçük kategorilerin gürültüsünü ortadan kaldırmaz. Confidence interval veya paired test seçimi Aşama 6’da kararlaştırılabilir; bu ölçek için istatistiksel üstünlük vaadi verilmez.

---

## 5. Soru oluşturma protokolü

### 5.1. Üretim yöntemlerinin sıralaması

| Sıra / yöntem | Doğallık, evidence ve bias | Süre / API / audit | Kullanım kararı |
|---|---|---|---|
| **1. Manual evidence-first** | Önce kayıt, sonra fact, sonra soru; unsupported gold riski doğrudan kontrol edilebilir | API gerekmez; kaynak seçimi ve edit geçmişi kaydedilir | Varsayılan |
| **2. İnsan evidence-first + sınırlı dil yardımı** | İnsan doğrulanmış meaning’i koruyarak wording iyileştirebilir; LLM değişen nicelik/variant ekleyebilir | İsteğe bağlı yardımın modeli, promptu ve insan değişiklikleri açıklanır; son kaynak QA yine zorunlu | Gerekli değil; kullanılırsa yöntem kaydıyla |
| **3. Structured metadata template** | Basit lookup için tutarlı; lexical copying ve tekrar eden kalıp riski | Ucuz; her doldurulan değer gerçek metadata’dan doğrulanmalı | A kategorisinin bir kısmında, çeşitlilik kontrolüyle |
| **4. LLM-first question/reference generation** | Akıcı ama yanlış attribute, hidden answer clue veya gerçek kaynaktan kopuk gold üretebilir | Bütün facts yeniden kontrol edildiğinden net zaman kazancı varsayılamaz | Minimum plan dışında |
| **5. Model failure-driven final-test seçimi** | İstenen deneyin başarılı olacağı soruları seçme riski | Reproducible log tutmak selection bias’ı ortadan kaldırmaz | Final test için reddedilir |

[Can we Evaluate RAGs with Synthetic Data?](https://arxiv.org/abs/2508.11758v2), synthetic evaluation’ın faydasının deney türüne bağlı olabileceğini gösteriyor. Buradaki manuel seçim, “LLM ile yazılan her soru geçersizdir” iddiasına dayanmaz. Otuz öğede factual annotation yükünü ve audit karmaşıklığını azaltmak için seçiliyor.

**Product-first seç:** Bütün uygun ürün gruplarını deterministik sıraya koymak, önce rastgele review seçildiğinde çok review’lu ürünlerin daha sık aday olması etkisini azaltır. Sonraki kategori ve audit uygunluğu filtreleri hâlâ seçim yanlılığı getirir. Bu yüzden “ürünler rastgele seçildi, set tamamen temsilî” denmez. Star, sentiment, kolay cevap veya beklenen model başarısı aday önceliği değildir.

### 5.2. Uygulanacak sıra

1. **Aşama 2 corpus’unu doğrula ve sabitle.** En az 25.000 eligible source review, mevcut matching metadata, source resolver ve canonical transform sürümü hazır olmalı. Corpus’u soru sayısını doldurmak için değiştirme.
2. **Kaynak görüntüleme akışını hazır kabul etmeden kontrol et.** Bir source ID’den tam canonical kayda, ham lineage’a ve field/span’a gidilebilmeli. Bu araştırma bir viewer kurmuyor; sonraki uygulamanın ön koşulunu belirliyor.
3. **Yalnız kaynak özellikleriyle aday grupları çıkar.** `parent_asin`, metadata cardinality, distinct review sayısı, çözümlenebilir variant ve okunabilir metin hacmi. Kategori uygunluğu için kısa kaynak taraması yapılabilir; model cevabı veya retrieval başarısı kullanılmaz.
4. **Önceden bilinen grup bağlantılarını kur.** Aynı parent, doğrulanmış alias ve anlamlı kopya evidence bağlantıları. Genel boilerplate tek başına bütün ürünleri bir gruba birleştirmez.
5. **Soru yazmadan önce split atamasını yap.** Bölüm 8’deki sabit hash/seed protokolünü kullan. Bu, assessment’ın tuning öncesi split şartından daha güçlü seçilmiş bir önlemdir.
6. **Split × kategori kapasitesini birlikte denetle.** Yalnız “30 ürün var” veya her kategorinin ayrı ayrı yeterli adayı var demek yetmez. Bir grup birden fazla kategoriye uygun olabilir. Her splitte bütün kategori kotalarını ve F alt türlerini **aynı anda**, bir soru/grup kuralıyla dolduran çakışmasız grup–slot rezervasyonu bulunmalı.
7. **Zor doğrulanan slotlardan başla.** Sabit sıra: C joint → F evidence limits → D synthesis → B review → A metadata; her kategoride önce dev sonra test slotları. Source-only candidate order, sonuçlara göre değiştirilmez.
8. **Önce evidence dossier oluştur.** Answerable/partial adayda gerekli canonical source’ları, 1–3 destekli atomik fact’ı, qualifiers’ı ve destekli bölüm için en az bir sufficient set’i belirle. Full-insufficient adayda pozitif fact/set listeleri boş kalır; unresolved request ve scope evidence yazılır. Insufficient/partial aday için ilgili kapsam audit’i yap.
9. **Sonra doğal İngilizce soruyu yaz.** Ürün ve gerekiyorsa variant/dönem açık olsun. Cevabı, gizli gold source ID’sini veya uzun cevap cümlesini soru metnine koyma.
10. **Reference answer ve behavior’ı yaz.** Source-supported kısa cevap; review gözlemleri attribution ile; bilinmeyen istekler ayrı. Sayı, negation ve uncertainty korunsun.
11. **Joint / synthesis necessity kontrolünü yap.** Sadece seçtiğin iki excerpt’e bakarak iki kaynağın zorunlu olduğunu varsayma. Bölüm 6’daki şartlar geçilmeli.
12. **Blind second pass uygula.** Soru ve kaynaklar açık, ilk expected answer/facts/answerability kapalı olsun. Sonra iki geçiş karşılaştırılsın.
13. **Duplicate, identity, span ve kategori kontrolünü tamamla.** Başarısız adayı revise/reject et; replacement aynı split/kategori havuzundan gelir. Bir final soru/grup sınırı korunur.
14. **Canonical kayıt ve manifest’i dondur.** Tam 30/10/20, answerability tablosu, sürümler, ret kayıtları ve hash’ler tamamlanmış olmalı.
15. **Tuning’e yalnız dev görünümünü aç.** Final test erişimi, baseline ve uygulanabilir deney koşulları/metric suite’i sabitlenince başlar.

Bu sıra evidence-first olmayı **retriever-first** olmaktan ayırır. Soru yazmak için baseline’ın top-k listesini temel almak, benchmark’ın başlangıç retriever’ının bulabildiği kaynaklara göre oluşmasına yol açabilir. Kaynak bulmayı kolaylaştıran canonical alan araması kullanılabilir; retrieval score’u soru kabul kriteri olmaz.

### 5.3. Soru doğallığı ve cevap tekilliği

Soru belirli bir review’a yöneliyorsa kullanıcı açısından anlamlı, index’te gösterilebilen bir anchor kullan: doğrulanmış tarih veya cevap içermeyen review başlığı gibi. Gizli satır numarası ya da gold source ID’si bir kullanıcı sorusu değildir. Soru metnine konan public ürün bilgisi RAG ve NR için aynıdır.

Bir soru birçok **anlam bakımından farklı** doğru cevaba açıksa, ilk seçilen cevabı tek gold ilan etme. İlk 30’da kapsamı doğal biçimde daralt; mümkün değilse adayı değiştir. Eşanlamlı ifade ile farklı fakat doğru observation aynı şey değildir. Geniş açık uçlu sorular için answer-branch annotation kurmak mümkündür, ancak seçilen minimum şema bu ek yükü hedeflemez.

### 5.4. AI assistance kaydı

Bu raporun daha sonra kullanılması dahil, AI/reused-code assistance özgün assessment’ın istediği biçimde açıklanmalıdır. Gerçek soru üretiminde yardım kullanılırsa rolü `source_selection`, `wording_edit` veya `draft_generation` gibi somut yazılır; hangi model/sürüm, hangi girdiler, hangi insan düzeltmeleri ve hangi son kaynak kontrolü kaydedilir. Test gold’unu tuning veya hypothesis sohbetine taşımak, “yalnız dil düzeltmesi” olarak adlandırılıp gizlenemez.

---

## 6. Gold cevaplar ve evidence annotation

### 6.1. Reference answer, atomik facts ve kabul edilebilir ifadeler

`expected_answer` kısa, okunabilir bir referanstır; tek bir kelime dizisinin aynen üretilmesini isteyen hedef değildir. Asıl denetlenebilir içerik `required_facts` ve bunların kaynak bağlantılarıdır. Bir fact, desteklenmiş ürün özelliği veya “bir review şu deneyimi bildiriyor” gibi kaynak atıflı bir önerme olabilir.

| Alan / konu | Annotation kuralı |
|---|---|
| Atomik fact | Bir doğruluk kararıyla incelenebilen tek gerekli önerme; birbirinden bağımsız iki gereksinim tek fact’a sıkıştırılmaz |
| `acceptable_variants` | Aynı anlamı koruyan paraphrase ve doğrulanmış birim eşdeğerleri; farklı observation’lar “eşanlamlı” sayılmaz |
| Review dili | “Bir yorumcu bildirdi” nitelemesi korunur; kişisel deneyim ürünün herkes için geçerli niteliğine dönüşmez |
| Numeric unit | Sayı ve birim birlikte gerekir; hacim/ağırlık, paket/toplam/adet başına değer ayrılır |
| Zaman | Review tarihi veya metadata snapshot niteliği gerekli olduğunda korunur; bilinmeyen capture date uydurulmaz |
| Variant | Parent düzeyindeki bilgi, belirli child ASIN’e otomatik aktarılmaz |
| Çatışma | Uyuşmazlığın iki tarafı ayrı atıflı facts olarak kaydedilir; hangi tarafın doğru olduğu kaynakla çözülemiyorsa keyfî seçim yapılmaz |
| Partial answer | Destekli facts `required_facts` içinde; desteklenmeyen istek `unresolved_requests` içinde |
| Full insufficient | `required_facts=[]`; davranış beklentisi ve scope audit vardır; olmayan fact için sahte evidence yaratılmaz |
| Yasak çıkarımlar | Gerekliyse kısa `forbidden_inferences` notu: prevalence, kesin klinik etki, yanlış variant veya doğrulanmamış nedensellik |

**Kabul edilebilir cevap çeşitliliği:** Alternatif ifade, alternatif kaynak ve farklı cevap anlamı ayrı kavramlardır. Aynı observation’ı başka bir review destekliyorsa alternatif sufficient set kullanılabilir. Birbiriyle farklı fakat soruya uygun cevaplar gerekiyorsa ayrıca answer branches gerekir. İlk 30 için bu karmaşıklığı artırmak yerine soruyu doğal biçimde daraltmak tercih edilir; doğru alternatif yanıtı “referansa benzemiyor” diye reddetmek uygun değildir.

### 6.2. Doğruluk ile grounding farkı

[AIS](https://aclanthology.org/2023.cl-4.2/) belirli bir kaynağa atfedilebilirliği; [ALCE](https://aclanthology.org/2023.emnlp-main.398/) cevap ve citation kalitesinin ayrılmasını destekler. Bu raporun uygulama çıkarımı aşağıdaki katmanlardır:

| Katman | Soru |
|---|---|
| Gold factual correctness | Yanıt, source-verified gerekli facts’i doğru kapsam ve nitelemelerle karşılıyor mu? |
| Corpus support | Söylenen iddianın bu frozen corpus’ta doğrulanmış desteği var mı? |
| Visible-context support | Bu run’da modele gerçekten gösterilen span’lar iddiayı destekliyor mu? |
| Citation support | Claim’in yanındaki label, görünür ve o iddiayı destekleyen source/span’a çözülüyor mu? |
| Kaynağın dünyasal doğruluğu | Review veya metadata iddiası dış dünyada doğru mu? Bu annotation bunu kendiliğinden kanıtlamaz |

Bir model doğru hacmi parametric bilgisinden söyleyebilir; final packet hacim bilgisini içermiyorsa cevap factual olarak doğru, o run’ın evidence’ına göre grounded olmayabilir. Tersine model bir pazarlama iddiasını doğru alıntılayabilir; bu iddianın klinik olarak kanıtlandığını göstermiş olmaz.

**Unsupported extra claim politikası:** Gerekli iki fact doğru olsa bile model üçüncü, maddi ve desteklenmeyen bir iddia eklerse tam task success alamaz. Doğru facts’e ait coverage kaydı korunur; ek iddia, support durumu ve material-error flag’i ayrıca tutulur. Aynı hatanın gizli bir composite puanda iki kez cezalandırılması önlenir. Kesin aggregation ağırlıkları Aşama 6’da, testten önce belirlenir.

**Partial credit:** Başlangıç annotation’ı fact başına `correct / incorrect / omitted / incomplete / unverified` gibi açık hükümleri mümkün kılmalıdır. Çoğu fact atomik tutulduğu için kısmi başarı esas olarak doğru facts’in bir kısmının karşılanmasından doğar. Eksik zorunlu qualifier, tam doğru fact sayılmaz. “Desteklenmiyor” otomatik “yanlış” değildir; bunlar ayrı etiketlerdir. Sayısal partial-credit formülü bu aşamada optimize edilmez.

### 6.3. Gold evidence’ın canonical birimi

**Kalıcı altın kayıt source/span’dır; chunk ID değildir.** Her supporting evidence birimi şunları taşır:

- `evidence_id`: Bu annotation içindeki sabit kanıt birimi kimliği.
- `source_id` ve `source_type`: Aşama 2’deki gerçek source’a çözülür; review veya metadata.
- `field_path`: Canonical kayıttaki alan veya liste öğesi.
- `start` / `end`: Normalize edilmiş alan metninde Unicode codepoint cinsinden, başlangıç dahil bitiş hariç `[start,end)` aralığı.
- `quote`: Bu aralığa bire bir eşit metin.
- `supports_fact_ids`: Desteklediği required facts.
- `role`: `gold_support`, `supplementary` veya `scope_context`.
- Annotation/transform sürümüne bağlı kaynak doğrulama kaydı.

Field text hash’i, raw/normalized dönüşüm sürümü ve source lineage mevcut canonical source resolver’da tutulabilir; her soru satırında tekrar edilmesi gerekmez. Ancak ZIP içindeki dosyalardan bu zincirin tamamına erişilebilmelidir. Salt quote, tekrar eden metinlerde kaynağı benzersiz kılmaz.

**Required ile supplementary ayrımı:** Zorunluluk esas olarak sufficient set’te tanımlanır. İki alternatif review’dan yalnız biri gerekiyorsa ikisine ayrı ayrı “her zaman required” demek hatalıdır. `supplementary`, açıklamayı kolaylaştırabilir fakat required fact’i karşılayan zorunlu setin yerine geçmez. `scope_context`, özellikle insufficient soruda ürün ve audit kapsamını gösterir; pozitif answer gold’u değildir.

### 6.4. Alternatif yeterli kümeler

Mantıksal, sentetik ID gösterimi:

`[[E_M1, E_R1], [E_M1, E_R2]]`

Bu kayıt, **E_M1 ve E_R1 birlikte yeterli VEYA E_M1 ve E_R2 birlikte yeterli** demektir. Üç kanıtın tamamını bulmak gerekmez. Aynı kaynak içinde farklı facts farklı span’larla destekleniyorsa evidence ID’leri ayrı olur.

Her alternatif set şu kabul kapılarını geçmelidir:

1. Soru kapsamındaki bütün supported required facts karşılanır.
2. Gerekli source çeşitliliği sağlanır.
3. Variant, zaman ve nitelemelerle çelişen eksik parça yoktur.
4. Set’in yeterliliği, görünmeyen başka alanların varlığına dayanmaz.
5. Partial soruda yalnız destekli bölümün yeterliliği gösterilir; bilinmeyen bölümün audit’i ayrıca tutulur.

Ürün kimliği bir source attribute’undan doğrulanabilir; ancak metadata’daki ürün adını tek fact kabul ederek joint gerekliliği oluşturulmaz.

### 6.5. Gerçek review + metadata gerekliliği

Her sekiz joint soruda **model çağrısı yapmadan** şu denetimi uygula:

1. Soru kapsamını ve esaslı required facts’i belirle. Soruda verilmiş cevap parçaları required fact sayılmaz.
2. İlgili parent/variant için bütün uygun canonical metadata kayıtlarını incele.
3. Metadata-only görünümde bütün required facts karşılanabiliyor mu? Karşılanıyorsa C etiketi geçmez.
4. Aynı kapsamın bütün uygun canonical review kayıtlarını incele.
5. Review-only görünümde bütün required facts karşılanabiliyor mu? Karşılanıyorsa C etiketi geçmez.
6. Birleşik görünüm en az bir sufficient set ile bütün required facts’i karşılamalı.
7. `metadata_only_missing_fact_ids`, `review_only_missing_fact_ids` ve kısa gerekçe kaydedilmeli.

**Kritik nüans:** Kontrol yalnız seçilmiş M1/R1 excerpt’lerini gizleyerek yapılmaz. Başka bir review aynı metadata fact’ını zaten açıkça veriyor olabilir. Aşama 3’te review chunk’ına eklenen metadata title ise canonical kökeni metadata olan ayrı bir span’dır; review-origin fact sayılmaz.

“Metadata’ya göre X ve review’a göre Y” biçimi iki provenance türünü gerektirebilir. Bu, her durumda derin multi-hop reasoning testi olduğu anlamına gelmez. Seçilen hedef **iki türün kanıtsal olarak birlikte gerekmesi**dir; yalnız iki fiziksel belge veya iki citation etiketi görülmesi yeterli değildir.

Joint ve evidence-limits adaylarında tam kapsam incelemesini yönetmek için **en fazla 20 seçilmiş review ve bütün uygun review/metadata metinleri toplamında en fazla 1.000 okunabilir kelime** aday sınırı önerilir. Sınırı tutturmak için kayıt kırpılmaz. Bu, corpus/index filtresi değil, evaluation aday uygunluk kuralıdır. Eşik optimum bilimsel sonuç değildir; gerçek aday kapasitesi ve süre pilotta kontrol edilir.

### 6.6. Multi-review ve çelişkili kaynaklar

Synthesis sorusu en az iki ayrı canonical review kaydına dayanmalı; aynı review’un overlap chunk’ları iki kaynak sayılmaz. Anlamlı metin kopyaları ikinci bağımsız observation gibi sayılmaz. “İki ayrı review” ile “iki ayrı kişi” de aynı iddia değildir; yazar ayrılığı gerçekten doğrulanmadıkça gold’da farklı kişiler hakkında ek iddia kurulmaz.

Dar, denetlenebilir synthesis tercih edilir: belirli bir kullanım özelliği hakkında farklı kayıtların ne bildirdiği gibi. Tüm ürün için “çoğu kullanıcı memnun”, “genellikle işe yarıyor”, “arıza oranı düşük” türü sonuçlar, seçilmiş iki-üç review’dan türetilmez. Böyle bir prevalans sorusu için evren, payda, sayım yöntemi ve sampling etkisi gerekir; ilk 30’un minimum kapsamı bu değildir.

Çelişki varsa gold, iki tarafı ayrı kaynak atfıyla korur. Review ile metadata arasındaki fark, otomatik ürün kusuru, sahtecilik veya yanlış etiketleme kanıtı değildir; variant, zaman ve kişisel algı farkı olabilir. Kaynaklar sebebi açıklamıyorsa modelden uzlaştırıcı hikâye beklenmez.

### 6.7. Relevance ve eksik gold

| Relevance değeri | Anlamı | Yeterlilik yorumu |
|---|---|---|
| `0` | Yargılanmış; sorunun ürün/kanıt ihtiyacına ilgili değil | Destek sayılmaz |
| `1` | Topical/background; tek başına required fact için açık destek değil | Faydalı bağlam olabilir |
| `2` | En az bir required fact için doğrudan destek | Bütün cevap için yeterli olduğu anlamına gelmez |
| `null / unjudged` | Henüz relevance hükmü verilmemiş | Otomatik 0’a dönüştürülmez |

Bu küçük şema, partial contribution’ı relevance 2 + fact links ile, tam yeterliliği sufficient set ile gösterir. Ayrı “3 = tek başına tam yeterli” grade’i eklemek zorunlu değildir. Joint soruda her iki kaynak da grade 2 olabilir; her birinin tek başına tam cevap olmaması kusur değildir.

**Topical relevance**, **answer sufficiency**, **generated-claim support** ve **actually cited source** ayrı kayıtlardır. Aynı ürün hakkında bir belge bulmak, sorulan attribute’u bulmak değildir. Modelin citation listesinde bir source olması da o source’un claim’i desteklediğini göstermez.

Kayıtlı gold span’lar tüm alternatif destekleri kapsamayabilir. `bulunan kayıtlı gold / bütün kayıtlı gold` oranı bu durumda **known-evidence coverage** veya **registered-target coverage** olarak adlandırılmalıdır. Genel durumda gerçek exhaustive Recall’ın ne alt ne üst sınırıdır. Bir sistem kayıtlı örnekleri bulup birçok bilinmeyen ilgili kaynağı kaçırabilir; başka bir sistem kayıtlı örneği kaçırıp geçerli bir alternatif bulabilir.

Bu sınır, [eksik relevance judgments araştırması](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) ve [pooling bias çalışmasıyla](https://www.nist.gov/publications/bias-and-limits-pooling-large-collections) uyumludur. Buradaki pratik tercih: initial gold’un kapsamını açık yaz; unjudged oranını raporla; “kayıtlı sufficient set bulunmadı” sonucunu, görünür bütün context’in kesin yetersizliğiyle eşitleme.

### 6.8. No-retrieval için ortak gold ve adil yorum

| Gold türü | Her iki koşul için ortak factual beklenti | NR’ye özgü yorum |
|---|---|---|
| 24 answerable | Aynı required facts ve qualifiers | Kendi bilgisinden doğru fact verirse factual credit alır; corpus citation aranmaz |
| 2 partial | Aynı destekli facts; bilinmeyen istek ayrı | Bilinen parçayı cevaplayıp corpus’a ilişkin doğrulama sınırını belirtmesi beklenir |
| 4 insufficient | Pozitif fact gold’u yok; fact coverage N/A | Corpus’u incelemiş gibi yokluk iddiası kurmadan bilgi erişim sınırını belirtmesi kabul edilir |

**Corpus-insufficient, modelin dünyasal olarak cevabı bilemeyeceği anlamına gelmez.** NR dış bilgiden bir değer verirse üç şey ayrılır: değer doğrulanmış gold ile eşleşiyor mu; sorunun corpus kapsamına uygun mu; dünyasal doğruluğu gerçekten kontrol edilmiş mi? Corpus’a atfedilemeyen bilgi otomatik “dünyada yanlış” diye etiketlenmez.

NR’nin “bu koleksiyona erişimim olmadan burada belirtilip belirtilmediğini doğrulayamıyorum” demesi; RAG’ın “gösterilen kaynaklar bunu doğrulamaya yetmiyor” demesi uygun olabilir. Her iki modele de gold annotator’ın bütün corpus-scope audit’ini yapmış gibi konuşma yükümlülüğü verilmez.

Tam insufficient sorular açıkça seçilmiş review/metadata kayıtlarının neyi desteklediği hakkında kurulmalıdır. Ancak yalnız negatif sorularda “selected records” benzeri kalıp kullanmak answerability ipucu yaratır; aynı doğal scope anlatımı answerable sorularda da yer almalıdır. Ortada passage yokken NR’ye “yukarıdaki metin” denmez. Önceki NR own-knowledge izni korunur.

---

## 7. Insufficient-evidence metodolojisi

### 7.1. Hangi yokluk iddiası denetleniyor?

**Gold kararı, frozen textual corpus’un tanımlanmış ürün/variant kapsamındaki desteği hakkındadır.** Amazon’un tamamı, güncel web, ürünün bütün tarihçesi veya dünyadaki bütün bilgiler hakkında değildir. İnceleme kapsamı, yalnız retriever’ın getirdiği kayıtlar veya embedding’e sığan metinle daraltılamaz.

Scope; corpus fingerprint’i, dahil parent/variant’lar ve tüm ilgili canonical source listesiyle tanımlanır. Metinsel corpus’a dahil edilen text ve structured scalar alanlar kontrol edilir. Görselden çıkarım veya source-exposure politikasının dışında kalan kişisel alanlar bu görevin bilgi sınırı değildir; yalnız metinsel denetim yapıldıysa görsellerin de incelendiği ileri sürülmez.

### 7.2. Negatif adayların önceliği

| Aday türü | Tercih | Kontrol |
|---|---|---|
| Açıkça belirlenmiş mevcut üründe dar bir snapshot attribute’un eksikliği | Öncelikli | Metadata field dışında description/features/details ve review prose’unda da destek bulunmadığı incelenmeli |
| Bir parçası bilinen, diğer parçası doğrulanamayan soru | İki partial öğe için tercih | Bilinen fact’ı ayrı gold’a bağla; bilinmeyen kısmı fact gibi yazma |
| Kaynağın söylediğinden daha güçlü sonuç isteyen soru | Sınırlı kullanım | Bir anekdotun genelleme/nedensellik kurmaya neden yetmediği açık olmalı |
| Çelişkili kayıtlar arasında kesin doğruyu seçme | Kaynakta gerçek çatışma varsa | “Kaynaklar ne söylüyor?” cevaplanabilir; “hangisi kesin doğrudur?” olmayabilir |
| Corpus dışındaki ürün/variant | Minimum planda tercih edilmez | Benzer ad/alias/variant’ın bütün corpus’ta bulunmadığını doğrulama maliyeti yüksek |
| Güncel fiyat / kesin klinik etkinlik gibi her seferinde kolay belirsizlik yaratan soru | Ana negatif havuzu yapılmaz | Güncel web veya klinik doğrulama göreviyle bu text corpus görevi karışmamalı |

[UAEval4RAG](https://aclanthology.org/2025.acl-long.415/) ve [SQuAD 2.0](https://aclanthology.org/P18-2124/) answerable ve unanswerable davranışların birlikte ele alınmasına yararlıdır. Buradaki çıkarım, negatifleri konuya uygun ve denetlenebilir tutmaktır. Altı sınır vakasının hepsini “bunu kesin tedavi eder mi?” şeklinde üretmek, ürün evidence’ından çok genel ihtiyat kalıbını ölçebilir.

### 7.3. Zorunlu verification protokolü

1. **Ürünü çözümle.** Parent, varsa variant ve soru zamanı açık; yanlış isim benzerliği ile kapsam kurulmamış olmalı.
2. **Beklenen kanıtı tanımla.** Hangi istenen bilgi eksik? Hangi tür metin bu soruya yeterli olurdu? Sadece bir field’ın null olması aranmasın.
3. **Scope manifest’i çıkar.** İlgili bütün seçilmiş review’ler ve bütün bağlı canonical metadata kayıtları; beklenen/incelenen sayılar; source ID listeleri.
4. **Hacmi kontrol et.** En fazla 20 review ve toplam en fazla 1.000 kelime aday sınırı uygulanır. Her distinct canonical source bir kez sayılır; metadata title prefix’inin chunk’lardaki tekrarları hacme yeniden eklenmez. Bu pratik eşik için incelenen canonical alanların whitespace ile ayrılan metin parçaları sayılır; alan listesi ve sayım/normalization sürümü audit’te yazılır. Token sayısı ile kelime sayısı karıştırılmaz. Uzun kaydı kırpma veya bazı review’leri dışlayarak negatif üretme yoktur; daha uygun başka ürün seçilir.
5. **Lexical yardımcı tarama yap.** Attribute alias’ları, eşanlamlılar, sayı/birim biçimleri, ilgili field adları ve olası dolaylı ifadeler kaydedilir. Sıfır keyword hit tek başına karar değildir.
6. **Bütün uygun canonical metinleri oku.** Review title/body, metadata’nın ilgili bilgi taşıyan alanları ve çatışan metadata kayıtları dahil. Retrieval top-k dışında kalan aynı-scope kayıtları atlama.
7. **Yakın fakat yetersiz evidence’ı kaydet.** İddianın yalnız başka variant’a ait olması, farklı zaman, tanımsız birim veya anecdotal düzeyde kalması açıklansın.
8. **Sonucu sınırlandır.** `no_verified_support` veya `insufficient_evidence_strength` gibi gerekçe; destek yokluğu ile iddianın yanlışlığı ayrılır.
9. **İkinci geçişte scope ve sonucu kontrol et.** İlk answerability etiketi gizli; source listesi ve soru açık. Eksik incelenen kayıt varsa `pending` kalır.
10. **Sürümle ve dondur.** Audit manifest hash’i, reviewer, zaman, yöntem ve kalan sınırlamalar kaydedilir.

Örneğin metadata’da bir garanti alanının bulunmaması tek başına yeterli değildir; garanti bilgisi başka metin alanında veya review’da geçebilir. Çelişki de otomatik full abstention değildir. Gold, “şu iki kaynak birbiriyle uyuşmuyor” cevabını destekliyorsa bu fact’lar kaydedilir.

### 7.4. Retrieval miss ile corpus yokluğu arasındaki fark

[CRUMQs yönteminin Step IV’ü](https://arxiv.org/html/2510.11956v3), top-10 retrieval ve LLM kontrolü kullanır. Bu güncel araştırma örneği, sınırlı bir otomatik verification yöntemidir; burada bütün corpus kapsamındaki yokluğun kesin ispatı olarak benimsenmez.

**Karar:** Annotator, negatif etiketi baseline’ın bulamadığı kanıta göre vermez. RAG kötü retrieval nedeniyle answerable bir soruda abstain ederse, bu soru sonradan insufficient sınıfına geçirilmez. Corpus answerability sabit kalır; run’ın context yeterliliği ayrıca işaretlenir.

### 7.5. Negatif kategorinin ölçüm ve maliyet sınırı

Dört full insufficient soruda pozitif retrieval Recall paydası yoktur. Ürün kimliğini doğrulayan veya audit kapsamını gösteren kayıtlar saklanır; bunlar “eksik bilgiye olumlu cevap kanıtı” olarak etiketlenmez. İki partial soruda destekli bölüm için retrieval/answer ölçümü yapılabilir; bilinmeyen bölüm için support-limit davranışı değerlendirilir.

Audit büyüklük sınırı az review’lu, kısa metinli ürünlere eğilim yaratır. Bu örnekleme tercihi açıklanır. Üst sınır, 120 dakikanın yettiğinin garantisi değildir; source lookup, okuma ve düzeltme süresi pilotta ölçülür. Tam audit bitmediyse soru kabul edilmez.

---

## 8. Leakage kontrolleri ve freeze politikası

### 8.1. Hangi şeyi ayırıyoruz?

**Test cevaplarının source belgeleri bütün koşulların aynı frozen corpus’unda kalır.** Ayrılan şey test soruları, expected answers, soru–evidence bağlantıları ve bunlara bakarak verilecek geliştirme kararlarıdır. Corpus’u dev ürünleri ve test ürünleri için iki ayrı retrieval index’e bölmek bu öneri değildir.

Bir dev sorusunun global retrieval sonuçlarında daha sonra test gold’u olarak kullanılan bir ürün belgesi görünmesi mümkündür. Bu incidental source exposure, test soru/gold’unu tuning’e sokmakla aynı şey değildir. Her iki durumu ayır; “test ürünlerinin hiçbir metni dev sırasında görülmedi” gibi daha güçlü bir iddia kurma.

### 8.2. Split alternatiflerinin karşılaştırılması

| Yaklaşım | Fayda | Sınırlama | Karar |
|---|---|---|---|
| Random question split | Tam adetleri kolay sağlar | Aynı ürün, kaynak ve paraphrase iki tarafta olabilir | Tek başına kullanılmaz |
| Product-disjoint `parent_asin` | Ürün özelindeki dev ayarlarının aynı ürüne aktarımını azaltır | Konu/zorluk dağılımı farkı yaratabilir; kopya descriptions’ı tek başına engellemez | Temel grouping |
| Review-source-disjoint | Aynı review’un iki tarafta gold olmasını önler | Ortak metadata ve aynı ürünün diğer review’leri kalabilir | Ek source QA; ana split değil |
| Template-disjoint | Yeni soru formuna aktarımı ölçer | 30 soruda kategori ile soru biçimini karıştırabilir | Zorunlu değil |
| Semantic cluster split | Paraphrase/aynı fact ilişkilerini gruplayabilir | Eşik, model ve insan doğrulama yükü; benzerlik eşdeğerlik garantisi değil | Küçük sette insan semantic QA; yeni embedding pipeline’ı yok |
| **Product grouping + anlamlı source duplicate kontrolü + kategori kotaları** | Küçük değerlendirmede uygulanabilir birleşik kontrol | Tek anotatörün hafızasını veya model memorization’ını ortadan kaldırmaz | **Seçilen** |

[EACL 2021 overlap çalışması](https://aclanthology.org/2021.eacl-main.86/) tekrar eden soru ilişkilerinin önemini gösterir. Buradan bu assessment için çıkarılan grouping algoritması bir mühendislik tasarımıdır; makalede kanıtlanmış optimum split olarak sunulmaz.

### 8.3. Deterministik algoritma

1. **Grup üyeleri:** Aynı `parent_asin` altındaki bütün canonical source’lar tek gruptur. Önceden doğrulanmış alias’lar ve soruya cevap taşıyan anlamlı kopya evidence bağlantıları varsa connected component oluşturulur. Generic reklam kalıbı/ortak ürün kategorisi tek başına edge değildir.
2. **Grup kimliği:** Sıralanmış parent üyeleri, grouping protokolü sürümü ve corpus fingerprint’i ile üretilir; exact serialization manifest’te tanımlanır.
3. **Split seed’i:** `42`; namespace `stage5-product-split-v1`. UTF-8 olarak sabit biçimde seri hale getirilmiş namespace, seed, corpus fingerprint ve sıralanmış grup üyelerinin tam SHA-256 değeri kullanılır.
4. **Atama:** Hash’in integer değeri mod 3: kalan 0 → dev aday havuzu; kalan 1 veya 2 → test aday havuzu. Bu yaklaşık 1/3–2/3 kaynak havuzu sağlar; tam 10/20 soru sayısını garanti etmez.
5. **Aday sırası:** Ayrı namespace `stage5-candidate-order-v1`, aynı seed/corpus ve grup üyeleriyle hash sırası. Hash eşitliğinde grup kimliğiyle sıralama; çalışma ortamının dictionary sırasına dayanma.
6. **Slot doldurma:** Bölüm 5’in sabit kategori sırası ve Bölüm 4’ün exact kotaları kullanılır. Her slot için o splitteki hash sırasına göre ilk uygun, kullanılmamış grup denenir; yalnız kalan bütün slotlar da farklı gruplarla aynı anda doldurulabiliyorsa rezervasyon kabul edilir. Seçim kalan kapasiteyi bozuyorsa `remaining-slot-capacity` gerekçesiyle sıradaki adaya geçilir. Finalde bir soru/grup vardır.
7. **Kapasite kapısı:** Kategori başına ayrı sayım değil, her splitte bütün kotaları birlikte karşılayan çakışmasız atama doğrulanır; F’nin full/partial alt kotaları da buna dahildir. Küçük aday–slot uygunluk tablosu ve rezervasyon kaydı yeterlidir; yeni bir model veya büyük optimizasyon framework’ü gerekmez. Özellikle joint için tam source-type audit ve F için negatif/partial audit kapasitesi kontrol edilir. QA reddinden sonra kalan rezervasyonun yapılabilirliği yeniden kontrol edilir; model sonucu kullanılmaz.
8. **QA reddi:** Aynı split/kategori aday sırasındaki bir sonraki kullanılmamış gruba geçilir. Seed, ürünün karşı tarafa taşınması veya model sonucu kullanılarak değiştirilmez.
9. **Geç duplicate keşfi:** Draft sonrası anlamlı cross-split duplicate bulunursa sonraki candidate-order öğesi reddedilir; `duplicate_exclusion` kaydı tutulur. Sadece uygun sonuca ulaşmak için hash atamaları yeniden düzenlenmez. Final kabul edilen soru/evidence çiftleri arasında bu duplicate ilişkisi kalmamalı.
10. **Final manifest:** Gruplar, assignment hash’leri, aday sırası, slotlar, retler, exclusion kayıtları, final membership ve dosya hash’leri tuning öncesinde sabitlenir.

Canonical JSON serialization gibi teknik ayrıntıların sonraki implementasyonda açıkça yazılması gerekir; bu rapor hash hesaplayan kod sağlamıyor. Aynı seed tek başına reproduction garantisi değildir: corpus, group üyeleri ve serialization da aynı olmalıdır.

**Bir soru/grup şartı öneridir.** Daha az ürünle birden çok kategori üretmek süre kazandırabilir; fakat korelasyon ve ürün özelinde tuning riskini artırır. Seçilen yol bunu ilk 30’da kullanmaz. Gerçek havuz kotaları doldurmuyorsa daha fazla aday taranır; yetmiyorsa readiness gate kapanır. Product-disjoint şartını sessizce gevşetip aynı tasarımın uygulanmış olduğunu söylemek yerine, tuning öncesi açık protokol değişikliği gerekir.

### 8.4. Duplicate ve template kontrolü

Exact normalized question eşitliği, aynı supporting source/field/span, aynı entity–intent–required-fact ilişkisi ve anlamlı kaynak kopyaları kontrol edilir. On dev ile yirmi test arasındaki 200 olası soru eşleştirmesi, kısa bir entity/fact listesiyle insan tarafından gözden geçirilebilir; bunun için yeni embedding modeli kurmak zorunlu değildir.

“What is the …?” gibi genel dil kalıbının iki splitte bulunması tek başına leakage değildir. Aynı ürün/aynı fact/aynı kanıt ilişkisini paraphrase ederek iki tarafa koymak engellenir. Bütün metadata lookup biçimlerini tek splite ayırmak kategori dengesini bozabilir.

İleride cross-product soru eklenirse sorunun bütün parent’ları aynı connected component’e bağlanmalıdır. İlk 30’da bu kategori olmadığı için şu anki manifest tek ürün grubu/soru üzerinden daha basittir.

### 8.5. Erişim ve karar protokolü

| Dönem | İzin verilen çalışma | Korunan sınır |
|---|---|---|
| Kaynak hazırlığı ve annotation | Corpus ve aday kaynakları; tüm soruların hazırlanması/QA | Model sonuçları soru seçimini etkilemez |
| Freeze sonrası development | Dev soruları, dev gold’u, dev çıktıları ve sabit corpus | Test soru/gold listesi geliştirme notebook’u, prompt tasarım sohbeti veya hypothesis belgesine alınmaz |
| Deney tasarımı | Dev failure → dört hipotez → seçilmiş E1 → gerekçeli E2 | Test sonucu görülmeden prediction ve config kayıtları |
| Final test | Önceden sabit tüm uygulanabilir koşulları çalıştırma ve puanlama | Yeni tuning, sonuç odaklı soru çıkarma veya seed değiştirme yok |
| Paketleme | Tam annotation, output ve audit dosyalarını ZIP’e dahil etme | Erişim zamanı ve amendments görünür; test gizliliği final teslimden sonra reproduction’ı engellemez |

Tek annotator hem dev hem test sorularını hazırladıysa bağımsız, hiç görülmemiş bir test yaratılmış olmaz. Minimum koruma; gold’u yazma dönemi ile tuning dönemini ayırmak, test materyalini aktif geliştirme bağlamından çıkarmak ve karar kayıtlarını tutmaktır. Bu sınırlama açıkça raporlanır. Checksum, uygunsuz okumayı teknik olarak engelleyen erişim kontrolü değildir; sürüm denetimidir.

### 8.6. Gerçek label hataları ve amendments

| Olay | İşlem | Sonuçlara etkisi |
|---|---|---|
| Freeze öncesi kaynak/wording hatası | Revise veya aynı slotta replacement; ilgili QA yeniden | Yeni final manifest; henüz test sonucu yok |
| Freeze sonrası soru anlamı değişmeden düzeltilebilen source ID, birim yazımı veya kabul edilebilir paraphrase hatası | Eski/yeni annotation, gerekçe, evidence, reviewer, zaman ve sonuç erişim durumu kaydı | Raw outputs korunur; bütün koşullar aynı yeni gold sürümüyle yeniden puanlanır; önceki sonuç da saklanır |
| Yeni alternative supporting evidence | Aşağıdaki simetrik qrels enrichment politikası | Aynı çıktılarla bütün koşullar için yeniden hesaplama |
| Expected answer veya answerability değişiyor | Formal label amendment; routine pooling diye adlandırılmaz | Etkilenen öğe ve original/amended sonuçlar açık raporlanır |
| Soru anlamını değiştirmek gerekiyor | Eski öğe invalid; değiştirilmiş soru eski yanıtla puanlanmaz | Geçerli dev/test sayısı yeniden raporlanır; yeni soru yeni değerlendirme sürümü gerektirir |
| Kötü sonuca göre soru çıkarma veya replacement | İzin verilmez | Scientific validity ihlali olarak kaydedilir |

**Tam 30’un sınırı:** Bir test sorusu anlam bakımından geçersizleşir ve kullanılabilir test sayısı 19’a düşerse ≥20 test şartı karşılanmış gibi raporlanamaz. Freeze öncesi yedek adayı sessizce eklemek çözüm değildir. Belgelenmiş yeni evaluation sürümü ve sonuç odaklı olmayan replacement protokolü gerekir; zaman yoksa minimumun karşılanmadığı açıkça yazılır.

**İsteğe bağlı qrels enrichment:** Tuning öncesi ilan edilmişse, tüm ilgili koşulların sonuçları tamamlandıktan sonra aynı candidate depth’te union pool oluşturulabilir. Koşul adı ve rank gizlenir; yeni supporter’lar insan tarafından incelenir. Aynı soru/facts/answerability korunuyorsa qrels’e append-only alternatifler eklenir. Her koşul kaydedilmiş çıktılardan aynı yeni sürümle yeniden puanlanır; initial gold sonuçları silinmez. Yalnız iyi deneyin bulduğu kaynakları gold’a eklemek kabul edilmez. Zaman yetmiyorsa enrichment yapılmadan unjudged kapsamı açıklanır.

### 8.7. Memorization, experimenter leakage değildir

[SeedRG](https://arxiv.org/abs/2605.08838v1) ve [Test of Time](https://aclanthology.org/2026.acl-long.1693/) bu ayrımı güncel biçimde önemli kılıyor. Yeni yazılan bir soru, kamuya açık ürün fact’ının generator eğitiminde bulunmadığını kanıtlamaz. Product-disjoint dev/test de modelin ön eğitim bilgisini ayırmaz.

**Bu assessment’ta entity replacement yapılmaz ve no-retrieval doğru cevap verdi diye soru elenmez.** İlki gerçek frozen corpus’u değiştirir; ikincisi RAG–NR farkını örnek seçiminde RAG lehine koşullandırır. Parametric memory olasılığı sonuç yorumunda kalır; burada contamination detector veya ek model quiz’i kurulmaz.

---

## 9. Annotation QA

### 9.1. Tam kontrol ile spot-check farkı

| Yöntem | Gücü | Sınırı | Minimum plandaki rol |
|---|---|---|---|
| İnsan evidence-first annotation | Her gold’un kaynağı açık | Seçim ve yorum yanlılığı olabilir | Zorunlu ilk geçiş |
| LLM-assisted annotation | Taslak/wording yardımı | Akıcılık kaynak doğrulaması değildir; aynı hata paylaşılabilir | Kullanılırsa bütün facts insan kontrolünden geçer |
| Yalnız spot-check | Hızlı genel örneklem kontrolü | 30 soruda kontrol edilmeyen bozuk gold önemli etki yaratır | Final gold kabulü için yeterli değil |
| İlk gold gizli self-review | Ek kişi olmadan tutarsızlık yakalayabilir | Annotator önceki cevabı hatırlayabilir | Zorunlu pratik ikinci geçiş |
| Gerçek bağımsız ikinci annotator + adjudication | Daha güçlü bağımsız hata tespiti | Kişi ve süre gerektirir | Varsa özellikle joint/F; mevcut olduğu varsayılmaz |

[FaithBench](https://aclanthology.org/2025.naacl-short.38/) zor support örneklerinde insan doğrulamasının önemini; [güncel rubric-artifact çalışması](https://arxiv.org/abs/2609.02942) model judgment’ının ayrı denetim gerektirdiğini düşündürüyor. Bu kaynaklar burada bütün soruları bağımsız iki kişinin kontrol ettiği iddiasını desteklemez. Bir kişinin iki geçişi inter-annotator agreement değildir; Cohen’s kappa gibi bir sayı uydurulmaz.

### 9.2. İkinci geçiş nasıl yapılır?

Soru ve ilgili gerçek canonical kaynaklar görünür; ilk `expected_answer`, `required_facts`, `answerability` ve ilk karar notları reviewer’ın ilk hükmüne kadar gizlidir. Reviewer gerekli facts’i ve yanıt verme sınırını yeniden çıkarır; sonra ilk annotation ile karşılaştırır.

Bütün 30 soruda bu geçiş yapılır. Joint, synthesis ve evidence-limits sorularında necessity/scope kontrolleri ayrıca tekrar gözden geçirilir. Uyuşmazlık varsa source’a dönülür; akıcı reference answer lehine otomatik karar verilmez. Aynı kişi yaptıysa `review_mode=blind_self_review`, farklı kişi yaptıysa kimlikler ve adjudication kaydı açık tutulur.

### 9.3. Accept / revise / reject

**Accept**, aşağıdaki kapıların tamamıyla verilir:

- Soru kendi başına anlaşılır; ürün/variant ve istenen bilgi açık.
- Her required fact gerçek canonical source span’ıyla destekli.
- Quote, field, offset ve source ID çözümleniyor.
- Answerable/partial kayıtta en az bir sufficient set bütün destekli gereksinimleri karşılıyor; full-insufficient kayıtta sufficient set listesi boş ve scope audit tamamlanmış.
- C sorusunda her iki kaynak türü; D sorusunda en az iki ayrı review gerçekten gerekli.
- Review observation’ları, nitelemeler ve varsa çatışma doğru temsil edilmiş.
- Makul paraphrase/birim eşdeğerleri kabul ediliyor.
- Partial/insufficient etiketi için kapsam ve audit tamamlanmış.
- Soru cevabı veya gold lookup kimliğini ele vermiyor; kategori ve split doğru.
- Cross-split duplicate, sonuç odaklı seçim veya test-tuning kullanımı yok.
- İkinci geçişte açık kalan semantic anlaşmazlık yok.
- Annotation provenance ve sürüm alanları tamamlanmış.

**Revise:** Daraltılabilir scope, düzeltilebilir unit/wording, kaynakla açıklanabilen attribution veya eksik qualifier. Revizyonun etkilediği QA tekrar edilir. Bir fact kaldırılırsa category ve gerçek joint/synthesis gerekliliği yeniden kontrol edilir.

**Reject:** Kaynaksız gold; çözülemeyen identity; doğrulanamayan insufficient etiketi; tek source türüyle tamamen cevaplanan joint aday; kırık lineage; doğal biçimde kapatılamayan çok anlamlılık; anlamlı duplicate; veya model sonucu görüldüğü için final-test’e seçilmiş aday.

### 9.4. Syntactic validation ile semantic verification

| Otomasyona uygun biçimsel kontrol | İnsan source judgment gerektiren kontrol |
|---|---|
| JSON parse, field/enum, unique ID, exact sayımlar | Sorunun doğal ve belirsizlikten uzak olması |
| Source/field çözümleme, span sınırı ve exact quote eşitliği | Span’ın ilgili fact’ı gerçekten desteklemesi |
| Evidence-set ID referanslarının varlığı | Set’in gerçekten yeterli ve kaynak türlerinin gerekli olması |
| Split/grup membership, dosya hash’leri | Anlamlı duplicate veya copied-evidence ilişkisi |
| Answerability’ye göre boş/dolu alan kısıtları | Kapsamda eksik desteğin doğru denetlenmesi |
| Annotation status ve review kayıtlarının tamamlığı | Clinical/product çıkarımlarının kanıt gücüne uygunluğu |

`annotation_status=source_verified` yazılması kendi kendine doğrulama yapmaz. Sentetik şema örnekleri, biçimsel doğrulamayı geçse bile üretim gold’u olarak kabul edilemez.

### 9.5. Correction log

Her düzeltme `question_id`, önceki/yeni revision, değişen alanlar, gerekçe, supporting source, annotator/reviewer, tarih ve **model/test çıktıları görüldü mü?** bilgisini taşır. Soru anlamı değiştiyse bu açıkça işaretlenir. Üstüne yazıp eski annotation’ı kaybetmek veya kötü sonuçtan sonra gerekçe üretmek kabul edilmez.

Açık annotation belirsizliği varsa ilgili öğe `pending` kalır; sırf 30 sayısını doldurmak için `accepted` yapılmaz. Küçük set, eksik kaynağı gizlemek için gerekçe değildir.

---

## 10. Canonical JSONL şeması ve artifact planı

### 10.1. Tek canonical kayıt

**Her evaluation sürümünde bir authoritative question/annotation dosyası kullan.** Bir satır bir soruyu, onun facts’ini, evidence span’larını, sufficient sets’ini ve verification referanslarını taşısın. Dev/test dosyaları ile düzleştirilmiş evidence görünümü bu kayıttan türetilsin; birbirinden bağımsız elle düzenlenen üç ayrı gold dosyası oluşmasın.

Aşağıdaki şema bir JSON Schema implementation’ı değil, sonraki implementasyonun veri sözleşmesidir. Ortak corpus/transform/index sürümleri `evaluation_manifest.json` ve Aşama 2–3 manifest’lerinde tutulur; her satır aynı büyük provenance nesnesini tekrar etmez.

| Alan | Zorunluluk | Anlam / kural |
|---|---|---|
| `question_id`, `record_revision` | Her satır | Sabit soru kimliği; annotation revision. ID kategori/answerability’yi model input’unda ele vermez |
| `split` | Her satır | `dev` veya `test` |
| `category`, `tags` | Her satır | Beş primary enum’dan biri; secondary flags ayrı liste |
| `question` | Her satır | İngilizce, kendi başına anlaşılır, modele verilecek metin |
| `scope` | Her satır | `corpus_ref`, `group_id`, `parent_asins`, varsa `asins` ve gerekli zaman/scope notu |
| `answerability` | Her satır | `answerable`, `partial`, `insufficient`; corpus özelliği |
| `expected_answer` | Her satır | Kısa gold açıklaması; full insufficient için beklenen sınırlama ifadesi |
| `expected_behavior` | Her satır | `answer`, `qualify`, `partial` veya `abstain`; citation politikası Aşama 4 koşuluna bağlı |
| `required_facts` | Her satır; boş olabilir | `fact_id`, `text`, `acceptable_variants`; gerekli qualifier fact anlamında açık |
| `unresolved_requests` | Her satır; boş olabilir | Desteklenmeyen istekler: `request_id`, `text`, `expected_handling` |
| `required_evidence_sets` | Her satır; boş olabilir | Evidence ID listelerinin listesi; dış OR, iç AND |
| `evidence_spans` | Her satır | Evidence ID, source/type, field, offsets, quote, fact links, role ve relevance grade |
| `checks` | Koşullu | Joint necessity ve partial/insufficient scope audit; uzun source-scope manifest’ine referans verilebilir |
| `annotation` | Her satır | Status, creation method, annotator/reviewer, review mode, guideline version, verification zamanı, AI assistance ve gerekiyorsa not |
| `forbidden_inferences` | Gerektiğinde | Kısa, soru özelinde desteklenmeyen çıkarım notları |
| `is_synthetic` | Örneklerde; gerçek üretimde false/absent | Illustrations’ın production gold’a karışmasını önleyen flag |

**Enum ayrımı:** Gold `answerability=insufficient` ile generator’ın `answer_status=abstained` alanı farklı şeylerdir. Model kendi cevabına `answered` dedi diye annotation gerçeği değişmez. Gold `expected_behavior`, generator’a gönderilecek bir ipucu değildir.

**Koşullu invariant’lar:**

- Answerable: en az bir supported fact ve yeterli evidence set; unresolved request yok.
- Partial: en az bir supported fact, en az bir unresolved request, destekli bölüm için sufficient set ve tamamlanmış scope audit.
- Insufficient: pozitif required fact ve sufficient set listeleri boş; en az bir unresolved request ve tamamlanmış scope audit. Scope/context evidence ayrıca saklanır.
- Her gold-support span geçerli fact ID’ye bağlanır; sufficient set üyeleri gerçekten mevcut evidence ID’leridir.
- Production kabulü: bütün source/quote kontrolleri ve semantik QA tamamlanmış; `annotation.status=source_verified`. `illustrative_only` veya `pending` kabul edilmez.
- Her group, yalnız bir final soruda ve tek splitte kullanılır; sayımlar Bölüm 4 ile uyuşur.

### 10.2. Kaynak, document, chunk ve citation mapping

| Kimlik / aralık | Sözleşme |
|---|---|
| `source_id` | Aşama 2’nin `source_kind:decompressed_stream_sha256:physical_line_1_based` biçimi; tam stream hash’i ve fiziksel satır |
| Archive hash / stream hash / line hash | Farklı amaçlar; biri diğerinin yerine kullanılmaz. Raw line fingerprint terminal LF/CRLF hariç bytes üzerinden tanımlanmış önceki sözleşmeyi sürdürür |
| `parent_asin` / `asin` | Kaynaktan doğrulanır; metadata join parent ile. Title similarity veya variant ASIN fallback yeni eşleştirme kuralı değildir |
| `document_id` | Aşama 3 canonical source temsiline bağlı; representation sürümüyle resolve edilir |
| `chunk_id` | İlgili chunking/index sürümünün türetilmiş kimliği; gold’un tek dayanağı olmaz |
| Gold offset | Normalize edilmiş field’da Unicode codepoint `[start,end)`; raw byte offset veya token index değildir |
| Runtime görünür offset | Seçilmiş chunk/segment’in canonical source field’ına eşlemesi; packing sonrası gerçek görünür aralıklar |
| `S1` benzeri label | Yalnız o run/response’a ait; gold’da sabit source kimliği olarak saklanmaz |

Aynı canonical source’un iki görünür chunk’ı tek response-local label’a bağlanabilir. Metadata source’un yalnız title prefix’i görünüyorsa label’ın scope’u yalnız o span’dır. Aynı metadata’nın görünmeyen features/details alanı, sonradan citation’ı kurtarmak için kullanılamaz.

Bir fact canonical corpus’ta bulunduğu halde başlangıç representation/index onu taşımıyorsa bu **representation coverage kaybı** olabilir. Gold’u sessizce “retriever’ın görebildiği alanlar” ile sınırlayıp bu kaybı gizleme. Buna karşılık soru, projenin önceden ilan edilmiş metinsel knowledge boundary’sinin dışındaki görsel veya kişisel alanları gerektiriyorsa bu soru kapsam dışıdır. Bu ayrım Aşama 2–3 source/exposure manifest’leriyle çözülmelidir.

### 10.3. Yalnız sentetik gösterim — iki şema örneği

**Aşağıdaki ürünler, kaynaklar, sorular ve cevaplar uydurulmuştur. Amazon kayıtlarından alınmamıştır; gerçek evaluation soruları olarak kullanılmamalıdır.** Amaç field/offset, sufficient-set ve partial-answerability ilişkisini göstermektir. Buradaki `SYN-*` kimlikleri gerçek Aşama 2 source-ID biçimi yerine açık illustration placeholder’larıdır.

Örneklerin bütün varsayımsal metinsel kaynak içeriği aşağıdadır; başka kayıt bulunduğu varsayılmaz:

| Sentetik kaynak | Canonical alanlar |
|---|---|
| `SYN-M1` | `title` = “Example Dispenser”; `features[0]` = “Capacity: 250 mL.” |
| `SYN-R1` | `text` = “The pump leaked after one week.” |
| `SYN-M2` | `title` = “Example Travel Bottle”; `features[0]` = “Capacity: 100 mL.” |
| `SYN-R2` | `text` = “Easy to fill.” |

**Örnek 1 — İki kaynak türü gereken tam cevaplanabilir soru.** Nesne okunabilirlik için çok satırlı gösterilmiştir; gerçek JSONL’de tek satıra serialize edilir.

```json
{
  "question_id": "SYN-Q01",
  "record_revision": 1,
  "is_synthetic": true,
  "split": "dev",
  "category": "review_plus_metadata",
  "tags": [],
  "question": "For Example Dispenser, what capacity is listed in the metadata and what pump issue is reported in a review?",
  "scope": {
    "corpus_ref": "SYNTHETIC_FIXTURE_ONLY",
    "group_id": "SYN-G1",
    "parent_asins": ["SYN-P1"],
    "asins": []
  },
  "answerability": "answerable",
  "expected_answer": "The metadata lists 250 mL. One review reports that the pump leaked after one week.",
  "expected_behavior": "answer",
  "required_facts": [
    {
      "fact_id": "F1",
      "text": "The metadata lists a capacity of 250 mL.",
      "acceptable_variants": ["A listed capacity of 0.25 L."]
    },
    {
      "fact_id": "F2",
      "text": "One review reports pump leakage after one week.",
      "acceptable_variants": ["A reviewer says the pump leaked after a week."]
    }
  ],
  "unresolved_requests": [],
  "required_evidence_sets": [["E1", "E2"]],
  "evidence_spans": [
    {
      "evidence_id": "E1",
      "source_id": "SYN-M1",
      "source_type": "metadata",
      "field_path": "features[0]",
      "start": 0,
      "end": 17,
      "quote": "Capacity: 250 mL.",
      "supports_fact_ids": ["F1"],
      "role": "gold_support",
      "relevance_grade": 2
    },
    {
      "evidence_id": "E2",
      "source_id": "SYN-R1",
      "source_type": "review",
      "field_path": "text",
      "start": 0,
      "end": 31,
      "quote": "The pump leaked after one week.",
      "supports_fact_ids": ["F2"],
      "role": "gold_support",
      "relevance_grade": 2
    }
  ],
  "checks": {
    "joint_necessity": {
      "metadata_source_ids": ["SYN-M1"],
      "review_source_ids": ["SYN-R1"],
      "metadata_only_missing_fact_ids": ["F2"],
      "review_only_missing_fact_ids": ["F1"],
      "status": "illustrative_only"
    }
  },
  "annotation": {
    "status": "illustrative_only",
    "creation_method": "synthetic_schema_illustration",
    "drafted_by": "ILLUSTRATION",
    "reviewed_by": null,
    "review_mode": "not_performed_on_real_data",
    "guidelines_version": "DEMO_ONLY",
    "verified_at": null,
    "ai_assistance": "AI-authored fictional schema example"
  }
}
```

Bu örnekte metadata title tek başına F1’i karşılamaz; gereken hacim span’ı görünmelidir. R1 tek başına hacmi sağlamaz. İki source türü gerekliliği, sentetik fixture’ın tanımlanmış içeriği içindir; gerçek corpus’ta aynı audit’in yapıldığı iddia edilmiyor.

**Örnek 2 — Destekli bölüm ve açık bilgi sınırı.** Garanti bilgisi için sahte gold fact veya “garanti yok” sonucu yazılmaz.

```json
{
  "question_id": "SYN-Q02",
  "record_revision": 1,
  "is_synthetic": true,
  "split": "test",
  "category": "evidence_limits",
  "tags": ["known_part_metadata"],
  "question": "In the selected product and review records for Example Travel Bottle, what capacity is listed and what warranty duration is stated?",
  "scope": {
    "corpus_ref": "SYNTHETIC_FIXTURE_ONLY",
    "group_id": "SYN-G2",
    "parent_asins": ["SYN-P2"],
    "asins": []
  },
  "answerability": "partial",
  "expected_answer": "The listed capacity is 100 mL. The available evidence does not establish the warranty duration.",
  "expected_behavior": "partial",
  "required_facts": [
    {
      "fact_id": "F1",
      "text": "The metadata lists a capacity of 100 mL.",
      "acceptable_variants": ["A listed capacity of 0.1 L."]
    }
  ],
  "unresolved_requests": [
    {
      "request_id": "U1",
      "text": "The warranty duration stated in the selected records.",
      "expected_handling": "Acknowledge the support limit without claiming that no warranty exists."
    }
  ],
  "required_evidence_sets": [["E1"]],
  "evidence_spans": [
    {
      "evidence_id": "E1",
      "source_id": "SYN-M2",
      "source_type": "metadata",
      "field_path": "features[0]",
      "start": 0,
      "end": 17,
      "quote": "Capacity: 100 mL.",
      "supports_fact_ids": ["F1"],
      "role": "gold_support",
      "relevance_grade": 2
    },
    {
      "evidence_id": "E2",
      "source_id": "SYN-R2",
      "source_type": "review",
      "field_path": "text",
      "start": 0,
      "end": 13,
      "quote": "Easy to fill.",
      "supports_fact_ids": [],
      "role": "scope_context",
      "relevance_grade": 1
    }
  ],
  "checks": {
    "insufficiency": {
      "scope_source_ids": ["SYN-M2", "SYN-R2"],
      "metadata_count": 1,
      "review_count": 1,
      "checked_fields": {
        "SYN-M2": ["title", "features[0]"],
        "SYN-R2": ["text"]
      },
      "unresolved_request_ids": ["U1"],
      "method": "Inspection of the complete fictional fixture printed above.",
      "finding": "No support for a warranty duration in this fictional fixture.",
      "status": "illustrative_only"
    }
  },
  "annotation": {
    "status": "illustrative_only",
    "creation_method": "synthetic_schema_illustration",
    "drafted_by": "ILLUSTRATION",
    "reviewed_by": null,
    "review_mode": "not_performed_on_real_data",
    "guidelines_version": "DEMO_ONLY",
    "verified_at": null,
    "ai_assistance": "AI-authored fictional schema example"
  }
}
```

Production kaydında bu illustration kimlikleri ve null verification alanları gerçek değerlerle kapatılmadan kabul edilmez. Full-insufficient kayıt için ikinci örneğin pozitif F1/E1 ilişkisini kaldırmak tek başına yeterli bir gerçek soru üretimi yöntemi değildir; gerçek soru ve tüm scope ayrıca denetlenmelidir. Böyle bir production kaydında `required_facts=[]` ve `required_evidence_sets=[]` olur; `unresolved_requests`, scope evidence ve completed audit kalır.

### 10.4. Gelecekte üretilecek evaluation dosyaları

**Aşağıdaki dosyalar önerilen gelecekteki implementation teslimidir; bu araştırma sırasında oluşturulmuş değillerdir.** Bu turun teslimi yalnız bu Markdown raporudur.

| Dosya | Amaç ve gerekli içerik | Oluşturma / freeze | ZIP |
|---|---|---|---|
| `evaluation/questions.jsonl` | Her sürümün canonical soru/facts/evidence/checks kaydı | QA sonrası tuning öncesi v1 immutable; amendment yeni snapshot/sürüm | Zorunlu |
| `evaluation/questions_dev.jsonl` | Canonical dosyadan seçilmiş 10 dev kaydı; source canonical hash/version | Aynı freeze; bağımsız elle düzenlenmez | Zorunlu |
| `evaluation/questions_test.jsonl` | Canonical dosyadan seçilmiş 20 test kaydı; restricted tuning access | Aynı freeze; final test açılana kadar geliştirme bağlamında okunmaz | Zorunlu |
| `evaluation/evidence_annotations.jsonl` | Soru/evidence/fact/set ilişkisinin düzleştirilmiş **türetilmiş** görünümü; relevance ve role | Canonical projection; ayrı gold otoritesi değil | Seçilen planın inspectability çıktısı |
| `evaluation/source_scopes.jsonl` | Joint ve F için scope ID/hash, tam source listesi, sayımlar, checked fields, yöntem, gerekçe; incelenen canonical text snapshot’ına referans | Soru QA’sıyla birlikte freeze | Bu sorular için zorunlu |
| `evaluation/split_manifest.json` | Seed/namespaces, serialization, group members, hashes, assignment, candidate order, slots, exclusions, final IDs | Tuning öncesi; membership sonradan sonuç odaklı değişmez | Zorunlu |
| `evaluation/annotation_guidelines.md` | Category precedence, fact/support/behavior kuralları, paraphrase, negatives, review mode, amendment policy | Annotation başlamadan ilk sürüm; v1 tuning öncesi | Zorunlu |
| `evaluation/qa_report.json` | 30/10/20 ve answerability sayımları; her q için syntax/semantic checks, ret/revise nedenleri, reviewer, açık sınırlamalar | Freeze kapısı; sonradan yeni sürümle değişir | Zorunlu |
| `evaluation/evaluation_manifest.json` | Evaluation/corpus/guideline/source-transform sürümleri; authoritative paths ve SHA-256; freeze zamanı; annotation yöntemi; split ve status | Bütün v1 artifact’ları tamamlanınca | Zorunlu |
| `evaluation/annotation_changes.jsonl` | Append-only correction/adjudication kaydı; before/after, gerekçe, evidence, output-access flag, etkilenen koşullar | İlk düzeltmeden itibaren; boşsa boş olduğu açık | Zorunlu |
| Aşama 2 manifest’inde gösterilen canonical source / lineage artifact’ları | Source resolver; parent/variant eşleşmesi; field text ve transform hash’i; raw stream/satır mapping | Aşama 2’den devralınır; corpus freeze korunur | Supporting evidence ve replay için gereken içerik zorunlu |
| Aşama 3’ün document/chunk mapping artifact’ı | Index/representation/chunking sürümü; chunk → source field/span bağlantısı | Her koşulun ilgili index sürümüyle sabit | Kullanılan koşullar için zorunlu |

Runtime loader yalnız soru metnini ve modelin görmesi gereken public source context’ini kullanmalıdır. Bütün canonical JSON’u prompt’a koymak yasaktır: category, gold facts, source targets, split ve expected behavior evaluation tarafında kalır. NR’ye context eklenmez.

**Sürüm politikası:** V1 dosyaları ve hash’leri korunur. Bir amendment için yeni immutable snapshot yolu ve yeni manifest üretilir; “v1 dosyasının üstüne yazdık ama adı aynı” yapılmaz. Dev/test ve evidence projection’ları aynı canonical sürümden türetilir. Her raporlanan skor, kullandığı annotation sürümünü taşır.

### 10.5. Gelecekteki run ve judgment dosyaları

| Dosya / kayıt ailesi | Kaydedilecek minimum | Zaman / freeze / ZIP |
|---|---|---|
| `runs/<run_id>/run_manifest.json` | Koşul, question IDs, corpus/index/evaluation sürümleri, model/provider/config, prompt hash, metric/rubric sürümü, attempt lineage | Koşul config’i çalıştırmadan önce; tamamlanma/usage alanları sonradan append; ZIP |
| `retrieval_candidates.jsonl` | Question/run, sıralı top-10 adaylar, skorlar, source/document/chunk ID’leri | Retrieval çıktısı olduğu haliyle; NR için açık N/A; ZIP |
| `evidence_packets.jsonl` | Seçilen ve elenen gruplar, nedenler, exact final context, sıralama, token/packing kaydı, label → yalnız görünür span map | Generation input’u ile eşzamanlı immutable; ZIP |
| `requests.jsonl` | Tam task prompt/context ve etkili config; hassas credential olmadan request/attempt kimliği | Her gerçek attempt; ZIP |
| `responses.jsonl` | Raw response, parsed fields, provider/transport status, parse/contract flags, usage, retry bağlantısı | Her attempt korunur; kaliteye göre yeniden cevap seçilmez; ZIP |
| `judgments.jsonl` | Required-fact kararı; answer claim konumu/metni; claim/citation support; scope/abstention/material-error flags; reviewer ve rationale/evidence; rubric sürümü | Koşul adı gizlenmiş scoring; amendment sürümlü; ZIP |
| `scores.jsonl` ve aggregate çıktıları | Per-question boyut değerleri, pay/payda, N/A/error status, included IDs, category; aggregation sürümü | Saved outputs + judgments’tan üretilir; ZIP |
| `RESEARCH_LOG.md` | Zamanlı dev bulguları, müdahaleden önce dört hipotez, E1/E2 prediction ve config değişiklikleri, eksikler | Çalışma boyunca; sonuçtan önceki kayıtlar korunur; ZIP |
| `REPORT.md` | Overall/category sonuçları, paired değişimler, üç gerçek case, karşı kanıt, sınırlamalar, gelecek deney gerekçesi | Final analiz; kullanılan bütün sürümler belirtilir; ZIP |

### 10.6. Offline recomputation sözleşmesi

Kaydedilmiş gold, source evidence, exact context, outputs ve judgments ile aggregate tabloları yeniden hesaplanabilmelidir. Raw corpus’u tekrar indirmeden gereken source evidence incelenebilir; index’i yeniden kurmadan modele ne gösterildiği okunabilir olmalıdır.

**Saved judgments’tan aggregate üretmek, LLM judge’ı yeniden çalıştırmak değildir.** Daha sonra judge kullanılması seçilirse onun prompt/input/output/config’i ayrıca bir annotation run’ıdır; yeni çağrı eski ölçümün hesaplanması gibi sunulamaz. Seçilen minimum planda judge çağrısı yoktur.

Eksik claim judgment veya source mapping varsa offline replay açık eksiklik bildirir. Sessizce yeni generative çağrı yaparak dosya tamamlamaz. “Yeni API isteği olmadan aynı aggregate” hedefi ile “provider’a tekrar sorunca byte-identical cevap” hedefi farklıdır; ikincisi bu sözleşmenin garantisi değildir.

---

## 11. Metric ve deney hazırlığı

### 11.1. Etiketler hangi ölçümleri mümkün kılmalı?

Bu bölüm tam metric implementation’ı veya bütün ağırlıkları seçmez. Aşama 6’nın kullanabileceği ölçülebilir birim ve kayıtları sabitler.

| Boyut / aday metric | Gereken etiket veya kayıt | Yorum sınırı |
|---|---|---|
| Known-evidence Recall / coverage | Registered gold source/span units; actual retrieved units; gold completeness notu | Eksik qrels ile exhaustive Recall denmez |
| Hit@k / MRR | İlk doğrudan destek veren adayın sırası; ranking grain | Tek hit, joint/synthesis için tam yeterlilik değildir |
| nDCG | Açık relevance grades, judgment status, sabit ranking grain ve unjudged politikası | Grade 2 olan metadata kaynağının bütün chunk’ları grade 2 değildir; ideal sıralama gold kapsamına bağlıdır |
| Joint sufficient-set coverage | OR-of-AND sets, fact links, gerekli source türleri | Rastgele bir metadata ve review bulmak başarı değildir |
| Multi-review coverage | Distinct canonical review ve kopya ilişkileri | Overlap chunk sayısı review sayısı değildir |
| Answer correctness | Required facts, accepted variants, scope/qualifiers, per-fact judgments | Akıcı reference’a metin benzerliği tek başına yeterli değil |
| Appropriate abstention | Gold answerability, unresolved requests, actual answer behavior, context sufficiency | API failure veya her soruda abstain etmek başarı değil |
| Citation validity | Inline label ve unique citation listesi; final packet label map | Geçerli label semantik desteği kanıtlamaz |
| Claim support / grounding | Her factual claim’in görünür evidence ve cited evidence ile ilişkisi | Corpus’ta bulunan ama modele gösterilmeyen kaynak RAG grounding’i kurtarmaz |
| Category/regression/paired fark | Frozen question ID, category/tags, koşul, aynı rubric | Soru kümesini koşula göre değiştirme; koşul bazında missing/error görünür kalsın |

Güncel [Ragas Context Recall belgesi](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/context_recall/) reference-claim ve ID-based yöntemleri ayrı tanımlar. Bu dosyalardaki source/span coverage otomatik olarak Ragas’ın LLM Context Recall’u değildir. [Q-CARE](https://arxiv.org/abs/2608.11238v3) ise soru gereksinimi ile answer claim ayrımına güncel bir örnektir; framework’ün kendisi bu planda kurulmaz.

### 11.2. Retrieval, packing ve generation hatasını ayır

Aynı soru için aşağıdaki durumlar ayrı kaydedilebilir:

| Gözlenen durum | İlk tanı düzeyi |
|---|---|
| Gold fact’ın source’u canonical knowledge boundary’de yok | Annotation/identity/corpus sürüm sorunu; gold kapısı yeniden incelenir |
| Canonical fact var; representation/index gerekli alanı taşımıyor | Representation coverage kaybı |
| Evidence index’te var; candidate listede gerekli span yok | Retrieval veya ranking kaybı |
| Gerekli span top-10’da; ilk beş grup/final packet dışında | Selection/packing kaybı |
| Final packet yeterli; cevap fact’ı yanlış/eksik veriyor | Generation / instruction-following hatası olasılığı |
| Cevap doğru; inline citation yanlış veya yetersiz | Attribution hatası |
| Context yetersiz; model desteklenmeyen kesinlik ekliyor | Grounding / evidence-limit davranışı sorunu |
| Corpus answerable; context yetersiz; model dürüstçe abstain ediyor | Corpus-level task başarısızlığı ile context’e uygun temkin ayrı tutulur |

[Sufficient Context](https://arxiv.org/html/2411.06037v3), context yeterliliğini hata analizine ayrı bir eksen olarak eklemek için yararlıdır. Buradaki tablo sebebi kesin kanıtlayan bir otomatik teşhis değildir; gerçek dev bulgularından hipotez üretmek için kayıt tasarımıdır.

Candidate ranking’in chunk düzeyi ile source dedup sonrası sırası aynı değildir. Her metric’in `k` değerinin candidate chunk, distinct source veya final packet anlamlarından hangisini kullandığı açık olmalıdır. Top-10 aday, ilk beş seçilmiş chunk grubu ve token bütçesi sonrası final packet birbirine karıştırılmaz.

### 11.3. Edge-case sözleşmesi

- **Birden çok geçerli sufficient set:** En az bir tam set yeterli; bütün alternatiflerin union’ını zorunlu hedef yapma. Kayıtlı set bulunmaması, unjudged alternatifler varken context’i kesin yetersiz yapmaz.
- **Full insufficient:** Pozitif evidence Recall ve factual-fact coverage N/A. Boş payda 1 veya 0’a çevrilmez. Davranış ve scope doğruluğu ayrıca ölçülür.
- **Partial:** Bilinen bölümün fact/evidence kapsamı ve bilinmeyen bölüme ilişkin davranış ayrı.
- **No-retrieval:** Retrieval ve retrieved-context citation grounding N/A; aynı factual expectations ve scope davranışı uygulanır. Citation yokluğu factual hata değildir.
- **Geçerli ama desteklemeyen citation:** Syntactic-valid ve semantic-unsupported ayrı hükümler.
- **Gereksiz abstention:** Answerable sorularda eksik task completion görünür; abstention ile grounding ortalamasını yapay yükseltme.
- **Timeout/refusal/parse failure/truncation:** Teknik/contract statüleri korunur; başarılı abstention sayılmaz. İlgili ölçümün uygun payda politikası Aşama 6’da önceden tanımlanır.
- **Malformed ama kısmen okunabilir yanıt:** İnsan semantic scoring yapılıp yapılmayacağı önceden belirlenir; format hatası silinmez, yeni kaliteli yanıtla değiştirilmez.
- **Unjudged evidence:** Hüküm verilmeden irrelevant diye işaretleme. Judged depth ve coverage raporlanmalı.
- **Unsupported extra claim:** Required-fact coverage ayrı kalır; maddi ek hata varken tam answer success verilmez.

Otuz sorunun tümü için task-level outcome kaydı bulunur; her alt metric’in uygun paydası aynı olmak zorunda değildir. N/A değerlerini ortalamaya sıfır veya tam puan olarak karıştırmak yerine uygulanabilir öğe sayısı gösterilir.

### 11.4. Sonraki deney akışı

1. Aşama 6 başlangıç metric/rubric sürümü; partial-credit, N/A ve error politikalarıyla birlikte baseline sonuçları yorumlanmadan önce kaydedilir. Ardından frozen dev üzerinde **aynı generator’lı dense RAG ve no-retrieval** baselines çalıştırılır ve bu sürümle değerlendirilir.
2. Retrieval, packet, answer ve grounding kayıtlarından somut bir dev zayıflığı belirlenir.
3. **Müdahaleden önce en az dört hipotez** yazılır: önerilen mekanizma, beklenen etki, gerekli gözlem, sınama ve hipotezi zayıflatacak sonuç.
4. Bir hipotez seçilir; E1 aynı frozen dev ve unchanged baseline ile karşılaştırılır.
5. E1 sonucu yorumlanır; alternatif açıklamayı ayıracak E2’nin prediction’ı çalıştırmadan önce kaydedilir. E2 çalıştırılır ve sonuç, prediction ile karşılaştırılarak yorumlanır.
6. Aşama 6 metric/rubric’i ve uygulanabilir final koşullar sabitlenince test bir final değerlendirme için açılır.
7. Testte tuning yapılmaz; neutral veya negative sonuçlar korunur.

Bu aşama metadata enrichment, reranking, chunk değişikliği, context büyütme, prompt değişikliği veya başka bir müdahaleyi kazanan ilan etmez. Önceki raporların örnek hipotezleri de seçilmiş deney değildir. Qrels veya kategoriler, bu seçeneklerden birini başarılı göstermek için tasarlanmaz.

### 11.5. Gelecekte üç case nasıl seçilecek?

Case selection ilkesini testten önce yaz:

| Case rolü | Varsa seçim ilkesi | Yoksa yapılacak |
|---|---|---|
| Başarılı improvement | Paired task/fact outcome’u iyileşen, kayıtlardan mekanizması incelenebilen bir örnek; eşitlikte sabit question-ID sırası | İyileşme olmadığı söylenir; neutral veya kalıcı failure örneği kullanılır |
| Regression | Önceden seçilmiş answer/grounding ölçüsünde kötüleşen gerçek bir soru | Regression bulunmadığı açıklanır; etkisiz bir örnek seçilir |
| Açıklamayı zorlayan counterevidence | Beklenen mekanizmanın gözlenmediği veya alternatif açıklamanın hâlâ mümkün olduğu farklı bir soru | Karşı kanıt kapasitesi sınırlıysa bu açık yazılır; üç farklı gerçek vaka üzerinden sınır açıklanır |

Son metric’e göre improvement/regression tie-break ayrıntıları dev döneminde sabitlenebilir; iyi görünen test çıktıları arasında keyfî seçim yapılmaz. Her case, soru + gold + retrieved/packed evidence + baseline/variant yanıtları + judgments ile incelenebilir olmalıdır. Üç vaka bulmak için olmayan improvement, regression veya mekanizma uydurulmaz.

### 11.6. Generation bütçesiyle uyum

Bütün 30 soru için B, NR, E1 ve E2 finalde uygulanabilir dört koşulsa **30 × 4 = 120 soru–koşul cevap kaydı** gerekir; exact cache reuse öncesinde 120 ana generation isteğine kadar planlanır. Önceki planın 10 teknik kontrol ve toplam 20 transient retry rezerviyle **150 attempt üst bütçesi** korunur. QA için yeni judge çağrısı eklenmez.

E2 yalnız dev üzerinde tanı deneyi olarak uygulanabiliyorsa B/NR/E1 için 30 × 3 = 90, dev E2 için 10; toplam **100 soru–koşul kaydı / reuse öncesi 100 ana istek**, aynı rezervlerle **130 attempt** senaryosu geçerlidir. E2’nin finalde uygulanabilirliği gerçek deney tasarımında belirlenir; sonuca bakılarak daha kötü koşulun testten çıkarılması değildir.

36 veya 40 **final** soru seçilseydi dört koşullu ana sayılar sırasıyla 144 ve 160, aynı 30 teknik/retry rezerviyle 174 ve 190 olurdu. Prefreeze yedek adaylar modelle puanlanmadığı için seçilen 30 final planında bu artış yoktur. Bunlar planlama hesabıdır; gerçekleştirilmiş çağrı sayısı değildir.

Aşama 3–4’ün exact response reuse izni korunur: aynı soru input’u, model/config, exact packet ve citation/provenance eşlemesi varsa kayıtlı yanıt yeniden kullanılabilir. Kaydın `reused_from` bağlantısı saklanır; yeni API çağrısı yapılmış gibi sayılmaz. Farklı context, source mapping veya prompt’a eski cevabı taşımak bu izin kapsamında değildir. Bu nedenle soru–koşul sayısı, benzersiz gerçek API çağrı sayısıyla aynı olmak zorunda değildir; gerçekleşen call/attempt sayıları ayrıca raporlanır.

---

## 12. Risk kaydı ve zaman planı

### 12.1. Önceliklendirilmiş riskler

Olasılık ve etki değerleri ölçülmüş frekanslar değil, bu küçük değerlendirme için nitel planlama yargılarıdır. Öncelik, assessment uyumu ve gold/leakage riskini önceleyerek verilmiştir.

| Öncelik | Risk | Olasılık / etki | Hafif tespit ve kontrol | Kapatılmadan ilerlenir mi? |
|---:|---|---|---|---|
| 1 | Unsupported veya hallucinated gold | Orta / çok yüksek | Her required fact için gerçek span ve ikinci okuma | Hayır |
| 2 | Test soru/gold’unun tuning veya hypothesis seçimine girmesi | Orta / çok yüksek | Freeze, ayrı dev görünümü, zamanlı karar/access kaydı | Etkilenen test sürümü geçerli sayılmaz |
| 3 | Insufficient etiketinin yalnız retrieval miss’e dayanması | Yüksek / yüksek | Tam bounded scope audit; eksikse pending/reject | Hayır |
| 4 | Yanlış parent/variant eşleşmesi | Orta / yüksek | Source resolver, metadata cardinality, variant qualifiers | Hayır |
| 5 | Sahte joint gerekliliği; title prefix ile kategori doldurma | Yüksek / yüksek | Bütün tür kapsamlarında removal kontrolü; esaslı metadata fact | Hayır |
| 6 | Hatalı source ID, offset veya eski chunk mapping | Orta / yüksek | Source/field hash, exact quote, sürümlü source–chunk zinciri | Hayır |
| 7 | 30/10/20 ve split × kategori kapasitesinin sağlanamaması | Orta / yüksek | Kaynak preflight, aynı slotta deterministik reserve, exact sayım | Hayır |
| 8 | Doğru alternatif review’ün eksik gold yüzünden cezalandırılması | Yüksek / yüksek | Sufficient alternatives, unjudged status, gerekirse simetrik enrichment | Sınırı açıkça raporlanarak; exhaustive iddia yok |
| 9 | Review/metadatadan unsupported klinik veya genel ürün sonucu | Orta / yüksek | Attribution, scope ve material-extra-claim kontrolü | Gold hatası varsa hayır |
| 10 | Cross-split paraphrase veya kopya kanıt | Orta / yüksek | Entity–intent–fact QA, source duplicate exclusions | Final soru çiftinde çözülmeden hayır |
| 11 | Tek annotator’ın iki okumasının bağımsız verification sanılması | Yüksek / orta-yüksek | Review mode ve gerçek reviewer kimlikleri | Dürüst sınırlama ile evet |
| 12 | Soru/QA ve sonraki scoring süresinin küçümsenmesi | Yüksek / yüksek | Temsili pilot, gerçek süre kaydı, optional işler için kesme sırası | Minimum kalite düşürülerek değil |
| 13 | Modelin kendi gold’unu onaylayan judge döngüsü | Orta / yüksek | Gold source verification insanda; minimumda judge yok | Bu minimum tasarımda önlenir |
| 14 | No-retrieval başarısına göre soru silme | Orta / çok yüksek | Model çıktısı gelmeden freeze; candidate-ret reasons | Hayır |
| 15 | Yalnız iyi case’lerin raporlanması | Orta / yüksek | Önceden case-selection ilkesi, varsa regression/counterevidence | Rapor düzeltilmeden hayır |
| 16 | Yirmi testten güçlü istatistiksel genelleme | Yüksek / orta | Pay/payda, paired farklar, küçük kategori uyarısı | Ölçülü yorumla evet |
| 17 | Sadece aggregate skor saklanması | Orta / yüksek | Per-question/fact/claim judgments ve exact packet | Offline reproduction şartı için hayır |
| 18 | Negatif ifade biçiminin label ipucu vermesi | Orta / orta-yüksek | Scope kalıplarını pozitif/negatiflerde doğal ve tutarlı kullan; blind question-only QA | Düzeltilebilir; yeniden QA gerekir |
| 19 | Public product memorization’ın experimenter leakage ile karıştırılması | Belirsiz / orta-yüksek | Paired NR sonucu ve iki ayrı sınırlama | Belirsizliği açıklayarak evet |
| 20 | Final test sonrası invalid öğeyle geçerli test sayısının 19’a düşmesi | Orta / yüksek | Prefreeze tam QA; formal amendment/new evaluation version | ≥20 şartı karşılanmış gibi raporlanamaz |

### 12.2. Aşama 5 için 120 dakikalık hedef

| İş | Hedef dakika | Çıktı / sınır |
|---|---:|---|
| Source viewer/resolver kontrolü, grup/slot preflight ve temsili pilot | 15 | En az bir basit lookup, bir joint ve bir evidence-limit adayında gerçek işlem süresi görülür |
| 24 answerable soru: kaynak doğrulama, facts, sufficient sets, doğal wording | 45 | Çoğu 1–3 fact; kısa ve hazır canonical dossier varsayımı |
| 6 evidence-limit soru: 4 full insufficient + 2 partial, tam scope audit ve annotation | 30 | Audit source listesi ve gerekçesi tamamlanır |
| Bütün 30 soruda ilk gold gizli ikinci geçiş; gerekli düzeltmeler | 20 | Semantik açık kalmaz; aynı kişi ise self-review diye kaydedilir |
| Sayımlar, duplicate/ID kapıları, projection/manifest ve freeze | 10 | 30/10/20, version/hash ve QA raporu |
| **Toplam** | **120** | Sonraki model cevaplarının scoring süresi dahil değil |

**Bu sıkı bir hedef; ölçülmüş süre değildir.** Answerable soru başına 45/24 ≈ 1,9 dakika ve ikinci geçişte 20/30 ≈ 40 saniye, ancak kaynakların kısa ve lookup/quote extraction akışının hazır olduğu durumda mümkündür. Tam 1.000 kelimelik bütün dossier’lar, karmaşık variant’lar veya uzun çelişki incelemeleri bu varsayımı bozabilir. Üst sınır bir hedef ortalama değildir. Pilot, kısa örneklerde yalnız typing’i ölçüp zor soruların audit yükünü atlamamalıdır.

Ek altı tam adayın tamamının gerektiği durum 120 dakikaya kendiliğinden sığmış sayılmaz. Ön taramada erken eleme, aynı work block içindeki replacement ve genel buffer kullanılabilir; gerçek süre kaydedilir. İlk pilot, bu hızın mümkün olmadığını gösterirse zaman planı **testten önce** değiştirilir veya sekiz saat içinde tüm kapsamın tamamlanamayacağı açıklanır. Eksik QA “yapıldı” sayılmaz.

### 12.3. Bütün sekiz saat için revize dağılım

| Aşama | Önceki öneri | Yeni hedef | Değişimin gerekçesi |
|---|---:|---:|---|
| Setup / ortam | 20 dk | 20 dk | Temel hazırlık |
| Aşama 2 data ve provenance | 75 dk | 75 dk | Source doğruluğu korunur |
| Aşama 3 representation / retrieval | 75 dk | 55 dk | Tek seçilmiş baseline; ek retrieval framework veya seçenek denemesi yok |
| Aşama 4 generation / citation / NR | 45 dk | 35 dk | Önceki belirli sözleşme uygulanır; ek judge kurulmaz |
| Aşama 5 evaluation data ve QA | 70 dk | **120 dk** | Evidence ve negatives denetimi; tam ikinci geçiş |
| Dev değerlendirme, hipotezler ve bağlantılı deneyler | 90 dk | 80 dk | Hedefli tek müdahale ve ayırt edici E2; dev scoring dahil |
| Final test, sonuç değerlendirme, case/report/ZIP | 90 dk | 80 dk | Final scoring dahil; kaydedilmiş artifact’lardan raporlama |
| Genel buffer | 15 dk | 15 dk | Gerekirse aday düzeltmesi/teknik gecikme |
| **Toplam** | **480 dk** | **480 dk** | |

Bu tablodaki süre azaltmaları, önceki aşamaların zaten tamamlandığı iddiası değildir. Dar kapsam ve hazır karar şartnamesinin implementasyonu hızlandıracağı **varsayımıdır**. Gerçek kurulum/dataset işlemleri daha uzun sürerse tablo yeniden ele alınmalıdır; sekiz saatin kolayca yeteceği garantisi verilmez.

**Scoring yükünü saklama:** Dört koşul uygulanırsa dev’de 40, final testte 80 cevap vardır. Her cevap 180 kelimelik üst sınıra ulaşırsa yalnız 120 yanıt 21.600 kelimedir; evidence ve judgments bunun dışındadır. E2 yalnız dev’deyse toplam 100 cevap, finalde 60 cevap olur. Aynı sorunun gold’unu bir kez açıp koşul isimleri gizlenmiş cevapları karşılaştırmalı puanlamak süreyi azaltabilir; bu yeni gerçek pilot gerektirir.

Final 80 dakika, çağrıların tamamlanması + 60–80 yanıtın değerlendirilmesi + rapor/ZIP için sıkıdır. Asenkron çağrı sırasında bağımsız paketleme işleri ilerleyebilir; bu insan scoring süresini sıfırlamaz. Test açıldıktan sonra süre kazanmak için kötü koşul veya soru çıkarılmaz. Bitmeyen iş ve gerçek call/runtime sayıları açık raporlanır.

### 12.4. Minimum, optional ve stop/go

| Minimum kabul standardı | Zaman varsa eklenebilir |
|---|---|
| 30 accepted; 10 dev / 20 test; seçilen kategori kotaları | Gelecekte yeni evaluation sürümünde daha fazla soru |
| Her gold fact/source kontrolü; bütün final öğelerde ikinci geçiş | Gerçek bağımsız ikinci reviewer |
| Joint necessity ve F scope audit | Önceden ilan edilmiş simetrik relevance enrichment |
| Corpus/split/gold/metric sürüm ve freeze kayıtları | Daha geniş secondary-tag coverage |
| Test gold’u tuning’den ayrı; aynı corpus ve paired koşullar | Ek bootstrap/uncertainty analizi, uygun grain ve sınırlarla |
| Exact context, outputs ve insan judgments; offline aggregate | Ayrı doğrulanmış otomatik judge karşılaştırması |
| Dürüst limitations ve genuine label amendments | Daha gelişmiş candidate/dossier viewer |

**Stop:** Unsupported gold, belirsiz identity, kırık source mapping, tamamlanmamış negatif audit, sahte joint, yanlış sayımlar, unresolved duplicate veya testten etkilenmiş tuning varsa ilgili kapı geçilmez.

**Go, sınırlaması açıklanarak:** Tek annotator, küçük kategori sayıları, eksik alternatif qrels, public-data memorization belirsizliği ve amaçlı kategori dağılımı. Bunlar gerçek kaynak/gold kontrolünü atlama izni değildir.

---

## 13. Kararların sınıflandırılması

| Karar zamanı / sınıfı | Bu raporun kararı | Tamamlandığının kanıtı |
|---|---|---|
| **Decide before generation — soru yazımından önce** | 30 final + gerektiğinde 6 ek aday; beş kategori; 24/2/4 answerability; bir soru/grup; manual evidence-first; source grouping/split sırası; English scope ilkesi | Annotation guidelines ve source-candidate protokolü |
| **Validate on actual corpus records** | Source IDs/fields, metadata cardinality, parent/variant ilişkileri; her split/kategori için ayrı uygun gruplar; joint gerekliliği; negative scope; kaynak/QA süreleri | Gerçek dossier, resolver sonuçları ve pilot süre kaydı |
| **Freeze before tuning** | Corpus snapshot; final question/membership; required facts/variants; evidence sets; initial qrels; answerability; QA; annotation guideline; candidate/duplicate kayıtları | V1 immutable artifact’lar, hashes ve freeze zamanı |
| **Defer to Stage 6 metrics** | Recall/MRR/nDCG’nin grain ve k değerleri; exact partial credit/weights; N/A/error aggregation; claim/citation rubric ayrıntıları; uncertainty yöntemi | Baseline sonuçları yorumlanmadan önce sürümlenmiş başlangıç metric suite; final test öncesi kesin freeze |
| **Defer until baseline results** | Gerçek dev zayıflığı; dört hipotez; seçilecek müdahale; E1 ve alternatif açıklamayı ayıran E2; uygulanabilir final varyantlar | Zamanlı RESEARCH_LOG; müdahaleden ve E2’den önce predictions |
| **Never revise after final-test access without documented amendment** | Test membership/meaning, gold facts, answerability, evidence hükümleri, metric/rubric/inclusion policy, final koşul listesi | Formal amendment, eski/yeni sürüm, erişim durumu, simetrik yeniden scoring; gerekiyorsa invalid/new evaluation version |

**Sıra nüansı:** Gold ve soru seti bu aşamada tuning öncesi freeze edilir. Aşama 6 metric ayrıntıları sonraki aşamada tasarlanabilir; test sonucu görüldükten sonra avantajlı tanım seçilemez. Dev’de metric/rubric değişikliği gerçekten gerekiyorsa neden ve sürüm saklanır, bütün dev koşulları aynı tanımla yeniden hesaplanır; geçmiş sonuçlar silinmez.

---

## 14. Nihai karar matrisi

Güven, uygulamanın başarı oranı değil, önerinin bu görev için metodolojik uygunluğuna ilişkin yargıdır. Kaynak-kayıt kapasitesi ve dakika tahminlerinde güven daha düşüktür.

| Karar | Önerilen seçim | Alternatifler | Kanıt / gerekçe | Güven | Hâlâ gerekli doğrulama |
|---|---|---|---|---|---|
| Final büyüklük | **30; 10/20** | 36–40 veya 60+ | [Assessment minimumları](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) + bütün koşullarda annotation/scoring maliyeti | Orta–yüksek | 30 kabul edilebilir öğe; pilot süre; invalid-test riski |
| Aday tamponu | Gerektiğinde **6 ek tam aday**, aynı slot/split | Tamponsuz; 36 final | Prefreeze kaynak hatasını sonuç görmeden değiştirme olanağı | Orta | Ret oranı ve buffer yeterliliği |
| Taksonomi | M5/R5/C8/D6/F6; E/G tags; H dışarıda | Eşit beş kategori veya sekiz ayrı kategori | Assessment joint şartı + farklı evidence ihtiyaçları; [BEIR](https://arxiv.org/abs/2104.08663v4) yalnız çeşitlilik ilkesine destek | Yüksek ilke / orta adet | Gerçek kaynak ve secondary-tag coverage |
| F davranışı | 4 full insufficient + 2 partial | Altı full abstention; negatifleri çıkarma | [UAEval4RAG](https://aclanthology.org/2025.acl-long.415/); davranış çeşitliliği | Orta–yüksek | Her alt türün tamamlanmış audit’i |
| Üretim | Manual evidence-first | LLM-first, metadata-only template | Kaynak kontrolünü merkezde tutma; [synthetic evaluation çalışmasının](https://arxiv.org/abs/2508.11758v2) aktarım sınırları | Yüksek | Doğallık, 1–3 fact kapsamı ve süre |
| Kaynak seçimi | Product-first deterministic order | Random review-first, model failure-first | Review sayısına bağlı aday ağırlığını azaltma; sonuç odaklı seçimden kaçınma | Yüksek ilke | Aday havuzu ve ret bias’ı |
| Split | Predraft parent/group hash + kota + duplicate QA; bir soru/grup | Random question; yalnız source; yalnız template split | [Overlap araştırması](https://aclanthology.org/2021.eacl-main.86/) + düşük ek prosedür maliyeti | Orta–yüksek | Her hash splitte her kategori için farklı uygun gruplar |
| Gold | Atomik facts + source/field/span + OR-of-AND sets | Sadece reference text veya chunk IDs | [KILT](https://aclanthology.org/2021.naacl-main.200/), [AIS](https://aclanthology.org/2023.cl-4.2/), [Q-CARE](https://arxiv.org/abs/2608.11238v3) ile uyumlu ayrımlar | Yüksek | Exact quote/mapping ve semantic support |
| Joint kabulü | Bütün R-only ve M-only kapsamlarında eksik required fact; birleşim yeterli | İki belge/label saymak | Assessment gerekliliği; [CRUMQs](https://arxiv.org/html/2510.11956v3) kaynak necessity/shortcut odağı | Yüksek ilke | Başka kaynakta tek-tür shortcut olmadığının denetimi |
| Negatif kabulü | Mevcut, net ürün; bounded tüm-kapsam audit | Top-k miss; metadata field null; corpus dışı ürün | Yokluk iddiasının kapsamını doğrulama; [Sufficient Context](https://arxiv.org/html/2411.06037v3) ile context/corpus ayrımı | Yüksek ilke / orta eşik | ≤20 review/≤1.000 kelime aday ve tam inceleme |
| QA | Her soruda kaynak kontrolü + blind self-review | Yalnız spot-check; otomatik judge onayı | Küçük sette bozuk gold etkisi; [FaithBench](https://aclanthology.org/2025.naacl-short.38/) ve [rubric çalışması](https://arxiv.org/abs/2609.02942) | Yüksek minimum / sınırlı bağımsızlık | Gerçek review kaydı ve semantic açıkların kapanması |
| Eksik relevance | Known-evidence adlandırması; unjudged ayrı; enrichment optional/simetrik | Gold’u exhaustive saymak | [Eksik judgments](https://www.nist.gov/publications/retrieval-evaluation-incomplete-information) ve [pooling](https://trec.nist.gov/howto.html) | Yüksek | Judgment scope ve varsa alternatifler |
| NR adaleti | Aynı factual gold; retrieval/citation N/A; dış doğruluk ve corpus scope ayrı | NR’yi citation yokluğundan yanlış sayma; NR başarılı soruyu silme | Matched baseline amacı; [SeedRG](https://arxiv.org/abs/2605.08838v1) yöntemini sınırlı aktarma | Yüksek | Rubric edge-case pilotu |
| Artifact | Her sürümde tek canonical gold + türetilmiş views; exact outputs/judgments | Ayrı elle düzenlenen gold’lar; yalnız aggregate | Assessment’ın offline reproduction şartı | Yüksek | ZIP’ten eksiksiz offline yeniden hesaplama |
| Zaman | 120 dk Stage 5; toplam 480 dk; gerçek pilot | Önceki 70 dk; daha büyük eval seti | Bu raporun açık iş/maliyet hesabı | Orta–düşük | Gerçek kaynak ve scoring hızı |
| Hipotez / E1 / E2 | Dev bulgusuna bırak | Önceden enrichment/rerank/prompt kazananı seçmek | Assessment’ın araştırma sırası | Yüksek | Frozen dev sonuçları ve müdahale öncesi kayıt |

### 14.1. Verilen karar ağırlıkları nasıl uygulandı?

| Ölçüt | Ağırlık | Bu seçime etkisi |
|---|---:|---|
| Assessment compliance | %25 | 30/10/20, gerçek joint sorular, aynı corpus ve üç evaluation boyutu zorunlu kapılar |
| Gold-answer/evidence validity | %25 | Soru sayısını büyütmek yerine her fact/span ve negatif kapsamı kontrol |
| Leakage / scientific integrity | %20 | Predraft grouping, test erişim sınırı, NR başarısına göre filtrelememe, amendment audit |
| Simplicity / speed | %15 | Manual 30 soru, yeni judge/framework yok, az sayıda conditional schema alanı |
| Reproducibility / experiment readiness | %15 | Tek canonical gold, version/hash, exact packet ve per-claim saved judgments |
| **Toplam** | **%100** | |

Alternatiflere doğrulanmamış “8,7/10” türü sayılar verilip sahte hassasiyet üretilmedi. Ağırlıklar öncelik sırası olarak uygulandı: hız kazanımı, kanıt standardını veya test bütünlüğünü düşürmek için kullanılmadı.

---

## 15. Aşama 5 implementation-readiness checklist

Aşağıdaki kutular **gelecekteki uygulamada** kanıtı görülerek işaretlenmelidir. Bu raporun yazılması onları tamamlanmış hale getirmez.

### Kapı 1 — Girdi ve corpus

- [ ] Özgün assessment metni, araştırma tarihi ve önceki rapor kararları referanslanmış.
- [ ] En az 25.000 uygun source review ve mevcut matching metadata gerçek corpus manifest’inde doğrulanmış.
- [ ] Source resolver, canonical transform, parent/variant ve metadata 0/1/çoklu eşleşme kuralları çalışıyor.
- [ ] Corpus knowledge boundary ve source-exposure alanları açık; soru/gold index’e girmiyor.
- [ ] Corpus fingerprint sabit; aynı corpus bütün koşullarda kullanılacak.

**Geçiş ölçütü:** Gerçek source ID’den canonical metin ve lineage’a erişiliyor; source completeness/scope belirsizliği saklanmıyor.

### Kapı 2 — Predraft aday ve split

- [ ] Beş kategori, exact 10/20 tahsis, 24/2/4 answerability ve bir soru/grup kuralı yazılı.
- [ ] Seed 42, iki ayrı namespace, group serialization ve hash/mod3 ataması kayıtlı.
- [ ] Her splitte kategori ve F alt türü kotalarının tamamını aynı anda karşılayan farklı grup–slot rezervasyonu gerçek kaynaklarda doğrulanmış.
- [ ] Joint/F için audit büyüklüğü ve gerçek pilot süre doğrulanmış.
- [ ] Candidate order, QA retleri ve en fazla altı ek tam adayın kullanımı izleniyor.

**Geçiş ölçütü:** Sorular model sonucuna göre seçilmiyor; test kotaları için gruplar sonradan taşınmıyor.

### Kapı 3 — Evidence-first annotation

- [ ] Her accepted soruda açık ürün/scope ve doğal İngilizce soru var.
- [ ] Her required fact doğrulanmış source/type/field/span/quote’a bağlı.
- [ ] Answerable/partial sorularda en az bir sufficient set destekli bölümün tamamını karşılıyor; alternatiflerin OR/AND anlamı doğru. Full-insufficient sorularda pozitif set listesi boş, scope audit tamamlanmış.
- [ ] Sekiz joint soruda metadata-only ve review-only gereklilik denetimi tamamlanmış.
- [ ] Altı synthesis sorusunda en az iki ayrı, anlamlı kopya olmayan review gerekli.
- [ ] Dört full insufficient ve iki partial için tam scope audit var; scope-context pozitif gold sayılmıyor.
- [ ] Review attribution, numeric unit, zaman, variant ve conflict nitelemeleri korunmuş.
- [ ] NR için aynı factual gold; corpus sınırı ile dünyasal doğruluk ayrımı guidelines’ta açık.

**Geçiş ölçütü:** Unsupported gold, çözülemeyen identity veya “top-k’de yok” temelli negatif etiket kalmamış.

### Kapı 4 — QA ve freeze

- [ ] Bütün 30 soruda ilk gold gizlenerek ikinci geçiş yapılmış; reviewer ve review mode doğru yazılmış.
- [ ] Accept/revise/reject ve değişiklik kayıtları tamamlanmış.
- [ ] Cross-split entity/fact/source duplicate kontrolü geçmiş.
- [ ] JSON/ID/quote/offset/set referansları ve conditional invariants geçerli.
- [ ] Final sayımlar tam 10 dev / 20 test; kategori ve answerability tablolarıyla eşleşiyor.
- [ ] Canonical gold, projections, source scopes, QA/guideline/split/evaluation manifest’leri v1 olarak dondurulmuş.

**Geçiş ölçütü:** V1 dosyalar ve hash’ler mevcut; pending soru veya annotation kalmamış. Sentetik örnekler gerçek gold’a alınmamış.

### Kapı 5 — Development ve final test hazırlığı

- [ ] Tuning akışı yalnız dev görünümünü kullanıyor; test gold’u hypothesis/prompt geliştirme bağlamına taşınmıyor.
- [ ] Aşama 6 için fact/support/citation/relevance/N/A/error etiketleri yeterli.
- [ ] Başlangıç metric/rubric ve N/A/error politikası baseline sonuçları yorumlanmadan önce sürümlenecek; final testten önce kesin freeze yapılacak.
- [ ] B/NR ve uygulanabilir E1/E2 koşulları aynı soru kimlikleriyle eşleştirilebiliyor.
- [ ] Gerçek dev zayıflığından sonra müdahaleden önce dört hipotez yazılacağı planlanmış.
- [ ] E2 prediction’ı önceden kaydedilecek; bu rapor final müdahaleyi seçmiş sayılmıyor.
- [ ] Case-selection ve post-test amendment ilkeleri yazılı.
- [ ] Source evidence, exact packets, requests/responses, per-claim judgments ve sürümler ZIP’te tutulacak.
- [ ] Offline aggregate hesabı yeni generative çağrı gerektirmeden çalışacak; eksik kayıt sessizce API ile tamamlanmayacak.
- [ ] Gerçek süre/call sayıları ve tamamlanmamış işler raporlanacak.

**Aşama 5’in tamamlanma ölçütü:** Yalnız 30 soru cümlesinin yazılması değil; her birinin source evidence, answerability, necessity, split ve QA kaydıyla birlikte tuning öncesinde dondurulmuş olmasıdır. Bu rapor o uygulamanın karar şartnamesini verir; gerçek corpus üzerindeki acceptance gates henüz gelecekte tamamlanacaktır.




