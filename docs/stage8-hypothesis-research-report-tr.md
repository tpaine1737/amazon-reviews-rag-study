# AIMultiple — Aşama 8: Kök Neden Hipotezleri ve Araştırma Yönü

**Araştırma tarihi:** 19 Ekim 2026  
**Dil ve teslim biçimi:** Türkçe, tek Markdown karar raporu  
**Kapsam:** Araştırma ve deney hazırlığı; uygulama veya deney sonucu içermez.  
**Girdi:** `aimultiple-stage8-hypothesis-research-prompt(1).md` ve erişilebilen önceki aşama raporları  
**Durum:** `awaiting_dev_baselines` · `selected_weakness=null` · `selected_hypothesis=null` · `registration_status=template_not_registered` · `experiment_status=not_run`

> **Temel karar:** Sağlanan Aşama 6–7 belgesi bir değerlendirme ve baseline çalışma tasarımıdır. Gerçek dev cevapları, retrieval izleri, puanlar ve seçilmiş bir zayıflık verilmemiştir. Bu nedenle aşağıdaki dört hipotez **koşullu adaydır**. Araştırma hazırlığı tamamlanabilir; assessment’ın “gözlenen zayıflık için kanıta dayalı tek hipotez seçimi” koşulu bugün tamamlanmış sayılamaz.

## Bölüm 1 — Yönetici özeti

**Şu anda savunulabilir karar, bir kazanan seçmek yerine gerçek Aşama 7 kayıtlarıyla seçimi mümkün kılacak araştırma paketini hazırlamaktır.** Önceki rapordaki `selected_weakness=null` ve `awaiting_dev_baselines` durumunu koruyorum. Çalışma alanında bulunan araştırma raporları, tasarımın uygulandığını veya modelin belirli bir hata yaptığını göstermiyor. Bu raporda gerçek soru kimliği, hata sıklığı, baseline skoru, deney çıktısı veya ölçülmüş performans artışı bulunmuyor. Dayanak: [Aşama 6–7 raporu](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md).

Koşullu tasarımı tek bir **varsayımsal belirtiler ailesi** üzerinde somutlaştırıyorum:

> **S\* — Varsayımsal belirti:** Kaynak corpus’a göre tamamen yanıtlanabilir, gerçekten hem review hem metadata gerektiren bir dev sorusunda kullanılabilir RAG cevabı üretilmesine rağmen en az bir zorunlu bilgi eksik veya yanlış kalıyor; `C_fact < 1`.

Bu ifade bir proje bulgusu değildir. Aynı belirtinin farklı aşamalarda doğabilecek dört açıklamasını ayırmaya yarar:

| Aday | Dar mekanizma | Ayırt edici koşullu iz | Planlanan tek ana müdahale |
|---|---|---|---|
| H1 — Tamamlayıcı kanıtın seçim dışında kalması | Doğru metadata ilk 10 adayda bulunur; review ağırlıklı ilk 5 grup tamamlayıcı kanıta yer bırakmaz | Aday havuzunda yeterli kanıt vardır, ilk 5’te yoktur | Aynı adaylar ve aynı kapasite içinde, önceden tanımlı kaynak türü seçim kuralı |
| H2 — Metadata parçasında ürün bağlamının eksilmesi | Özellik parçası embedding’e ürün başlığından kopuk girer | Kanonik bilgi mevcuttur; ilgili parçanın embedding görünümünde kimlik bağlamı yoktur | Yalnız uygun metadata parçalarının embedding görünümüne kendi başlığını ekleme |
| H3 — Packing sırasında tamamlayıcı kanıtın düşmesi | Doğru kanıt ilk 5’tedir; token sınırına göre bütün grup çıkarılırken model girdisinden kaybolur | `H@5=1`, `DeliveredEvidenceHit=0`; gerçekten gönderilen paket bunu doğrular | Aynı ilk 5 içinde yalnız packing kabul/çıkarma kuralını değiştirme |
| H4 — Görünür kanıtla soru parçalarını kapsama başarısızlığı | Gerekli kanıt model girdisinde yeterlidir; mevcut talimat altında cevap bütün istenen parçaları karşılamaz | Yeterli actual context yanında `C_fact<1` | Aynı paket üzerinde yalnız soru parçalarının kapsanmasını vurgulayan tek talimat değişikliği |

Bu adaylar aynı anda farklı sorularda etkili olabilir. Birinde kazanım gözlenmesi diğerlerinin bulunmadığını veya tek bir nedenin kanıtlandığını göstermez. Mevcut dev izleri bir sınıfın gerekli koşulunu zaten dışlıyorsa o sınıf elenir; dört hipotez kotasını doldurmak için açıklanmış biçimde imkânsız bir mekanizma tutulmaz.

**Koşullu inceleme sırası:** Önce gold ve kaynak kimliğinin geçerliliğini doğrula; sonra bilginin temsil, aday sıralama, seçilen gruplar, gerçekten gönderilen context ve cevap aşamalarından hangisinde ilk kez kaybolduğunu belirle. Bu sıra bir hipotezin ampirik üstünlüğü değildir. H1–H4 arasındaki seçim ancak gerçek izler, karşı örnekler, temiz bir müdahale ve yapılabilir E2 birlikte değerlendirildiğinde yapılabilir.

Literatür taraması retrieval kapsamı, chunk bağlamı, görünür kanıtın kullanılması ve citation faithfulness arasındaki ayrımı destekleyen birincil çalışmaları içeriyor. 2025–2026 çalışmaları da incelendi; Ekim 2026 preprint’i hakemli sonuç gibi sunulmadı. Kaynakların bulguları, bu corpus veya seçilmiş Gemini sürümü üzerinde elde edilmiş sonuçlar değildir. Ayrıntılı kaynak–karar bağlantıları Bölüm 4’tedir.

**Bütçe açısından yeni karar:** Önceki 480 dakikalık planın Aşama 7 sonrasında bıraktığı 160 dakika, burada ayrıntılandırılan iyimser 185 dakikalık kalan işe yetmiyor. Araştırma/kayıt için 35, sonraki E1+E2 için 40, final değerlendirme/rapor için 95 ve buffer için 15 dakika ayrıldığında **25 dakikalık açık** oluşuyor. Gerçek süre defteri olmadığı için bu açık kapanmış sayılamaz. Detaylar Bölüm 12’dedir.

Bu çalışma sırasında yeni değerlendirme sorusu yazılmadı; corpus arşivleri veya model ağırlıkları indirilmedi; proje verileri üzerinde retrieval, embedding, generation, judge veya deney çalıştırılmadı; held-out test soruları, gold’u, cevapları ve skorları açılmadı. İstenen yeni araştırma raporu dışında proje dosyası veya gerçek `RESEARCH_LOG.md` oluşturulmadı/değiştirilmedi.

## Bölüm 2 — Assessment kısıtlarının ve sağlanan materyallerin doğrulanması

### 2.1. Gerçekte erişilen materyaller

[AIMultiple’ın özgün assessment belgesi](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) doğrudan okunabildi. Erişimde belge başlığı “Assessment Task Design, Build, and Self-Evaluate an End-to-End RAG Pipeline 2.md” olarak döndü; sabit bir `revisionId` verilmedi. Bu nedenle erişilen metin doğrulandı, fakat özgün belgenin değişmez bir revision’ının sabitlendiği iddia edilmiyor. Bu turda ayrıca bir assessment PDF’i sunulmadı.

| Materyal | Erişim ve niteliği | Bu rapora etkisi |
|---|---|---|
| Yeni Aşama 8 prompt’u | Yüklenen Markdown dosyası bütünüyle okundu | 15 bölümlük yapı, en az dört kart ve eksik dev verisi için koşullu çıktı uygulanıyor |
| [Aşama 1](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage1-research-report-tr.md) | Araştırma raporu erişilebilir | Teknoloji ve ücretsiz kullanım kısıtlarının geçmişi |
| [Aşama 2](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage2-data-research-report-tr.md) | Araştırma raporu erişilebilir | Corpus, örnekleme, join, kaynak kimliği ve provenance sözleşmesi |
| [Aşama 3–4](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage3-4-integrated-research-report-tr.md) | Bütünleşik mimari/prompt raporu erişilebilir | Representation, exact retrieval, packing, RAG/NR ve generator önerileri |
| [Aşama 5](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage5-evaluation-dataset-research-report-tr.md) | Soru/gold tasarım raporu erişilebilir | 10/20 split hedefi, kategori ve answerability dağılımı, evidence sözleşmesi |
| [Aşama 6–7](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md) | Metric ve dev baseline çalışma planı erişilebilir | Skor tanımları ve handoff; gerçek sonuç veya seçilmiş zayıflık içermiyor |
| Gerçek dev deney artifact’ları | Bu isteğe sağlanmadı; mevcut görünür dosyalarda bulunmadı | Gözlem, pay/payda, mekanizma skoru ve ampirik seçim yapılamıyor |
| Gerçek corpus/config manifest’i | Sağlanmadı | “25.000 kayıt işlendi”, “join oranı şu” veya “baseline bu pinlerle çalıştı” denemez |
| Held-out test | Soru/etiket/çıktı/skor incelenmedi | Dev kararlarının testten bağımsız kalması korunuyor |

Önceki araştırma kararları ile uygulama kanıtı farklı şeylerdir. Kullanıcı başka bir ortamda corpus’u hazırlamış veya baseline’ı çalıştırmış olabilir; burada o işlemlerin yapılmadığını değil, **doğrulayacak gerçek kayıtlarının sağlanmadığını** söylüyorum.

### 2.2. Özgün assessment’tan gelen bağlayıcı koşullar

Aşağıdaki koşullar doğrudan [özgün assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing) ile doğrulandı.

| Koşul | Aşama 8 karşılığı | Bugünkü durum |
|---|---|---|
| Toplam sekiz saat | Gerçek kullanılan süre düşülerek kalan süreyle karar verilir | Gerçek süre defteri eksik |
| En az 25.000 review ve bulunan eşleşen metadata | Aynı kaynak corpus bütün deneylerde korunur | Fiilî sayı/hash/join ölçümü eksik |
| Ücretsiz, açık kaynak, yerelde çalışabilen vector DB ve embedding; ücretsiz katman generator | Araştırma müdahalesi bu kısıtları bozamaz | Önceki öneriler korunuyor; hesap erişimi ölçülmüş değil |
| Dense RAG ve aynı generative model ile NR | Değişmemiş B ve NR çıktıları saklanır | Gerçek çıktılar eksik |
| En az 30 soru; tuning öncesi en az 10 dev, 20 test | Hipotez ve yaklaşım yalnız dev üzerinden seçilir | Tasarım mevcut; gerçek split manifest’i eksik |
| Retrieval, answer quality ve grounding dahil en az üç boyut | Bir boyut iyileşirken diğerinin bozulması görünür tutulur | Metric sözleşmesi mevcut; gerçek scorer/judgment eksik |
| Gözlenen bir zayıflık ve en az üç ilgili birincil kaynak | İlgililik gerçek zayıflığa bağlanır | Şimdilik yalnız S\* için koşullu kaynak eşlemesi |
| Müdahaleden önce en az dört hipotez; tek seçim ve erteleme gerekçeleri | Kartlar, tahminler ve gerekçeler sürümlenir | Dört şablon var; gerçek seçim ve preregistration yok |
| İki bağlantılı deney | E1 hedefli müdahale; E2 güçlü alternatif açıklama kontrolü | Yalnız hazırlık planı |
| Yaklaşım sabitlendikten sonra final test | Baseline’lar ve uygulanabilir varyantlar test edilir; yeniden tuning yapılmaz | Henüz bu aşamaya geçilemez |
| Sonuç, regresyon, başarısız koşu, belirsizlik ve üç vaka | Mevcutsa karşı kanıt da gösterilir | Gerçek vakalar bekleniyor |
| Tek ZIP; kod, config, evaluation ve çıktılar, `RESEARCH_LOG.md`, `REPORT.md` | Sonuçlar kaydedilmiş çıktılardan sıfır yeni generation çağrısıyla hesaplanabilir | İlerideki uygulama teslimatı; bu raporun gerçekleştirdiği iş değil |

### 2.3. Korunacak önceki tasarım kararları

Bu tablo **önerilen baseline sözleşmesini** özetler. Gerçek Aşama 7 snapshot’ı farklıysa farklar önce açıkça karşılaştırılır; eldeki baseline bu rapora uydurulmak üzere sessizce yeniden oluşturulmaz. Dayanaklar: [Aşama 2](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage2-data-research-report-tr.md), [Aşama 3–4](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage3-4-integrated-research-report-tr.md), [Aşama 5](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage5-evaluation-dataset-research-report-tr.md), [Aşama 6–7](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md).

| Katman | Korunacak sözleşme | Hipotez seçimine etkisi |
|---|---|---|
| Corpus | Exact-byte dedup sonrası en az 25.000 uygun review hedefi; sabit örnekleme, seed 42 ve eşleşen metadata | Deney için kaynak eklemek/silmek ayrı corpus değişikliğidir |
| Join | `parent_asin` üzerinden 0/1/çoklu eşleşme ayrımı; başlığa dayalı fuzzy veya keyfî ilk eşleşme yok | Yanlış entity bağlantısı, ranking başarısızlığı diye adlandırılamaz |
| Kaynak kimliği | `source_kind:full_decompressed_stream_SHA256:1_based_physical_line` | Arşiv hash’i, açılmış stream hash’i ve satır hash’i birbirinin yerine kullanılamaz |
| Span provenance | Kanonik normalize alanda Unicode code point, yarı açık `[start,end)`; alan yolu, transform sürümü ve hash | Kaynak ID’sinin bulunması tek başına gerekli span’ın görünürlüğünü kanıtlamaz |
| Belgeler | Review ve metadata ayrı; geniş metadata enrichment baseline’da kapalı | Kaynak türü ayrımı gerçek alanlara dayanır |
| Review kimlik eki | Güvenilir tekil metadata join’inden en çok 64 BGE tokenlık başlık eki baseline’da zaten açık | “Review’e ilk kez başlık eklemek” bu baseline için yeni H2 olamaz |
| Metadata başlığı | Başlık metadata gövdesinde bir kez bulunur; her metadata chunk’ına otomatik tekrarlanmaz | H2, yalnız başlıktan kopmuş metadata parçaları için anlamlı olabilir |
| Chunk | 320 BGE token gövde; uzun içerikte 40 overlap; gerçek birleşik girişte sessiz truncation yok | Boyut, kaynak sınırı ve görünür metin deney dışı değiştirilmez |
| Embedding | `BAAI/bge-base-en-v1.5`; revision `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a`; CLS, normalize fp32, 768 boyut, 512 token sınırı | H2 aynı encoder’da yalnız embedding görünümünü değiştirebilir |
| Arama | LanceDB 0.40.0; exact cosine; ilk 10 aday; başlangıçta ilk 5 grup | ANN kullanılmıyorsa “ANN recall kaybı” bu baseline’a uygun açıklama değildir |
| Sıralama | Yuvarlanmamış distance artan; eşitlikte tam chunk ID; sınır eşitliği politikası sabit | Görüntüde yuvarlanmış skorlar yeni sıra gerekçesi olamaz |
| Grup | Birincil chunk gövdesi ve varsa review’ün mevcut metadata kimlik segmenti | Beş grup, beş canonical source demek değildir |
| Packing | İlk 5’in altından bütün grup çıkarma; 6–10’dan backfill yok; aynı gösterim segmenti bir kez | H3, retrieval ile gönderilen context arasındaki kaybı ayırır |
| Input bütçesi | Kanıt en çok 3.000 Gemini token; toplam input plan sınırı 4.096; API token sayımıyla denetim | BGE ve Gemini token birimleri karıştırılmaz; aynı cap aynı gerçek uzunluk değildir |
| Generator | `gemini-3.8-flash`, Standard Interactions `v1beta`, `google-genai==2.31.0`; thinking low; düşünme dahil output cap 2.048 | Aynı model/API/config korunur; gerçek response metadata’sı kaydedilir |
| Sampling | `temperature`, `top_p`, sampling `top_k`, `candidate_count` ve seed gönderilmez | Seed’in gönderilmemesi “API seed desteklemiyor” iddiası değildir; determinizm varsayılmaz |
| Prompt/çıktı | RAG-P1 / NR-P1; dört JSON alanı: `answer`, `answer_status`, `citations`, `limitation`; answer+limitation en çok 180 İngilizce kelime ve üç ana nokta | H4 dışında prompt sabit; word cap H4’te de sabit |
| RAG / NR davranışı | RAG görünür kanıta atıf ve yetersizlik açıklaması; NR kendi bilgisiyle cevaplayabilir, `citations=[]` | NR’ye retrieval veya context grounding skoru atanmaz |
| Oturum | Tools, history ve memory yok; store/background/stream false | Gizli ek bilgi veya geçmiş cevap etkisi önlenir |
| Çıktı seçimi | Kaliteden bağımsız ilk tamamlanmış provider yanıtı; düzeltme/yeniden deneme yoluyla iyi cevap seçilmez | Karşılaştırmanın örnekleme kuralı sabittir |
| Teknik retry/cache | Soru-koşul başına en çok bir transient retry; toplam 20 retry rezervi; yalnız tam eşleşen request için cache | Koşul kaydı ile fiziksel API denemesi ayrı sayılır |
| Dev / test | Önerilen 10/20; ürün/source component düzeyinde split; test seçim için kapalı | Ortak corpus kullanımı, test sorusunu kullanmakla aynı şey değildir |

Önceki Aşama 3–4 raporundaki olası `k=3/5/10` denemesi, Aşama 6–7’de başlangıç baseline’ından önce uygulanacak ek tuning olarak kaldırılmıştı. Bu rapor başlangıç `k=5` kararını korur. Kaydedilmiş ilk 10 adayı okumak ile başka `k` üzerinde retrieval/generation çalıştırmak farklı işlemlerdir.

## Bölüm 3 — Gözlenen zayıflık ve development kanıtı

### 3.1. Bugün ne biliyoruz, neyi bilmiyoruz?

Gerçek bir dev gözlemi sunulmadı. Bu nedenle “metadata çoğunlukla gelmiyor”, “RAG, NR’den kötü”, “packing şu kadar soruyu bozuyor” veya “generator doğru kanıtı kullanmıyor” cümlelerinin hiçbiri bugünkü proje bulgusu olamaz.

S\*’ın operasyonel tanımı, **geçerli, tamamen yanıtlanabilir `review_plus_metadata` sorusu + kullanılabilir RAG cevabı + `C_fact<1`** birleşimidir. Burada `C_fact`, zorunlu nitelikler ve kaynak kapsamı korunarak karşılanan atomik required fact oranıdır. Sadece yanlış citation etiketi veya bütün gerekli bilgileri karşılayıp fazladan doğrulanmamış iddia ekleme bu tanıma kendiliğinden girmez. Bunlar farklı araştırma aileleri gerektirebilir. Metric dayanağı: [Aşama 6–7](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md).

### 3.2. Gerçek kayıtlarla doldurulacak evidence inventory

Aşağıdaki boşluklar **sıfır gözlem anlamına gelmez**; veri verilmediğini gösterir.

| Alan | Doldurulacak gerçek değer | Kontrol |
|---|---|---|
| Corpus/version/fingerprint | `<sağlanmadı>` | Gerçek eligible review sayısı; metadata sayısı; hash |
| Join coverage | `<pay / tanımlı payda sağlanmadı>` | Review veya unique parent paydası açık; 0/1/çoklu eşleşme ayrı |
| Dev soru kimlikleri ve ürün bileşenleri | `<sağlanmadı>` | Test kimliği değil; sabit dev manifest’i |
| B / NR model, prompt, config hash’leri | `<sağlanmadı>` | Ortak generator; izinli prompt farkları |
| Retrieval ve görünür paket izleri | `<sağlanmadı>` | İlk 10, seçilen 5, düşenler, actual request |
| Gold fact ve alternatif sufficient set’ler | `<sağlanmadı>` | Canonical source/field/span/transform |
| Metric/rubric/scorer sürümleri | `<sağlanmadı>` | Gözlem tanımı skor değişiminden bağımsız |
| Kullanılabilir yanıt / planlanan koşul | `<pay / payda sağlanmadı>` | Terminal failure ve pending ayrımı |
| S\* örnekleri / uygun joint dev soruları | `<pay / payda sağlanmadı>` | Yalnız kullanılabilir cevaplar; dışlamalar ayrıca |
| S\* örnekleri / tüm planlanan joint dev soruları | `<pay / payda sağlanmadı>` | Operasyonel kapsamı ikinci payda ile görünür tut |
| Kategori bazında A/G/H/D ve coverage | `<sağlanmadı>` | Ortalama yanında ham payda ve missingness |
| Destekleyici vaka kimlikleri | `<sağlanmadı>` | Exact response ve packet hash’ine bağla |
| Karşı örnek kimlikleri | `<sağlanmadı>` | Aynı varsayılan mekanizma varken başarılı cevaplar dahil |
| Seçilmiş gerçek zayıflık | `null` | Önceden seçilmiş ve desteklenmişse korunur |
| Gerçek harcanan süre / kalan quota | `<sağlanmadı>` | Zaman çizelgesi yeniden başlatılmaz |

### 3.3. Doldurulabilir vaka worksheet’i

Her satır gerçek bir dev sorusuna karşılık gelecek; burada soru üretilmiyor.

| Dev ID | Kategori / answerability | Ürün/component | Eksik/yanlış required fact | Gold alternatifleri | İlk 10’da erişim | H@5 | Actual D | C_fact / A | G ve citation bulgusu | Teknik/etiket sorunu | Doğrudan gözlem | Yorum / rakip açıklama |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `<gerçek ID>` | `<...>` | `<...>` | `<...>` | `<...>` | `<evet/hayır/bilinmiyor>` | `<...>` | `<...>` | `<...>` | `<...>` | `<...>` | `<...>` | `<...>` |

“İlk 10’da yok” yalnız kaydedilmiş aday havuzunda bulunmadığını gösterir. Tam sıralama kaydı olmadan “11. sıradaydı” veya “vektör araması hiç bulamıyor” denemez. Bir metadata kaynağının ID’sinin görülmesi de gereken `features` veya `details` alanının görünür olduğu anlamına gelmez; paket yalnız ürün başlığını içerebilir.

### 3.4. Dev verisi geldiğinde hata ailesini doğru yönlendirme

| Gerçek izde bulunabilecek durum | İlk araştırma yönü | H1–H4 ailesiyle ilişki |
|---|---|---|
| Kanonik fact var; yanlış parent/variant kaynak bağlanmış | Entity linkage ve provenance geçerliliği | Önce bu hata doğrulanır; salt ranking açıklaması seçilmez |
| Kanonik fact var; ilgili alan representation’da yok | Alan seçimi / transform kaybı | H2’nin başlık hipotezinden farklıdır; kart yeniden daraltılır |
| Doğru M/R ilk 10’da, seçilen 5 eksik | Kapsam ve seçim kapasitesi | H1 adayı |
| Doğru M/R seçilen 5’te, actual packet eksik | Packing | H3 adayı |
| Actual packet yeterli; required fact eksik | Generation ve kapsam talimatı | H4 ile güçlü generation rakipleri |
| Gerekli bilgiler doğru; citation ID yanlış | Citation üretimi, label bağlama ve çıktı ayrıştırma | Dört citation-specific mekanizma gerekir; retrieval kartları zorlanmaz |
| ID’ler geçerli; claim kaynak tarafından desteklenmiyor | Attribution, kapsam/epistemik tür, claim–label bağlantısı | `V` ile `CC/CP` ayrılır; doğru ID yeterli değildir |
| Kaynak yetersizken desteklenmeyen hedef cevaplanıyor | Abstention ve bilgi sınırı kalibrasyonu | H6 türü yeni koşullu aile; S\* zorla kullanılmaz |
| Meşru alternatif kanıt tanındığında “hata” kayboluyor | Gold / metric validity | Önce sürümlü annotation düzeltmesi; model iyileşmesi sayılmaz |
| Boş/bozuk response veya tamamlanmamış judgment | Teknik kullanılabilirlik / değerlendirme eksikliği | Kullanılabilir cevapta mekanizma arama paydasına gizlice alınmaz |

Başlangıçta corpus/gold hatalarını düzeltmek bir model müdahalesinin sonucu olarak sunulamaz. Kaynakta mevcut bir fact’in indeks görünümünden kaybolması ise soruyu geçersiz yapmaz; bu durum representation başarısızlığı olarak kalır. Geçerli alternatif görünür kanıtın tanınması, kayıtlı gold set’in hâlâ kaçırılmış olabileceği gerçeğini de değiştirmez. Bu ayrım [Aşama 5](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage5-evaluation-dataset-research-report-tr.md) ve [Aşama 6–7](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md) sözleşmesini korur.

### 3.5. Örneklem ve kullanılabilirlik sınırları

Önceki tasarım `review_plus_metadata` için dev/test **2/6**, bütün kategori toplamları için **10/20** soru hedefliyordu. Bu sayılar gerçek gerçekleşmiş soru veya hata sayıları değildir. İki joint dev sorusundaki sonuç bile, tüm ürünler için yaygın bir etki tahminine dönüştürülemez. Planlanan diğer dev kategori sayıları metadata lookup 2, single review lookup 2, multi-review synthesis 2 ve evidence limits 2’dir. Dayanak: [Aşama 5](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage5-evaluation-dataset-research-report-tr.md).

Tüm planlanan baseline koşulları kapatılmış, ilgili kullanılabilir yanıtların judgment’ları tamamlanmışsa; bazı terminal teknik başarısızlıklar ayrıca raporlanarak uygun, gözlenen bir zayıflık seçilebilir. “20 kullanılabilir cevap elde edene kadar” kaliteye göre yeniden deneme yapılmaz. Buna karşılık seçimi etkileyen gold veya semantic judgment hâlâ pending ise zayıflık ve hipotez seçimi dondurulamaz.

## Bölüm 4 — Kök neden araştırması: birincil kaynaklar

### 4.1. Tarama kapsamı ve kaynak statüsü

Canlı araştırma 19 Ekim 2026 referans tarihiyle yapıldı. Öncelik özgün makaleler, ACL Anthology, arXiv’in belirli sürümleri, yazar kopyaları ve resmî teknik belgelerdi. Aşağıdaki tablolar **S\* için koşullu ilgililik** gösterir. Gerçek zayıflık örneğin yalnız citation ise, retrieval kaynaklarının varlığı “o zayıflıkla doğrudan ilgili üç kaynak” şartını otomatik karşılamaz; ilgili kaynak altkümesi yeniden seçilmelidir.

Yayın yılı ile ilk preprint yılı ayrıldı. CIKM 2026 için kabul bilgisi bulunan L1’in 7–11 Kasım 2026 konferansı araştırma tarihinde henüz gerçekleşmemiştir. L10 Ekim 2026 preprint’idir. M2’de kurumsal bibliyografik kayıt ve özet okunabildi; kapalı tam metin okunmuş gibi kullanılmadı. Ledgerwood’un `10.1073/pnas.1812592115` kaydına yönelen PMC erişimi doğrulama engeline takıldığı için o çalışmaya içerik iddiası dayandırılmadı.

### 4.2. Tam künyeler ve doğrudan URL’ler

| ID | Tam künye ve doğrulanmış statü | Doğrudan kaynak |
|---|---|---|
| L1 | JungMin Yun; YoungBin Kim. **Beyond One-Shot Expansion: Contrastive Evidence Exploration for Multi-Hop Retrieval.** 2026. arXiv:2609.07050v1, 7 Eylül 2026; kayıtta CIKM 2026 kabul bilgisi. | <https://arxiv.org/abs/2609.07050> — tam metin: <https://arxiv.org/html/2609.07050v1> |
| L2 | Tong Chen; Hongwei Wang; Sihao Chen; Wenhao Yu; Kaixin Ma; Xinran Zhao; Hongming Zhang; Dong Yu. **Dense X Retrieval: What Retrieval Granularity Should We Use?** EMNLP 2024, 15159–15177. | <https://aclanthology.org/2024.emnlp-main.845/> — PDF: <https://aclanthology.org/2024.emnlp-main.845.pdf> |
| L3 | Renyi Qu; Ruixuan Tu; Forrest Sheng Bao. **Is Semantic Chunking Worth the Computational Cost?** Findings of NAACL 2025, 2155–2177. | <https://aclanthology.org/2025.findings-naacl.114/> — PDF: <https://aclanthology.org/2025.findings-naacl.114.pdf> |
| L4 | Max Conti; Manuel Faysse; Gautier Viaud; Antoine Bosselut; Celine Hudelot; Pierre Colombo. **Context is Gold to find the Gold Passage: Evaluating and Training Contextual Document Embeddings.** EMNLP 2025, 22594–22608. | <https://aclanthology.org/2025.emnlp-main.1150/> — PDF: <https://aclanthology.org/2025.emnlp-main.1150.pdf> |
| L5 | Hailey Joren; Jianyi Zhang; Chun-Sung Ferng; Da-Cheng Juan; Ankur Taly; Cyrus Rashtchian. **Sufficient Context: A New Lens on Retrieval Augmented Generation Systems.** ICLR 2025; arXiv:2411.06037v3, 23 Nisan 2025; ilk sürüm 2024. | <https://arxiv.org/abs/2411.06037v3> — yazar deposu: <https://github.com/hljoren/sufficientcontext> |
| L6 | Nelson F. Liu; Kevin Lin; John Hewitt; Ashwin Paranjape; Michele Bevilacqua; Fabio Petroni; Percy Liang. **Lost in the Middle: How Language Models Use Long Contexts.** Transactions of the Association for Computational Linguistics 12, 157–173, 2024. | <https://aclanthology.org/2024.tacl-1.9/> |
| L7 | Lovisa Hagström; Sara Vera Marjanovic; Haeun Yu; Arnav Arora; Christina Lioma; Maria Maistro; Pepa Atanasova; Isabelle Augenstein. **A Reality Check on Context Utilisation for Retrieval-Augmented Generation.** ACL 2025, Long Papers, 19691–19730. | <https://aclanthology.org/2025.acl-long.968/> — PDF: <https://aclanthology.org/2025.acl-long.968.pdf> |
| L8 | Jonas Wallat; Maria Heuss; Maarten de Rijke; Avishek Anand. **Correctness is not Faithfulness in Retrieval Augmented Generation Attributions.** ICTIR 2025, Padua, 18 Temmuz 2025; DOI 10.1145/3731120.3744592. | Yazarın yayımlanmış makale kopyası: <https://staff.fnwi.uva.nl/m.derijke/wp-content/papercite-data/pdf/wallat-2025-correctness.pdf> |
| L9 | JinWei Shi; Qizhuo Xie; Qianzi Hou; Zhipeng Wang; Wanting Su; Jianhua Zhao; Tao Zheng; Tieke He. **CoDA: Restoring Contextual Dominance via Copy-Encouraged Attention Intervention for Mitigating RAG Hallucinations.** Findings of ACL 2026, 11879–11892. | <https://aclanthology.org/2026.findings-acl.576/> — PDF: <https://aclanthology.org/2026.findings-acl.576.pdf> |
| L10 | Zizhuo Zhang; Xiong Peng; Jingwei Sun; Rong Yao; Borui Jiang; Bo Han. **Rethinking Faithfulness in LLMs: A Pairwise Context-Sensitive Perspective.** arXiv:2610.07894v1, 6 Ekim 2026; preprint. | <https://arxiv.org/abs/2610.07894> — tam metin: <https://arxiv.org/html/2610.07894v1> |
| L11 | Wenhan Xiong; Xiang Lorraine Li; Srini Iyer; Jingfei Du; Patrick Lewis; William Yang Wang; Yashar Mehdad; Wen-tau Yih; Sebastian Riedel; Douwe Kiela; Barlas Oğuz. **Answering Complex Open-Domain Questions with Multi-Hop Dense Retrieval.** arXiv:2009.12756v2, 19 Şubat 2021; ilk sürüm 2020. | <https://arxiv.org/abs/2009.12756> |
| M1 | Brian A. Nosek; Charles R. Ebersole; Alexander C. DeHaven; David T. Mellor. **The preregistration revolution.** PNAS 115(11), 2600–2606, 2018; DOI 10.1073/pnas.1708274114. | DOI: <https://doi.org/10.1073/pnas.1708274114> — erişilen özgün makale PDF’i: <https://psychologicalsciences.unimelb.edu.au/__data/assets/pdf_file/0007/2888098/The-preregistration-revolution.pdf> |
| M2 | Norbert L. Kerr. **HARKing: Hypothesizing After the Results are Known.** Personality and Social Psychology Review 2(3), 196–217, 1998; DOI 10.1207/s15327957pspr0203_4. | Kurumsal kayıt ve özet: <https://kar.kent.ac.uk/41330/> — DOI: <https://doi.org/10.1207/s15327957pspr0203_4> |

### 4.3. Bulguların bu araştırmaya nasıl uygulandığı

Bu tablodaki “karar” sütunu benim proje uyarlamamdır; yazarların Amazon Health & Personal Care üzerinde verdiği bir öneri değildir.

| ID | Özgün ortam ve çekirdek bulgu | S\* ile mekanizma bağlantısı | Aktarılabilirlik ve neyi kanıtlamadığı | Araştırma kararı |
|---|---|---|---|---|
| L1 | MuSiQue, HotpotQA ve 2Wiki üzerinde iteratif, contrastive evidence exploration ve coverage odaklı son sıralama incelenir. Ablasyonlar tamamlayıcı kanıt kapsamasının katkısını ayırmaya çalışır. | Tek seferlik benzerlik sırasının çok kaynaklı ihtiyacı tamamlamaması H1 ile uyumludur. | Farklı retriever/reader’lar ve birden fazla LLM adımı vardır. Paket yöntemin kazancı yalnız coverage kuralına veya bizim modele mal edilemez. | İlk 10’a erişim ile gerekli bütün evidence set’in seçilmesini ayrı gözle. LLM query expansion yöntemini sekiz saatlik projeye taşımaya çalışma. |
| L2 | Wikipedia temelli beş QA veri kümesinde passage, sentence ve proposition birimleri karşılaştırılır; LLaMA-2-7B deneylerinde 100/500 retrieved-token bütçeleri kullanılır. Daha küçük birimler bazı koşullarda bilgi yoğunluğunu artırır. | Representation ve retrieval birimi H2/H1 ayrımını etkileyebilir. | Proposition üretimi kaynak dönüşümü içerir. Review deneyimini daha kesin bir ürün iddiasına dönüştürme riski burada ayrıca önemlidir. Aynı k, aynı token bütçesi değildir. | Genel chunking değişikliğini başlık bağlamı hipotezine karıştırma; görünür evidence ve gerçek tokenları ayrıca izle. |
| L3 | Document retrieval, evidence retrieval ve answer generation görevlerinde semantic chunking’in ek maliyeti her koşulda tutarlı yarar sağlamaz; değerlendirme ölçütleri görevler arasında farklıdır. | S\* görüldüğünde otomatik semantic chunking yükseltmesine karşı kanıttır. | Sonuçlar kullanılan encoder, veri ve similarity ölçütleriyle sınırlıdır; bütün semantic chunking yöntemlerinin yararsızlığını göstermez. | 320/40 baseline’ını gerekçesiz değiştirme. Ancak gerçek sınır/temsil kaybı varsa dar bir alternatif düşün. |
| L4 | ConTEB, parçanın dışındaki belge bağlamını gerektiren örnekler içerir. Insurance bölümünde ülke kimliği yalnız başlıkta olabilir. Contextual yöntemlerin kazancı veri kümeleri arasında aynı değildir. | Başlıktan ayrılmış metadata özellik parçası H2 için doğrudan benzer bir mekanizma sağlar. | Bağlam ihtiyacı kontrollü biçimde oluşturulmuş görevler ve farklı uzun-context modelleri vardır. BGE’nin 512-token CLS görünümünde aynı etki varsayılamaz. | Yalnız başlığı eksik metadata embedding görünümünde, kendi kanonik başlığını test et; genel model/late-chunking değişikliği yapma. |
| L5 | QA/RAG ortamlarında context’in soruyu yanıtlamaya yeterli olması ile modelin onu başarıyla kullanması ayrılır; davranış model ve veri kümesine göre değişir. | H3’ün görünürlük kaybı ile H4’ün yeterli kanıt sonrası eksik cevabını ayırır. | Çalışmadaki yeterlilik değerlendiricisi bizim kayıtlı span metric’imiz değildir; incelenen modeller bu projedeki Gemini 3.8 Flash ile aynı değildir. | Actual packet yeterliliğini kaydet. `D=0` değerinden tek başına anlamsal yetersizlik çıkarma. |
| L6 | Çok belgeli QA ve key–value görevlerinde bazı modellerin performansı ilgili bilginin konumuna duyarlıdır; orta konumlar dezavantajlı olabilir. | H4 için konum/dikkat rakibi ve E2’de order kontrolü sağlar. | Uzun context bulgusu, 3.000-token sınırlı kısa paket ve güncel modelde otomatik geçerli değildir. | Context üyelerini ve tokenlarını sabit tutan tek önkayıtlı order kontrastı düşün; packing kaybıyla karıştırma. |
| L7 | Gerçek claim-verification context’leri kullanan DRUID, sentetik knowledge-conflict ortamlarıyla karşılaştırılır. Context kullanımı hakkında sentetik görevlerden çıkan tablo gerçek kaynaklarda farklılaşır. | Oracle veya yapay evidence-removal deneyinin dış geçerliliğini sınırlar. | Claim verification, ürün QA’sının aynısı değildir; tek bir context özelliğinden evrensel nedensel sonuç çıkmaz. | Dev oracle’ını production iyileşmesi veya saf bileşen izolasyonu diye sunma; doğal kaynaklı karşı örnekleri koru. |
| L8 | NQ/KILT-Wikipedia tabanlı RAG attribution deneyleri, doğru destek veren citation ile cevabın gerçekten o kaynağa dayanarak üretilmesi arasındaki farkı inceler. | H4 ve citation ailesinde yüzeysel destek ile causal use ayrımını gerektirir. | Geçerli citation, attention veya iç bilgi kullanımının doğrudan ölçümü değildir; çalışmadaki oranlar bu projeye aktarılamaz. | `V/CC/CP` ile mekanizma iddiasını ayır. Doğru atıftan “model bu kaynağı nedensel olarak kullandı” sonucunu çıkarma. |
| L9 | Llama tabanlı modellerde RAGTruth, Dolly ve CoFaithfulQA gibi ortamlar için copy-encouraged attention intervention değerlendirilir. | Context varken başarısızlığın generation içinde de açıklanabileceğini gösteren araştırma ailesidir. | Kapalı Gemini API’sinde aynı attention müdahalesine erişim yoktur; sonuçlar prompt cümlesinin etkisini doğrulamaz. | H4’ü “attention mekanizması kanıtlandı” diye adlandırma; beyaz kutu yöntemini uygulamak için generator değiştirme. |
| L10 | PFaithBench’te aynı sorunun yeterli/yetersiz context eşleriyle context-sensitive faithfulness incelenir; over-answering ve over-abstention birlikte ele alınır. | Gerçek zayıflık bilgi sınırıysa, cevaplama ile uygun geri durmayı ayrı koşullarda sınamak anlamlıdır. | Yeni preprint; dönüştürülmüş context’ler ve farklı modeller. Özgün corpus answerability’si, evidence silinince kendiliğinden değişmez. | Evidence-removal ancak ayrı diagnostic endpoint ile; özgün `A` skorunu yeni gold yazarak yükseltme. |
| L11 | Açık alan çok adımlı QA’da önceki kanıta koşullanan dense retrieval araştırılır. | Birbirini tamamlayan belgelerin bulunması tek bağımsız benzerlik işleminden farklı olabilir. | Öğrenilmiş/çok adımlı retrieval, bu projenin sabit BGE ve tek-pass baseline’ından farklıdır. | H1 için mekanizma bağlamı sağlar; MDR eğitimi veya yeni retriever kurulumu önerilmez. |
| M1 | Önceden belirtilmiş tahmin ile sonuç bilindikten sonraki açıklamanın ayrılmasını ve analiz kararlarının kaydını tartışır. | E1 tahmini müdahaleden önce; E2 dal tahmini E1 görüldükten sonra ama E2’den önce olmalıdır. | Preregistration veri kalitesini, nedensel tanımlamayı veya küçük örneklem gücünü otomatik sağlamaz. | Tahmin, analiz paydası, exclusions, karşı sonuç ve zaman sırası ayrı alanlarda saklanır. |
| M2 | Makalenin erişilen özeti, sonucun bilinmesinden sonra kurulan hipotezin önceden kurulmuş gibi sunulmasını HARKing olarak ele alır. | E1 sonrasında yeni açıklama üretmek ile onu geçmişe yazmak arasındaki sınırı koyar. | Bu rapor kapalı tam metinden ayrıntılı yöntem iddiası çıkarmıyor. | Yeni fikir “E1 sonrası exploratory” etiketiyle eklenir; önceki kart ve tahmin silinmez. |

### 4.4. Resmî belgelerle baseline’a özgü kontroller

| ID / kurum, belge, sürüm | Doğrudan URL | Doğrulanan bilgi ve proje kararı | Sınır |
|---|---|---|---|
| D1 — BAAI, `bge-base-en-v1.5` model kartı; sabit revision `a5beb1e3e68b9ab74eb54cfd186867f64f240e1a` | <https://huggingface.co/BAAI/bge-base-en-v1.5/blob/a5beb1e3e68b9ab74eb54cfd186867f64f240e1a/README.md> | 768 boyut ve 512 sequence sınırı; H2’de gövde+başlık+etiket+özel tokenların birleşik sınırı korunur. | Resmî model sınırı, projede doğru pooling/tokenization uygulanmış olduğunun kanıtı değildir. |
| D2 — LanceDB, **Vector Search**, 19 Ekim 2026 erişimi | <https://docs.lancedb.com/search/vector-search> | Exact exhaustive search ile ANN ayrımı; exact baseline’da ANN parametresi ayarlamak uygun ilk hipotez değildir. | Vector komşuluğunda exact sonuç, semantik gold evidence recall’ının yüzde yüz olduğu anlamına gelmez. |
| D3 — McAuley Lab, **Amazon Reviews 2023** resmî veri açıklaması, 19 Ekim 2026 erişimi | <https://amazon-reviews-2023.github.io/> | Review–metadata bağlantısında `parent_asin` ve ürün varyantlarının ilişkisi; kaynak türü ve variant kapsamı saklanır. | Resmî şema örnekleri, seçilmiş corpus’un gerçek join oranı değildir. Aynı parent bütün variant özelliklerini eşitlemez. |
| D4 — Google AI for Developers, **Rate limits**, 19 Ekim 2026 erişimi | <https://ai.google.dev/gemini-api/docs/rate-limits> | Etkin limitlerin hesap/proje ve kullanım katmanıyla doğrulanması gerekir; çağrı planı gerçek quota kontrolüne bağlanır. | Belirli bir ücretsiz RPD/RPM rakamı varsayılmıyor; hesap erişimi bu araştırmada test edilmedi. |

Generator pinleri ve API davranışı için önceki güncel resmî belge kontrolleri [Aşama 6–7 raporunda](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md) kayıtlıdır. Bu rapor yeni bir model karşılaştırması veya ücretsiz hesap kapasitesi testi yapmaz.

### 4.5. Kaynaklardan çıkan ve çıkmayan karar

Araştırma, temsil–kapsam–görünürlük–cevap kullanımını ayrı izlemeyi gerekçelendiriyor. Daha fazla bağlam eklemek, semantic chunking’e geçmek veya daha büyük bir generator kullanmak otomatik çözüm değildir. Yeni çalışmalar eski konum ve context kullanımı bulgularını tümüyle geçersiz kılmıyor; bunların veri, context üretim biçimi ve modele bağlı olduğunu daha belirgin hale getiriyor.

Gerçek S\* desteklenirse H1/H2/H3 hattı için L1, L2, L4 ve L5; yeterli kanıt sonrası generation hattı için L5, L6, L7 ve gerektiğinde L8–L10 doğrudan aday kaynak kümesidir. En az üç kaynak şartı, gerçek seçilen mekanizmaya yazılı bağlantıyla tamamlanacaktır; bu rapordaki toplam kaynak sayısı tek başına o kapıyı açmaz.

## Bölüm 5 — Dört yanlışlanabilir hipotez

### 5.1. Kartların okunma kuralı

Dört kart da yalnız Bölüm 1’deki S\* varsayımı için hazırlanmıştır. **“Destekleyici gözlem yok” ile “hipotez yanlış” aynı şey değildir.** Mevcut durumda ampirik destek değerlendirilmemiştir. Gerçek izler geldiğinde kartlarda şart koşulan olayın bulunmaması, ilgili dar hipotezin elenmesini gerektirebilir.

Her kartın yön tahmini, müdahalenin uygulandığı teknik kayıtla birlikte yorumlanır. Bir policy’nin istediği kanıtı seçememesi, o policy için olumsuz sonuçtur. Generator’ın hiç yanıt üretmemesi ise cevap mekanizmasını sınamak için kullanılabilir gözlem sağlamaz. Bu iki başarısızlık türü sonradan birbirine çevrilemez.

### 5.2. H1 — İlk beş seçiminde tamamlayıcı metadata’ya yer ayrılamaması

| Zorunlu alan | Koşullu hipotez kartı |
|---|---|
| **1. ID ve kısa ad** | **H1 — Complementary-evidence selection loss.** |
| **2. Mekanizma** | S\* vakalarının bir kısmında doğru ürünün gerekli metadata span’ini taşıyan birincil metadata grubu ilk 10 adayda bulunur; fakat ilk 5 birincil grup review’dür. Benzer review’lere ayrılan sınırlı seçim kapasitesi, sorunun gerektirdiği tamamlayıcı metadata’yı dışarıda bırakır. Mevcut review title prefix’i bu feature kanıtının yerine geçmez. |
| **3. Gözlenen destek** | **Henüz mevcut değil.** Gerçek dev ID’leri, ilk 10’daki gerekli canonical span’ler, birincil kaynak türleri, seçilen ilk 5 ve `C_fact` gereklidir. Metadata source ID’sinin tek başına görünmesi yeterli destek sayılmaz. |
| **4. Karşı / eksik kanıt** | Gerekli metadata ilk 10’da hiç yoksa bu dar “seçim slotu” açıklaması desteklenmez. İlk 5 zaten gerekli set’i içeriyorsa H1 o vakayı açıklayamaz. Aynı review ağırlığına rağmen başarılı cevap veren ve alternatif kanıtı bulunan vakalar karşı örnek olarak saklanır. |
| **5. Literatür bağlantısı** | [L1](https://arxiv.org/html/2609.07050v1) tamamlayıcı evidence coverage; [L2](https://aclanthology.org/2024.emnlp-main.845/) seçim birimi/bütçe; [L11](https://arxiv.org/abs/2009.12756) çok kaynaklı retrieval bağlantısı sağlar. Bunlar önerilen basit selector’ı doğrulamaz. |
| **6. Birincil tahmin** | Uygun vakalar varsa, aynı ilk 10’dan kaynak türünü gözeten seçim `RegisteredAllRequiredEvidenceHit@5` değerini artırır. Birincil mekanizma karşılaştırması sabit positive-gold dev kümesinde soru bazında paired `ΔH@5`’tir; etkinleşen altküme ayrıca önceden kaydedilir. |
| **7. İkincil imza** | Embedding ve aday distance/sıraları değişmez; seçilen pre-pack sıra değişir. `C_evidence@5` ve sonra `D` artabilir. Eksik fact gerçekten görünür hale gelip kullanılırsa `C_fact` ve/veya `A` yükselir; diğer required review fact’lerinin kaybı ve `G` regresyonları ayrıca görünür tutulur. |
| **8. Hipotezi zorlayacak sonuç** | Runtime kuralı beklenen metadata grubunu seçtiği halde tam-set coverage artmıyorsa, örneğin çıkarılan review zorunlu tek kanıtsa, **bu seçim kuralının mekanizma tahmini başarısızdır**. `H/D` yükselip `C_fact` yükselmiyorsa ranking kaybının cevap başarısızlığını açıklama gücü zayıflar. Bu sonuçlar daha geniş retrieval ailesini tek başına çürütmez. |
| **9. Minimal ayırt edici test** | Sonraki E1’de yalnız selector değiştirilir: İlk 5 birincil grup bütünüyle review ve rank-1 review’ün canonical `join_status=unique_valid` kaydı varsa, 6–10 arasında **o join’in bağladığı exact metadata source ID** için en yüksek sıralı birincil metadata grubu seçilir; en düşük sıralı seçilmiş review onunla değiştirilir. Gruplar özgün aday sırasına göre dizilir. Sıfır/çoklu/çelişkili join veya uygun aday yoksa no-op. K=5 ve packing/cap/prompt aynıdır. |
| **10. En güçlü rakip açıklama** | Dar eligibility içinde E1’in olası **cevap kazanımı** için güçlü rakip, değişen context içeriği/uzunluğu/konumunun generator davranışını değiştirmesidir. H2 düşük metadata rank’inin nedeni olmaya devam edebilir; selector deneyi representation kök nedenini sınamaz. E1 sonrası E2, kaydedilmiş en güçlü kalan rakiple eşleştirilir. |
| **11. Confounder’lar** | İlk review yanlış ürünü işaretleyebilir; metadata eklemek gerçek token uzunluğunu ve evidence türünü değiştirir; packing onu tekrar çıkarabilir; review kaybı multi-review sorularını bozabilir; tam olmayan gold gerçek coverage’ı kaçırabilir. Aynı cap, eşit gerçekleşmiş token demek değildir. |
| **12. Süre/API yapılabilirliği** | Kaydedilmiş adaylar ve modüler selector varsa yerel değişiklik için koşullu 5–10 dakika hazırlık öngörülür; ölçülmüş süre değildir. Seçilirse E1 en çok 10 yeni dev generation; E2 için ayrıca en çok 10 planlanır. Scoring ve quota gecikmesi bu yerel hazırlığa dahil değildir. |
| **13. Bağımlılıklar** | Aday body/span provenance, birincil source type, canonical unique-valid join ve bağlı exact metadata source ID, selected-prepack rank ve actual packet kayıtları; `H/C/D` scorer’ı. Runtime selector’a soru kategorisi, gold parent, required fact veya relevance label verilmez. Çoklu metadata kayıtları corpus/index’ten silinmez; bu dar selector onlar için no-op olur. |
| **14. Durum** | `candidate_conditional`; `deferred_awaiting_stage7`. Seçilmiş veya doğrulanmış değildir. |

**H1 metric uygulama sınırı:** Varyantın `H@5` değeri değiştirilmemiş cosine ilk 5’i üzerinde hesaplanamaz. `original_candidate_rank` ile `variant_selected_prepack_rank` ayrı saklanır; varyantın kendi seçilmiş beş grubunun gösterilebilir canonical span’leri puanlanır. Aynı tanım B için özgün ilk 5’e uygulanır. Böylece metric’in tanımı sabit, değerlendirdiği koşul çıktısı doğru kalır.

### 5.3. H2 — Metadata özellik parçasının embedding’de ürün bağlamını kaybetmesi

| Zorunlu alan | Koşullu hipotez kartı |
|---|---|
| **1. ID ve kısa ad** | **H2 — Metadata title-context loss in representation.** |
| **2. Mekanizma** | Kanonik metadata’da doğru bilgi ve ürün başlığı vardır; uzun metadata parçalanınca bazı özellik chunk’ları kendi ürün başlığından kopuk embedding’e girer. Ürüne özgü sorguda bu bağlamsız temsil yararlı parçanın benzerlik sırasını düşürür. Bu hipotez eksik kanonik bilgi veya yanlış join hipotezi değildir. |
| **3. Gözlenen destek** | **Henüz mevcut değil.** Gerçek başarısız dev sorularının gold metadata body’si, embedding’e giren exact metin, başlık varlığı, aday erişimi ve sırası gerekir. Review title prefix’in zaten açık olduğu varsayımı gerçek config ile doğrulanmalıdır. |
| **4. Karşı / eksik kanıt** | İlgili metadata chunk’larının embedding görünümü zaten yeterli ürün başlığını içeriyorsa dar H2 doğrudan zayıflar. Ürün kimliği doğru ama fact alanı representation’dan tümüyle çıkarılmışsa sorun başlık eksikliği değildir. Çok benzer başlıklı varyantlar başarıyla ayrılıyorsa bu da kaydedilir. |
| **5. Literatür bağlantısı** | [L4](https://aclanthology.org/2025.emnlp-main.1150/) bağlamı başlıkta kalan parçalar; [L2](https://aclanthology.org/2024.emnlp-main.845/) retrieval birimi; [D1](https://huggingface.co/BAAI/bge-base-en-v1.5/blob/a5beb1e3e68b9ab74eb54cfd186867f64f240e1a/README.md) encoder sınırı. |
| **6. Birincil tahmin** | Başlığı gerçekten eksik uygun metadata parçalarının kendi başlığıyla embedding edilmesi, sabit positive-gold dev kümesinde `H@5` değerini artırır. Gerekli metadata parçalarının top-10 erişimi/rank’i mekanizmanın ara göstergesi olarak önceden tanımlanır; havuz dışında gerçek rank uydurulmaz. |
| **7. İkincil imza** | Review vektörleri, canonical body ve gösterilen chunk metni değişmez. Metadata vektörleri ve aday sıraları değişebilir. `D` ve `C_fact` ancak ilgili canonical kanıt gerçekten seçilip görünür olursa artmalıdır. Embedding’e eklenen fakat modele gösterilmeyen başlık, grounding/evidence puanı alamaz. |
| **8. Hipotezi zorlayacak sonuç** | Uygun metadata görünümü gerçekten değişmişken ilgili parçaların erişimi/coverage’ı yükselmiyorsa beklenen temsil etkisi desteklenmez. Rank yükselip fact coverage düşüyorsa başlık benzerliği yanlış ürün veya yanlış alanı öne çıkarıyor olabilir. Başlığa özgü olmayan eş uzunluklu içerikli tekrar da benzer sonuç verirse title’a özgü açıklama zayıflar; title’ın üstünlüğü ise kimliği genel query–title overlap’ten tek başına ayıramaz. |
| **9. Minimal ayırt edici test** | Sonraki E1’de yalnız kendi başlığı bulunmayan metadata chunk’larının **embedding görünümüne** kanonik title’dan en çok 64 BGE tokenlık kimlik eki eklenir. Kural corpus’taki bütün uygun metadata chunk’larına, soru/gold’dan bağımsız uygulanır. Body/chunk sınırları, gösterim, review prefix, query, model ve packing sabit kalır. |
| **10. En güçlü rakip açıklama** | Kazanç ürün kimliğinden değil, sorguyla ortak ek kelimeler veya embedding giriş uzunluğundan doğabilir. Başka bir rakip, doğru temsil edilmiş parçanın yalnız sınırlı seçim kapasitesi nedeniyle dışarıda kalmasıdır. |
| **11. Confounder’lar** | Başlık uzunluğu ve semantic içerik birlikte değişir; tekrar token ağırlığını etkiler; metadata içindeki yanlış/çelişkili başlık yanlış kimliği güçlendirebilir. İndeksin yeniden oluşturulmasıyla model/pooling/order ayarlarının kazara değişmesi engellenmelidir. |
| **12. Süre/API yapılabilirliği** | Yeni generation öncesinde uygun metadata sayısı ve yeniden embedding/index süresi ölçülmelidir. Sabit 20 dakikaya sığdığı varsayılamaz. Seçilirse E1 en çok 10 dev generation; yalnız metadata vektörlerinin yeniden hesabı ayrıca yerel maliyettir. Kalan süreyi aşarsa H2 ertelenir. |
| **13. Bağımlılıklar** | Tam canonical title/body lineage, actual embedding-view metni/hash’i, pinned tokenizer, 512 sınırı, uygun chunk sayısı, yeni view/index fingerprint’i. Review vektörleri yalnız tam eşleşme halinde yeniden kullanılabilir. |
| **14. Durum** | `candidate_conditional`; `deferred_awaiting_stage7_and_cost_check`. Kanıtsız “en olası kök neden” olarak seçilmez. |

**H2’nin sabit corpus şartıyla ilişkisi:** Kaynak corpus ve source ID’leri değişmez; dönüştürülmüş bir retrieval görünümü ve yeni indeks sürümü oluşur. Embedding görünümü yeni version/hash alır; aynı canonical chunk gövdesi ve kaynak span’leri korunur. Başlığın zaten mevcut olmadığı doğrulanmadan tekrar ekleme yapılmaz; boş veya çelişkili başlık uydurularak doldurulmaz. Gövde, etiketler, ek ve special tokenlar toplamı 512’yi aşarsa sessiz truncation uygulanamaz.

### 5.4. H3 — Bütün grup packing politikasının tamamlayıcı kanıtı çıkarması

| Zorunlu alan | Koşullu hipotez kartı |
|---|---|
| **1. ID ve kısa ad** | **H3 — Complementary-evidence loss during packing.** |
| **2. Mekanizma** | Gerekli M/R kanıt set’i seçilen ilk 5’te vardır; aşağıdan bütün grup çıkaran packing politikası, tamamlayıcı bir grubu token sınırı nedeniyle eler. Bu görünürlük kaybı S\* cevabındaki eksik fact’e katkıda bulunur. |
| **3. Gözlenen destek** | **Henüz mevcut değil.** Gerçek aynı-soru/aynı-koşul `H@5=1` ve `D=0`; çıkarılan gerekli span; provider’a gönderilen exact packet; geçerli alternatif görünür kanıtın yokluğu değerlendirilmelidir. Yerelde hazırlanmış fakat gönderilmemiş paket yeterli değildir. |
| **4. Karşı / eksik kanıt** | Gerekli kanıt actual packet’te bütünüyle mevcutsa H3 o vakayı açıklamaz. Gerekli set’i taşıyan mevcut **bütün grupların**, display başlıkları/label/prefix ve uygulanabilir dedup sonrası birleşimi cap’e sığmıyorsa problem yalnız çıkarma önceliğiyle çözülemez; yalnız gold span metninin sığması yetmez. `D=0` olup kayıt dışı meşru alternatif görünür kanıt varsa “model yetersiz context gördü” iddiası askıya alınır. |
| **5. Literatür bağlantısı** | [L5](https://arxiv.org/abs/2411.06037v3) yeterli context ayrımı; [L2](https://aclanthology.org/2024.emnlp-main.845/) gerçek evidence bütçesi; [L6](https://aclanthology.org/2024.tacl-1.9/) ise görünürlükten farklı bir konum rakibi sağlar. |
| **6. Birincil tahmin** | Yalnız packing çıkarma önceliği değiştirildiğinde sabit positive-gold dev kümesinde `DeliveredEvidenceHit` artar. `H@5` ve pre-pack `C_evidence@5` değişmemelidir. |
| **7. İkincil imza** | Kayıp complementary span actual packet’e geri gelir; uygun sorularda `C_fact` ve/veya `A` artabilir. Retrieval distance/rank ve seçilmiş pre-pack gruplar aynıdır. Gerçek token sayısı, düşen review kanıtı ve `G` regresyonları kaydedilir. |
| **8. Hipotezi zorlayacak sonuç** | Policy doğru uygulanmasına rağmen `D` yükselmiyorsa bu packing kuralının beklenen yararı yoktur. `D` yükselip `C_fact` değişmiyorsa görünürlük kaybının cevap hatasını açıklaması yetersiz kalır. Gerekli review span’lerinin yerine metadata korunmasıyla `D/A` düşmesi geçerli bir negatif sonuçtur. |
| **9. Minimal ayırt edici test** | Sonraki E1’de aynı ilk 5 üzerinde: cap aşılırken birincil kaynak türünden birden fazla grup bulunanlar arasındaki en düşük sıralı grup çıkarılır; böyle grup kalmazsa en düşük sıralı kalan grup çıkarılır. Özgün göreli sıra, bütün grup çıkarma ve backfill yokluğu korunur. Yalnız packing admission kuralı değişir. |
| **10. En güçlü rakip açıklama** | Kalan grupların token konumu veya dikkat dağıtıcı içeriği değiştiği için cevap değişmiş olabilir; görünürlük tek neden olmayabilir. Ayrıca kaynak türünü korumak, doğru ürünün gerekli fact’ini korumakla aynı değildir. |
| **11. Confounder’lar** | Aynı cap altında farklı gerçek token sayısı ve grup sayısı; çıkarılan grubun eşsiz review kanıtı olması; title-only metadata segmentinin tam feature kaynağı sanılması; source type ile gold relevance’ın karıştırılması. |
| **12. Süre/API yapılabilirliği** | Mevcut packer modüler ve exact token kayıtları varsa yerel hazırlık için koşullu 5–10 dakika; gerçek süre henüz yoktur. Seçilirse E1 en çok 10 yeni generation. Çok sayıda token-helper denemesi ücretsiz katmanda latency ekleyebilir. |
| **13. Bağımlılıklar** | Pre-pack ve delivered gruplar, exact displayed-span union, drop nedeni, input token hesabı, S-label haritası ve teslim durumu. Gold yalnız scoring/diagnosis’te kullanılır; packing kararına girmez. |
| **14. Durum** | `candidate_conditional`; `deferred_awaiting_actual_packets`. Order hipoteziyle birleştirilmiş değildir. |

### 5.5. H4 — Yeterli görünür kanıt altında soru parçalarının eksik karşılanması

| Zorunlu alan | Koşullu hipotez kartı |
|---|---|
| **1. ID ve kısa ad** | **H4 — Insufficient emphasis on question-part coverage.** |
| **2. Mekanizma** | Modelin gerçekten gördüğü context sorunun gerekli bilgilerini karşılamaya yeterliyken, mevcut instruction altında cevap seçimi bütün istenen parçaları kapsamaz. Soru parçalarının kapsanmasını açıkça öne çıkaran tek talimat değişikliği, aynı evidence ile required fact coverage’ı artırabilir. Bu, modelin attention iç işleyişine ilişkin doğrudan bir iddia değildir. |
| **3. Gözlenen destek** | **Henüz mevcut değil.** Gerçek dev ID’leri, `D=1` veya adjudicated `context_sufficiency=yes_alternative`, kullanılabilir yanıt ve `C_fact<1` gerekir. Yanlış etiket, teknik başarısızlık veya yalnız fazladan iddia bu dar H4’ün kanıtı sayılmaz. |
| **4. Karşı / eksik kanıt** | Eksik fact model girdisinde yoksa dar H4 açıklaması öncelik alamaz. Aynı talimat ve benzer yeterli paketle bütün parçaları doğru karşılayan vakalar; sorunun 180 kelime/üç nokta içinde makul cevaplanabilirliği ve mevcut prompt’ta açık kapsam talimatı olup olmadığı incelenir. |
| **5. Literatür bağlantısı** | [L5](https://arxiv.org/abs/2411.06037v3) yeterlilik/kullanım ayrımı; [L6](https://aclanthology.org/2024.tacl-1.9/) konum rakibi; [L7](https://aclanthology.org/2025.acl-long.968/) context kullanımının görev bağımlılığı. [L9](https://aclanthology.org/2026.findings-acl.576/) bu API’de erişilebilir bir uygulama yöntemi değildir. |
| **6. Birincil tahmin** | Baseline actual packet’i `m>0` known required facts için yeterli ve değerlendirilebilir bütün dev sorularından **E1 öncesinde dondurulan** altkümede paired ortalama `ΔC_fact > 0` beklenir. Başarılı cevaplar da dahil edilir. Partial soruda yeterlilik yalnız bilinen fact’lere ilişkindir; unresolved hedefler çözülmüş sayılmaz, sınır davranışı ve UAR ayrıca korunur. |
| **7. İkincil imza** | Retrieval, evidence üyeleri ve S-label’lar aynı kalır. Her iki koşulda metric hesaplanabildiği ve request/packet provenance doğrulandığı kayıtlarda `H/C/D` sayısal olarak sabittir; delivery missingness ayrı raporlanır. Tüm dev’de `A`, `G`, citation ve davranış göstergeleri izlenir. `C_fact` artıp `A` aynı kalabilir. |
| **8. Hipotezi zorlayacak sonuç** | Talimat gerçekten değiştiği halde yeterli-context altkümesinde `C_fact` artmaz veya düşerse yön tahmini desteklenmez. Benzer uzunlukta nötr talimat aynı sonucu verirse soru kapsamına özgü açıklama zayıflar. Kapsam artışına yanlış/kanıtsız ek iddialar eşlik etmesi net kalite kazanımı sayılmaz. |
| **9. Minimal ayırt edici test** | Sonraki E1’de yalnız prompt’a, mevcut 180 kelime ve üç ana nokta sınırı içinde görünür kanıtla desteklenen her istenen parçayı karşılamayı vurgulayan tek cümle eklenir. Gold fact listesi, cevap anahtarı, yeni kaynak veya chain-of-thought isteği eklenmez. Aynı actual packet kullanılır. |
| **10. En güçlü rakip açıklama** | Konum/distractor etkisi, genel instruction salience veya tek örnekli API değişkenliği aynı farkı doğurabilir. Gözlenemeyen attention aktivasyonu hipotezin doğrulanmış aracısı sayılmaz. |
| **11. Confounder’lar** | Prompt uzunluğu ve anlamı birlikte değişir; daha uzun cevaplar daha fazla fact ve hata fırsatı yaratabilir; kısa cevap bütçesi değişmeden kalmalıdır; provider model zamanlaması ve nondeterminism kontrol altında tam sabitlenemez. |
| **12. Süre/API yapılabilirliği** | Payload/config sürümlenebiliyorsa yerel prompt hazırlığı için koşullu 3–5 dakika; scoring ve API bekleme hariçtir. Seçilirse tüm 10 dev’de en çok 10 yeni generation. Uygun altküme boşsa bu deney H4’ü değerlendiremez. |
| **13. Bağımlılıklar** | Exact delivered packet/hash, source map, tamamlanmış fact judgments, context sufficiency kararı, unchanged B yanıtları, prompt/config hash ve provider metadata. |
| **14. Durum** | `candidate_conditional`; `deferred_awaiting_sufficient_context_cases`. Düşük uygulama maliyeti tek başına seçilme gerekçesi değildir. |

### 5.6. H5 geçerlilik kontrolü ve dört ciddi alternatif şartı

**H5 — Annotation/metric artifact**, ancak izler gerektirirse ayrı bir explanatory hypothesis olur. Eksik alternatif gold, yanlış span, soru belirsizliği veya yanlış variant kapsamı görünürdeki hatayı açıklayabilir. Böyle bir durum ortaya çıkarsa “modelin başarısı yükseldi” diye raporlanmaz; eski ve düzeltilmiş judgment’ların etkisi aynı kaydedilmiş B/E1/E2 çıktılarında simetrik hesaplanır.

H1–H4 bir listeyi doldurmak için dokunulmaz değildir. Örneğin bütün S\* vakalarında actual packet yeterliyse H1 ve H3 bu vakaların açıklaması olarak ertelenmekten ziyade izlerle dışlanır. O durumda gerçek generation belirtisi için kapsama talimatı, konum/distractor etkisi, review–metadata epistemik türünü karıştırma ve aşırı abstention gibi **birbirinden ayrılabilen dört yeni dar aday** kurulmalıdır. Bunların gerekli koşulları da gerçek izlere dayanmalıdır. Bugün o ek kartlar seçilmiş veya preregister edilmiş sayılmıyor.

## Bölüm 6 — Hipotez tahmin matrisi

### 6.1. İşaretlerin ve işlem türlerinin anlamı

Aşağıdaki “destekler” ifadeleri nedensel kanıt değil, bir mekanizmanın gerekli koşuluyla uyum anlamındadır. “Zayıflatır” yalnız belirtilen dar hipotezin açıklama alanını daraltır. “Ayırmaz” aynı gözlemin birden fazla açıklamayla uyumlu kaldığını belirtir.

**Salt okunur baseline analizi:** Var olan rankings, canonical fields, request/response, annotations ve logların incelenmesi. Yeni context kurma, yeniden embedding, yeni retrieval sorgusu veya model çağrısı yoktur.

**Sonraki müdahale:** Yeni selector/embedding-view/packing/prompt/order/kanıt çıkarma davranışının uygulanması. Model çağrısı yapılmasa bile müdahale edilmiş context veya index üzerinde sonuç bakmak, “sadece dosya kontrolü” sayılmaz; tahminler bundan önce kaydedilir.

### 6.2. Karşılaştırmalı prediction matrix

| Kontrol veya olası kontrast | Tür | H1 | H2 | H3 | H4 | Ayırt etme gücü / sınır |
|---|---|---|---|---|---|---|
| Gerekli doğru M span’i ilk 10’da, ilk 5 bütünüyle birincil R ve eksik | Salt okunur | Dar seçim mekanizmasını destekler | Bu vakada aday erişim kaybını zayıflatır; daha düşük rank nedeni olabilir | İlk 5 zaten eksik olduğu için bu ilk kaybı açıklamaz | Context yetersizse dar H4 desteklenmez | Seçim kaybının yeri bulunur; ranking nedeninin tekliği kanıtlanmaz |
| Gerekli canonical fact var; metadata embedding görünümünde title yok | Salt okunur | Ayırmaz | Gerekli temsil koşulunu destekler | Ayırmaz | Ayırmaz | Başlık eksikliği ile başarısızlık birlikteliği tek başına etki değildir |
| `H=1`, actual `D=0`, gerekli span drop kaydında | Salt okunur | Bu vakada ilk seçim kaybını zayıflatır | Gerekli set zaten seçilmiş olduğundan ilk kaybı açıklamaz | Doğrudan görünürlük kaybı izi | Yeterli-context şartı sağlanmaz | Alternatif görünür kanıt ve gerçek teslim doğrulanmalı |
| Actual context yeterli, `C_fact<1` | Salt okunur | Tek başına yeterli açıklama değildir | Tek başına yeterli açıklama değildir | Gerekli kanıt kaybı açıklamasını zayıflatır | Destekler | Kapsama talimatı, konum, yanlış yorumlama ve API varyasyonu hâlâ rakiptir |
| Doğru parent bulunuyor ama farklı variant’ın özelliği taşınıyor | Salt okunur | Ranking açıklamasını karıştırır | Başlık eklemek sorunu güçlendirebilir | Packing’den ayrı bağlantı/kapsam sorunu | Görünür “kanıt” doğru soru için yeterli değildir | Önce identity/scope validity; aynı-parent eşitliği yeterli değil |
| Kayıtlı alternatif dışındaki görünür kaynak cevabı tam destekliyor | Salt okunur, gerekirse sürümlü annotation review | Görünürdeki kaçırmayı açıklayabilir | Aynı | Aynı | Anlamsal yeterlilik ayrı kalır | `H/D=0` ile “kanıtsız cevap” eşitlenmez |
| Aynı ilk 10’da selector değişir; `H↑` ve `D↑` | Sonraki E1 adayı | Yön tahminiyle uyumlu | Sadece representation açıklamasına karşı kısmi kanıt | Yeni packet etkisi hâlâ mümkündür | `C_fact` sonucu ayrıca gerekir | Sabit cap yanında gerçek length, source ve position değişebilir |
| Metadata embedding title eki; `H↑`, body aynı | Sonraki E1 adayı | Nihai seçim etkisi aracı olabilir | Yön tahminiyle uyumlu | `D` ayrıca kontrol edilir | Cevap etkisi ayrı aşamadır | Semantic title ile ek token etkisi E2’de ayrıştırılabilir |
| Aynı seçilen 5’te packing değişir; `H=`, `D↑` | Sonraki E1 adayı | İlk seçim sabit | Temsil sabit | Yön tahminiyle uyumlu | `D↑` sonrası kullanım izlenir | Order/length eşit değilse saf görünürlük etkisi denemez |
| Aynı packet’te kapsam cümlesi; `H/C/D=`, `C_fact↑` | Sonraki E1 adayı | Doğrudan değişmiyor | Doğrudan değişmiyor | Doğrudan değişmiyor | Yön tahminiyle uyumlu | Genel prompt/uzunluk/API varyasyonu rakiptir |
| Aynı packet üyeleri ve label’larla tek önkayıtlı order değişimi | Sonraki E2 adayı | Coverage sabitken değişim yalnız kapsam açıklamasını sınırlar | Temsil sabit | Görünürlük sabitken konum rakibini sınar | Position-sensitive kullanım rakibini sınar | Yeni sıra packing’i yeniden değiştirmemeli |
| Dev gold seçimiyle oracle context | Sonraki diagnostic adayı | Birden çok upstream nedeni geçer | Aynı | Aynı | Oracle’da hâlâ başarısızlık generation sorunuyla uyumludur | İçerik/uzunluk/distractor birlikte değişir; tek neden ve production kazancı çıkarılamaz |
| Görünür bütün alternatif destek kaldırıldığında uygun abstention | Sonraki diagnostic adayı | Dar S\* testinden farklı | Aynı | Türetilmiş context koşulu | Bilgi sınırı mekanizmasını araştırır | Original corpus `A` ayrı; yeni uygun davranış original gold’u değiştirmez |

### 6.3. Okunabilir tanı sırası

1. **Geçerlilik:** Soru, gold, source identity, variant ve judgment doğru mu?
2. **Temsil:** Gerekli canonical alan doğru belge/chunk/embedding görünümüne taşınmış mı?
3. **Aday ve seçim:** Gerekli span ilk 10’da mı; koşulun seçilmiş pre-pack 5’inde mi?
4. **Görünürlük:** O span tamamlanmış isteğin gerçek context’inde mi?
5. **Cevap:** Yeterli görünen bilgi hangi required fact’lere dönüştürülmüş?
6. **Attribution ve davranış:** Claim–source destek ilişkisi, citation etiketi ve abstention kapsamı doğru mu?

Bu sıranın avantajı, yalnız son answer score’a bakarak bütün başarısızlıkları generator’a veya retrieval’a atfetmeyi önlemesidir. Sıralama kesin bir tek-neden modeli değildir; önceki aşamadaki bir değişiklik sonraki aşamaların dağılımını da değiştirebilir.

## Bölüm 7 — Hipotez değerlendirmesi ve seçim

### 7.1. Ağırlıklı rubrik

Prompt’un önerdiği ağırlıklar korunur. Bu, Aşama 7’de **zayıflık seçimi** için kullanılan rubriğin yerine geçen bir yeniden puanlama değildir; Aşama 8’de aynı zayıflığa ilişkin **hipotez seçimi** içindir.

| Ölçüt | Kod | Ağırlık | Değerlendirilecek şey |
|---|---|---:|---|
| Gerçek dev kanıtıyla destek | E | %30 | Belirti, gerekli mekanizma izi, farklı component’ler ve karşı örnekler |
| Temiz müdahaleyle test edilebilirlik / falsification | T | %25 | Tek ana faktör, gözlenebilir manipulation check, belirli karşı sonuç |
| Alternatif açıklamanın sınanabilmesi | X | %20 | Güçlü rakip ve küçük, ayırt edici E2 |
| Sekiz saat içinde yapılabilirlik | F | %15 | Gerçek kalan süre, tooling, yerel compute ve API quota |
| Assessment araştırma hedefine uygunluk | R | %10 | Anlamlı answer/evidence başarısızlığını açıklama |

Her ölçüt 0–4 aralığında puanlanır:

\[
S=\frac{30E+25T+20X+15F+10R}{4},\qquad 0\leq S\leq100.
\]

Bu ağırlıklar ve eşikler proje karar kuralıdır; kalibre edilmiş olasılık, significance test’i veya yayımlanmış bir değerlendirme metric’i değildir.

| Puan | E — ampirik destek | T — test temizliği | X — rakip kontrolü | F — yapılabilirlik | R — uygunluk |
|---:|---|---|---|---|---|
| 0 | Gerekli iz yok veya açıkça çelişiyor | Ölçülemez | Rakip tanımlanmamış | Yapılamaz | Kapsam dışı |
| 1 | Yalnız belirtiyle uyumlu | Tahmin belirsiz | Yalnız rakibin adı var | Maliyet/bağımlılık bilinmiyor | Kozmetik etki |
| 2 | En az bir geçerli vakada gerekli mekanizma izi var | Metric/falsifier var; önemli confound kalıyor | Rakip ve gözlem tanımlı | Maliyet sınırlandırılmış; risk var | İkincil ama gerçek hata |
| 3 | Birden fazla component ve karşı örnekle değerlendirildi | Tek ana faktör ve manipulation check açık | Küçük E2 farklı beklentiler üretiyor | Ölçülmüş süre ve quota sığıyor | Birincil kalite sorunu |
| 4 | İzler güçlü rakiplerden en az birini kısmen ayırıyor | Null, negatif ve başarısız test yorumu önceden açık | Farklı sonuçların açıklama sınırı açık | Düşük bağımlılık, doğrulanmış maliyet ve geri dönüş | Joint evidence / destek sınırı gibi merkezi araştırma konusu |

**Eksik veri E=0 değildir.** Bugün `E=not_evaluable_missing_dev`, toplam `S=null` yazılır. E=0, gerçek gözlemler incelendikten sonra verilen puandır. Aynı nedenle hesap/hardware/time doğrulaması olmadan F’yi yüksek puanlamak doğru olmaz.

### 7.2. Puanlamadan önce hard gate’ler

Gerçek seçime geçmek için desteklenmiş tek zayıflık; tamamlanmış ilgili judgments; geçerli source/gold; en az dört ciddi ve farklı açıklama; bunlara uygun en az üç birincil kaynak; müdahale öncesi tahmin; aynı B/corpus; kapalı test; uygulanabilir E1 ve E2; yeterli gerçek kalan bütçe gerekir.

Puanlamada E, T, X, F ve R’nin her biri en az 2 olmalıdır. Yüksek toplam, hard gate başarısızlığını telafi edemez. Bu uygunluk filtresini geçenler arasında tam sayı/rasyonel toplam karşılaştırılır. Tam eşitlikte sırasıyla daha yüksek E, daha yüksek T, daha az yeni fiziksel generation gereksinimi, son olarak sabit hipotez ID sırası kullanılır. Bu tie-break kuralı sonuç görüldükten sonra değiştirilemez.

### 7.3. Bugünkü karşılaştırma ve erteleme gerekçeleri

| ID | Mekanizma / beklenen ana sonuç | Gerçek destek / karşı kanıt | Minimal test | Başlıca confounder | Emek / API | Koşullu öncelik | Bugünkü karar ve özel gerekçe |
|---|---|---|---|---|---|---|---|
| H1 | Seçim kapsamı; `H@5↑` | Sağlanmadı | İlk 10 içinde tek selector kuralı | Doğru ürün seçimi ve değişen gerçek token/kanıt içeriği | Düşük yerel değişiklik; seçilirse E1 en çok 10 çağrı | Gerekli span 6–10’da ve ilk 5 tümü R ise önce değerlendir | **Ertelendi:** Havuzdaki complementary evidence ve etkinleşme sıklığı bilinmiyor |
| H2 | Metadata temsil bağlamı; `H@5↑` | Sağlanmadı | Yalnız metadata embedding title görünümü | Semantic title / ek uzunluk ve reindex drift | Metadata yeniden embedding; maliyet bilinmiyor; E1 en çok 10 çağrı | İlgili parçalar gerçekten title’dan kopuksa değerlendir | **Ertelendi:** Gerçek temsil kaybı ve yeniden embedding süresi doğrulanmadı |
| H3 | Packing görünürlük kaybı; `D↑` | Sağlanmadı | Aynı pre-pack 5’te tek çıkarma kuralı | Görünürlük ile position/length birlikte değişebilir | Düşük yerel değişiklik; token-helper ve E1 en çok 10 çağrı | `H=1/D=0` gerçek teslim izi varsa önce değerlendir | **Ertelendi:** Actual packet ve drop provenance yok |
| H4 | Yeterli kanıtla required fact coverage; `C_fact↑` | Sağlanmadı | Aynı packet’te tek kapsam cümlesi | Genel prompt etkisi / API değişkenliği | Düşük yerel değişiklik; E1 en çok 10 çağrı | Context yeterli ve fact eksikliği doğrulanırsa değerlendir | **Ertelendi:** Yeterli-context hata kümesi yok; ucuz olması kanıt sağlamıyor |

| Hipotez | E | T | X | F | R | Toplam / 100 | Seçim |
|---|---|---|---|---|---|---|---|
| H1 | Veri bekleniyor | Gerçek aday doğrulaması bekleniyor | Rakip izleri bekleniyor | Süre/quota bekleniyor | Gerçek zayıflık bekleniyor | `null` | Ertelendi |
| H2 | Veri bekleniyor | Gerçek aday doğrulaması bekleniyor | Rakip izleri bekleniyor | Re-embedding maliyeti bekleniyor | Gerçek zayıflık bekleniyor | `null` | Ertelendi |
| H3 | Veri bekleniyor | Gerçek aday doğrulaması bekleniyor | Rakip izleri bekleniyor | Süre/quota bekleniyor | Gerçek zayıflık bekleniyor | `null` | Ertelendi |
| H4 | Veri bekleniyor | Gerçek aday doğrulaması bekleniyor | Rakip izleri bekleniyor | Süre/quota bekleniyor | Gerçek zayıflık bekleniyor | `null` | Ertelendi |

**Seçim:** `selected_hypothesis=null`. Tablodaki sıra bir başarı tahmini veya ampirik ranking değildir. Gerçek Aşama 7’de başka bir zayıflık önceden seçilmişse önce onun kanıtı korunur; S\* örneğine uydurmak için konu değiştirilmez.

## Bölüm 8 — Deney 1 için önkayıt hazırlığı

### 8.1. Bu bölümün statüsü

Bu bölüm uygulanacak bir deney emri veya tamamlanmış preregistration değildir. Tek gerçek hipotez seçildikten sonra, kartın gerekli koşulları ve bu bölümün boş alanları gerçek artifact’larla doldurulacaktır. **Müdahale kodu, değiştirilmiş context/index veya ilk varyant çıktısı görülmeden önce** tahmin ve analiz planı sürümlenmelidir.

Önce B ile aynı davranışın doğru yeniden üretildiği teknik olarak doğrulanmalıdır; bunun için eski sorular üzerinde yeni kaliteli cevap aramak gerekmez. Exact config/payload farkı ve kayıtlı baseline ile uyum denetimi yeterli olabildiği yerde yeni generation tüketilmez.

### 8.2. Değişmemiş B snapshot’ı

B, “aynı ayarlara benzer yeni bir koşu” değildir; gerçek Aşama 7’nin dondurulmuş baseline’ıdır. Aşağıdaki kimlikler birbirine bağlanır:

| Snapshot bileşeni | Dondurulacak içerik |
|---|---|
| Kaynak corpus | Sample manifest, gerçek sayılar, canonical source IDs, archive/stream/line hash ayrımı |
| Temsil ve retrieval | Transform/chunk/embedding-view sürümleri, model revision/pooling, index fingerprint, exact arama ayarları |
| Evaluation | Kanonik soru/gold sürümü; dev manifest’i; test için yalnız split/count/freeze bilgisi |
| Generator | Requested/returned model metadata, API/SDK/config, prompt şablonu ve rendered request hash |
| Context | İlk 10 aday, seçilmiş pre-pack gruplar, drop kararları, actual delivered packet, S-map ve exact token kayıtları |
| Çıktılar | B ve NR’nin ilk tamamlanmış cevapları, bütün denemeler, failure/retry/cache lineage |
| Puanlama | Metric spec, rubric, scorer sürümü, fact/claim judgments, per-question scores, pending/NA nedenleri |
| Çalışma ortamı | Gerçek hardware/OS/runtime, çağrı tarihleri, time/API ledger, kod/config sürümü |

H2 seçilirse yalnız embedding-view/index varyantı yeni fingerprint alır; B’nin index’i ve çıktıları korunur. H4 seçilirse yalnız prompt varyantı yeni hash alır; aynı packet’in üyeleri ve metni sabitlenir.

### 8.3. Birincil endpoint ve bütün dev sonuçları

“Ana mekanizma endpoint’i” ile assessment’ın answer quality sonucunu ayırıyorum. Bir hipotezin öngördüğü ara değişim, kullanıcının cevap kalitesinin iyileştiğini tek başına göstermez.

| Seçilen H | Tek ana faktör | Birincil mekanizma endpoint’i | Sabit analiz kümesi | Bütün dev’de zorunlu ikincil sonuç |
|---|---|---|---|---|
| H1 | Top-10’dan seçilen pre-pack 5’in seçim kuralı | Paired `ΔH@5` | Dondurulmuş positive-gold dev soruları; hedef tasarımda 9, gerçek sayı manifest’ten | `D, C_fact, A, G`, citation/abstention ve kategori regresyonları |
| H2 | Uygun metadata embedding görünümünde kendi title eki | Paired `ΔH@5` | Aynı positive-gold küme; title-eksik etkilenen altküme ayrıca | Rank/erişim, `D, C_fact, A, G`; yanlış ürün/variant |
| H3 | Sabit pre-pack 5’te packing çıkarma önceliği | Paired `ΔD` | Aynı positive-gold küme; teslimi değerlendirilmiş paired kayıtlar | `H/C` invariance, `C_fact, A, G` ve çıkarılan diğer kanıt |
| H4 | Tek soru-kapsamı talimatı | Paired `ΔC_fact` | Baseline packet’i `m>0` bilinen required facts için yeterli bütün dev soruları, başarılar dahil; partial sorularda unresolved kısım ayrı; ID’ler önceden sabit | Tüm 10 dev `A`; `G/V/CC/CP`; yanlış/kanıtsız ekler, unresolved sınır davranışı/UAR |

Uygun küme boşsa sonuç `not_evaluable_no_eligible_cases` olur. Sorular sonuçlarına göre E1 sonrasında altkümeye alınamaz veya çıkarılamaz. Etkinleşen policy altkümesi, etkilenen chunk sayısı ve baseline yeterlilik altkümesi E1 sonucundan önce tanımlanır. Varyantın sonradan iyileştirdiği sorulardan oluşturulan “başarılı müdahale altkümesi” birincil analiz olamaz.

### 8.4. Önceki metric sözleşmesiyle tutarlılık

Ayrıntılı tanımlar [Aşama 6–7 raporunda](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md) bulunur. E1 sırasında yeni bir metric seçerek eski başarısızlığı görünmez yapmak yerine şu kurallar korunur:

- **`H@5`:** Koşulun seçilmiş pre-pack beş grubunda, kayıtlı alternatif sufficient set’lerden en az birinin **bütün** required canonical span’leri görünür mü? Dış alternatifler OR, set içi kanıtlar AND’dir.
- **`C_evidence@5`:** Kayıtlı yeterli set’ler üzerinden en iyi kısmi coverage. `H=1` ile `C=1` aynı koşulda uyumlu olmalıdır.
- **`D`:** Aynı tam-set ölçümü gerçek tamamlanmış isteğin görünür paketinde yapılır. Hiç gönderilmemiş veya teslimi bilinmeyen pakete başarı/başarısızlık uydurulmaz. Exact cache reuse varsa geçmiş fiziksel isteğin doğrulanmış packet lineage’ı kullanılır.
- **`D≤H`:** Yalnız aynı soru/koşulda packing seçilmiş set’in drop-only altkümesiyse geçerlidir. Farklı NA/paydalı aggregate ortalamalar bu eşitsizlikle karşılaştırılmaz.
- **`A`:** `VerifiedTaskAnswerScore` 0/0,5/1 sözleşmesi korunur. Known fact coverage, unresolved hedef davranışı, material error `E` ve unverified extra `U` birlikte değerlendirilir. Bütün fact’leri verip yanlış/kanıtsız ek yapmak tam puan sağlamaz.
- **`G`:** Material atomic claim’lerin actual visible context tarafından desteklenme oranı; soru bazında macro ortalama. NR, yanıtsız koşul veya material claim bulunmayan cevap için uygun yerde NA’dır, otomatik 0 veya 1 değildir.
- **Citation:** `V` gerçek S-map label geçerliliği; `CC` desteklenen claim kapsamı; `CP` claim–label çiftinin minimal destek set’lerine katkısıdır. Yanlış citation label tek başına factual `E` sayılmaz.
- **Davranış:** Full-insufficient sorularda CAR; known fact’lerin açıkça withholding’i için corpus-level FAc; unresolved hedeflerin desteklenmeden cevaplanması için UAR; yeterli context ile withholding için RAG’e özgü FAcontext korunur. Sessiz omission, otomatik abstention değildir.

Önerilen soru tasarımında positive-gold paydası dev/test 9/17; full-insufficient paydası 1/3; unresolved hedef içeren payda 2/4’tür. Bunlar gerçekleşmiş sayılar olarak değil, [Aşama 5–6 planı](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md) ile tutarlılık denetimi için kullanılır.

Registered `H/D=0` değerleri yalnız kayıtlı sufficient set’in bulunmadığını söyler. Görünür başka kaynak tam destek sağlıyorsa `context_sufficiency=yes_alternative` adjudication’ı ayrı tutulur; kanıtsız veya context-yetersiz cevaba zorla dönüştürülmez. H2’nin encoder’a ekleyip göstermediği title ise görünür kanıt değildir.

**Teknik ve pending durumları:** Kapatılmış terminal teknik/contract unusable/not-run koşulları tüm planlanan soruların `A_delivery` karşılaştırmasında 0, semantic score’da NA’dır. Hâlâ sürmekte olan plan veya karar bekleyen judgment erkenden 0 yapılmaz. Duplicate JSON key, yanlış alan tipi, eksik/fazla zorunlu alan ve geçersiz enum gibi hard contract sorunları ile kelime/dil/citation/status uyumsuzluğu gibi soft flags ayrılır. Bir metric pending diye hazır başka metric silinmez.

### 8.5. Kontrol ve manipulation-check planı

| Kontrol | E1 öncesinde sabitlenen kural | E1 sonrası yalnız ölçülecek şey |
|---|---|---|
| Tek faktör | H1 selector, H2 embedding view, H3 packing veya H4 prompt’tan yalnız biri | Gerçekte değişen config/payload alanlarının diff’i |
| Kaynak ve soru | Aynı corpus, source ID, dev soru/gold sürümü | Beklenmeyen değişiklik varsa validity sorunu |
| Generator | Aynı model/API/decoding/output cap ve session davranışı | Requested/returned model, zaman, finish reason |
| Retrieval bütçesi | Candidate depth 10; seçilmiş en çok 5 grup | H1/H2’de gerçek selected set, H3/H4’te invariance |
| Token bütçesi | Aynı evidence ve toplam input cap; aynı output sınırı | Gerçek input/evidence/output token farkları |
| Source görünürlüğü | Gerçek body/span/label haritası | Eklenen/düşen required ve distractor span’ler |
| Prompt | H4 dışında exact prompt sabit | H4’te yalnız kayıtlı cümle değişimi |
| Response seçimi | İlk tamamlanmış cevap; kalite retry’sı yok | Bütün fiziksel attempts, cache ve retry nedenleri |
| Missingness | Önceden metric-specific NA/pending/terminal kuralları | Scored/planned ve paired eligible paydalar |
| Değerlendirme | Sabit rubric, mümkünse koşul adı gizli değerlendirme sırası | Gerçek adjudication; aynı kişinin ikinci geçişi bağımsız IAA değildir |

H4 için **yalnız tasarım örneği** olarak cümle şu olabilir: “Within the existing length and format limits, address every requested part that is supported by the provided evidence.” Bu cümle henüz gerçek prompt sürümüne eklenmiş veya test edilmiş değildir. Görünür kanıttan bağımsız cevap verme, özel gold fact listesi veya yeni bir reasoning çıktısı istemez. Nihai cümle, mevcut gerçek RAG-P1 ile çakışmadığı doğrulanınca E1 öncesinde sabitlenir.

**Packet ve input-cap kapısı:** H4 cümlesi, E2 kontrol cümlesi veya order değişimi sonrasında bütün request’in token sayısı yeniden doğrulanır. Aynı blok bytes ve label’lar, ayırıcı/tokenizer sınırları nedeniyle aynı toplam token sayısını garanti etmez. Exact packet ile 4.096 total-input cap birlikte sağlanamıyorsa packet yeniden küçültülmez; bu prompt/order-only kontrastı uygun değildir. Daha kısa bir cümle veya uygun başka tek kontrast, herhangi bir varyant sonucu görülmeden sürümlenip dondurulmalıdır; sonuç sonrası sessiz dışlama yapılamaz. E2’nin kontrol cümlesi yeni JSON/format yükümlülüğü getiremez; mevcut contract içinde kalır.

### 8.6. Önceden yazılacak tahmin, karşı sonuç ve analiz

Önkayıt, yalnız “accuracy artacak” cümlesinden oluşmamalıdır. Seçilen H için yönlü mekanizma tahmini, birincil payda, uygulama kontrolü, beklenen sabit katmanlar, güçlü rakip, null/negatif sonuç yorumu, missingness ve raporlama planı birlikte yazılır.

Tüm dev sorularında `d_q=A_E1(q)-A_B(q)` eşleştirilmiş farkları, win/tie/loss sayıları, kategori kırılımları ve regressions gösterilir. Ana teslim başarısı analizi bütün planlanan 10 dev koşulunu korur; kullanılabilir/puanlanmış yanıt analizi ayrıca verilir. Kategori macro ancak beş kategorinin tamamı tanımlıysa hesaplanır; boş kategori sessizce düşürülmez.

Önerilen küçük, amaçlı 10/20 soru tasarımında formal confidence interval veya p-value zorunlu değildir. Bir ürün/component sorusunu çıkarma duyarlılığı:

\[
\Delta_{-q}=\frac{\sum_i d_i-d_q}{N-1}
\]

olarak raporlanabilir; aralık **confidence interval değildir**. Tek cevap/koşul modelin stochastic varyansını tahmin etmez. Bu nedenle “nedensel mekanizma doğrulandı” yerine “bu sabit örneklerde öngörülen yönde, şu rakiplerle hâlâ uyumlu sonuç” dili kullanılır.

`C_fact` örneğin 1/3’ten 2/3’e çıkarken `A` hâlâ 0,5 kalabilir. Bu **sentetik matematik örneği**, gerçek dev sonucu değildir; mekanizma endpoint’i ile assessment score’unun neden ayrı raporlanacağını açıklar. Bunun tersine `A↑` olup mekanizma endpoint’i değişmiyorsa, H’nin beklenen yolu desteklenmiş sayılmaz.

## Bölüm 9 — Deney 2 için açıklama kontrolü yol haritası

### 9.1. Tek dal; sonucu önceden yazılan küçük takip

E1’in sonucu görüldükten sonra bir E2 dalı seçilebilir; assessment bunu özellikle ister. Ancak **o dala özgü tahmin, yeni context/index/prompt müdahalesine başlamadan ve E2 sonucu görülmeden önce** kaydedilir. Buradaki bütün dalların çalıştırılması planlanmıyor. Tek seçilmiş hipotez için bir E1 ve **tek bağlantılı E2** vardır.

E2 kaydı şu soruya cevap vermelidir: “E1’deki değişimi H açıklıyorsa ne bekliyorum; en güçlü rakip açıklıyorsa ne farklı bekliyorum?” Yalnız yeni bir skor yükseltici ayar denemek bu koşulu karşılamaz. Dayanak: [özgün assessment](https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing), [M1](https://doi.org/10.1073/pnas.1708274114).

### 9.2. E1 sonucu için karar ağacı

Önce deneyin geçerliliği ve manipulation check incelenir. `Δ>0`, `Δ=0` ve `Δ<0` aşağıda birincil mekanizma endpoint’inin **betimleyici** işaretidir; significance veya keyfî bir minimum başarı yüzdesi değildir. `Δ=0` ortalamanın değişmediğini söyler; soru düzeyinde birbirini götüren kazanım ve regresyonlar “hiç etki yok” sayılamaz.

**Tek dal için bağlayıcı sıra:** Önce validity/uygun-payda engeli varsa `inconclusive` seçilir. Geçerli karşılaştırmada tüm-dev `ΔA_delivery<0`, ortak değerlendirilebilir sorularda `ΔG<0` veya herhangi bir paired soruda yeni material `E/U` varsa regresyon tanısı önceliklidir: dal `degrades` olur; mekanizma endpoint’i artmışsa ayrıca `mixed_gain_with_regression` etiketi konur. Böyle bir regresyon tetikleyicisi yoksa ana endpoint’in işareti sırayla `improves / unchanged / degrades` dalını belirler. Metric-specific missingness bu tetikleyicileri değerlendirmeyi engelliyorsa o belirsizlik açıkça çözülmeden dal dondurulmaz. Tetikleyici tanımı E1 öncesi log’a yazılır.

| E1 dalı | Dalı belirleyen kayıt | E2’de sınanabilecek soru | Ne zaman kayıt? | İzin verilen yorum |
|---|---|---|---|---|
| **İyileşti** | Geçerli karşılaştırma; mekanizma endpoint’i ↑; `A/G` etkisi ayrıca biliniyor | Öngörülen mekanizma mı, position/length/genel talimat gibi rakip mi değişimi açıklıyor? | E1 kayıtları incelendikten sonra, tek E2 müdahalesinden önce | İkinci artış gerekmez; mekanizma ile rakibin farklı beklentileri incelenir |
| **Değişmedi** | Uygun karşılaştırma ve müdahale var; endpoint ortalaması aynı; öncelikli regresyon tetikleyicisi yok | H yanlış mı, soru bazında karşıt etkiler mi var, downstream darboğaz mı? | Yeni açıklama açıkça E1 sonrası olarak yazılır; E2’den önce | Null önemsiz diye atılmaz; yeni koşul tek faktörde kalır |
| **Kötüleşti** | Endpoint ↓ veya anlamlı task/grounding regresyonu | Hangi rakip yol kayba yol açtı: yanlış entity, kaybolan review, order veya aşırı cevap? | Regresyon izi üzerinden tek gerekçe ve tahmin E2’den önce | Olumsuz sonucu örtmek için birden fazla onarım birleştirilmez |
| **Belirsiz** | Uygun vaka yok, ilgili judgment pending, teknik failure, payload ihlali veya karşılaştırılamayan koşullar | Mekanizma hakkında yorum yapmak için geçerli veri var mı? | Gerekli teknik/etiket düzeltme sürümlenir; geçerli E2 varsa önceden kaydedilir | Yetersiz deney, “etki yok” değildir. Geçerlilik sağlanamazsa deney şartı eksik raporlanır |

Mekanizma endpoint’i artarken `A` düşebilir; bu durumda “mekanizma imzası gözlendi, task kalite regresyonu var” diye iki eksen birlikte yazılır. `A/G` kötüleşmesini saklayarak “iyileşti” dalına olumlu sistem etiketi verilmez.

### 9.3. H1/H2/H3 için koşullu E2 seçenekleri

| E1 ve iz | Tek E2 tasarımı | Güçlü rakip / ayırt edici tahmin | Sabitler ve sınır |
|---|---|---|---|
| H1: `H↑, D↑` ve cevap kapsamı ↑; position en güçlü kalan rakip olarak kaydedildi | E1 packet’inde kenarda bulunan gerekli destek bloğu, varsa en az üç bloklu paketin ortasına taşınır; diğerlerinin göreli sırası korunur | Coverage-only açıklaması kazanımın korunmasını; edge avantajı rakibi `C_fact/A↓` öngörür. D’nin hesaplanabildiği kayıtlarda D sabittir | Gold ile hedef blok seçiliyorsa dev-only oracle order diagnostic’tir. Aynı bloklar/label/prompt/cap; iki mekanizma birlikte etkili olabilir |
| H1: `H↑` fakat `D` değişmedi; gerekli grup packing’de düştü | E1’in seçilmiş 5’i sabitken yalnız H3 benzeri çıkarma önceliği | Görünürlük rakibi doğruysa `D↑` beklenir; yalnız seçim kapsamı artışı yetmemiştir | Selector E1 olarak kalır; packing tek yeni faktördür; B ve E1 kaydı ayrı karşılaştırılır |
| H1: `D↑` fakat `C_fact/A` değişmedi | E1 packet’i üzerinde tek soru-kapsamı talimatı | Downstream generation rakibi doğruysa sabit `D` ile `C_fact↑` beklenir | Yeni retrieval, ek kaynak veya farklı model yok; H1’in tek neden iddiası daralır |
| H1: doğru R kanıtı korunuyor; yanlış rank-1 parent yüzünden yanlış M seçilmiş ve doğru M aynı 6–10 havuzunda | E1 selector’ında yalnız anchor parent, dev canonical gold parent ile değiştirilir; exact unique-valid M kaydı ve diğer selection/packing kuralları aynı | Yanlış anchor rakibi önemliyse doğru M span’i seçilir ve `H/D` ile `C_fact↑` beklenir; doğru M görünürken cevap düzelmezse generation rakibi kalır | **Dev-only oracle entity diagnostic.** Gerekli doğru R kanıtı veya uygun M aday yoksa bu kontrast hazır değildir; order deneyi yerine geçmez |
| H1: replacement gerekli R kanıtını kaybettirdi | Aynı ilk 10’dan, cap’e sığan yeterli set’i taşıyan en çok 5 **bütün grubu** koruyan tek oracle admission | Oracle packet’te `D=1` manipulation check; ardından `C_fact↑` tahmini. D tamken artış yoksa salt görünürlük açıklaması yetersizdir | Dev-only; corpus/text/prompt sabit, göreli sıra korunur. Üyelik değişir; length/distractor confound’u kalır. Uygun set yoksa hazır değil |
| H2: title ekiyle erişim/coverage ↑ | Aynı uygun metadata parçalarında title eki yerine, aynı ek-token bütçesinde kendi canonical body’sinden önceden tanımlı **içerikli tekrar/uzunluk kontrolü** | Title’a özgü bilgi önemliyse title koşulunun coverage’ı kontrolden yüksek olmalıdır; benzer sonuç title özgüllüğünü zayıflatır | Body tekrarı nötr değildir. Title üstünlüğü ürün kimliğini genel query–title overlap’ten tek başına ayırmaz; yeni embedding maliyeti vardır |
| H2: erişim artmadı veya yanlış ürün ↑ | Aynı title–body-tekrar kontrastı; yalnız izde başlık tokenlarının yanlış ürüne çektiği somut rakip varsa | Rakip doğruysa body kontrolünde yanlış-ürün seçimi azalmalı ve ilgili metadata coverage’ı yükselmelidir; artmaması bu açıklamayı zorlar | Yalnız embedding eki içeriği değişir. Böyle yönlü tahmini destekleyen iz veya süre yoksa E2 hazır sayılmaz |
| H3: `D↑` ve cevap kapsamı ↑; kenar konum avantajı güçlü rakip | E1’in aynı delivered blokları içinde gerekli kenar destek bloğunu ortaya taşıyan tek oracle order kontrastı | Görünürlük-only açıklaması kazanımın korunmasını, position rakibi `C_fact/A↓` öngörür; D sabittir | Dev-only hedef seçimi; en az üç blok/uygun konum gerekir. Exact bytes/labels/prompt/cap aynı; yeni dropout yok |
| H3: policy uygulandı, `D` artmadı veya gerekli R kayboldu | Aynı pre-pack 5 içinden, cap’e sığan bir sufficient set’i taşıyan bütün grupları koruyan tek oracle admission | `D=1` manipulation check sonrası `C_fact↑` beklenir; artmaması görünürlük dışında downstream açıklamayı gerektirir | Dev-only; yalnız kabul edilen üyelik değişir, canonical text ve göreli sıra aynı. Length/distractor farkı kalır; uygun whole-group set yoksa test hazır değil |

Bu tablo her olumsuz sonuçta mutlaka yeni bir iyileştirme üretme taahhüdü değildir. Özellikle H2’nin ikinci re-embedding maliyeti veya H3’ün cap altında yeterli set kuramaması E2’yi uygulanamaz kılabilir; bu nedenle **E2’nin yapılabilirliği H seçilmeden önce** rubriğe girer. E1 sonrasında güçlü rakip farklı çıkarsa neden değiştiği kaydedilir ve tek E2 o rakibe göre yeniden önkayıt edilir. Order kontrolü H2 representation açıklamasını sınamış gibi sunulamaz; bu kontroller hiçbir dalda otomatik varsayılan değildir.

### 9.4. H4 için dört dallı somut hazırlık örneği

H4 daha temiz packet sabitleri sunduğu için aşağıdaki örnek ayrıntılıdır; **bu ayrıntı H4’ün seçildiği anlamına gelmez**.

| E1 dalı | Planlanabilecek tek E2 | H4’e özgü tahmin ve rakip beklenti | Sonuç nasıl yorumlanır? |
|---|---|---|---|
| `C_fact↑`; Bölüm 9.2 regresyon tetikleyicisi yok | Kapsam cümlesini, aynı ek-prompt token bütçesine eşlenmiş ve mevcut contract’ı değiştirmeyen nötr kontrol cümlesiyle değiştir | Kapsama özgü anlam etkiliyse `C_fact(E1)>C_fact(E2)` beklenir; benzer sonuç H4’ün özgüllüğünü zorlar ve genel talimat/uzunluk rakibiyle uyumludur | Tek örnekli varyasyon nedeniyle kesin mekanizma kanıtı değildir; packet ve input-cap birlikte korunur |
| `C_fact` ortalaması aynı; regresyon önceliği yok; kaçırılan fact’in desteği gerçekten orta blokta | B prompt’u korunur; aynı B packet’te yalnız o destek bloğu başa taşınır, diğer blokların göreli sırası/bytes/S-label’ları aynıdır | Middle-position rakibi doğruysa `C_fact(E2)>C_fact(B)` beklenir; artmaması bu dar konum açıklamasını zorlar | Gold ile hedef blok seçildiğinden **dev-only oracle order diagnostic**. Gerekli orta-konum izi yoksa bu dal hazır değildir |
| `C_fact↓` veya Bölüm 9.2’deki herhangi bir regresyon tetikleyicisi; mixed gain dahil | E1 cümlesi yerine aynı uzunlukta, yeni yükümlülük getirmeyen nötr cümle; packet sabit | Kapsam baskısı açıklaması için diagnostic öncelik: yeni `E/U` varsa sayısı ↓; yoksa `G` düşmüşse `G↑`; yoksa `A` düşmüşse `A↑`; yalnız coverage düşmüşse `C_fact↑`. İlk uygun endpoint E2’den önce sabitlenir; beklenen düzelmenin olmaması açıklamayı zorlar | Bütün ikincil etkiler yine raporlanır. B’ye dönüş ikinci sistem iyileşmesi diye sunulmaz; kontrolün semantiği ve API varyasyonu kalır |
| Uygun yeterli-context vaka yok / teknik sonuç belirsiz | Önce geçerlilik engeli kaydedilir; gerçek uygun kontrast yoksa model çağrılı E2 başlatılmaz | N=0 veya eksik yanıt mekanizma hakkında null tahmin testi sağlamaz | `inconclusive` ve eksik assessment koşulu açık kalır; test açılmaz |

Order kuralı E2 öncesinde tam belirlenir; birden fazla olası sıra denenip en iyisi seçilmez. Gerekli gold chunk’ını bilerek öne taşıma, **oracle order diagnostic** olarak ayrı etiketlenir. Gold kullanmayan sabit permütasyon production’a uygulanabilir olabilir; bunun statüsü E2 sonucu görüldükten sonra başarıya göre değiştirilmez.

Nötr cümlenin de anlamı vardır; “saf sıfır etkili placebo” olduğu varsayılamaz. Exact ek-token eşlemesi olanaksızsa fark kaydedilir ve kontrol yaklaşık olarak adlandırılır. E1 ve E2’de cevabın gerçekleşmiş uzunluğu, fact sayısı, `E/U` ve `G` birlikte incelenir.

### 9.5. Oracle context ve evidence-removal sınırları

**Oracle context**, dev gold kullanılarak gerekli kanıtın özellikle seçildiği tanı koşuludur. Retrieval, temsil ve packing kaybını aynı anda geçebilir; distractor, uzunluk, ürün belirsizliği ve konum da değişebilir. Oracle başarısı “retrieval tek nedendir” sonucunu vermez; başarısızlığı da yalnız generator kapasitesini izole etmez. Oracle’ın her soruda güvenilir bir performans üst sınırı olması garanti değildir. Kaynak bağlamı: [L5](https://arxiv.org/abs/2411.06037v3), [L7](https://aclanthology.org/2025.acl-long.968/).

Oracle admission’da birden fazla uygun whole-group set varsa, E2 başlamadan sabitlenen sıra kullanılır: en az grup sayısı, sonra özgün aday rank dizisinin sözlük sırası, sonra full chunk ID dizisi. Gold kullanımı diagnostic kaydında görünürdür. Paylaşılan kaynakların label kimliği korunur; yeni görünen kaynağa yeni label verilir ve exact S-map saklanır. Context order diagnostic’inde ise üye ekleme/çıkarma yapılmaz. Hiçbirinde birden fazla oracle paketten iyi cevap veren seçilmez.

**Evidence-removal**, ancak gerçek zayıflık abstention/context sensitivity ise düşünülebilir. Türetilmiş dev packet’ten hedefi destekleyen **bilinen bütün görünür alternatif kanıtlar** kaynak sadakati ve mask provenance ile kaldırılır. Canonical corpus, soru ve özgün gold değiştirilmez. Kalan packet yeniden yetersizlik açısından değerlendirilir; yanlış bir iddia eklenerek “kanıt çıkarma” yapılmaz.

Bu koşulda modelin uygun biçimde geri durması, özgün corpus’a göre yanıtlanabilir sorunun `A` puanını düşürebilir. O düşüş gizlenmez. Ayrı adlandırılmış bir `context_removal_behavior` diagnostic’i raporlanır; original `A` yerine yeni cevap anahtarı yazarak iyileşme üretilmez. Karar bağlamı: [L10](https://arxiv.org/html/2610.07894v1). Bu rapor böyle bir paket üretmemiştir.

### 9.6. E2’nin final test’e taşınma kuralı

Dev gold’a ihtiyaç duymayan, bütün sorulara önceden belirlenmiş biçimde uygulanabilen bir E2 sistem varyantıysa, applicable variant olarak yaklaşım sabitlendikten sonra final test planına girer. Yalnız dev gold kullanan oracle/targeted removal kontrolü production varyantı değildir ve testte gold yardımıyla uygulanmaz.

Bu statü **E2 sonucu görülmeden önce** kaydedilir. Kötü sonuç veren, aslında uygulanabilir E2’yi sonradan “sadece diagnostic’ti” diye final karşılaştırmadan çıkarmak kabul edilmez. Final test hangi yaklaşımın seçileceği yeri değildir; seçilmiş yaklaşımın kapalı verideki sonucunun raporlandığı aşamadır.

## Bölüm 10 — Leakage, confounder’lar ve geçerlilik tehditleri

### 10.1. Test izolasyonu ve corpus sabitliği

Hipotez, müdahale ve E2 dalı yalnız dev kayıtlarından seçilir. Test soruları, gold evidence, model cevapları veya skorları bu kararlara girmez. Split manifest’inin sayıları/hash’i doğrulanabilir; bu, test içeriğini inceleme izni vermez. Ortak kaynak corpus bütün koşullarda kullanılabilir: Bir kaynak ürünün corpus’ta bulunması ile o ürüne ait held-out sorunun kullanılmasını birbirine karıştırmamak gerekir. Önceki component split sözleşmesi [Aşama 5 raporunda](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage5-evaluation-dataset-research-report-tr.md) tanımlıdır.

H2 gibi bütün corpus’a gold’dan bağımsız uygulanan representation değişimi kaynak corpus’u değiştirmez; yeni bir indeks görünümü oluşturur. Buna karşılık yalnız dev’de eksik çıkan fact’leri seçip index’e özel cevap cümleleri eklemek, gold’un retrieval’a taşınması olur. Runtime selection/packing kurallarında dev category, gold parent, required fact listesi ve oracle source ID bulunamaz.

### 10.2. Kaynak, ürün ve epistemik tür

Review’deki tekil deneyim, üreticinin doğrulanmış ürün özelliği veya bütün kullanıcılar için geçerli sağlık iddiası değildir. Metadata’daki ürün açıklaması da bağımsız doğrulama statüsüne yükseltilmez. Soru “bir reviewer ne bildirdi?” diyorsa cevap bu atfı korumalıdır. Yanlış epistemik tür ve aşırı genelleme, gerekli qualification’ları kaybettirerek factual değerlendirmeyi etkiler.

`parent_asin` join’inin doğru olması, aynı parent altındaki renk/beden/stil gibi variant kapsamlarının eşit olduğu anlamına gelmez. Böyle bir karışıklık yanlış ranking, yetersiz context veya hallucination diye tek bir etikete sıkıştırılmaz; kaynak–variant–claim ilişkisi üzerinden ayrıştırılır. Şema dayanağı: [Amazon Reviews 2023 resmî açıklaması](https://amazon-reviews-2023.github.io/).

Review’e eklenen metadata başlığının kendi source provenance’ı vardır. Aynı S etiketi altında başlık görünür kalıp feature grubu düşerse, modelin görmediği feature alanı citation’a sonradan eklenemez. Citation çözümü actual visible-span union’a bağlı kalır.

### 10.3. Kontrol sınırları ve giderilemeyen confounder’lar

| Tehdit | Neden yorumu bozabilir? | Önceden alınacak önlem | Kalan sınır |
|---|---|---|---|
| Equal k ile eşit bilgi varsayımı | Chunk uzunluğu ve source sayısı değişir | k, cap, gerçek token/grup/source sayısını birlikte raporla | Tam aynı bilgi bütçesi her policy’de mümkün olmayabilir |
| Coverage ile position’ın birlikte değişmesi | Yeni kanıt farklı konumlara yerleşir | Exact packet kaydet; tek order E2 kontrastı | Order sonucu da model değişkenliğine açıktır |
| H2 title içeriği ve uzunluğu | Kimlik, query overlap ve tekrar birlikte değişir | Embedding-only matched-length kontrolünü önceden tanımla | Kontrol metninin de semantiği vardır |
| Wrong-product anchor | Rank-1 review başka ürüne aittir | Parent/variant judgments; runtime gold kullanmadan kural | Benzer/popüler ürünler sistematik avantajlı olabilir |
| Gold eksikliği | Meşru alternatif kanıt yanlış kaçırma sayılır | Source-backed alternative review; kayıtlı ve anlamsal yeterlilik ayrı | Bütün corpus relevance’ı exhaustive etiketlenmiş değildir |
| Soru belirsizliği | Yanıtın hangi kapsamı karşılaması gerektiği değişir | Source QA ve sabit interpretation kaydı | Dev sorularının amaçlı seçimi population temsil etmez |
| Prompt uzunluğu | H4’te anlam ile uzunluk birlikte değişir | Cap sabit, nötr kontrol ve gerçekleşmiş uzunluk kaydı | Saf anlamsız placebo garanti edilemez |
| API/model değişkenliği | Aynı request farklı cevap verebilir; hosted model değişebilir | Model metadata, request zamanları, exact cache ve ilk yanıt kuralı | Seed/config eşitliği true determinism sağlamaz |
| Teknik failure/missingness | Sadece başarılı koşulara bakmak farkı çarpıtır | Planlanan payda ve semantic eligible payda ayrı | Az kullanılabilir vaka mekanizma yorumunu sınırlar |
| Judge beklentisi | Koşul adını bilmek yorumlamayı etkileyebilir | Sabit rubric, koşul adı gizlenebiliyorsa gizli scoring | Aynı kişinin ikinci geçişi bağımsız değerlendirici değildir |
| Çoklu karşılaştırma | Dört H ve çok sayıda E2 dalında en iyi sonuç seçilebilir | Tek H, tek E1, tek kayıtlı E2; diğer dallar çalıştırılmaz | Dev araştırması yine keşif unsuru taşır |
| Corpus kapsamından taşma | Dış dünyada doğru fakat corpus’ta doğrulanmamış ekler puanı etkiler | `E` ile `U` ayrımı ve sabit değerlendirme sınırı | NR bilgisi “kaynakta yok” diye otomatik yanlış sayılamaz |

H2’nin **içerikli tekrar/uzunluk kontrolü**, kendi canonical body’sinden belirli tokenların tekrarından kurulabilir; bu tekrar da query ile eşleşme ağırlığını değiştirir ve nötr değildir. Title’ın üstünlüğü ürün kimliği bağlamını generic query–title semantic overlap açıklamasından tek başına ayıramaz. Seçim kuralı, tekrar konumu ve ek-token eşleme politikası E2’den önce dondurulur.

### 10.4. Annotation düzeltmesi ve HARKing sınırı

Geçerli source-backed bir annotation hatası ortaya çıkarsa eski kayıt silinmez. Eski/yeni gold sürümü, değişen alan, kaynak gerekçesi, kararın hangi sonuçlar görüldükten sonra verildiği ve bütün sabit çıktılara simetrik rescore kaydedilir. Sorunun anlamı değişiyorsa bu yalnız typo düzeltmesi değildir; yeni soru/run sürümü gerektirir. Başarısız soruları yeniden yazarak eski deneyin başarısı artırılamaz.

Testte geçersiz bir soru çıkarsa önceden belirlenmiş validity politikası uygulanır. 20 test sorusundan birinin geçersiz kalması, otomatik olarak 19’un minimumu karşıladığı anlamına gelmez. Sonuca bakıp yedek soru seçmek veya test gold’unu müdahaleye göre değiştirmek kabul edilmez. Dayanak: [Aşama 5–6 geçerlilik sözleşmesi](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md).

E1’den sonra daha iyi bir açıklama geliştirmek araştırmanın normal parçasıdır. Kayıtta bunun E1 sonrası olduğu açık olmalıdır. Önceki H kartını değiştirip yeni açıklamayı önceden beklenmiş gibi göstermek, öngörü ile sonuç-sonrası açıklama ayrımını bozar. [M1](https://doi.org/10.1073/pnas.1708274114), [M2](https://kar.kent.ac.uk/41330/).

Yerel dosya hash’i, commit veya timestamp karar sırasını denetlenebilir kılar; kendi başına üçüncü tarafça değişmez registration kanıtı değildir. Assessment haricî kayıt platformu şart koşmadığından ek bir approval/registry süreci önerilmiyor.

## Bölüm 11 — `RESEARCH_LOG.md` şartnamesi ve kopyalanabilir şablon

### 11.1. Her bölüm için asgari içerik ve sentetik kayıt örneği

Aşağıdaki **SENTETİK** örnekler yalnız kayıt biçimini gösterir. `SYN-DEV-A` gibi kimlikler gerçek soru değildir; gerçek metin, sonuç, metrik veya timestamp yerine kullanılamaz. Bu rapor gerçek projede `RESEARCH_LOG.md` oluşturmuyor.

| Log bölümü | Minimum viable content | SENTETİK biçim örneği |
|---|---|---|
| Assessment ve dataset versions | Belge URL/snapshot; corpus count/hash; join pay/payda tanımı; sampling/transform | **SENTETİK:** “Corpus fingerprint: `<gerçek hash>`; unique-parent join coverage: `<pay/payda>`.” |
| Baseline ve metrics | B/NR config, prompt, index, request/response ve scorer/judgment sürümleri | **SENTETİK:** “`SYN-B`, `<config hash>` ve `<metric version>` ile değerlendirilir.” |
| Dev weakness | Operasyonel belirti; gerçek ID/count; support ve counterexample; teknik dışlamalar | **SENTETİK:** “`SYN-DEV-A` için gerekli metadata feature span’i selected-5 içinde yok; actual ID ve sayılar henüz doldurulmadı.” |
| Primary literature | En az üç tam citation; özgün bulgu/ortam; yerel çıkarım ve karar | **SENTETİK kullanım kaydı:** “L4’ün title-context bulgusu H2’ye motivasyon; bizim corpus’ta henüz ölçüm yok.” |
| H1 | Mekanizma, iz, yön tahmini, test, karşı sonuç, rakip, maliyet ve durum dahil 14 alan | **SENTETİK:** “Adayda bulunan M kanıtının selector ile seçilmesi `H↑` öngörür; gerekli R kaybı tahmini zorlar.” |
| H2 | Aynı 14 alan; embedding-view ile visible evidence ayrımı | **SENTETİK:** “Title eksikliği doğrulanırsa yalnız metadata embedding görünümü; display aynı kalır.” |
| H3 | Aynı 14 alan; pre-pack ile actual packet ayrımı | **SENTETİK:** “`SYN-DEV-A` için `H=1/D=0` olsaydı drop provenance aranırdı.” |
| H4 | Aynı 14 alan; yeterli-context altkümesi ve `C_fact` | **SENTETİK:** “Yeterli context altında kapsam talimatı `C_fact↑`; `H/C/D` sabit öngörür.” |
| Comparison / selection | Hard gate’ler; E/T/X/F/R; ağırlıklar; tek seçim veya null | **SENTETİK:** “`selected_hypothesis=null`; E gerçek dev izi bekliyor.” |
| Deferred hypotheses | Her alternatif için özel kanıt/maliyet/discrimination gerekçesi | **SENTETİK:** “H2: etkilenen chunk sayısı ve yeniden embedding süresi henüz bilinmiyor.” |
| E1 preregistration | Tek factor; B snapshot; primary/secondary; payda; falsifier; controls; tahmin zamanı | **SENTETİK:** “`registered_at=<gerçek ISO8601>`; `intervention_started_at=null`; sonuç yok.” |
| E2 rule / prediction | Dört dal; yalnız seçilen bir dal; rakip; E2 öncesi branch prediction; applicability | **SENTETİK:** “İyileşme dalında aynı packet order kontrolü düşünülecek; henüz dal seçilmedi.” |
| Confounders / controls | Sabitler, gerçekleşen farklar ve kalan yorum sınırı | **SENTETİK:** “Cap aynı; actual token farkı ölçülene kadar eşit uzunluk iddiası yok.” |
| Chronology / amendments | Gerçek zaman, event, o sırada görülen sonuçlar, old/new hash ve gerekçe | **SENTETİK:** “T0: H kartları; T1: E1 müdahalesi; T2: E1 sonuç incelemesi; T3: E2 tahmini. Gerçek saatler doldurulacak.” |
| Open questions / uncertainty | Eksik veri, n/paydalar, süre/quota, next gate, AI/reuse disclosure | **SENTETİK:** “Kalan süre `<ledger>`; uygun paired vaka `<n>`; sonraki kapı gerçek dev handoff doğrulaması.” |

### 11.2. Kopyalanabilir tam log şablonu

Aşağıdaki blok bir **şablondur**. `null` alanları tahminle doldurulmaz. Bu raporun tarihi registration tarihi değildir. Gerçek timestamp’ler ISO 8601 olarak UTC veya açık saat dilimiyle yazılmalı; bütün olaylar aynı zaman standardıyla sıralanmalıdır.

````markdown
# Research Log

> TEMPLATE ONLY — NOT REGISTERED.
> Bu dosya gelecekte gerçek proje kayıtlarıyla doldurulacaktır.
> SENTETİK örnekler gerçek observation/result yerine kullanılamaz.

report_version: <version>
registration_status: template_not_registered
selected_weakness: null
selected_hypothesis: null
experiment_status: not_run
author_and_ai_assistance: <kim ne yaptı; kullanılan AI/kod/kaynak katkısı>
time_standard: <UTC veya açık offset>

## Assessment and dataset versions

- Assessment URL: https://docs.google.com/document/d/1_VjdS-1Lu5T7tk5M13M_VY1WpEU6Fv1vYu2_2CcWiSY/edit?usp=sharing
- Erişilen metin/snapshot hash ve tarih: null
- Belge revision: <varsa gerçek değer; yoksa unavailable>
- Corpus manifest/version/hash: null
- Eligible review sayısı; metadata sayısı: null
- Join payı/payda TANIMI ve 0/1/çoklu eşleşme: null
- Sample seed/policy; dedup; transform; source-ID policy: null
- Canonical field/offset/hash sözleşmesi: null
- Evaluation version, dev count, test count/freeze hash: null
- Test içerik erişimi: <gerçek durum; içerik buraya kopyalanmaz>
- SENTETİK örnek: "Manifest: <gerçek dosya>; count: <gerçek sayı>."

## Baseline configurations and metric definitions

- B/NR run IDs ve config hash'leri: null
- Corpus / representation / embedding / index fingerprints: null
- Requested ve returned model; API/SDK; prompt/rendered payload hash: null
- k/candidate/packing/token/response contract: null
- B/NR attempts ve seçilmiş raw/parsed response dosyaları/hash'leri: null
- Actual packet / S-map / retrieval trace dosyaları/hash'leri: null
- Metric spec / rubric / scorer / judgments sürümü: null
- Planlanan, terminal, usable, scored, pending koşul sayıları: null
- Cache/retry/output seçim kuralı ve actual physical-attempt lineage: null
- SENTETİK örnek: "SYN-B'nin H/D kapsamı aynı metric sürümüyle hesaplanacak."

## Development weakness (observation, question IDs, counts)

- Operational symptom: null
- Primary error family: null
- Gerçek supporting dev IDs ve component IDs: null
- Counterexample IDs ve karşı kanıt: null
- Hata payı / eligible payda / planned payda: null
- Required facts, gold alternative sets, source spans: <dev kayıtlarına link>
- Ranking / actual context / answer / judgment bağlantıları: null
- Doğrudan gözlem: null
- Mekanizma yorumu ve alternatif: null
- Teknik, gold ve judgment dışlamaları; pending sebepleri: null
- Önceden seçilmiş Stage 7 weakness korunuyor mu / değişim gerekçesi: null
- SENTETİK örnek: "SYN-DEV-A bir biçim örneğidir; gerçek soru değildir."

## Primary literature (>=3 relevant sources and why)

Her kullanılan kaynak için:
- Citation ID ve bütün yazarlar: <...>
- Tam başlık / yıl / venue / doğrulanan sürüm: <...>
- Doğrudan tam URL ve erişim durumu: <...>
- Özgün task/dataset/model ve bulgu: <...>
- Seçilen gerçek dev belirtisiyle bağlantı: <...>
- Bizim çıkarımımız; transfer sınırı: <...>
- Hangi tahmini veya test kararını etkiliyor: <...>

- En az üç doğrudan ilgili kaynak ID'si: null
- SENTETİK kullanım örneği: "L5 yeterlilik/kullanım ayrımına gerekçe; yerel etki bilinmiyor."

## H1 — Mechanism, predicted result, falsifying observation

1. ID / short name: H1 — <gerçek mekanizma>
2. Mechanism statement: null
3. Observed support (dev IDs, metrics, trace links): null
4. Contradictory / missing evidence: null
5. Primary literature link and decision: null
6. Primary prediction / metric / direction / denominator: null
7. Secondary prediction / expected invariants: null
8. Challenging or falsifying observation: null
9. Minimal discriminating test / one changed factor: null
10. Strongest plausible alternative: null
11. Confounders and measurement plan: null
12. Actual remaining time / estimated new calls / feasibility: null
13. Dependencies and validity gates: null
14. Status and timestamp/version: candidate_conditional / null
SENTETİK örnek: "Complementary evidence seçimde kayboluyorsa H@5 artışı beklenir."

## H2 — Mechanism, predicted result, falsifying observation

1. ID / short name: H2 — <gerçek mekanizma>
2. Mechanism statement: null
3. Observed support (dev IDs, metrics, trace links): null
4. Contradictory / missing evidence: null
5. Primary literature link and decision: null
6. Primary prediction / metric / direction / denominator: null
7. Secondary prediction / expected invariants: null
8. Challenging or falsifying observation: null
9. Minimal discriminating test / one changed factor: null
10. Strongest plausible alternative: null
11. Confounders and measurement plan: null
12. Actual remaining time / estimated new calls / feasibility: null
13. Dependencies and validity gates: null
14. Status and timestamp/version: candidate_conditional / null
SENTETİK örnek: "Metadata title görünümü değişir; canonical body/display değişmez."

## H3 — Mechanism, predicted result, falsifying observation

1. ID / short name: H3 — <gerçek mekanizma>
2. Mechanism statement: null
3. Observed support (dev IDs, metrics, trace links): null
4. Contradictory / missing evidence: null
5. Primary literature link and decision: null
6. Primary prediction / metric / direction / denominator: null
7. Secondary prediction / expected invariants: null
8. Challenging or falsifying observation: null
9. Minimal discriminating test / one changed factor: null
10. Strongest plausible alternative: null
11. Confounders and measurement plan: null
12. Actual remaining time / estimated new calls / feasibility: null
13. Dependencies and validity gates: null
14. Status and timestamp/version: candidate_conditional / null
SENTETİK örnek: "Pre-pack H sabitken actual D artışı öngörülür."

## H4 — Mechanism, predicted result, falsifying observation

1. ID / short name: H4 — <gerçek mekanizma>
2. Mechanism statement: null
3. Observed support (dev IDs, metrics, trace links): null
4. Contradictory / missing evidence: null
5. Primary literature link and decision: null
6. Primary prediction / metric / direction / denominator: null
7. Secondary prediction / expected invariants: null
8. Challenging or falsifying observation: null
9. Minimal discriminating test / one changed factor: null
10. Strongest plausible alternative: null
11. Confounders and measurement plan: null
12. Actual remaining time / estimated new calls / feasibility: null
13. Dependencies and validity gates: null
14. Status and timestamp/version: candidate_conditional / null
SENTETİK örnek: "Yeterli-context kümesi önceden sabit; C_fact artışı öngörülür."

## Hypothesis comparison and selection rationale

- Hard gate sonuçları ve kanıt linkleri: null
- Ağırlıklar: E=30, T=25, X=20, F=15, R=10
- Ölçek: 0..4; total=(30E+25T+20X+15F+10R)/4
- Eksik dev verisinde E ve total: not_evaluable / null
- Minimum her ölçüt: 2; hard gate geçmeden total seçim sağlamaz
- Tie-break: total, E, T, daha az yeni physical generation, sabit ID

| H | E | T | X | F | R | Total | Kanıt ve karar |
|---|---|---|---|---|---|---|---|
| H1 | null | null | null | null | null | null | <...> |
| H2 | null | null | null | null | null | null | <...> |
| H3 | null | null | null | null | null | null | <...> |
| H4 | null | null | null | null | null | null | <...> |

- Seçilen tek H ve dayanak: null
- Seçim timestamp / log hash / baseline sonuçlarına erişim durumu: null
- SENTETİK örnek: "Veri yokken selected_hypothesis=null."

## Deferred hypotheses and rationale

- H1 durumu / özgül gerekçe / yeniden açılma kanıtı: null
- H2 durumu / özgül gerekçe / yeniden açılma kanıtı: null
- H3 durumu / özgül gerekçe / yeniden açılma kanıtı: null
- H4 durumu / özgül gerekçe / yeniden açılma kanıtı: null
- İzlerle elenen açıklamalar ve yerine kurulan ciddi alternatifler: null
- SENTETİK örnek: "H2'nin yeniden embedding süresi bilinmediğinden F puanı bekliyor."

## Experiment 1 pre-registration (before any intervention)

- Selected H / operational weakness / strongest rival: null
- Immutable B snapshot references and hashes: null
- One changed causal factor and exact policy/prompt diff: null
- E1 variant applicability to future test, fixed before E1 result: null
- All planned dev IDs; fixed eligibility and subgroup definitions: null
- Primary mechanistic endpoint / direction / denominator: null
- All-dev task A and secondary G/citation/behavior/regression plan: null
- Manipulation check and expected unchanged layers: null
- Falsifying observation / null / negative / inconclusive interpretation: null
- Controlled variables; actual tokens/length/position measurements: null
- Missingness / terminal failure / pending / exclusions policy: null
- Paired differences, W/T/L, category and sensitivity analysis: null
- Response selection / retry / exact cache reuse / call counting: null
- Planned core/helper/retry calls and actual remaining time/quota: null
- Registered at: null
- Frozen log / config / analysis-plan hashes: null
- First intervention started at: null
- First E1 generation request at: null
- E1 outputs first inspected at: null
- Results: NOT_RUN
- SENTETİK örnek: "Prediction hash kaydedilmeden intervention_started_at dolamaz."

## Experiment 2 decision rule and prediction-registration policy

- E1 sonucu sonrası yalnız bir dal seçilir.
- Branch-specific prediction, E2 intervention/ilk sonuçtan ÖNCE kaydedilir.

| E1 branch | Tek olası diagnostic | Rival / distinct prediction | Status |
|---|---|---|---|
| Improves | <...> | <...> | not_selected |
| Unchanged | <...> | <...> | not_selected |
| Degrades | <...> | <...> | not_selected |
| Inconclusive | <validity gate veya uygun tek diagnostic> | <...> | not_selected |

- Actual E1 branch and supporting result links: null
- Selected E2 contrast / one changed factor: null
- H prediction vs strongest rival prediction: null
- Primary diagnostic endpoint / denominator / controls: null
- Production-applicable or dev-only oracle; reason: null
- Applicability decision fixed before E2 result: null
- Registered at / log hash: null
- First E2 intervention at / first request at: null
- E2 outputs first inspected at: null
- Results: NOT_RUN
- SENTETİK örnek: "Aynı packet üyeleriyle tek order kontrolü; tüm dallar çalıştırılmaz."

## Confounders and controlled variables

- Fixed corpus/source IDs/questions/gold/generator: null
- Intended diff / unintended diff / validity impact: null
- Actual evidence/input/output tokens and group/source counts: null
- Identity/variant/scope/epistemic-type checks: null
- Position, distractor, prompt semantics/length and API variation: null
- Alternative gold / annotation completeness / scoring blindness limits: null
- Remaining causal-interpretation limits: null
- SENTETİK örnek: "Aynı cap ile aynı actual token sayısı iddia edilmiyor."

## Decision chronology / timestamps / amendments

| Actual timestamp | Event | Seen: B / E1 / E2 / test | Old/new artifact hashes | Reason / prediction |
|---|---|---|---|---|
| <gerçek ISO8601> | <gerçek olay> | <gerçek erişim durumu> | <gerçek hash'ler> | <...> |

- Amendment ID / author / actual time: null
- Changed source/gold/config/metric/hypothesis field: null
- Source-backed reason and evidence link: null
- Which outcomes had already been seen: null
- Symmetric rescore of saved outputs / impact: null
- Meaning-changing question amendment requires new version/run: <policy>
- E1 sonrası yeni açıklama etiketi: exploratory_after_E1
- Rejected hypotheses and counterevidence retained: <locations>
- SENTETİK örnek: "T0<T1<T2<T3 bir sıra örneğidir; gerçek timestamp değildir."

## Open questions and uncertainty

- Missing actual evidence / pending judgments / unresolved alternatives: null
- Usable/scored/planned/paired denominators: null
- Strongest remaining rival and interpretation limit: null
- Actual elapsed / remaining minutes: null
- Actual core/technical/retry/helper calls used and remaining: null
- Account quota verification / hardware / runtime: null
- Three real case slots, including counterevidence if available: null
- Next gate / responsible action / incomplete assessment conditions: null
- AI assistance and substantial reused material disclosure: null
- SENTETİK örnek: "Sonraki kapı: Stage 7 dev handoff; test içeriği gerekli değil."
````

### 11.3. Kayıt bütünlüğü için uygulama kuralı

Şablon gerçek kayda dönüştürüldüğünde original prediction metni korunur. Yeni sürüm eskisine ve baseline artifact hash’lerine bağlanır. Bir E1 sonucu görülmüşse sonraki değişiklik “müdahale öncesi” diye etiketlenemez. E2 tahmini E1 sonrasında oluşturulabilir; olay sırası bunu açıkça göstermelidir.

Önerilen log formatı muhasebe yükünü sınırlı tutar: gerekli küçük kaynak/karar alanları doldurulur, büyük raw outputs ilgili dosyalara bağlanır. Binlerce satır context’i günlüğe kopyalamak yerine exact packet ve source provenance ayrı artifact olarak saklanır.

## Bölüm 12 — Risk kaydı ve süre/API bütçesi

### 12.1. Önceliklendirilmiş risk kaydı

P0 deney başlangıcını engelleyen, P1 yorumu ciddi biçimde bozabilecek, P2 sınırlılık olarak yönetilebilecek risktir. Bu öncelikler proje değerlendirmesidir; ölçülmüş risk olasılıkları değildir.

| Öncelik / risk | Erken tespit | Etki | Uygulanabilir önlem / karar |
|---|---|---|---|
| **P0 — Gerçek dev verisi yok** | B/NR responses, retrieval, judgments ve weakness kayıtları bulunmuyor | Hipotez seçimi ampirik olamaz | Koşullu rapor; minimum handoff bekle; seçimi null tut |
| **P0 — Test leakage** | Karar kaydında test ID/gold/score veya testten türetilmiş ayar | Final değerlendirme bağımsızlığını bozar | Dev-only export ve chronology; test içeriğini seçime açma |
| **P0 — Baseline/corpus drift** | Hash/config/version uyuşmazlığı | Değişmemiş B karşılaştırması kaybolur | Snapshot reconcile; yeni sürüm varsa farkı açıkla; eski sonucu sakla |
| **P0 — Gold/source validity sorunu** | Yanlış span, parent/variant, eksik alternatif veya pending fact | Gerçek olmayan bir zayıflık seçilebilir | Source-backed QA/amendment; ilgili seçim tamamlanana kadar bekler |
| **P0 — Kalan süre açığı** | Gerçek remaining ledger ile gereken iş karşılaştırılır | İki deney veya final minimumu tamamlanamaz | Bölüm 12.2 stop/go; optional işi çıkar; gerçek süre tasarrufu yoksa açık raporla |
| **P0 — E2 ayırt edici değil** | E2 yalnız yeni skor arıyor veya birden fazla ayar değiştiriyor | Assessment açıklama kontrolü karşılanmaz | H seçmeden güçlü rival ve tek-factor E2 tanımla |
| **P1 — Actual packet yerine local draft kullanımı** | Request hash/delivery lineage yok | Görünmeyen kanıta başarı puanı verilebilir | Provider’a giden exact payload ve ilk tamamlanmış response’a bağla |
| **P1 — H1 metric yanlış kümede** | Varyant H özgün cosine top-5 üzerinden hesaplanmış | Selector etkisi görünmez veya yanlış yorumlanır | Original candidate rank ile selected pre-pack rank ayrı; aynı tanım koşul çıktısına |
| **P1 — H2 gövde/truncation yan etkisi** | Body hash değişmiş veya 512 sınırı sessiz kesilmiş | Tek-factor temsil testi bozulur | Embedding-view-only diff; full tokenizer kontrolü; display evidence sabit |
| **P1 — Eşit cap/eşit uzunluk karışıklığı** | Gerçek token ve grup sayısı kaydedilmiyor | Kazanç kanıt türünden mi bütçeden mi ayrılamaz | Actual input/evidence/output ve çıkarılan span ölçümü |
| **P1 — Free-tier kota / latency** | Rate-limit/timeout, hesap kapasitesi kontrolsüz | Çağrı planı süreye sığmayabilir | Gerçek quota/pilot ledger; teknik retry kuralı; ücretli geçiş varsayma |
| **P1 — Kaliteye göre retry/cache seçimi** | Birden çok cevap arasından yüksek skorlu seçim | Paired karşılaştırma yanlı olur | İlk tamamlanmış cevap; exact reuse provenance; tüm attempts |
| **P1 — Sonuca göre hipotez yeniden yazımı** | Timestamp sırası veya değişim gerekçesi eksik | HARKing | Eski kartları koru; amendment ve görülen sonuçları kaydet |
| **P2 — Az ve amaçlı dev sorusu** | Etki bir component veya iki joint soruya dayanıyor | Genellenebilirlik ve yön kararlılığı sınırlı | Ham pay/payda, karşı örnekler, W/T/L ve component çıkarma duyarlılığı |
| **P2 — Citation desteğinden causal use çıkarımı** | Geçerli label/support “kaynak kullanımı kanıtı” diye sunuluyor | Mekanizma iddiası aşırı güçlenir | `V/CC/CP` ile nedensel yorum ayrı; L8 sınırı |
| **P2 — Tek değerlendirici beklentisi** | Rubric/pending ve blind-pass kayıtları eksik | Küçük farklar yargıca duyarlı olabilir | Sabit rubric, saklı koşul adı mümkünse; ikinci geçişi IAA diye sunma |

### 12.2. Sekiz saat için gerçek kalan süre kapısı

Gerçek elapsed time verilmedi. Aşağıdaki rakamlar **mühendislik plan tahminleridir**, fiilî süre ölçümü değildir. Önceki [Aşama 6–7 zaman planı](sandbox:/workspace/scratch/217919e2fc9e/aimultiple-stage6-7-evaluation-baseline-research-report-tr.md) Aşama 7’ye kadar şunları ayırıyordu:

| Önceki iş | Planlanan dakika |
|---|---:|
| Setup | 15 |
| Veri hazırlığı | 60 |
| Retrieval | 40 |
| Generator | 25 |
| Soru/gold ve source QA | 120 |
| Metric uygulama/kalibrasyon | 25 |
| Dev baseline ve hata incelemesi | 35 |
| **Aşama 7’ye kadar toplam** | **320** |
| **480’den kalan** | **160** |

Önceki kalan 160 dakika; araştırma ve E1/E2 için 50, final değerlendirme/rapor/teslim için 95, buffer için 15 dakika olarak bölünmüştü. Aşama 8’in gerektirdiği dört tam kart, literatür uygulaması ve müdahale öncesi kayıt ayrıntılandırıldığında şu iyimser alt plan ortaya çıkıyor:

| Aşama 8’den itibaren gerekli iş | Koşullu minimum dakika | Gerekçe / varsayım |
|---|---:|---|
| Dev trace inventory ve failure doğrulaması | 8 | Dosyalar düzenli ve aynı scorer sürümünde hazır |
| Doğrudan ilgili üç primary source’u okuyup mekanizmaya bağlama | 10 | Bu rapordaki kaynaklar başlangıç sağlar; bütün literatür baştan taranmıyor |
| Dört kart ve prediction matrix | 10 | Gerçek izler uygun aileyi destekliyor; yeniden aile kurmak gerekmiyor |
| Karşılaştırma ve tek seçim | 3 | Gate’ler geçilmiş; gerçek kanıt puanlanabilir |
| E1 tahmin/controls/analysis plan kaydı | 4 | Snapshot ve log tooling hazır |
| **Aşama 8 araştırma/kayıt toplamı** | **35** | Gerçek dev verisi eksikse takvim tamamlanmış sayılmaz |
| Sonraki E1 hazırlık, koşu, scoring ve manipulation check | 20 | Dar değişiklik; düşük latency; yeniden büyük kurulum yok |
| Seçilen tek E2 hazırlık, tahmin, koşu ve değerlendirme | 20 | Küçük follow-up; kapsam genişlemesi yok |
| Final test, kontrol, üç vaka, rapor ve teslim | 95 | B/NR ve applicable variants; scoring throughput yeterli |
| Buffer | 15 | Yeni model veya mimari araştırması için kullanılmaz |
| **Gerekli kalan süre** | **185** | **Önceki 160’a göre 25 dakika açık** |

Aritmetik açıktır:

\[
320+35+40+95+15=505\text{ dakika}>480.
\]

Bu rapor açığı minimum soru sayısını, gold kontrolünü, ikinci deneyi veya final raporlamayı keserek kapatmıyor. Gerçek önceki işlerde **en az 25 dakikalık belgelenmiş tasarruf** varsa iyimser plan sığabilir. Aksi halde sekiz saat içinde tamamlanma iddiası kurulamaz. H2’nin yeniden embedding’i, daha uzun API beklemesi veya scorer eksikleri açığı büyütebilir.

Genel kapı `R=480-actual_elapsed_minutes` ile hesaplanır. Aşama 8’in başında bu tahminlerle `R≥185` gerekir; yani önceki fiilî elapsed en çok 295 dakika olmalıdır. Aşama 8 kayıt işi **gerçekten tamamlandıktan sonra** E1 başlangıç kapısı en az `40+95+15=150` kalan dakikadır. Bunlar garanti değil, bu tahminlere bağlı fizibilite eşikleridir; gerçek daha yüksek maliyet ölçümü varsa kapı da yükselir.

Bu raporun hazırlanması/okunması için kullanılan zamanın assessment defterine nasıl yazıldığı ayrıca belirtilmelidir. Araştırma desteğinin değerlendirme saatinden kendiliğinden muaf olduğu varsayılmaz; sekiz saat yeniden başlatılmaz.

Finalde 60–80 yeni test cevabı değerlendirilmesi gereken senaryolarda, yalnız cevap başına 45–60 saniyelik semantic/source kontrol bile yaklaşık 45–80 dakika eder. Bu da **tahmindir**; 95 dakikalık final rezervinin neden rahat bir bütçe olmadığını gösterir. **95 dakikalık final rezervinin en az 60 dakikası semantic scoring ve QC için korunur; 45–80 dakika aralığı bu rezervi azaltma izni değildir.** İnsan kontrolü yetişmiyorsa otomatik judge’a geçip kalibrasyon maliyetini görünmez yapmak çözüm sayılmaz.

### 12.3. Generation, teknik deneme ve helper bütçesi

Bu Aşama 8 araştırmasında **0 assessment generation çağrısı, 0 judge çağrısı, 0 embedding/evaluation koşusu** yapıldı. Aşağıdaki sayılar gelecekteki çalışma için üst planlardır; önceki 20 baseline çağrısının gerçekten harcandığı anlamına gelmez.

| İş | E2 production-applicable ise | E2 gerçekten dev-only diagnostic ise |
|---|---:|---:|
| Aşama 7: 10 dev × B/NR | 20 | 20 |
| E1: 10 dev × bir varyant | 10 | 10 |
| Seçilen tek E2: en çok 10 dev | 10 | 10 |
| Final: 20 test × B/NR/E1/E2 | 80 | Uygulanmaz |
| Final: 20 test × B/NR/E1 | Uygulanmaz | 60 |
| **Toplam core generation** | **120** | **100** |
| Global teknik pilot rezervi | 10 | 10 |
| Global transient retry rezervi | 20 | 20 |
| **Toplam generation-attempt üst planı** | **150** | **130** |

Seçilen E2 daha küçük, önceden tanımlı bir dev altkümesinde gerçekten yeterli discrimination sağlıyorsa daha az çağrı gerekebilir. Alt küme ve nedeninin E2 sonucundan önce yazılması gerekir. Dört hipotezin her biri için on çağrı veya dört E2 dalının tamamı bu bütçeye dahil değildir; **öyle bir grid önerilmiyor**.

Gerçek baseline zaten 20 core çağrıyla tamamlanmışsa, yeni kalan core ihtiyaç dört koşullu final senaryosunda en çok 100, dev-only E2 senaryosunda 80 olur. Kullanılmış teknik pilot ve retry çağrıları global rezervden düşülür; her aşamada yeni 10+20 rezerv açılmaz.

İlk completed yanıtın cache’den tam eşleşmeyle yeniden kullanılması, yeni condition kaydı yaratabilir ama yeni fiziksel generation değildir. `reused_from_attempt_id` ve request/packet/model/config eşitliği kaydedilir. Aynı prompt’tan yeni stochastic örnek isteniyorsa bu cache reuse değildir; yeni trial/attempt olarak sayılır.

**CountTokens ayrı muhasebedir:** Önceki paket politikasıyla baseline için en çok 70; dört koşullu bütün proje için 570; dev-only E2 senaryosu için 450 helper isteği planı korunur. Bunlar generation çağrısı değildir, fakat latency/quota açısından bedelsiz zaman da değildir. Teknik pilotun helper istekleri ayrıca sayılır. Bu araştırmada böyle bir istek yapılmadı. Hesap limitleri [resmî rate-limit belgesine](https://ai.google.dev/gemini-api/docs/rate-limits) göre gerçek hesapta doğrulanmalıdır.

İstek başına ilk timeout planı 90 saniye, izinli transient retry en çok bir ve global retry bütçesi 20’dir. Provider `Retry-After` bilgisi dikkate alınır. Timeout’un provider’da tüketim oluşturmadığı varsayılmaz; usage bilinmiyorsa unknown saklanır. JSON/citation/answer kalitesini düzeltmek için ikinci cevap alınmaz.

### 12.4. Zorunlu ve isteğe bağlı işler

| Zorunlu; kesilemez | Yalnız zaman kalırsa, ayrı gerekçeyle |
|---|---|
| Gerçek dev weakness ve source validity doğrulaması | Daha fazla literatür ailesinin geniş taraması |
| En az üç doğrudan ilgili primary source | Alternatif embedding/generator benchmark’ı |
| En az dört farklı, yanlışlanabilir kart; tek seçim | Bütün H’ler için ayrı uygulama |
| E1 ve bağlantılı E2; tahminler zamanında kayıtlı | Çoklu k, chunk size, prompt veya order grid’i |
| Değişmemiş B/corpus; test izolasyonu | Birden fazla oracle veya distractor sweep |
| Üç kalite boyutu; failed runs ve regressions | Otomatik judge ekleme ve yeni kalibrasyon çalışması |
| Minimum dev/test sayıları; finalde applicable variants | Ek stochastic tekrarlar ve daha geniş istatistik çalışması |
| Kaydedilmiş çıktılardan yeniden hesaplama, üç vaka, limitation ve teslim dosyaları | Fine-tuning, learned reranker, iterative query expansion veya attention müdahalesi |

Düşük ek maliyetle en çok açıklık sağlayan işler, zaten kaydedilmiş ilk 10 ile actual packet’i karşılaştırmak; source türünün yanında exact span’i görmek; her hata için bir karşı örnek aramak; gerçekleşmiş token ve failure paydalarını yazmaktır. Bunlar yeni model çağrısı gerektirmeyebilir. Yeni context üretmek veya yeniden indekslemek ise salt okunur inceleme değildir.

## Bölüm 13 — Şimdi ve daha sonra verilecek kararlar

| Karar zamanı | Verilecek karar | Gerekli dayanak | Bugünkü işlem |
|---|---|---|---|
| **Aşama 7 verisinden şimdi karar ver** | Gerçek tek zayıflık; operasyonel tanım; support/counterexample ID ve paydalar; geçerli hata ailesi | B/NR outputs, gold, actual packet ve tamamlanmış ilgili judgments | Veriler eksik; seçimi null tut. S\* yalnız hazırlık örneği |
| **Önkayıttan önce araştır/doğrula** | En az üç doğrudan ilgili kaynak; dört ciddi mekanizma; mevcut config ile uyum; güçlü rakip; müdahale maliyeti | Kaynak okumaları ve gerçek baseline trace/config/time ledger | Literatür ve şablon hazır; gerçek mekanizmayla eşleme ve maliyet kapısı bekliyor |
| **E1’den önce dondur** | Tek H; diğerlerini erteleme gerekçeleri; tek-factor diff; baseline hash; primary/secondary/payda; falsifier; retry/cache; E2 genel kuralı | Geçen gate’ler ve timestamp/version kaydı | Bu rapor gerçek preregistration değildir |
| **E1’den sonra, E2’den önce seç** | Gerçek E1 dalı; kalan en güçlü rakip; tek E2 contrast; yönlü tahmin; applicability; kontrol/NA kuralları | E1’in sabit outputs ve manipulation-check bulguları | Bugün yalnız olası dallar var; hiçbiri seçilmedi |
| **Final held-out test’e ertele** | Sabit yaklaşımın genel/kategori sonucu; regressions, failure, coverage, üç vaka ve belirsizlik | Dondurulmuş yaklaşım ve test değerlendirme kaydı | Test açılmadı; bu araştırmada açılmayacak |
| **Geliştirme kararları için test kullanma** | Weakness, H seçimi, prompt/k/packing/embedding ayarı, gold’u sonuca göre değiştirip kazanım üretme | Böyle bir karar için test kanıtı kabul edilmez | Dev-only karar kaydı korunur |

Önceki baseline teknik olarak uygulanmış fakat config rapordan farklıysa, gerçek B tanımlanır ve fark açıklanır. Bu rapordaki öneriyi uygulamak için B geriye dönük değiştirilmez. Fark hipotezin gerekli koşulunu ortadan kaldırıyorsa kart revize edilir; revision hangi sonuçların bilindiğiyle birlikte kaydedilir.

Tek bir H’nin seçilmesi, diğer açıklamaların yok sayılması değildir. Seçilmeyen adaylar log’da ve sonuç tartışmasında kalır; E2 özellikle en güçlü kalan açıklamayla yüzleşir. Testteki başarısızlıkları sonradan “başka hipotez daha iyiymiş” diyerek yeni geliştirme turuna çevirmek, kapalı final evaluation rolünü bozar.

## Bölüm 14 — Nihai karar matrisi

| Decision | Recommended answer / conditional rule | Observational support | Alternative(s) | Confidence | Next validation |
|---|---|---|---|---|---|
| Bugün gözlenen zayıflık seçilebilir mi? | **Hayır; `selected_weakness=null` korunur.** | Sağlanan Aşama 6–7 raporu gerçek sonuç içermiyor | Gerçek önceki seçim varsa kanıtıyla koru | Eksik-girdi tespitinde yüksek; zayıflık hakkında değerlendirme yok | Gerçek dev handoff |
| Araştırma yönü ne? | S\* için temsil → seçim → actual görünürlük → cevap kapsamını ayıran koşullu tasarım | Projeye özgü iz yok; kaynaklar ve önceki mimari mevcut | Gerçek zayıflık citation/abstention/validity ise farklı dar aile | Tasarımın uygunluğunda orta; mekanizma doğruluğu bilinmiyor | Operational symptom ve ilk kayıp aşaması |
| H1 ne zaman öncelikli? | Gerekli doğru metadata span’i ilk 10’da, ilk 5 tümü birincil review ve eksikse | Henüz yok | Temsil kaybı, yanlış entity, packing veya generation | Koşullu | Candidate span ve canonical join |
| H2 ne zaman öncelikli? | İlgili metadata chunk’ının embedding görünümü gerçekten title’dan kopuksa; maliyet sığıyorsa | Önceki mimari bu olasılığa izin veriyor; gerçekleştiği bilinmiyor | Kaynak alanı kaybı, query mismatch, seçim kapasitesi | Koşullu | Actual encoder metni ve etkilenen chunk maliyeti |
| H3 ne zaman öncelikli? | Aynı koşulda `H=1/D=0` ve required span’ın whole-group drop izi varsa | Henüz yok | Alternatif görünür kanıt, konum etkisi, bütçeye sığmayan set | Koşullu | Actual request ve whole-group feasibility |
| H4 ne zaman öncelikli? | Yeterli actual evidence altında required fact eksikliği doğrulanırsa | Henüz yok | Konum/distractor, kaynak türünü karıştırma, genel prompt ve API varyasyonu | Koşullu | Sufficiency/fact judgments |
| Tek hipotez seçimi | E/T/X/F/R = 30/25/20/15/10; gate’ler ve gerçek kayıtlar geçince tek seçim | Ampirik puan yok | Kanıtsız sayısal ranking | Süreçte yüksek; winner yok | Gerçek puanlar ve özgül defer gerekçeleri |
| E1 faktörü | Seçilen H’ye göre yalnız selector, embedding-view, packing veya prompt | Plan var; uygulama yok | Aynı anda retriever+prompt+token değişimi | Kontrol tasarımında orta–yüksek | Exact intended diff ve B snapshot |
| Primary endpoint | H1/H2: H; H3: D; H4: C_fact; tüm dev A/G ve regressions ayrıca | Önceki metric sözleşmesi | Yalnız aggregate accuracy veya yalnız citation validity | Metric ayrımında yüksek | Metric/scorer ve actual denominators |
| E2 seçimi | Gerçek E1 sonucundan sonra, yeni müdahaleden önce yönlü tahminle tek güçlü rakip kontrolü | Henüz E1 sonucu yok | Bütün dal/ayarları deneyip en iyi sonucu seçme | Süreçte yüksek; belirli dal seçilmedi | E1 manipulation-check ve branch freeze |
| Oracle | Yalnız açık dev diagnostic; production skoru değil | Literatür dış geçerlilik sınırları | Gold-aware production selection | Kapsam ayrımında yüksek | Oracle müdahalesinin üyelik/uzunluk/konum farkı |
| Citation yorumu | Görünür destek ve doğru label, causal use kanıtı değildir | L8 ve önceki claim/citation sözleşmesi | Kaynağın sadece listelenmesine başarı verme | Yüksek kavramsal güven | Actual claim–source minimal sets |
| Sabit corpus | Kaynak kayıtları/ID’ler sabit; H2 yeni retrieval görünümü/version alır | Önceki veri/provenance kararları | Deney için kaynak veya gold answer eklemek | Süreçte yüksek | Gerçek manifest ve index-view diff |
| Süre uygunluğu | Aşama 8 başında iyimser 185 dakika gerekir; önceki planda 25 dakika açık | Plan aritmetiği; actual elapsed yok | Minimum QA/deney/test’i gizlice kısaltmak | Aritmetikte yüksek; sürede düşük | Gerçek elapsed ve kalan iş süreleri |
| API uygunluğu | 120/100 core; global rezervlerle 150/130 generation-attempt planı; helper ayrı | Önceki ve bu raporun koşul sayıları | Her aşamada rezervi yeniden açmak | Plan aritmetiğinde yüksek; quota bilinmiyor | Actual calls ve hesap limitleri |
| Aşama 8 statüsü | **Koşullu araştırma raporu hazır; ampirik seçim ve preregistration kapıları kapalı.** | Sağlanan girdilerin türü ve kapsam | Şablonu tamamlanmış assessment adımı gibi göstermek | Yüksek | Bölüm 15 handoff |

## Bölüm 15 — Aşama 8 tamamlanma ve geçiş checklist’i

### 15.1. Sıralı pass/fail kapıları

“Hazır” yalnız belge/tasarım hazırlığını; “bekliyor” gerçek proje kanıtı eksikliğini belirtir. Bu tabloda bir şablonun varlığı fiilî uygulama şartını geçirmez.

| Sıra | Geçiş koşulu | Bugünkü durum | Geçmek için gereken |
|---:|---|---|---|
| 1 | Özgün assessment ve yeni prompt okunmuş | **GEÇTİ** | Erişim ve revision sınırı Bölüm 2’de kayıtlı |
| 2 | Önceki aşamalarla çelişkiler açık ve baseline tasarımına uyum var | **TASARIM HAZIR** | Gerçek config farklıysa reconcile |
| 3 | Sabit corpus ve source lineage doğrulanmış | **BEKLİYOR** | Gerçek manifest/count/hash/join |
| 4 | Dev-only B/NR outputs, traces ve ilgili judgments mevcut | **BEKLİYOR** | Minimum handoff dosyaları |
| 5 | Tek observed weakness; gerçek ID/payda/counterexample ile destekli | **BEKLİYOR** | Gerçek Aşama 7 seçimi veya kanıttan seçim |
| 6 | Gold/identity/technical validity sorunları seçimi bozmuyor | **BEKLİYOR** | Source QA ve metric-specific pending çözümü |
| 7 | Aynı gerçek zayıflık için en az dört ciddi, farklı hypothesis | **KOŞULLU KARTLAR HAZIR** | İzlerle uygunluk; elenen sınıflar yerine gerekçeli gerçek alternatifler |
| 8 | Her H için yön, test, falsifier ve güçlü rakip var | **KOŞULLU TASARIM HAZIR** | Gerçek payda/ID, uygulanabilir exact contrast ve maliyet |
| 9 | En az üç primary source gerçek mekanizmaya doğrudan uygulanmış | **KOŞULLU KAYNAK EŞLEMESİ HAZIR** | Gerçek zayıflığa bağlanan en az üç kaynak |
| 10 | Tek H seçilmiş, diğerleri gerekçeli ertelenmiş | **BEKLİYOR** | Rubrik ve hard gate’lerle `selected_hypothesis` |
| 11 | Değişmemiş B, soru/gold, corpus ve kontrol ayarları dondurulmuş | **BEKLİYOR** | Gerçek hash’ler, actual outputs ve intended diff |
| 12 | E1 ve uygulanabilir tek E2 için remaining time/API yeterli | **GEÇMEDİ / DOĞRULANMADI** | Gerçek ledger; planlanan 25 dakikalık açığın belgelenmiş çözümü |
| 13 | Tahmin ve analiz planı ilk müdahaleden önce zamanlı/sürümlü | **BEKLİYOR** | `registered_at` ve actual artifact hash’leri; şablon tarih sayılmaz |
| 14 | Test geliştirme kararlarına açılmamış | **BU ARAŞTIRMADA KORUNDU** | Gelecek çalışma chronology’sinde de koru |
| 15 | Bu isteğin araştırma sınırı korunmuş | **GEÇTİ** | Kod, gerçek soru, müdahale veya evaluation çağrısı yapılmadı |

**DO NOT RUN — HENÜZ ÇALIŞTIRMA.** Bu istek yalnız araştırma ve karar desteği içindir. E1/E2, yeni embedding/index görünümü, yeni değerlendirme sorusu, scorer/generator çalışması ve held-out test değerlendirmesi bu raporla başlatılmaz. Gerçek dev packet sağlandığında salt okunur tanı ve kanıta dayalı seçim tamamlanabilir; sonraki uygulama aşamasına geçiş kendi tamamlanmış gate’leri ve görev kapsamıyla yapılmalıdır.

### 15.2. Bugünkü kapanış kaydı

- **Gerçek gözlenen weakness:** `null — Stage 7 dev evidence not supplied`.
- **Hipotezler:** H1–H4, yalnız S\* için koşullu ve yanlışlanabilir adaylar.
- **Seçilmiş hipotez:** `null`.
- **Deney kaydı:** `template_not_registered`.
- **E1 / E2 sonuçları:** `not_run`.
- **Yeni assessment generation / judge çağrısı:** 0 / 0.
- **Test kullanımı:** Soru, gold, çıktı veya skor incelenmedi.
- **Sonraki karar kapısı:** Aşağıdaki dev-only handoff ile gerçek zayıflığı, dört ciddi alternatifi ve bütçeyi doğrulamak.

### 15.3. Aşama 7’den sağlanması gereken minimum dosyalar ve alanlar

Aşağıdaki yollar **istenen mantıksal handoff adlarıdır**; eşdeğer mevcut dosya/alanlar kabul edilir. Yeni baseline çalıştırmanız veya her şeyi yeniden adlandırmanız istenmiyor. Mevcut gerçek kayıtları tek bir önerilen `stage7_dev_handoff.zip` içinde paylaşabilirsiniz. Bütün repository, 25.000 review arşivi, test soruları/gold’u/cevapları/skorları ve API anahtarları gerekli değildir.

| Dosya / mantıksal grup | Minimum gerekli gerçek alanlar |
|---|---|
| **1. `analysis/freeze_manifest.json`** ve referans verdiği corpus/config manifest’leri | Corpus/evaluation/representation/index fingerprint; eligible review ve metadata sayısı; join coverage pay/payda tanımı ve 0/1/çoklu sayıları; source-ID/transform politikası; B/NR/model/prompt/scorer sürümleri; dev/test için **yalnız sayılar ve freeze kimlikleri** |
| **2. `evaluation/questions_dev.jsonl`** | Bütün dev soru ID’leri ve gerçek question metni; category; answerability; product/component/parent/variant scope; required atomic facts; unresolved targets; expected behavior; alternative sufficient evidence set bağlantıları |
| **3. `evaluation/evidence_annotations_dev.jsonl`** | Kanonik annotations’dan türetilmiş dev-only görünüm: question/fact/source ID; review/metadata türü; parent/variant; field path; normalize canonical quote; Unicode yarı açık offset; transform/hash; desteklediği fact; alternatif set üyeliği. Mevcut `scope_audits` kayıtlarının dev-only görünümü: partial/insufficient soruların kaynak kapsamı, denetim sınırı ve tamamlanma durumu |
| **4. `evaluation/source_fields_dev.jsonl`** veya eşdeğer source resolver export’u | Dev gold ve bütün kaydedilmiş dev adayları için gerekli **tam canonical normalize alanlar**; source/field/parent/variant; hash ve offset eşlemesi; document/chunk ID; body, embedding ve display görünümü/metni veya exact hash+resolver; review title prefix ve metadata title lineage; join status. Test soru/gold içeriği eklenmez |
| **5. `runs/baseline_rag_dev/retrieval.jsonl` ve `contexts.jsonl`** | Her dev ID için ilk 10 adayın raw distance, rank, chunk/source/type/parent/variant kimlikleri; body ve kimlik eki kaynakları; seçilmiş pre-pack 5; düşen gruplar ve nedenleri; actual evidence/input tokenları; **gerçek gönderilen paket**, S-map, request/attempt/hash ve teslim durumu |
| **6. `runs/baseline_rag_dev/` ve `runs/baseline_nr_dev/` altında `config.json`, `run_manifest.json`, `attempts.jsonl`, `responses.jsonl`** | Bütün planlanan soru-koşul satırları; exact prompt/model/API/config; first-completed seçimi; raw ve parsed cevap; status/finish reason; zaman ve token usage; failures/retries; cache `reused_from` ve physical attempt kimlikleri; gerçek hardware/runtime. Anahtar veya credential eklenmez |
| **7. Her iki run için `judgments.jsonl` ve `per_question_scores.jsonl`; metric spec/rubric/scorer sürümü** | Required-fact `c_j` ve unresolved `b_l` kararları; `E/U`; `A_delivery/A_semantic`; RAG için `H/C/D`, actual sufficiency, atomic claims/g support, claim–label bağları/minimal supporting sets, `V/CC/CP` ve davranış ölçütleri; bütün pay/payda, NA/pending/exclusion gerekçeleri ve source span dayanakları. Varsa dev-only `annotation_changes` geçmişi: old/new değer ve sürüm, source-backed gerekçe, timestamp, görülen sonuçlar, etkilenen koşullar ve symmetric rescore durumu; değişiklik yoksa açıkça “yok” |
| **8. `analysis/selected_weakness.md`, `weakness_candidates.md` ve `error_cases.jsonl`** | Seçilmiş tek gerçek zayıflık veya seçim yapılmadığı bilgisi; operational tanım; destekleyici dev ID’leri ve sayılar; karşı örnekler; Stage 7 seçim gerekçesi/gate’leri; geçerlilik sorunları. Henüz seçim yoksa gerçek izlerden seçilebilmesi için aday hata kayıtları yeterlidir |
| **9. `analysis/time_api_ledger.json`** veya eşdeğer mevcut defter | Gerçek elapsed/remaining dakika; kullanılan core generation/technical/retry/helper çağrıları ayrı; kalan global rezerv; gerçek hesap quota doğrulaması ve latency/throughput bilgisi; tamamlanmamış zorunlu işler |
