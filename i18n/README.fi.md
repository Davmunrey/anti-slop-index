<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Claude, tekoälymalli, on kääntänyt tämän sivun [englanninkielisestä README-tiedostosta](../README.md), eikä kukaan suomea äidinkielenään puhuva ole vielä tarkistanut sitä. Englanninkielinen versio on määräävä. Jos osaat suomea, voit [korjata käännöstä](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Tarkista muutospyynnöt](../examples/pr-review/) · [Kokeile interaktiivista demoa](https://davmunrey.github.io/anti-slop-index/#playground) · [Toista esimerkki tai lisää oma](../examples/maintenance/#replay-a-business-rule)

Kuratoitu hakemisto repositorioista, jotka auttavat välttämään geneeristä tekoälysisältöä, joukko niistä tiivistettyjä lyhyitä taitoja sekä pisteytystyökalu, joka kertoo, toimiiko tästä mikään.

Hakemisto kattaa kirjoittamisen, dokumentaation, koodin, käyttöliittymäsuunnittelun, käyttöliittymäkirjastot, joilla agentit rakentavat, sovellusten julkaisemisen, kaaviot, diaesitykset, kuvat, videon, agenttien vastaustyylin sekä työkalut, jotka mittaavat tekoälyhöttöä tai suojaavat siltä.

## Hakemisto

Jokaisella alueella on oma englanninkielinen sivunsa, jolla on jokainen merkintä, kuvaus sen toiminnasta ja arviomme siitä. Arvio voi olla kriittinen, ja tunnetut projektit otetaan mukaan silloinkin.

- [Kirjoittaminen](../index/writing.md)
- [Dokumentaatio](../index/docs.md)
- [Koodi](../index/code.md)
- [Käyttöliittymäsuunnittelu](../index/design.md)
- [Käyttöliittymäkirjastot ja designjärjestelmät](../index/ui-kits.md)
- [Julkaisu ja lanseeraus](../index/shipping.md)
- [Kaaviot ja diagrammit](../index/dataviz.md)
- [Diaesitykset](../index/slides.md)
- [Kuvat](../index/images.md)
- [Video ja animaatio](../index/video.md)
- [Agenttien vastaustyyli](../index/chat-style.md)
- [Mittaaminen](../index/measurement.md)
- [Puolustus](../index/defences.md)

[Hakemiston yleiskuvaus](../index/README.md) kertoo, miten merkintää luetaan ja miten merkinnät valitaan.

## Käytä taitoja

Taidot on kirjoitettu englanniksi. Agentti voi noudattaa niitä, kirjoitti se millä kielellä tahansa.

| Taito | Käytä sitä, kun |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | kirjoitat tai muokkaat tekstiä, jota ihmiset lukevat |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | kirjoitat, muokkaat tai katselmoit koodia |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | kirjoitat tai tarkistat kehittäjille tarkoitettua dokumentaatiota |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | suunnittelet tai rakennat verkkosivua, sovellusnäkymää tai komponenttia |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | rakennat sovellusta, joka päätyy oikeille käyttäjille, tai arvioit, onko se valmis |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | teet tai tarkistat kaavion tai diagrammin |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | kirjoitat tai rakennat diaesitystä |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | vastaat keskustelussa tai agenttiistunnossa |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | kirjoitat kehotteen kuvia tuottavalle mallille, piirrät kuvan koodilla tai tarkistat mallin tuottaman kuvan |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | teet videon tai animaatioelokuvan joko koodilla tai antamalla kehotteen videoita tuottavalle mallille |

Jokainen taito on yksi alle 800 sanan Markdown-tiedosto, ja sen lähteet on mainittu sen rinnalla. Taidot asettavat toimintaohjeet kieltojen edelle: pelkkä kiellettyjen kaavojen luettelo sai mallin vain siirtymään seuraavaan oletustapaansa, joten jokainen taito alkaa siitä, mitä tehdä, ja päättyy suojiin ylikorjaamista vastaan.

Claude Codessa asennat ne kaikki yhtenä lisäosana:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Muissa agenteissa liitä `SKILL.md`-tiedoston sisältö sääntötiedostoon, jota agenttisi lukee, ja säilytä lopussa oleva lähdemainintarivi.

Taito on tekstiä, jota agentti tottelee, joten lue jokainen taito ennen asentamista, myös meidän. Meidän taitomme eivät sisällä komentoja eivätkä linkkejä tämän repositorion ulkopuolelle.

## Pisteytä työsi

```bash
python3 scorer/slop_score.py draft.md
```

Pisteytystyökalu tarvitsee Python 3.9:n tai uudemman eikä mitään muuta. Se laskee vain pinnalta näkyviä kaavoja: matala pistemäärä ei tarkoita, että työ on hyvä, eikä mikään pistemäärä kerro, kuka tekstin on kirjoittanut. Siinä on sanavalintoja ja ilmauksia koskevat säännöt englannille, espanjalle ja 31 muulle kielelle. Muunkielinen teksti saa vain ne tarkistukset, jotka pätevät kaikilla kielillä, kuten otsikkoina käytetyt emojit. Uuden kielen säännöt edellyttävät kahta kyseisellä kielellä kirjoitettua lähdettä, ja voit auttaa niissä [tässä tiketissä](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Toimiiko se?

Testasimme jokaisen taidon Claude Sonnetilla taidon kanssa ja ilman, kolme kertaa kehotetta kohden, ja julkaisimme jokaisen vastauksen. Matalampi pistemäärä osoittaa, että malli noudatti taitoa. Se ei osoita, että lukijat pitävät tuloksesta enemmän, eikä ihmislukijoilla ole vielä tehty sokkovertailua. Vastausten lukeminen opetti enemmän kuin pistemäärät: ilman kirjoittamiseen tarkoitettua taitoa malli keksi faktoja aina, kun kehote ei antanut niitä, ja taidon kanssa se jätti näkyviin aukkoja täytettäväksi. Englanninkielinen [arviointisivu](../evals/README.md) esittää tulokset ja niiden rajoitukset.

## Miksi hakemisto eikä yksi suuri yhdistelmä

Pitkiä sääntökokoelmia noudatetaan vähemmän tarkasti, ja ne maksavat enemmän. Lähteet ovat keskenään ristiriidassa, suuri osa aineistosta on kopioitua, ja lisenssit vaihtelevat. Siksi projekti linkittää lähteisiin ja arvioi jokaisen, tiivistää jokaiselle alueelle yhden lyhyen taidon niistä säännöistä, joista useat toisistaan riippumattomat lähteet ovat samaa mieltä, ja mittaa, mitä taidot muuttavat.

Lukemisen tekivät Claude-agentit ylläpitäjän ohjauksessa, eivätkä ne kloonanneet tai ajaneet mitään. [Lukumuistiinpanot](../research/) on julkaistu, ja väärä arvio on virhe, josta voit ilmoittaa.

## Osallistu

Osallistuminen on tervetullutta englanniksi, ja [CONTRIBUTING.md](../CONTRIBUTING.md) kertoo, miten se tapahtuu. Korjaukset tähän käännökseen ovat tervetulleita suomeksi.

## Lisenssi ja lähdemaininta

Sisältö on lisensoitu [CC BY 4.0](../LICENSE) -lisenssillä ja koodi [Apache 2.0](../LICENSE-CODE) -lisenssillä. Molemmat edellyttävät lähdemainintaa. Jos kopioit, käännät tai muokkaat jotain täältä, näytä tämä rivi siellä, missä lukijasi näkevät sen, englanniksi ja sanatarkasti:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Hakemiston repositoriot kuuluvat tekijöilleen, ja niillä on omat lisenssinsä.
