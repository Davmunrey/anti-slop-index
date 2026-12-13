<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Isinalin ni Claude, isang modelong AI, ang pahinang ito mula sa [README sa Ingles](../README.md), at wala pang katutubong tagapagsalita ang sumuri rito. Ang bersiyong Ingles ang batayan. Kung nakababasa ka ng wikang ito, maaari mong [iwasto ang salin](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Suriin ang mga pull request](../examples/pr-review/) · [Subukan ang interactive na demo](https://davmunrey.github.io/anti-slop-index/#playground) · [Ulitin ang halimbawa o magdagdag ng sarili mo](../examples/maintenance/#replay-a-business-rule)

Isang piling indeks ng mga repository na tumutulong sa iyong iwasan ang pare-parehong output ng AI, isang hanay ng maiikling skill na hinango mula sa mga ito, at isang panukat na nagsasabi kung may gumagana nga sa alinman dito.

Saklaw nito ang pagsusulat, dokumentasyon, code, disenyo ng interface, ang mga UI kit na ginagamit ng mga agent sa pagbuo, ang paglalabas ng app, mga chart, slide, larawan, video, istilo ng sagot ng agent, at mga tool na sumusukat sa gasgas at maramihang gawang output ng AI o nagtatanggol laban dito.

## Ang indeks

May sariling pahina ang bawat larangan, sa Ingles, na naglalaman ng bawat entry, kung ano ang ginagawa nito, at ang aming hatol dito. Maaaring kritikal ang hatol, at isinasama pa rin ang mga kilalang proyekto kahit ganoon ang hatol.

- [Pagsusulat](../index/writing.md)
- [Dokumentasyon](../index/docs.md)
- [Code](../index/code.md)
- [Disenyo ng interface](../index/design.md)
- [Mga UI kit at design system](../index/ui-kits.md)
- [Paglalabas at paglulunsad](../index/shipping.md)
- [Mga chart at diagram](../index/dataviz.md)
- [Mga slide](../index/slides.md)
- [Mga larawan](../index/images.md)
- [Video at animasyon](../index/video.md)
- [Istilo ng sagot ng agent](../index/chat-style.md)
- [Pagsukat](../index/measurement.md)
- [Mga depensa](../index/defences.md)

Ipinapaliwanag ng [pangkalahatang-ideya ng indeks](../index/README.md) kung paano basahin ang isang entry at kung paano pinipili ang mga entry.

## Gamitin ang mga skill

Nakasulat sa Ingles ang mga skill. Masusunod ng isang agent ang mga ito habang sumusulat ito sa anumang wika.

| Skill | Gamitin ito kapag ikaw ay |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | nagsusulat o nag-e-edit ng prosang babasahin ng mga tao |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | nagsusulat, nag-e-edit o nagrerepaso ng code |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | nagsusulat o nagsusuri ng dokumentasyon para sa mga developer |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | nagdidisenyo o bumubuo ng web page, screen ng app o component |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | bumubuo ng app na gagamitin ng totoong mga user, o nagpapasya kung handa na ito |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | gumagawa o nagrerepaso ng chart o diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | nagsusulat o bumubuo ng slide deck |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | sumasagot sa isang chat o session ng agent |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | nagsusulat ng prompt para sa modelong gumagawa ng larawan, gumuguhit ng larawan gamit ang code o nagrerepaso ng larawang ginawa ng modelo |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | gumagawa ng video o animated na pelikula, gamit man ang code o isang prompt para sa modelong gumagawa ng video |

Ang bawat skill ay isang Markdown file na wala pang 800 salita, at nakalagay sa tabi nito ang pagkilala sa mga pinagkunan nito. Inuuna ng mga skill ang proseso bago ang pagbabawal: kapag listahan lang ng mga ipinagbabawal na pattern ang ibinigay, lumipat lang ang modelo sa susunod nitong nakagawian, kaya nagsisimula ang bawat skill sa kung ano ang dapat gawin at nagtatapos sa mga pananggalang laban sa sobrang pagwawasto.

Sa Claude Code, i-install ang lahat ng ito bilang plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Sa ibang agent, i-paste ang nilalaman ng isang `SKILL.md` sa file ng mga patakaran na binabasa ng iyong agent, at panatilihin ang linya ng pagkilala sa dulo.

Ang skill ay tekstong susundin ng isang agent, kaya basahin muna ito bago i-install, kasama ang mga skill namin. Walang command at walang link palabas ng repository na ito ang mga skill namin.

## Sukatin ang iyong gawa

```bash
python3 scorer/slop_score.py draft.md
```

Python 3.9 o mas bago lang ang kailangan ng panukat. Binibilang lamang nito ang mga pattern sa ibabaw: hindi ibig sabihin ng mababang iskor na mahusay ang gawa, at walang iskor na nagsasabi kung sino ang sumulat ng isang teksto. May mga patakaran ito sa pagpili ng salita at pagpapahayag para sa Ingles, Espanyol at 31 iba pang wika. Ang prosa sa ibang wika ay dumaraan lamang sa mga pagsusuring may bisa sa lahat ng wika, gaya ng emoji na ginagamit bilang heading. Ang mga patakaran para sa isang bagong wika ay nangangailangan ng dalawang pinagkunang nakasulat sa wikang iyon, at maaari kang tumulong sa mga ito sa [isyung ito](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Gumagana ba ito

Pinatakbo namin ang bawat skill sa Claude Sonnet, nang may skill at wala, tatlong beses bawat prompt, at inilathala namin ang bawat sagot. Ipinapakita ng mas mababang iskor na sinunod ng modelo ang skill. Hindi nito ipinapakita na mas gusto ng mga mambabasa ang resulta, at wala pang naisasagawang bulag na paghahambing ng mga tao. Mas marami kaming natutunan sa pagbasa ng mga sagot kaysa sa mga iskor: kapag walang skill sa pagsusulat, nag-imbento ang modelo ng mga datos tuwing walang ibinigay ang prompt, at kapag mayroon, nag-iwan ito ng mga kitang puwang na pupunan. Inilalahad ng [pahina ng ebalwasyon](../evals/README.md), sa Ingles, ang mga resulta at ang mga hangganan nito.

## Bakit indeks at hindi isang malaking pagsasama-sama

Hindi gaanong mahigpit na nasusunod ang mahahabang hanay ng patakaran, at mas magastos ang mga ito. Nagkakasalungat ang mga pinagkunan, kopya ang marami sa mga ito, at magkakaiba ang mga lisensiya. Kaya nagli-link ang proyekto sa mga pinagkunan na may hatol sa bawat isa, humahango ng isang maikling skill bawat larangan mula sa mga patakarang pinagkakasunduan ng ilang independiyenteng pinagkunan, at sinusukat kung ano ang binabago ng mga skill.

Mga Claude agent ang nagbasa, sa patnubay ng tagapangalaga ng proyekto, at wala silang ini-clone o pinatakbong anuman. Nakalathala ang [mga tala sa pagbasa](../research/), at ang maling hatol ay isang bug na maaari mong i-report.

## Mag-ambag

Tinatanggap ang mga ambag sa Ingles, at ipinapaliwanag ng [CONTRIBUTING.md](../CONTRIBUTING.md) kung paano. Tinatanggap sa Filipino ang mga pagwawasto sa saling ito.

## Lisensiya at pagkilala

Lisensiyado ang nilalaman sa ilalim ng [CC BY 4.0](../LICENSE) at ang code sa ilalim ng [Apache 2.0](../LICENSE-CODE). Parehong nangangailangan ng pagkilala ang dalawa. Kung kokopyahin, isasalin o iaangkop mo ang anuman dito, ipakita ang linyang ito ng pagkilala kung saan ito makikita ng iyong mga mambabasa, sa Ingles, eksakto kung paano ito nakasulat:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Pag-aari ng kani-kanilang may-akda ang mga repository sa indeks, at nananatili sa mga ito ang sarili nilang lisensiya.
