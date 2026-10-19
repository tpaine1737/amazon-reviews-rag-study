# AIMultiple RAG — Bir Sonraki Deney Önerisi

**Öneri:** E1’in ana ürün seçimini doğru hedef ürün kimliğiyle değiştiren, iki koşullu **oracle-anchor tanı deneyi**.  
**Tarih:** 19 Ekim 2026 — Türkiye saati.  
**Durum:** Araştırılmış deney önerisi; deney çalıştırılmadı.  
**Kapsam:** Tek müdahale, sekiz yeni soru, koşul başına üç tekrar, tek rapor.

> **Temel karar:** Otomatik bir ürün eşleştiricisi geliştirmeden önce, doğru ana ürün bilgisi verildiğinde mevcut E1 seçicisinin ve üreticinin bundan yararlanıp yararlanamadığını ölç. Bunun için yalnız ana ürün kimliğini değiştir; doğru cevabı veya doğru kanıt parçalarını sisteme verme.

Bu raporda geçmiş çalışmaya ilişkin sayılar, kullanıcının paylaştığı tamamlanmış çalışmanın gerçek sonuçları olarak kabul edilmiştir **[D0]**. Önerilen soru sayısı, yeni ölçüt, zaman bütçesi ve karar kuralları ise ileriye dönük tasarım kararlarıdır. Geçmişteki ham cevaplar burada yeniden değerlendirilmemiştir. H1–H4 adları bu son prompt’taki anlamlarıyla kullanılır: **H1 temsil, H2 seçim, H3 sunum, H4 talimat**. Yeni öneri, daha önce seçilmiş H2’nin dar bir mekanizma testidir; eski önkaydın yeniden yazılması değildir.

## 1. Karar ve yerel bulgularla gerekçesi

E1’in önemli kazanımı, başka ürünlerin kanıtını ayıklarken doğru ürüne ait tamamlayıcı kanıtı koruyabilmesidir. Ancak bunu yapabilmesi, ana ürünü doğru seçmesine bağlıdır. Mevcut ana ürün kuralı, sorunun hedefini çözümlemek yerine ilk on aday içindeki parça çoğunluğunu kullanıyor. **Bir ürünün adaylarda çok temsil edilmesi, sorulan ürün olması için yeterli bir koşul değildir.** Bu çıkarım, kuralın tanımından ve gözlenen yanlış ana ürün vakalarından gelir.

### 1.1. Tamamlanmış deney ne gösterdi?

| Gösterge | Dev: B → E1 | Final test: B → E1 | Deney seçimi açısından anlamı |
| --- | --- | --- | --- |
| A | 0,85 → 0,90 | 0,875 → 0,85 | Dev kazancı testte genel cevap kazancına dönüşmedi. |
| H@5 | 0,78 → 0,89 | 0,82 → 0,88 | Kanıt seçimi iyileşebilirken cevap başarısı düşebiliyor. |
| G | 0,93 → 0,98 | 0,91 → 0,97 | Daha iyi grounding, tek başına daha iyi A anlamına gelmedi. |
| Yanlış ürün atfı | 2 → 0 | 2 → 1 | Kimlik hataları azaldı; tamamen ortadan kalkmadı. |
| E1’in yanlış ana ürün seçimi | 1/10 | 3/20 | Ana ürün seçimi gözlenmiş bir başarısızlık noktası. |

**Final testin tamamı (20 soru, bir kez):**

| Ölçüt | B | NR | E1 | E2 |
| --- | ---: | ---: | ---: | ---: |
| A | 0,875 | 0,00 | 0,85 | 0,80 |
| H@5 | 0,82 | – | 0,88 | 0,76 |
| G | 0,91 | – | 0,97 | 0,95 |
| Yanlış ürün atfı | 2 | 0 | 1 | 1 |

**Veri kaynağı: [D0].** Dev’de yeni kapsam hatası, önkayıtlı regresyon tetikleyicisini çalıştırdı; E1’in sınıflaması `degrades / mixed gain` olarak korunmalıdır. E2’nin kayıtlı tahminleri, incelenen koşullarda kimlik kazancının dikkat dağıtıcıları çıkarmaya, kapsam kazancının ise eklenen aynı ürün kanıtına bağlı olduğu açıklamasını destekledi. Bu sonuç, her yeni soruda aynı davranışın oluşacağını garanti etmez.

Final testte E1−B farkı **−0,025**; eşleştirilmiş sonuç **1 kazanç, 17 beraberlik, 2 kayıp**. Paylaşılan leave-one-out aralığı **[−0,05; 0]** bir duyarlılık aralığıdır; güven aralığı değildir. Dev’de %10 ve testte %15 yanlış ana ürün görülmesi de bu küçük, farklı soru kümeleri arasında kanıtlanmış bir artış eğilimi olarak yorumlanmamalıdır.

### 1.2. Hangi sorular bu öneriyi işaret ediyor?

| Soru / bulgu | Gösterdiği sorun | Önerilen deneyle ilişkisi |
| --- | --- | --- |
| **q-74fe36fc** | Doğru ürünün ikinci yorumu 8. sıradayken ilk beşi benzer adlı başka ürün dolduruyor. | İlk on içinde mevcut kanıtın ürün kimliği nedeniyle seçilememesi, aday havuzunu büyütmeden incelenebilir. Bu soru eski dev’de mekanizma örneğidir; yeni sonucun parçası olmaz. |
| **q-02782835** | E2’de yanlış ana ürün yüzünden gold yorum paketten düşüyor. | Ana ürün hatasının yararlı kanıtı gerçekten dışarıda bırakabildiğini gösteren doğrudan test örneği. E2 vakasının aynı sonucu E1 için otomatik olarak kanıtladığı söylenmez. |
| **q-966ed90a, q-74fe36fc** | Başka ürünlerin yorumları hedef ürüne atfediliyor. | Doğru ürün kanıtı ile doğru ürün atfı birlikte ölçülmeli. |
| **q-36a66ed7** | B, başka ürünün yorumundan gelen tesadüfen doğru içerikle 0,5 alıyor; doğru biçimde cevap veremediğini belirten E1 ise 0 alıyor. | Yeni değerlendirme, yalnız içerik eşleşmesini ödüllendirmemeli. Bu vaka ana ürün düzeltmesinin kesin çözeceği bir hata olarak gösterilemez. |
| **q-4ee1240d** | E1’in `limitation` alanı başka ürünlerin yorumlarını hedef ürünün yorumları gibi tanıtıyor. | Ana ürün düzeltildikten sonra da üretim hatası kalabilir. Bütün cevap alanları değerlendirilmeli. |
| **q-719acc65** | Gerekli metadata alanını taşıyan başlıksız c01 ilk onda yok. | Oracle ana ürün, ilk on dışındaki alanı bulamaz. Bu, önerinin açık sınırıdır; H1 ayrı bir aday olarak kalır. |

**Veri kaynağı: [D0].** Testteki üç yanlış ana ürün vakasını, E1’in iki A kaybıyla aynı vakalarmış gibi eşleştirmiyorum; böyle bir eşleştirme verilmedi.

Benzer adlı varlıkların karışması ve yanlış varlığın dokümanının öne çıkması, AmbER’in doğrudan incelediği bir retrieval sorunudur. Bunun bu projedeki karşılığı, ürün kimliğini parça sayısından ayrı değerlendirmektir; Wikipedia’daki popülerlik ile Amazon’daki chunk sayısını aynı değişken saymak değildir. [K1](https://aclanthology.org/2021.acl-long.345/)

## 2. Tek hipotez: doğru ana ürün, kullanılabilir cevap kapsamını artırır mı?

### 2.1. İleriye dönük hipotez

> **NX1:** Sorunun hedef ürünü açıkça belirlenebiliyorken, ilk on adayda hedef ürüne ait gerekli bilgi bulunduğu halde mevcut E1 başka bir ürünü ana ürün seçiyorsa, yalnız ana ürün kimliğini doğru hedefe çevirmek, mevcut seçme ve paketleme kuralları altında **hedef ürüne bağlı gerekli bilgi kapsamını artırır**. Bu artış, yeni yanlış ürün atfı veya kapsam hatası üretmeden gerçekleşmelidir.

Bu hipotez üç ayrı gözlemi birbirine bağlar: doğru ürünün seçilmesi, ona ait yararlı kanıtın gerçekten teslim edilmesi ve cevabın bu kanıtı doğru ürüne bağlaması. Ana ürünün doğru olması, sonraki iki adımı tanım gereği doğru yapmaz.

**Deneyin bilgi değeri:** “Bir soru–ürün eşleştiricisi geliştirirsek ne kadar kazanırız?” sorusundan önce, “Böyle bir eşleştirici hedefi kusursuz verse bile mevcut boru hattı bundan yararlanıyor mu?” sorusunu yanıtlar. Olumlu sonuç, ileride otomatik eşleştiriciye yatırım için gerekçe oluşturur; onun uygulanabilirliğini veya başarısını ölçmez.

### 2.2. Oracle tam olarak ne bilir?

Oracle, soru yazılırken doğrulanmış **hedef `parent_asin`** değerini bilir. Bu, bilinçli kullanılan ayrıcalıklı deney bilgisidir. Yeni koşula “gold kullanmayan üretim çözümü” denmemelidir.

Oracle’a aşağıdakiler verilmez:

- Doğru cevap veya gerekli fact listesi.
- Gold span’ler, yeterli kanıt kümeleri veya tercih edilecek kaynak kimlikleri.
- Hangi review’ın seçilmesi gerektiği.
- İlk on dışında belge getirme yetkisi.
- Soruya özel yeni prompt, ürün uyarısı veya cevap düzeltme adımı.

Bu sınırlı oracle **genel performans üst sınırı değildir**. Doğru ürünün yanlış chunk’larını seçebilir; gerekli kanıt bütçeye sığmayabilir; model gördüğü kanıtı yanlış kullanabilir. Sonucu “erişilebilir üretim kalitesi” diye sunmak da doğru olmaz.

## 3. Tasarım: iki koşul, değişen tek faktör

### 3.1. Koşullar

| Bileşen | C: Kontrol | T: Müdahale |
| --- | --- | --- |
| Başlangıç sistemi | Tamamlanmış çalışmanın dondurulmuş E1’i | Aynı E1 |
| Ana ürün | E1’in mevcut parça çoğunluğu kuralı | Hedef ürün ilk on içindeyse doğrulanmış hedef `parent_asin` |
| Hedef ürün ilk onda yoksa | Mevcut E1 | Mevcut E1 ile aynı davranış |
| Doldurma, sıralama, bağ bozma | Mevcut E1 kodu | Aynı kod |
| Paketleme ve cevap üretimi | Mevcut ayarlar | Aynı ayarlar |

Karşılaştırma **C ile T** arasındadır. B, NR ve E2 yeni koşullar olarak eklenmez. B–T karşılaştırması, eski seçim değişikliğini yeni ana ürün değişimiyle birleştirir; burada aranan ana ürün etkisini ayıramaz.

Aşağıdaki gösterim bir uygulama sözleşmesidir; mevcut seçicinin ayrıntılarını yeniden tanımlamaz:

```text
candidates = frozen_raw_top10(question)
anchor_C = existing_E1_anchor(candidates)

if target_parent_asin in product_ids(candidates):
    anchor_T = target_parent_asin
else:
    anchor_T = anchor_C

groups_C = existing_E1_select(candidates, anchor=anchor_C)
groups_T = existing_E1_select(candidates, anchor=anchor_T)

packet_C = existing_pack(groups_C)
packet_T = existing_pack(groups_T)

response_C = existing_generate(question, packet_C)
response_T = existing_generate(question, packet_T)
```

Gerçek E1’in eşit parça sayısındaki bağ bozma kuralı, eksik yerleri doldurma davranışı ve sırası çalışmanın kayıtlarından alınır. Bu raporda verilmediği için bunlar hakkında yeni bir kural uydurulmaz. Müdahale noktasının yalnız `anchor_parent_asin` olduğu kod farkından ve istek kayıtlarından denetlenir.

### 3.2. Sabit tutulanlar

Corpus aynı **25.000 review, 11.794 ürün, %100 metadata eşleşmesi ve 39.585 chunk** olarak kalır. Review düzeyindeki SHA-256 örneklemesi ve seed 42 değiştirilmez. Review ve metadata ayrı doküman olmaya devam eder. Mevcut BGE revision’ı, chunk sınırları, review embedding’indeki en fazla 64 tokenlık ürün başlığı ve başlıksız metadata devam parçaları korunur. **Yeniden embedding veya yeni indeks gerekmez.** [D0]

Sorgu metni ve vektörü, LanceDB exact cosine sıralaması ve **aynı ham ilk on aday** iki koşulda ortaktır. En fazla beş grup ve 3.000 token bütçesi; kaynak etiketleri, dedup ve packing politikası; üretim prompt’u ve JSON şeması değişmez.

Üretici, kullanıcının gerçek çalışmada bildirdiği **`gemini-3.5-flash-lite`, thinking LOW** olarak kalır. Diğer üretim parametreleri, çıktı sınırı ve istek biçimi gerçek çalışma konfigürasyonundan aynen alınır. Bunların sayısal değerleri bu prompt’ta bulunmadığından eski taslak raporlardan taşınmaz. İstek zamanı ve sağlayıcının döndürdüğü model/sürüm bilgisi varsa kaydedilir.

### 3.3. Değişebilecek şeyler neden ikinci faktör değildir?

Ana ürün değişince seçilen kaynaklar, paket uzunluğu, grup sayısı, H@5 ve D değişebilir. Bunlar ana ürün müdahalesinin **sonuçlarıdır**. Aynı kalması gereken şey, seçici ve paketleme politikasıdır; ortaya çıkan paket değildir.

Bununla birlikte, iki koşullu deney “ürün kimliği etiketinin saf psikolojik etkisini” ölçmez. Doğru ürün kanıtının artması, dikkat dağıtıcıların azalması ve içerik miktarının değişmesi birlikte aracılık edebilir. Her biri ayrı bir nedensel etkiymiş gibi raporlanmamalıdır.

Dört doğru ana ürün kontrolünde ise C ve T aynı ana ürünü kullanır. Bu sorularda **kanıt paketi ve modele giden istek içeriği bayt düzeyinde aynı olmalıdır**. Fark varsa üretimden önce uygulama hatası giderilir. Bu kontrollerde gözlenen cevap farkları, koşulun anlamsal değişiminden kaynaklanamaz.

## 4. Soru seti: sekiz yeni, önceden dondurulmuş tanısal soru

### 4.1. Eski dev ve test nasıl kullanılır?

Mevcut dev, sorunun gerekçesi ve çevrimdışı uygulama kontrolü için kullanılabilir. Yeni etki tahmini eski dev cevaplarına dayanmaz.

**Yirmi soruluk eski final test tekrar çalıştırılmaz, genişletilmez veya ayar setine çevrilmez.** Paylaşılan test hata analizinin yeni hipoteze ilham verdiği açıkça yazılır. Yeni ölçüt, eski A tablosuna geriye dönük uygulanarak E1’in tarihî sonucu düzeltilmez.

Önerilen yeni küme, çıktılarına daha önce bakılmamış **ileri dönük tanısal değerlendirme setidir**. Soru ve değerlendirme protokolü üretimden önce tutulur. Ancak mevcut retrieval davranışına göre amaçlı seçildiği ve oracle hedef etiketini kullandığı için doğal dağılımdan kör bir üretim testi olarak sunulmaz.

### 4.2. Sabit sayı ve katmanlar

| Katman | Soru sayısı | Üretimden önceki seçim koşulu | İşlevi |
| --- | ---: | --- | --- |
| **Etkin katman S** | **4** | E1 ana ürünü yanlış; hedef ürün ve en az bir gerekli fact’in doğru ürün kanıtı ham ilk onda mevcut | Ana ürün düzeltmesinin cevap yararını sınar. |
| **Kontrol katmanı N** | **4** | E1 ana ürünü doğru; T aynı ana ürünü seçer | Aynı istekten gelen cevap değişkenliğini görünür kılar. |
| **Toplam** | **8** | Her biri ayrı hedef ürün/karışabilir ürün ailesi | Küçük, koşullu mekanizma testi |

Her soru tek bir ürüne yönelir ve corpus bakımından **tamamen cevaplanabilir** olur. Her soruda tam **iki gerekli fact** bulunur: biri metadata, biri review kaynaklı. Bu seçim, kimlik ile tamamlayıcı kanıt sorununu birlikte incelemeyi ve insan değerlendirmesini kısa tutmayı sağlar. Review fact’i, belirli bir yorumun söylediğiyle sınırlanır; tek yorumdan genel ürün veya sağlık etkisi sonucu çıkarılmaz.

Bu sekiz soru, eski değerlendirmedeki bütün kategori dağılımını yeniden üretmez. Özellikle tamamen yetersiz veya gerçek anlamda çok ürünlü karşılaştırma sorularındaki performansı ölçmez.

### 4.3. Yeni sorular nasıl oluşturulur?

1. **Ürün ayrımını koru.** Eski 30 sorunun hedef ürünlerini ve kanıt ilişkileriyle aynı değerlendirme bileşenine alınmış ürünleri dışla. Aynı `parent_asin`, doğrulanmış varyant veya yakın kopya ürün farklı bir bağımsız vaka sayılmaz. Yeni kümede de bir karışabilir ürün ailesinden yalnız bir hedef soru alınır.

2. **Yeni adayları corpus’tan belirle.** Benzer ad taşıyan, fakat marka, model, paket veya başka açık kimlik bilgisiyle ayrılabilen ürün ailelerine öncelik ver. Aynı corpus ve indeksi kullanmak uygundur; yeni soru ve değerlendirme hedefleri eskilerden ayrılır. Eski test sorularını yeniden ifade ederek yeni soru üretme.

3. **Soru sırasını üretim öncesinde sabitle.** Örneğin yeni aday ailelerinin kimliklerini `next-anchor-v1|seed=43|family_id` girdisinin SHA-256 sırasıyla sırala. Bu yalnız yeni değerlendirme kayıt sırasıdır; corpus’un seed 42 örneklemesini değiştirmez. Aile tanımı ve aday listesi önce kaydedilir.

4. **Soru ile iki fact’i önce yaz.** Soru, başlık veya ayırt edici kimlik bilgisi üzerinden hedefi açıkça anlatmalı; yanıtta istenen değeri sorunun içine yerleştirmemeli. `parent_asin` etiketi, kullanıcıya görünen soruda çözülemeyen bir belirsizliği gizlice çözmemeli. Belirsiz soru, yanlış ana ürün ürettiği için kabul edilmez.

5. **Ham retrieval’ı bir kez çalıştır.** Soru metni artık değişmeden ham ilk on aday, ürün kimlikleri ve mevcut E1 ana ürünü kaydedilir. Soru, yanlış ana ürün tetiklenene kadar yeniden yazılmaz. Katmana kabul, üretim cevabı görülmeden yapılır.

6. **İlk uygun dört vakayı ve dört kontrolü al.** Hedef ürünün ilk onda bulunması tek başına yeterli değildir; etkin katmanda en az bir gerekli fact’e ait uygun kanonik kanıt da bulunmalıdır. Kontroller de benzer soru biçimi, iki fact ve benzer ürün karışması riski taşımalı; çok kolay sorulardan sonradan seçilmemelidir.

7. **Kalan değerlendirme kayıtlarını tamamla.** Hedef ürün, iki gerekli fact’in niteleyicileri, OR-of-AND kanıt kümeleri, kanonik kaynak/span kimlikleri ve cevaplanabilirlik gerekçesi kaydedilir. Metadata kanıtı, yalnız review’dan çıkarılabilecek bir kullanıcı deneyimi fact’inin yerine geçirilmez. Ürün ailesi ile tekil varyantın kapsamı da korunur.

Soru açıklaştırmanın yanıtı sızdırmaması ve doğru kimlik bilgisinin bilgi erişiminden ayrı değerlendirilmesi, LongTailQA’nın ilgili yöntem dersleridir. Onların soruya açıklama eklemesi veya gold doküman sunması burada ikinci bir müdahale olarak uygulanmaz. [K4](https://aclanthology.org/2026.lrec-1.405/)

### 4.4. Kayıt sınırı ve dürüst uygulanabilirlik kapısı

Kayıt taraması **en fazla 24 yeni aday soru veya 60 dakika**, hangisi önce dolarsa, ile sınırlanır. Bu sürede dört etkin ve dört kontrol bulunamazsa yeni cevap üretimi başlatılmaz. Kayıt durumu:

```text
insufficient_activation_within_budget
```

Bu sonuç hipotezin çürütülmesi değildir. Deneyin mevcut bütçede yeterli sayıda uygun vaka bulamadığını gösterir. Kota tutmadığında eski testten soru alınmaz, kabul ölçütü gevşetilmez veya tarama sessizce uzatılmaz.

Testteki 3/20 yanlış ana ürün oranı yeni adaylara aynen taşınamaz. Yalnız kaba bir planlama örneği olarak %15 kabul edilse, 24 taramada beklenen yanlış ana ürün sayısı **3,6** olur; bunların hepsinin gerekli kanıt koşulunu sağlaması da beklenemez. Bu nedenle dört etkin vakanın kolayca bulunacağı garanti edilmez.

**Kanıt fırsatı ayrıca kaydedilir:** Gerekli kanıtın tamamı ilk onda mı, yeterli gruplar beş grup/3.000 token içine sığabilir mi, mevcut seçici gerçekten farklı paket üretiyor mu? Bu tanılar, üretim cevabı görülmeden kaydedilir. Oracle paketinin daha yüksek D ürettiğini görüp yalnız bu soruları tutmak yasaktır; D artmayan uygun vakalar da değerlendirmede kalır. Paket hiç değişmiyorsa ilgili vaka “müdahale cevaba ulaşmadı” olarak raporlanır.

## 5. Tekrarlar ve çalıştırma düzeni

**Her soru ve koşul için üç ayrı fiziksel üretim çağrısı:**

```text
8 soru × 2 koşul × 3 tekrar = 48 cevap
```

Üç tekrarın amacı en iyi cevabı seçmek değildir. Kullanıcının taze örneklerde gördüğü yeni hataların, tek bir yanıt üzerinden başarı veya başarısızlık ilan edilmesine yol açmasını azaltır. Sadece üç tekrar, seyrek hata olasılığını güvenilir biçimde tahmin etmez; aynı sağlayıcıdan alınan çağrıların tam istatistiksel bağımsızlığı da varsayılmaz.

- Aynı sorunun retrieval ve paketleri bir kez hazırlanır; tekrarlar arasında değiştirilmez.
- Üretim cevap cache’i iki koşul için eşit biçimde kullanılmaz. Tek cevabın üç kez kopyalanması tekrar sayılmaz. Retrieval/embedding cache’i kullanılabilir.
- İsteklere rastgele nonce eklenmez; temperature veya diğer üretim parametreleri değiştirilmez.
- Soru ve tekrar blokları önceden rastgele sıralanır. Her blokta C/T sırası dengelenir; bütün C cevapları bir gün, bütün T cevapları başka gün alınmaz.
- Her slot için **ilk tamamlanan cevap** tutulur. Yanlış, kötü veya biçim açısından kullanılamaz tamamlanmış cevap için kalite yeniden denemesi yapılmaz.
- Yalnız geçici teknik hatalarda, slot başına en çok bir ve bütün deneyde en çok sekiz yeniden deneme yapılır. Sağlayıcının bekleme talimatına uyulur.
- Soru kimliği, koşul, tekrar, paket hash’i, istek zamanı, yanıt, bitiş durumu ve kullanım bilgisi birlikte saklanır.

Dört kontrol sorusundaki istekler iki koşulda aynı olduğundan, buradaki cevap değişimleri pratik bir oynaklık göstergesi sağlar. Sistematik zaman etkisi veya model sürüm değişimi görülürse bu durum deney etkisi diye yorumlanmaz.

## 6. Ölçütler, yönlü tahmin ve karar kuralları

### 6.1. Birincil ölçüt: hedef ürüne bağlı gerekli fact kapsamı

Yeni ölçütün adı **`C_target`** olsun:

```text
C_target =
  doğru ifade edilen, hedef ürüne ait olan ve gerçekten teslim edilen
  doğru ürün kanıtıyla desteklenen gerekli fact sayısı
  / gerekli fact sayısı
```

İki gerekli fact bulunduğu için tek cevap puanı **0, 0,5 veya 1** olur. Fact, bütün cevap alanları birlikte okunarak bir kez sayılır; aynı fact’in tekrar edilmesi puanı artırmaz.

Bir fact’in puan alması için içerik, hedef ürün ve gerekli niteleyiciler doğru olmalı; modelin gerçekten gördüğü pakette o ürüne ait yeterli kanıt bulunmalıdır. Kayıtlı OR-of-AND kümesine ek olarak geçerli alternatif kanonik destek de kabul edilir. Paket dışındaki bir kaynak, bu ölçütte teslim edilmiş destek sayılmaz.

**Atıf etiketi ile ürün atfını ayır:** Pakette uygun doğru ürün desteği bulunduğunda, tek başına yanlış yazılmış citation etiketi fact puanını otomatik olarak silmez; CC/CP’de değerlendirilir. Buna karşılık “bu ürünün yorumunda…” diyerek başka ürüne ait deneyimi hedefe bağlamak anlamsal bir kimlik hatasıdır. Yalnız yanlış üründen gelen tesadüfen doğru içerik puan almaz.

Bu ölçüt, A’nın yeni adı değildir: **doğru ürün ve teslim edilmiş destek koşulu içeren ayrı bir tanısal ölçüttür**. Destek bulunması da modelin içsel olarak o kaynağı kullandığını kanıtlamaz; gözlenebilir cevap–ürün–kanıt ilişkisi ölçülür.

q-36a66ed7 türü bir durumda, yanlış ürün kanıtıyla üretilen şanslı içerik yeni fact kredisi kazanmaz. Cevaplanabilir fact’i dürüstçe yanıtlayamamak da fact’i tamamlamak sayılmaz ve sıfır kalır. Dürüst sınır belirtmenin değeri ayrıca davranış ölçütlerinde görünür.

### 6.2. Birincil karşılaştırmanın paydası

Her soru için önce üç tekrar ortalaması alınır, sonra koşullar karşılaştırılır:

```text
d_i = mean_r(C_target[T, i, r]) - mean_r(C_target[C, i, r])

Birincil etki = dört etkin sorudaki d_i değerlerinin ortalaması.
```

**Birincil bağımsız vaka sayısı dörttür.** Etkin katmandaki 24 koşul cevabı, 24 ayrı soru sayılmaz. Kontrol katmanının sonuçları ayrı sunulur; amaçlı seçilmiş 4+4 ortalaması doğal soru dağılımındaki beklenen kazanç olarak kullanılmaz.

Teknik olarak kullanılamayan veya terminal hatayla biten slot, bütün planlanan slotların bulunduğu teslim başarısı tablosunda sıfır katkıyla gösterilir; anlamsal `C_target` ise NA olur. Etkin katmanda eksik/kullanılamaz slot varsa tam karşılaştırma tamamlanmış sayılmaz. Mevcut kullanılabilir cevaplar betimlenebilir; teknik kayıp, hipotezi çürüten anlamsal bulgu diye gösterilmez. Sekiz yeniden deneme sınırı bu nedenle aşılmaz.

### 6.3. İkinciller ve kaliteyi koruyan ölçütler

| Ölçüt | Kullanımı |
| --- | --- |
| **Yanlış ürün atfı** | `answer` ve `limitation` birlikte taranır. Yanlış atıflı cevap sayısı/toplam kullanılabilir cevap ve etkilenen soru sayısı ayrı verilir. |
| **Özgün A** | Yeni sorularda eski tanımıyla hesaplanır; tarihî test A değerleri değiştirilmez. |
| **H@5 ve D** | Her koşulun seçtiği beş grup ve gerçek teslim paketi üzerinde hesaplanır. Aynı ham ilk on, aynı H@5 veya D demek değildir. |
| **Fact bazında doğru ürün kanıtının teslimi** | Tam yeterli küme değişmese bile tek bir gerekli fact’in kazanılıp kaybedildiğini gösterir. Hedef ürüne ait herhangi bir chunk’ın varlığıyla karıştırılmaz. |
| **G, V/CC/CP** | Mevcut tanımlarla; kaynak–iddia ilişkisinin öznesi/ürünü açıkça kontrol edilerek. |
| **C_fact, E, U ve kapsam ihlalleri** | Daha az konuşmanın yanlış atfı azaltırken bilgi kaybettirip kaybettirmediğini gösterir. `limitation` içindeki ek iddialar dahildir. |
| **FA ve cevap durumu** | Corpus’ta yanıtlanabilir bir fact’in karşılıksız bırakılması ile paketin yetersizliğini ayırır. Paket yetersizliğine uygun çekinme ayrıca işaretlenir. |
| **CAR ve UAR** | Bu tasarımda tamamen yetersiz veya kısmen cevapsız soru olmadığından ilgili paydalar yoksa **NA** verilir; sıfır/başarı uydurulmaz. |
| **Token, grup sayısı, cevap uzunluğu ve teknik durum** | Paket değişiminin yolunu, aşırı kısaltmayı, kesilmeyi ve teknik sapmaları açıklar. |

G ve CC/CP, doğru özne–yüklem ilişkisini değerlendiren bir rubric ile kimlik hatalarını yakalayabilir. “Bu metrikler kimliği göremez” diye evrensel bir iddia kurulmaz. Yanlış varlığın gerçek kaynak içeriğinin hedefe bağlanması, yeni birincil ölçütte ve bütün alanları kapsayan hata kontrolünde açıkça görünür yapılır. [K2](https://arxiv.org/abs/2607.09349v1)

### 6.4. Yönlü tahmin

Etkin katmanda **T−C için C_target > 0** beklenir. Mekanizma ile tutarlı bir örüntüde doğru ürüne ait gerekli kanıtın teslimi artar; yanlış ürün atfı azalır veya zaten yoksa artmaz. Doğru ana ürünün %100 olması başarı ölçütü değildir: oracle bunu tanım gereği sağlar.

Kontrollerde beklenen sistematik fark sıfırdır. Üç tekrarın cevapları birebir aynı çıkmak zorunda değildir. Etkin katmandaki kazanım, kontrollerde görülen oynaklıkla birlikte okunur.

### 6.5. Sonuçlar nasıl yorumlanacak?

| Gözlenen sonuç | Önceden belirlenen yorum |
| --- | --- |
| C_target ortalaması artar, en az 3/4 etkin soruda fark pozitiftir; doğru ürün kanıtı kazanımlarıyla uyumludur; yeni ihlal veya mevcut hata türlerinin sıklığında artış yoktur. | **Hipotezi destekleyen küçük ölçekli tanısal sinyal.** Bir otomatik eşleştiricinin geliştirilmesine gerekçe sağlar. Genel başarı kanıtı değildir. |
| Artış yalnız bir veya iki üründe görülür ya da aynı istek kontrollerindeki dalgalanma kadar küçük/tutarsızdır. | **Sınırlı veya sonuçsuz sinyal.** Tek başarılı vaka bütün mekanizmayı doğrulamaz. |
| Doğru ürün kanıtının teslimi artar, fakat C_target artmaz veya düşer. | **Ana ürün düzeltmesinin cevap kapsamını artırmaya yeterli olduğu hipotezine karşı bulgu.** Üretim/sunum açıklamaları güçlenir. |
| Gerekli kanıt ilk onda ve bütçeye sığabilir olduğu halde ana ürün düzeltmesi onu teslim ettirmez. | **Mevcut E1 doldurma/packing davranışı altında beklenen yol gerçekleşmemiştir.** Yalnız ana ürünü çözümlemek yeterli bir seçim düzeltmesi değildir. |
| C_target artarken yeni yanlış ürün atfı, maddi hata, U veya kapsam ihlali çıkar; ya da mevcut hata türü daha sık görülür. | **Mixed gain / regresyon.** Tek ortalamayla başarılı ilan edilmez. |
| Paket değişmez, uygun vaka kotası dolmaz veya teknik karşılaştırma eksik kalır. | **Etkinleşme/uygulama/ölçüm sınırı.** Anlamsal hipotez çürütülmüş sayılmaz. |

“Yeni ihlal”, aynı sorunun kontrol cevaplarında görülmeyen bir hata türünün T cevaplarından en az birinde görülmesidir. Ayrıca aynı hata türü mevcut olsa bile, aynı sorudaki görülme sayısının artması da güçlü başarı iddiasını durdurur. Örneğin C’de 1/3, T’de 3/3 yanlış ürün atfı, tür yeni olmadığı gerekçesiyle kabul edilmez. Bu karar kuralları dört etkin soruya uygulanır; hata türü başına cevap sayıları soru bazında ve etkin katmanın toplamında verilir. Üç tekrar uzun dönem hata oranını belirlemez; ortaya çıkan işaret istatistiksel olarak kanıtlanmış zarar değil, muhafazakâr bir mixed gain/regresyon sınıflamasıdır. Aynı istek kontrollerindeki sapma da oynaklık veya uygulama sorunu olarak ayrıca gösterilir.

Dört soru için varsayılan p-değeri veya güven aralığı raporlanmaz. Dört soru farkı, kazanma/beraberlik/kaybetme, üç tekrarın dağılımı ve bir soruyu çıkarınca ortalama farkın nasıl değiştiği yeterlidir. Sonuncusu yine **duyarlılık analizi** olarak adlandırılır.

### 6.6. En güçlü rakip açıklama

**En güçlü mekanizma rakibi:** Kalan hata, ana ürün seçiminin ötesinde modelin doğru kaynağı doğru ürüne bağlayamaması veya kapsamı yanlış ifade etmesidir. q-4ee1240d’nin `limitation` hatası bunu özellikle önemli kılar. Oracle doğru ürün kanıtını daha iyi teslim ettiği halde C_target ve yanlış atıf iyileşmiyorsa, yalnız ana ürünü düzeltmenin yeterli olduğu açıklaması zayıflar.

**Ölçüm açısından temel rakip**, tek örnekli üretimin oynaklığıdır. Üç tekrar, dengeli sıra ve aynı istek kontrolleri buna karşı konur. “Daha az bilgi vererek daha az yanlış atıf” açıklaması ise C_target ile C_fact ve davranış kayıtlarından incelenir. Bilgi seçiminin precision ve recall etkilerini birlikte izlemek gerektiği, knowledge selection deneylerinin bu projeye aktarılan dersidir. [K3](https://aclanthology.org/2025.findings-emnlp.218/)

## 7. İnsan değerlendirmesi ve maliyet

### 7.1. Değerlendirme düzeni

Mevcut çalışmada Claude ilk geçişi, kullanıcı ikinci kontrolü yaptı. Bu süreç otomatik olarak iki bağımsız insan hakem anlamına gelmez. Yeni küçük deneyin **temel maliyet planı insan değerlendirmesine** dayanır; ayrıca bir model hakem zorunlu tutulmaz.

Koşul adları ve beklenen yön gizlenmiş, rastgele sıralanmış 48 cevap değerlendirilir. Değerlendirici soru, kanonik iki fact, hedef ürün, gerçek paket ve cevapla çalışır. Her cevapta iki fact’in durumu, yanlış ürün atfı, E/U ve kapsam kontrolü doldurulur. Ardından karşılaştırma açılır ve tutarsız kararlar aynı rubric ile gözden geçirilir. Paket içeriği koşulu sezdiriyorsa tam körlük sağlandığı iddia edilmez.

Geçerli alternatif kanıt bulunursa gerekçesi ve span’i kaydedilir, iki koşula simetrik uygulanır. Model cevabı beğenilmediği için gold değiştirilmez. Bütün cevaplar değerlendirilmeden yalnız iyi görünen vakalardan sonuç çıkarılmaz.

### 7.2. API ve yerel kaynaklar

| Kalem | Sayı / sınır |
| --- | ---: |
| Üretim cevapları | **8 × 2 × 3 = 48** |
| Geçici teknik hata için ek girişim | **En fazla 8** |
| Toplam üretim girişimi | **En fazla 56** |
| Yeni LLM ile soru üretimi | **0** |
| Zorunlu model-hakem çağrısı | **0** |
| Yeni embedding / indeks oluşturma | **0** |
| Yerel aday retrieval | En fazla 24 soru için birer sorgu |
| Eski test üzerinde yeni üretim | **0** |

15 RPM ve 500 RPD değerleri, kullanıcının bildirdiği çalışma kısıtları olarak kullanılır; genel ve kalıcı sağlayıcı garantisi sayılmaz. Günlük kalan kota diğer kullanımlar düşüldükten sonra en az 56 girişimi karşılamalıdır. Yeni üreticiye geçiş veya ücretli katman gerektiren bir tasarım önerilmiyor.

Salt RPM hesabıyla 48/15 = **3,2 dakika**, 56/15 ≈ **3,73 dakika** yalnız hız limitinden doğan yaklaşık alt sınırlardır; gerçek bitiş süresi değildir. **5 RPM** planlı hızda en fazla 56 girişimin dağıtılması yaklaşık 11,2 dakika sürer; model gecikmeleri ve beklemelerle **15–30 dakika** ayırmak daha uygundur. Sayaç/token yardımcı uçları kullanılıyorsa onların istekleri ayrıca tutulur; 56 sayısı üretim girişimleri içindir.

Apple M5 ve 16 GB RAM üzerinde yeni büyük model yüklenmesi veya yeniden embedding yapılmadığından mevcut yerel kurulum kullanılır. Yerel gecikme ölçümü verilmediği için kesin sorgu süresi vaat edilmez. Ücretsiz katmanda kalındığı varsayımıyla planlanan ek üretim API ücreti **0**; esas maliyet insan zamanıdır.

### 7.3. Süre bütçesi

| İş | Planlama tahmini |
| --- | ---: |
| Yeni aday soru yazımı ve retrieval ile kayıt taraması | 50 dk; kesin sınır 60 dk |
| Kabul edilen sekiz sorunun kanıt ve değerlendirme kayıtlarını tamamlama | 45 dk |
| Ana ürün override’ı, çevrimdışı paket kontrolü ve protokolü dondurma | 20 dk |
| 48 üretim, hız sınırlaması ve teknik kontroller | 20 dk |
| 48 cevabın değerlendirilmesi | 75 dk |
| Eşleştirilmiş sonuçlar ve kısa yorum | 20 dk |
| Tampon | 20 dk |
| **Toplam plan** | **250 dk = 4 saat 10 dk** |

Bunlar ölçülmüş süreler değildir. Özellikle **75 dakika / 48 cevap ≈ 94 saniye/cevap**, hazır kaynak eşlemesi ve iki fact için iyimser bir değerlendirme temposudur. Daha uzun veya tartışmalı cevaplarda süre artar; değerlendirme kısaltılarak bütçe tutturulmaz.

Bu modül, başlangıçtan planlanan sekiz saatlik çalışmaya sığabilecek ölçektedir. Ancak tamamlanmış assessment’ın **gerçekte kalan süresi verilmediğinden**, şimdi kalan zamana sığdığı iddia edilmez. Yaklaşık dört saatlik çalışma alanı yoksa rapora gelecekte yürütülecek deney olarak konur. Bu rapor deneyin yapılmış olduğunu ima etmez.

Claude ile ek ilk geçiş tercih edilirse sekiz sorunun 48 cevabı için **48 ilave judgement çağrısı** gerekir; model erişimi, ücret ve kotası ayrı bütçedir. Mevcut hesap bunu ücretsiz veya zaten erişilebilir varsaymaz.

## 8. Neden H1, H3, H4 veya başka bir seçenek değil?

| Seçenek | Lehindeki yerel kanıt | Bu tek deney için öncelik kararı |
| --- | --- | --- |
| **H1: metadata devam parçalarına başlık** | q-719acc65; 14.316 metadata chunk’ının 2.524’ü başlıksız, yaklaşık %17,6. | Güçlü bir alternatif. Ancak mevcut ilk ondaki kanıtın yanlış ana ürünle kaybını doğrudan sınamaz. Değişen embedding görünümü ve vektörlerin yeniden hesaplanması gerekir. %17,6 chunk oranı, %17,6 soru hatası demek değildir. |
| **H3: review yanında açık ürün kimliği** | Dev yanlış atıfları ve q-4ee1240d. | Çok düşük maliyetli ve ciddi bir aday. Fakat paketten çıkarılmış doğru kanıtı geri getiremez. Oracle doğru kanıtı teslim ettirdiği halde cevap hatası sürerse önceliği artar. |
| **H4: kaynak ürününü kontrol talimatı** | Modelin başka ürün kanıtını hedefe bağlaması. | Ucuzdur; bu projede test edilmemiştir ve işe yaramayacağı söylenemez. Ancak ana ürünün kanıtı dışarı atmasını düzeltmez; cevap uzunluğu ve çekinmeyi de değiştirebilir. |
| **Doğrudan otomatik query-aware ana ürün** | Parça çoğunluğunun hedef kimliğiyle uyuşmaması. | Üretime daha yakındır; fakat yeni eşleştirme modeli/kuralı, belirsizlik, eşik ve fallback kararları getirir. Önce kusursuz hedef bilgisinin bu E1 içinde yarar sağlayıp sağlamadığını öğrenmek daha açıklayıcıdır. |
| **K veya token bütçesini büyütme; yeni reranker** | Daha fazla kanıt toplama ihtimali. | Yanlış ürünleri de artırabilir; gözlenen ana ürün mekanizmasını daha geniş bir değişiklikle karıştırır. |
| **Yalnız değerlendirme metriğini değiştirme** | q-36a66ed7’deki açık ölçüm çatışması. | Yeni değerlendirme kuralı gereklidir ama tek başına sistemi değiştirmez. Burada ortak ölçüm protokolü olarak uygulanır; ikinci sistem müdahalesi değildir. |
| **Eski final testi yeniden örnekleme** | Eski hatalarda tekrar değişkenliğini gösterebilir. | Final test artık ayar için kullanılamaz; bu önerinin parçası değildir. |

H1’in dayanağı yalnız sezgi değildir: ConTEB’de başlıkta bulunan kimliğin bağımsız chunk temsilinde eksik kalması doğrudan ele alınır. Yine de o çalışmanın uzun bağlamlı ve eğitilmiş temsilleri, bu sistemde 64 tokenlık başlık eklemesinin beklenen kazancını vermez. [K5](https://aclanthology.org/2025.emnlp-main.1150/)

H4 de peşinen elenmemelidir. Deceptive Grounding ön baskısındaki ürün/varlık odaklı talimat benzeri müdahale farklı model profillerinde farklı etkiler göstermiştir. Bu bulgu, Gemini için aynı sonucu vaat etmez; H4’ün sıradaki seçenek olabileceğini açık bırakır. Buradaki seçim, **kanıt kaybı yaratan mevcut ana ürün kararının nedensel önemini önce sınamak** içindir. [K2](https://arxiv.org/html/2607.09349v1)

## 9. Birincil kaynaklar: tam künye, doğrudan URL ve aktarım sınırı

**Araştırma tarihi:** 19 Ekim 2026. Arama eksenleri ürün/varlık karışması, kaynak atfı, kanıt seçimi ve tanısal gold kontrolleridir. Örnek arama sorgusu: `retrieval augmented generation entity disambiguation conflicting evidence product identity citations source titles study`. Aşağıdaki kaynakların yayın kayıtları ve ilgili yöntem/bulgu/sınırlılık bölümleri birincil tam metinlerden kontrol edildi. Bu, kapsamlı sistematik tarama iddiası taşımayan hedefli bir literatür araştırmasıdır.

### K1. AmbER — benzer adlı varlıklarda retrieval karışması

**Anthony Chen, Pallavi Gudipati, Shayne Longpre, Xiao Ling ve Sameer Singh. 2021.** “Evaluating Entity Disambiguation and the Role of Popularity in Retrieval-Based NLP.” *Proceedings of the 59th Annual Meeting of the Association for Computational Linguistics and the 11th International Joint Conference on Natural Language Processing, Volume 1: Long Papers*, ss. 4472–4485. Association for Computational Linguistics. DOI: **10.18653/v1/2021.acl-long.345**.

- Yayın kaydı: [https://aclanthology.org/2021.acl-long.345/](https://aclanthology.org/2021.acl-long.345/)
- Tam metin: [https://aclanthology.org/2021.acl-long.345.pdf](https://aclanthology.org/2021.acl-long.345.pdf)

**Bulgu ve yöntem:** Aynı adı paylaşan varlıkları ayırt etmeye yetecek sorgularla TF-IDF, DPR, BLINK ve Bootleg değerlendirilir. Yanlış eş adlı varlığın dokümanının gold dokümandan üstte sıralanması ayrı ölçülür. Nadir varlıklar daha sorunludur; gold doküman verilen koşul erişim ile aşağı akış başarısını ayırır.

**Uyum:** q-74fe36fc ve yanlış ana ürün için mekanizma düzeyinde yüksek. **Sınır:** Wikipedia/Wikidata ve görev şablonları; Amazon ürünleri, BGE/Gemini veya parça çoğunluğu seçicisi test edilmez. Oracle gold doküman vermek de burada yalnız ürün kimliğini değiştirmekten daha güçlü bir müdahaledir.

### K2. Deceptive Grounding — gerçek kanıtın yanlış varlığa bağlanması

**Cedric Caruzzo, Donggeun Yoo ve Tae Soo Kim. 2026.** “Deceptive Grounding: Entity Attribution Failure in Clinical Retrieval-Augmented Generation.” **arXiv ön baskı, arXiv:2607.09349v1**, 10 Temmuz 2026. DOI: **10.48550/arXiv.2607.09349**. Doğrulanan kayıtta hakemli bir konferans/dergi yayını gösterilmemektedir.

- Sabit sürüm: [https://arxiv.org/abs/2607.09349v1](https://arxiv.org/abs/2607.09349v1)
- Tam metin: [https://arxiv.org/html/2607.09349v1](https://arxiv.org/html/2607.09349v1)
- PDF: [https://arxiv.org/pdf/2607.09349v1](https://arxiv.org/pdf/2607.09349v1)

**Bulgu ve yöntem:** Hedef ilacın kanıtı ile başka ilaca ait dikkat dağıtıcı içerik kontrollü olarak değiştirilir; gerçek kaynak içeriğinin yanlış ilaca atfedilebildiği gösterilir. Yanlış atfı azaltmak, başka hata türlerinin azalmasıyla eşdeğer değildir.

**Uyum:** q-36a66ed7 ve q-4ee1240d için kavramsal olarak çok yüksek. **Sınır:** Klinik, büyük ölçüde sentetik adversarial koşullar; belge üretimi ile otomatik değerlendirmenin aynı model ailesine dayanması ve 88 örneklik insan doğrulaması. Yerel hata oranı veya müdahale kazancı çıkarılamaz. “Hiçbir grounding ölçütü bunu yakalayamaz” genellemesi benimsenmez.

### K3. Knowledge selection — kanıtı korumadan gürültü çıkarmanın sınırı

**Xiangci Li ve Jessica Ouyang. 2025.** “How Does Knowledge Selection Help Retrieval Augmented Generation?” *Findings of the Association for Computational Linguistics: EMNLP 2025*, ss. 4104–4121. Association for Computational Linguistics, Suzhou, China. DOI: **10.18653/v1/2025.findings-emnlp.218**.

- Yayın kaydı: [https://aclanthology.org/2025.findings-emnlp.218/](https://aclanthology.org/2025.findings-emnlp.218/)
- Tam metin: [https://aclanthology.org/2025.findings-emnlp.218.pdf](https://aclanthology.org/2025.findings-emnlp.218.pdf)

**Bulgu ve yöntem:** WoW ve HotpotQA’da yararlı/dikkat dağıtıcı bilgi cümlelerinin oranları değiştirilir; GPT-4o-mini, Llama 3.1 8B ve Mistral 7B ile cevap başarısı ölçülür. Bilgi seçiminin etkisi hem precision/recall’a hem üretici ve göreve bağlıdır.

**Uyum:** E2’nin kimlik ve kapsam etkilerini ayırması için yüksek; D ve cevap kapsamını birlikte izleme gerekçesini destekler. **Sınır:** Uniform cümle örnekleme, gerçek ürün ana ürünü seçimi değildir. Wikipedia görevleri, uzunluk düzeni ve modeller farklıdır; bu deney için beklenen sayısal kazanç vermez.

### K4. LongTailQA — açık hedef kimliği ve tanısal gold koşulları

**William Xion, Uwe Hadler, Tim Cofala, Maximilian Idahl, Soumyadeep Roy ve Wolfgang Nejdl. 2026.** “LongTailQA: Benchmarking LLMs and RAG Models on Disambiguated Long-Tail Entities.” *Proceedings of the Fifteenth Language Resources and Evaluation Conference*, ss. 5182–5191. ELRA Language Resource Association, Palma de Mallorca, Spain. DOI: **10.63317/4tdekxzqph7x**.

- Yayın kaydı: [https://aclanthology.org/2026.lrec-1.405/](https://aclanthology.org/2026.lrec-1.405/)
- Tam metin: [https://aclanthology.org/2026.lrec-1.405.pdf](https://aclanthology.org/2026.lrec-1.405.pdf)

**Bulgu ve yöntem:** PopQA, EntityQA ve WITQA soruları varlık açıklamalarıyla açıklaştırılır; açıklamanın cevabı ele vermemesi kontrol edilir. Gold-only ve gold + top-five koşulları, eksik erişim ile karışık bağlamı incelemek için kullanılır.

**Uyum:** Yeni soruda hedefin açık olması ve oracle’ın tanısal rolü için yüksek. **Sınır:** Contriever/Wikipedia; kısa cevap/string eşleşmesi. Gold koşulları tam makale verebilir ve belge konumunu değiştirebilir; buradaki aynı ilk on, aynı bütçe deneyinin eşdeğeri değildir.

### K5. ConTEB — başlığından ayrılan parçanın temsil sorunu

**Max Conti, Manuel Faysse, Gautier Viaud, Antoine Bosselut, Celine Hudelot ve Pierre Colombo. 2025.** “Context is Gold to find the Gold Passage: Evaluating and Training Contextual Document Embeddings.” *Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing*, ss. 22594–22608. Association for Computational Linguistics. DOI: **10.18653/v1/2025.emnlp-main.1150**.

- Yayın kaydı: [https://aclanthology.org/2025.emnlp-main.1150/](https://aclanthology.org/2025.emnlp-main.1150/)
- Tam metin: [https://aclanthology.org/2025.emnlp-main.1150.pdf](https://aclanthology.org/2025.emnlp-main.1150.pdf)

**Bulgu ve yöntem:** Doküman bağlamını kullanan temsiller değerlendirilir. Insurance alt kümesinde kimliğin bölüm başlığında bulunduğu, parçanın içinde tekrarlanmadığı durumlar özellikle ele alınır.

**Uyum:** q-719acc65 ve başlıksız metadata parçaları için doğrudan mekanizma benzerliği; H1’i ciddi alternatif olarak korur. **Sınır:** Uzun bağlam ve eğitim yaklaşımı, basit başlık prefix’i ile aynı müdahale değildir. Retrieval bulguları bu sistemin answer veya ürün atfı kazanımı olarak aktarılamaz.

**Kaynaklar arası sınır:** K1 ve K4 ortak Wikipedia/Wikidata zeminine sahiptir; bütünüyle bağımsız alan replikasyonları sayılmaz. K2 başka bir alandadır fakat ön baskı ve adversarial tasarımdır. Hiçbiri önerilen E1 oracle-anchor deneyinin Amazon Health & Personal Care üzerinde başarılı olacağını önceden kanıtlamaz.

### D0. Bu raporun yerel sonuç kaynağı

**Kullanıcının 19 Ekim 2026 tarihli son mesajında paylaştığı tamamlanmış AIMultiple çalışması özeti.** Corpus, sistem, dev/test sonuçları, soru kimlikleri, dört hipotez, E1/E2 açıklamaları ve donanım/kota bilgileri bu mesajdan alınmıştır. Haricî URL’si bulunmayan kullanıcı tarafından sağlanmış birincil proje verisidir. Ham logların burada bağımsız yeniden denetimi yapıldığı iddia edilmez.

## 10. Uygulamadan önce dondurulacak kısa protokol

Aşağıdaki kayıt, mevcut tarihî önkayıtların yanına **yeni ileriye dönük kayıt** olarak eklenebilir. Gerçek tarih/sürüm/hash alanları ancak uygulama sırasında mevcut dosyalardan doldurulur.

```yaml
experiment_id: NX1_ORACLE_ANCHOR
status: proposed_not_run
purpose: diagnostic_value_of_correct_target_identity

control: frozen_E1_modal_anchor
treatment: same_E1_with_target_parent_asin_override
oracle_access: target_parent_asin_only
candidate_pool: identical_frozen_top10
packing: unchanged_E1_max5groups_3000tokens
prompt_and_generator: unchanged_actual_run_configuration

questions_total: 8
active_questions: 4
correct_anchor_controls: 4
required_facts_per_question: 2
fact_sources: [metadata, review]
answerability: fully_answerable
old_final_test: completed_frozen_no_reuse
new_cohort: prospective_output_unseen_diagnostic
recruitment_max_candidates: 24
recruitment_max_minutes: 60
recruitment_failure: do_not_generate_or_relax_eligibility

repeats_per_question_condition: 3
generation_calls: 48
technical_retry_budget: 8
max_generation_attempts: 56
generation_response_cache: disabled_for_both_arms
judge_api_calls_required: 0

primary_metric: C_target
primary_population: four_predeclared_active_questions
analysis_unit: question_mean_over_three_responses
direction: treatment_greater_than_control
guardrails:
  - wrong_product_attribution_in_answer_and_limitation
  - material_error_E
  - unverifiable_extra_claim_U
  - scope_violation
historical_A_results: unchanged
time_budget_minutes_estimate: 250
claim_scope: conditional_diagnostic_not_deployable_linker_performance
```

Bu kayda gerçek corpus/index/konfigürasyon kimlikleri, yeni soruların sürümü, koşul sırası, değerlendirme rubric’i ve mevcut çalışma süresi eklenir. Dört etkin vaka için ham aday → seçilen grup → teslim edilen kanıt → cevap fact’i ilişkisini gösteren kısa bir tablo, sonuç raporunun ana kanıtı olur.

## 11. “Next experiment” için İngilizce özet paragrafı

We propose a controlled oracle-anchor experiment to test whether correcting product identity improves E1 before implementing an automatic query-to-product resolver. The motivation is E1’s incorrect anchor in 3/20 test questions, compared with 1/10 on development data, and q-02782835, where a wrong anchor removed the required review under E2. We will compare frozen E1 against the same pipeline with only its anchor replaced by the annotated target parent_asin when that product occurs among the original ten candidates. No answer facts, gold spans, new documents, prompt changes, or re-embedding will be introduced. The spent final test will remain untouched. A prospective diagnostic cohort will contain eight new product-disjoint questions: four wrong-anchor cases with relevant target evidence available and four correct-anchor controls. Recruitment stops after 24 candidate questions or 60 minutes; unmet quotas prevent generation. Three fresh responses per condition require 48 generation calls, with eight technical retries reserved. The primary endpoint is target-supported required-fact coverage, averaged within questions; attribution errors in both answer and limitation, delivered evidence, and original A are secondary checks. Improved evidence delivery without improved coverage would challenge anchor correction as a sufficient remedy. Estimated effort is approximately four hours, dominated by annotation and review. This is a conditional diagnostic experiment, not a deployable resolver evaluation or an estimate of population-wide improvement.

