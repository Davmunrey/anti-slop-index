<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Halaman ini diterjemahkan oleh Claude, sebuah model AI, daripada [README bahasa Inggeris](../README.md), dan belum disemak oleh penutur asli. Versi bahasa Inggeris ialah rujukannya. Jika anda memahami bahasa ini, anda boleh [membetulkan terjemahannya](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Semak permintaan tarik](../examples/pr-review/) · [Cuba demo interaktif](https://davmunrey.github.io/anti-slop-index/#playground) · [Ulang contoh atau tambah contoh anda sendiri](../examples/maintenance/#replay-a-business-rule)

Indeks pilihan bagi repositori yang membantu anda mengelakkan hasil AI yang generik, satu set skill ringkas yang disaring daripadanya, dan alat pemarkah yang memberitahu anda sama ada mana-mana bahagiannya benar-benar berkesan.

Skopnya merangkumi penulisan, dokumentasi, kod, reka bentuk antara muka, kit UI yang digunakan oleh ejen untuk membina, penerbitan aplikasi, carta, slaid, imej, video, gaya balasan ejen, serta alat yang mengukur kandungan AI generik yang dihasilkan secara pukal atau melindungi daripadanya.

## Indeks

Setiap bidang mempunyai halaman tersendiri dalam bahasa Inggeris yang memuatkan setiap entri, fungsinya dan penilaian kami terhadapnya. Penilaian itu boleh jadi kritis, dan projek terkenal tetap disenaraikan walaupun penilaiannya kritis.

- [Penulisan](../index/writing.md)
- [Dokumentasi](../index/docs.md)
- [Kod](../index/code.md)
- [Reka bentuk antara muka](../index/design.md)
- [Kit UI dan sistem reka bentuk](../index/ui-kits.md)
- [Penerbitan dan pelancaran](../index/shipping.md)
- [Carta dan rajah](../index/dataviz.md)
- [Slaid](../index/slides.md)
- [Imej](../index/images.md)
- [Video dan animasi](../index/video.md)
- [Gaya balasan ejen](../index/chat-style.md)
- [Pengukuran](../index/measurement.md)
- [Pertahanan](../index/defences.md)

[Gambaran keseluruhan indeks](../index/README.md) menerangkan cara membaca entri dan cara entri dipilih.

## Gunakan skill

Skill ini ditulis dalam bahasa Inggeris. Ejen boleh mengikutinya semasa menulis dalam apa-apa bahasa.

| Skill | Gunakan apabila anda sedang |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | menulis atau menyunting prosa yang akan dibaca orang |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | menulis, menyunting atau menyemak kod |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | menulis atau menyemak dokumentasi untuk pembangun |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | mereka bentuk atau membina halaman web, skrin aplikasi atau komponen |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | membina aplikasi yang akan digunakan oleh pengguna sebenar, atau memutuskan sama ada aplikasi itu sudah sedia |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | menghasilkan atau menyemak carta atau rajah |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | menulis atau menyediakan set slaid |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | membalas dalam sesi sembang atau sesi ejen |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | menulis prompt untuk model penjana imej, melukis gambar menggunakan kod atau menyemak imej yang dijana oleh model |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | menghasilkan video atau filem animasi, sama ada dengan kod atau melalui prompt kepada model penjana video |

Setiap skill ialah satu fail Markdown yang kurang daripada 800 patah perkataan, dengan kredit kepada sumbernya diletakkan di sebelahnya. Skill ini mendahulukan proses berbanding larangan: senarai corak terlarang semata-mata hanya mengalihkan model kepada tabiat lalai yang berikutnya, jadi setiap skill bermula dengan perkara yang perlu dilakukan dan berakhir dengan langkah berjaga-jaga terhadap pembetulan yang berlebihan.

Dalam Claude Code, pasang kesemuanya sebagai pemalam:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Dalam ejen lain, tampal kandungan sesebuah `SKILL.md` ke dalam fail peraturan yang dibaca oleh ejen anda, dan kekalkan baris kredit di hujungnya.

Skill ialah teks yang akan dipatuhi oleh ejen, jadi bacalah sesebuah skill sebelum memasangnya, termasuk skill kami. Skill kami tidak mengandungi arahan dan tiada pautan ke luar repositori ini.

## Markahkan hasil kerja anda

```bash
python3 scorer/slop_score.py draft.md
```

Alat pemarkah hanya memerlukan Python 3.9 atau versi yang lebih baharu. Alat ini sekadar mengira corak di permukaan: markah yang rendah tidak bermakna hasil kerja itu bagus, dan tiada markah yang menunjukkan siapa yang menulis sesuatu teks. Alat ini mempunyai peraturan pemilihan kata dan ungkapan untuk bahasa Inggeris, bahasa Sepanyol dan 31 bahasa lain. Prosa dalam bahasa lain hanya melalui semakan yang terpakai bagi semua bahasa, seperti emoji yang digunakan sebagai tajuk. Peraturan untuk bahasa baharu memerlukan dua sumber yang ditulis dalam bahasa itu, dan anda boleh membantu dalam [isu ini](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Adakah ia berkesan

Kami menjalankan setiap skill pada Claude Sonnet, dengan dan tanpa skill itu, tiga kali bagi setiap prompt, dan menerbitkan setiap balasan. Markah yang lebih rendah menunjukkan bahawa model mengikut skill tersebut. Markah itu tidak menunjukkan bahawa pembaca lebih menyukai hasilnya, dan belum ada perbandingan buta oleh manusia yang dijalankan. Membaca balasan memberi lebih banyak pengajaran daripada markahnya: tanpa skill penulisan, model mereka-reka fakta setiap kali prompt tidak memberikannya, dan dengan skill itu, model meninggalkan ruang kosong yang jelas kelihatan untuk diisi. [Halaman ujian](../evals/README.md), dalam bahasa Inggeris, membentangkan keputusan dan batasannya.

## Mengapa indeks dan bukan satu gabungan besar

Set peraturan yang panjang kurang dipatuhi dengan teliti dan kosnya lebih tinggi. Sumber-sumbernya saling bercanggah, sebahagian besarnya salinan, dan lesennya berbeza-beza. Oleh itu, projek ini memaut kepada sumber-sumber itu berserta penilaian bagi setiap satu, menyaring satu skill ringkas bagi setiap bidang daripada peraturan yang dipersetujui oleh beberapa sumber bebas, dan mengukur perubahan yang dibawa oleh skill itu.

Pembacaan dilakukan oleh ejen Claude di bawah bimbingan penyelenggara, dan ejen itu tidak mengklon atau menjalankan apa-apa pun. [Nota pembacaan](../research/) diterbitkan, dan penilaian yang salah ialah pepijat yang boleh anda laporkan.

## Menyumbang

Sumbangan dialu-alukan dalam bahasa Inggeris, dan [CONTRIBUTING.md](../CONTRIBUTING.md) menerangkan caranya. Pembetulan bagi terjemahan ini dialu-alukan dalam bahasa Melayu.

## Lesen dan kredit

Kandungan dilesenkan di bawah [CC BY 4.0](../LICENSE) dan kod di bawah [Apache 2.0](../LICENSE-CODE). Kedua-duanya mewajibkan kredit. Jika anda menyalin, menterjemah atau mengadaptasi apa-apa daripada sini, paparkan baris kredit ini di tempat yang akan dilihat oleh pembaca anda, dalam bahasa Inggeris tepat seperti yang tertulis:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repositori dalam indeks ini milik pengarangnya dan kekal di bawah lesen masing-masing.
