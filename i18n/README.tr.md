<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Bu sayfayı bir yapay zekâ modeli olan Claude, [İngilizce README](../README.md) dosyasından çevirdi ve çeviriyi henüz anadili Türkçe olan biri kontrol etmedi. Esas alınan metin İngilizce sürümdür. Türkçe okuyorsanız [çeviriyi düzeltebilirsiniz](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Çekme isteklerini inceleyin](../examples/pr-review/) · [Etkileşimli demoyu deneyin](https://davmunrey.github.io/anti-slop-index/#playground) · [Örneği tekrarlayın veya kendi örneğinizi ekleyin](../examples/maintenance/#replay-a-business-rule)

Basmakalıp yapay zekâ çıktısından kaçınmanıza yardım eden depoların seçilmiş bir dizini, bu depolardan damıtılmış bir dizi kısa beceri ve bunların işe yarayıp yaramadığını gösteren bir puanlama aracı.

Kapsamında yazı, dokümantasyon, kod, arayüz tasarımı, ajanların geliştirme yaparken kullandığı arayüz kitleri, uygulamayı yayına alma, grafikler, slaytlar, görseller, video, ajanların yanıt üslubu ve özensiz, seri üretim yapay zekâ içeriğini ölçen ya da ona karşı koruma sağlayan araçlar var.

## Dizin

Her alanın İngilizce bir sayfası var ve bu sayfada her girdi, ne işe yaradığı ve hakkındaki değerlendirmemizle birlikte yer alıyor. Değerlendirme eleştirel olabilir ve tanınmış projeler bu durumda da listeye alınır.

- [Yazı](../index/writing.md)
- [Dokümantasyon](../index/docs.md)
- [Kod](../index/code.md)
- [Arayüz tasarımı](../index/design.md)
- [Arayüz kitleri ve tasarım sistemleri](../index/ui-kits.md)
- [Yayına alma ve lansman](../index/shipping.md)
- [Grafikler ve diyagramlar](../index/dataviz.md)
- [Slaytlar](../index/slides.md)
- [Görseller](../index/images.md)
- [Video ve animasyon](../index/video.md)
- [Ajanların yanıt üslubu](../index/chat-style.md)
- [Ölçüm](../index/measurement.md)
- [Koruma](../index/defences.md)

[Dizine genel bakış](../index/README.md) sayfası, bir girdinin nasıl okunacağını ve girdilerin nasıl seçildiğini anlatır.

## Becerileri kullanın

Beceriler İngilizce yazılmıştır. Bir ajan, hangi dilde yazarsa yazsın bunlara uyabilir.

| Beceri | Ne zaman kullanılır |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | insanların okuyacağı bir metni yazarken ya da düzenlerken |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | kod yazarken, düzenlerken ya da gözden geçirirken |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | geliştirici belgelerini yazarken veya gözden geçirirken |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | bir web sayfası, uygulama ekranı ya da bileşen tasarlarken veya geliştirirken |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | gerçek kullanıcılara ulaşacak bir uygulama geliştirirken ya da uygulamanın hazır olup olmadığına karar verirken |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | bir grafik ya da diyagram hazırlarken veya gözden geçirirken |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | bir slayt sunumu yazarken ya da hazırlarken |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | bir sohbette ya da ajan oturumunda yanıt verirken |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | bir görsel üretim modeli için istem yazarken, kodla resim çizerken ya da üretilmiş bir görseli gözden geçirirken |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | ister kodla ister bir video üretim modeline istem vererek bir video ya da animasyon filmi hazırlarken |

Her beceri, 800 kelimenin altında tek bir Markdown dosyasıdır ve kaynakları yanında belirtilir. Beceriler yasaklardan önce süreci anlatır: Yasaklı kalıpları tek başına listelemek, modeli sıradaki varsayılan kalıbına kaydırdı. Bu yüzden her beceri ne yapılacağıyla başlar ve aşırı düzeltmeye karşı önlemlerle biter.

Claude Code'da hepsini bir eklenti olarak kurun:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Başka bir ajanda, bir `SKILL.md` dosyasının gövdesini ajanınızın okuduğu kurallar dosyasına yapıştırın ve sondaki atıf satırını koruyun.

Beceri, bir ajanın uyacağı bir metindir. Bu yüzden, bizimkiler de dâhil, her beceriyi kurmadan önce okuyun. Bizimkilerde hiçbir komut ve bu deponun dışına giden hiçbir bağlantı yok.

## Çalışmanızı puanlayın

```bash
python3 scorer/slop_score.py draft.md
```

Puanlama aracının Python 3.9 veya daha yeni bir sürümden başka bir gereksinimi yoktur. Yalnızca yüzeydeki kalıpları sayar: Düşük puan, işin iyi olduğu anlamına gelmez ve hiçbir puan bir metni kimin yazdığını söylemez. Aracın İngilizce, İspanyolca ve 31 dil daha için kelime seçimi ve anlatım kuralları var. Başka dillerdeki metinlere yalnızca, başlık olarak emoji kullanımı gibi her dilde geçerli olan denetimler uygulanır. Yeni bir dilin kuralları, o dilde yazılmış iki kaynak gerektirir; bu kurallar için [bu kayıtta](https://github.com/Davmunrey/anti-slop-index/issues/11) yardım edebilirsiniz.

## İşe yarıyor mu

Her beceriyi Claude Sonnet üzerinde, beceri varken ve yokken, her istem için üçer kez çalıştırdık ve bütün yanıtları yayımladık. Daha düşük bir puan, modelin beceriye uyduğunu gösterir. Okurların sonucu tercih ettiğini ise göstermez ve insanların yaptığı kör bir karşılaştırma henüz yapılmadı. Yanıtları okumak puanlardan daha öğretici oldu: Yazı becerisi olmadan model, istemde bilgi bulunmadığı her durumda bilgi uydurdu; beceriyle birlikte ise doldurulacak boşlukları görünür biçimde bıraktı. Sonuçlar ve sınırları, İngilizce [deney sayfasında](../evals/README.md) anlatılıyor.

## Neden tek büyük bir birleştirme değil de bir dizin

Uzun kural setlerine daha az titizlikle uyulur ve bunlar daha pahalıya mal olur. Kaynaklar birbiriyle çelişiyor, büyük bölümü kopya ve lisansları farklı. Bu yüzden proje kaynaklara bağlantı verip her biri hakkında bir değerlendirme yazar, birkaç bağımsız kaynağın üzerinde birleştiği kurallardan her alan için tek bir kısa beceri damıtır ve becerilerin neyi değiştirdiğini ölçer.

Okumayı, proje sorumlusunun yönlendirmesiyle Claude ajanları yaptı; hiçbir şeyi klonlamadılar, hiçbir şey çalıştırmadılar. [Okuma notları](../research/) yayımlandı ve yanlış bir değerlendirmeyi hata olarak bildirebilirsiniz.

## Katkıda bulunun

Katkıları İngilizce olarak kabul ediyoruz; nasıl katkı vereceğinizi [CONTRIBUTING.md](../CONTRIBUTING.md) anlatıyor. Bu çeviriye yönelik düzeltmeleri ise Türkçe gönderebilirsiniz.

## Lisans ve atıf

İçerik [CC BY 4.0](../LICENSE), kod ise [Apache 2.0](../LICENSE-CODE) lisansıyla sunulur. İki lisans da atıf gerektirir. Buradaki herhangi bir şeyi kopyalar, çevirir ya da uyarlarsanız aşağıdaki atıf satırını okurlarınızın göreceği bir yerde, İngilizce ve olduğu gibi gösterin:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Dizindeki depolar yazarlarına aittir ve kendi lisanslarını korur.
