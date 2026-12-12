# Translations

The project README in 51 languages. AI models translated [SOURCE.md](SOURCE.md), a shorter English version of the README. It leaves out the generated tables and entry counts so that adding a project does not make the translations out of date. The index and evaluation pages are in English.

[Back to the English README](../README.md)

| Language | Translation | Checked by a native speaker |
|---|---|---|
| Spanish | [Español](README.es.md) | not yet |
| Portuguese (Brazil) | [Português (Brasil)](README.pt-BR.md) | not yet |
| Portuguese (Portugal) | [Português (Portugal)](README.pt-PT.md) | not yet |
| French | [Français](README.fr.md) | not yet |
| Italian | [Italiano](README.it.md) | not yet |
| Catalan | [Català](README.ca.md) | not yet |
| Galician | [Galego](README.gl.md) | not yet |
| Basque | [Euskara](README.eu.md) | not yet |
| Welsh | [Cymraeg](README.cy.md) | not yet |
| German | [Deutsch](README.de.md) | not yet |
| Dutch | [Nederlands](README.nl.md) | not yet |
| Swedish | [Svenska](README.sv.md) | not yet |
| Norwegian Bokmål | [Norsk bokmål](README.nb.md) | not yet |
| Danish | [Dansk](README.da.md) | not yet |
| Icelandic | [Íslenska](README.is.md) | not yet |
| Finnish | [Suomi](README.fi.md) | not yet |
| Polish | [Polski](README.pl.md) | not yet |
| Czech | [Čeština](README.cs.md) | not yet |
| Slovak | [Slovenčina](README.sk.md) | not yet |
| Hungarian | [Magyar](README.hu.md) | not yet |
| Romanian | [Română](README.ro.md) | not yet |
| Slovenian | [Slovenščina](README.sl.md) | not yet |
| Croatian | [Hrvatski](README.hr.md) | not yet |
| Serbian | [Српски](README.sr.md) | not yet |
| Bulgarian | [Български](README.bg.md) | not yet |
| Russian | [Русский](README.ru.md) | not yet |
| Ukrainian | [Українська](README.uk.md) | not yet |
| Greek | [Ελληνικά](README.el.md) | not yet |
| Lithuanian | [Lietuvių](README.lt.md) | not yet |
| Latvian | [Latviešu](README.lv.md) | not yet |
| Estonian | [Eesti](README.et.md) | not yet |
| Turkish | [Türkçe](README.tr.md) | not yet |
| Arabic | [العربية](README.ar.md) | not yet |
| Hebrew | [עברית](README.he.md) | not yet |
| Persian | [فارسی](README.fa.md) | not yet |
| Urdu | [اردو](README.ur.md) | not yet |
| Swahili | [Kiswahili](README.sw.md) | not yet |
| Hindi | [हिन्दी](README.hi.md) | not yet |
| Marathi | [मराठी](README.mr.md) | not yet |
| Bengali | [বাংলা](README.bn.md) | not yet |
| Tamil | [தமிழ்](README.ta.md) | not yet |
| Telugu | [తెలుగు](README.te.md) | not yet |
| Chinese (Simplified) | [简体中文](README.zh-CN.md) | not yet |
| Chinese (Traditional) | [繁體中文](README.zh-TW.md) | not yet |
| Japanese | [日本語](README.ja.md) | not yet |
| Korean | [한국어](README.ko.md) | not yet |
| Vietnamese | [Tiếng Việt](README.vi.md) | not yet |
| Thai | [ไทย](README.th.md) | not yet |
| Indonesian | [Bahasa Indonesia](README.id.md) | not yet |
| Malay | [Bahasa Melayu](README.ms.md) | not yet |
| Filipino | [Filipino](README.fil.md) | not yet |

## Help with a translation

If you read one of these languages, the most useful thing you can do is read the page and report what sounds wrong or machine-made, with the [translation form](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml) or a pull request. Once a native speaker has read a whole page and its corrections are in, the last column changes to their GitHub name.

## How the translations are kept in step

`scripts/validate.py` checks every translation against `SOURCE.md`: the same link targets in the same order, the same code blocks, and the credit line in English, word for word. It also scores each one with the writing rules for its language. When `SOURCE.md` changes, every translation has to change with it before CI passes.
