<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Halaman ini diterjemahkan oleh Claude, sebuah model AI, dari [README berbahasa Inggris](../README.md), dan belum diperiksa oleh penutur asli. Versi bahasa Inggris adalah acuannya. Jika Anda menguasai bahasa ini, Anda dapat [memperbaiki terjemahannya](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Tinjau pull request](../examples/pr-review/) · [Coba demo interaktif](https://davmunrey.github.io/anti-slop-index/#playground) · [Ulangi contoh atau tambahkan contoh Anda](../examples/maintenance/#replay-a-business-rule)

Indeks pilihan berisi repositori yang membantu Anda menghindari keluaran AI yang generik, sekumpulan skill singkat yang disarikan dari repositori tersebut, dan alat pemberi skor yang menunjukkan apakah ada di antaranya yang benar-benar berhasil.

Cakupannya meliputi penulisan, dokumentasi, kode, desain antarmuka, kit UI yang dipakai agen untuk membangun, perilisan aplikasi, grafik, slide presentasi, gambar, video, gaya balasan agen, serta alat untuk mengukur konten AI generik yang diproduksi massal atau untuk menangkalnya.

## Indeks

Setiap bidang punya halaman sendiri dalam bahasa Inggris yang memuat setiap entri, apa yang dilakukannya, dan penilaian kami terhadapnya. Penilaian bisa saja kritis, dan proyek terkenal tetap dicantumkan meskipun penilaiannya kritis.

- [Penulisan](../index/writing.md)
- [Dokumentasi](../index/docs.md)
- [Kode](../index/code.md)
- [Desain antarmuka](../index/design.md)
- [Kit UI dan sistem desain](../index/ui-kits.md)
- [Perilisan dan peluncuran](../index/shipping.md)
- [Grafik dan diagram](../index/dataviz.md)
- [Slide presentasi](../index/slides.md)
- [Gambar](../index/images.md)
- [Video dan animasi](../index/video.md)
- [Gaya balasan agen](../index/chat-style.md)
- [Pengukuran](../index/measurement.md)
- [Pertahanan](../index/defences.md)

[Ikhtisar indeks](../index/README.md) menjelaskan cara membaca entri dan cara entri dipilih.

## Gunakan skill

Skill ditulis dalam bahasa Inggris. Agen dapat mengikutinya saat menulis dalam bahasa apa pun.

| Skill | Gunakan saat Anda sedang |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | menulis atau menyunting prosa yang akan dibaca orang |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | menulis, menyunting, atau meninjau kode |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | menulis atau meninjau dokumentasi untuk pengembang |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | merancang atau membangun halaman web, layar aplikasi, atau komponen |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | membangun aplikasi yang akan dipakai pengguna sungguhan, atau memutuskan apakah aplikasi itu sudah siap |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | membuat atau meninjau grafik atau diagram |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | menulis atau menyusun slide presentasi |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | membalas dalam sesi obrolan atau sesi agen |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | menulis prompt untuk model pembuat gambar, menggambar dengan kode, atau meninjau gambar yang dihasilkan model |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | membuat video atau film animasi, baik dengan kode maupun dengan prompt ke model pembuat video |

Setiap skill berupa satu berkas Markdown yang panjangnya di bawah 800 kata, dengan atribusi sumbernya di sampingnya. Skill ini mendahulukan proses daripada larangan: daftar pola terlarang saja hanya membuat model beralih ke kebiasaan bawaan berikutnya, sehingga setiap skill dimulai dengan apa yang perlu dilakukan dan diakhiri dengan pengaman agar tidak terjadi koreksi berlebihan.

Di Claude Code, pasang semuanya sebagai plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Di agen lain, tempelkan isi sebuah `SKILL.md` ke berkas aturan yang dibaca agen Anda, dan pertahankan baris atribusi di bagian akhirnya.

Skill adalah teks yang akan dipatuhi agen, jadi bacalah skill sebelum memasangnya, termasuk skill dari kami. Skill kami tidak berisi perintah dan tidak memuat tautan ke luar repositori ini.

## Beri skor pada hasil kerja Anda

```bash
python3 scorer/slop_score.py draft.md
```

Alat pemberi skor hanya membutuhkan Python 3.9 atau versi yang lebih baru. Alat ini sebatas menghitung pola di permukaan: skor rendah tidak berarti hasil kerjanya bagus, dan tidak ada skor yang menunjukkan siapa penulis sebuah teks. Aturan diksinya tersedia untuk bahasa Inggris, bahasa Spanyol, dan 31 bahasa lain. Prosa dalam bahasa lain hanya melewati pemeriksaan yang berlaku di semua bahasa, misalnya emoji yang dipakai sebagai judul bagian. Aturan untuk bahasa baru memerlukan dua sumber yang ditulis dalam bahasa tersebut, dan Anda dapat membantu menyusunnya di [isu ini](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Apakah ini berhasil

Kami menjalankan setiap skill di Claude Sonnet, dengan dan tanpa skill tersebut, tiga kali untuk setiap prompt, lalu menerbitkan semua balasannya. Skor yang lebih rendah menunjukkan bahwa model mengikuti skill. Skor itu tidak menunjukkan bahwa pembaca lebih menyukai hasilnya, dan belum ada perbandingan buta oleh manusia yang dilakukan. Membaca balasannya memberi lebih banyak pelajaran daripada skornya: tanpa skill penulisan, model mengarang fakta setiap kali prompt tidak menyediakannya, sedangkan dengan skill itu, model menyisakan bagian kosong yang terlihat jelas untuk diisi. [Halaman evaluasi](../evals/README.md), dalam bahasa Inggris, memuat hasilnya beserta keterbatasannya.

## Mengapa indeks, bukan satu gabungan besar

Kumpulan aturan yang panjang lebih jarang dipatuhi dengan saksama dan biayanya lebih besar. Sumber-sumbernya saling bertentangan, banyak di antaranya berupa salinan, dan lisensinya berbeda-beda. Karena itu, proyek ini menautkan setiap sumber beserta penilaian atasnya, menyarikan satu skill singkat per bidang dari aturan yang disepakati beberapa sumber independen, dan mengukur apa yang diubah oleh skill tersebut.

Agen Claude melakukan pembacaannya di bawah arahan pengelola proyek, dan tidak mengkloning atau menjalankan apa pun. [Catatan pembacaan](../research/) diterbitkan, dan penilaian yang keliru adalah bug yang bisa Anda laporkan.

## Berkontribusi

Kami menerima kontribusi dalam bahasa Inggris, dan [CONTRIBUTING.md](../CONTRIBUTING.md) menjelaskan caranya. Koreksi atas terjemahan ini dapat diajukan dalam bahasa Indonesia.

## Lisensi dan atribusi

Konten dilisensikan di bawah [CC BY 4.0](../LICENSE) dan kode di bawah [Apache 2.0](../LICENSE-CODE). Keduanya mewajibkan atribusi. Jika Anda menyalin, menerjemahkan, atau mengadaptasi apa pun dari sini, tampilkan baris atribusi ini di tempat yang akan dilihat pembaca Anda, dalam bahasa Inggris persis seperti yang tertulis:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Repositori dalam indeks ini adalah milik penulisnya masing-masing dan tetap memakai lisensinya sendiri.
