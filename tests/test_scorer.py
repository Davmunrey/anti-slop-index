# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Engine tests. Rule content is tested by scripts/validate.py against each rule's own examples."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scorer"))
import slop_score  # noqa: E402


def ruleset(unit, *rules):
    for rule in rules:
        rule.setdefault("title", rule["id"])
        rule["_re"] = slop_score.compile_rule(rule)
    return {"domain": "test", "unit": unit, "rules": list(rules)}


class ProseView(unittest.TestCase):
    def test_code_urls_and_comments_are_hidden_but_lines_survive(self):
        text = "One delve.\n```\ndelve\n```\nSee `delve` and https://x.dev/delve\n<!-- delve -->\nlast"
        view = slop_score.prose_view(text)
        self.assertEqual(view.count("delve"), 1)
        self.assertEqual(view.count("\n"), text.count("\n"))

    def test_ignore_block(self):
        text = "a\n<!-- slop-ignore-start -->\ndelve\n<!-- slop-ignore-end -->\nb"
        self.assertNotIn("delve", slop_score.prose_view(text))
        self.assertNotIn("delve", slop_score.raw_view(text))

    def test_curly_quotes_are_straightened(self):
        self.assertIn("it's", slop_score.prose_view("it’s"))


class Rules(unittest.TestCase):
    def test_phrase_stem_and_boundaries(self):
        rule = {"id": "T001", "phrases": ["delv*", "rich tapestry"]}
        pattern = slop_score.compile_rule(rule)
        self.assertEqual(len(pattern.findall("Delving into a rich\n tapestry, she delved.")), 3)
        self.assertFalse(pattern.search("The undelved self-delving"))

    def test_regex_rule_defaults_to_case_insensitive(self):
        pattern = slop_score.compile_rule({"id": "T002", "regex": r"^in conclusion\b"})
        self.assertTrue(pattern.search("x\nIn conclusion, y"))

    def test_allowance_forgives_hits_in_proportion_to_length(self):
        rules = ruleset("words", {"id": "T003", "regex": "—", "allowance": 2, "weight": 1})
        text = ("word " * 1000) + "— — —"
        result = slop_score.score_text(text, "test", rules)
        self.assertEqual(result["findings"][0]["hits"], 3)
        self.assertAlmostEqual(result["weighted_hits"], 1.0, places=1)

    def test_weight_and_line_numbers(self):
        rules = ruleset("lines", {"id": "T004", "regex": r"except:\s*pass", "weight": 3})
        text = "\n".join(["x = 1"] * 99 + ["try: f()", "except: pass"])
        result = slop_score.score_text(text, "test", rules)
        self.assertEqual(result["findings"][0]["examples"][0]["line"], 101)
        self.assertAlmostEqual(result["score"], 3 / 1.01, places=1)

    def test_tiny_input_does_not_explode(self):
        rules = ruleset("words", {"id": "T005", "phrases": ["delve"]})
        self.assertEqual(slop_score.score_text("delve", "test", rules)["score"], 5.0)

    def test_code_rules_see_code_that_prose_rules_skip(self):
        raw = ruleset("lines", {"id": "T006", "regex": "TODO"})
        prose = ruleset("words", {"id": "T007", "regex": "TODO"})
        text = "```\nTODO\n```"
        self.assertEqual(len(slop_score.score_text(text, "test", raw)["findings"]), 1)
        self.assertEqual(len(slop_score.score_text(text, "test", prose)["findings"]), 0)


class CommandLine(unittest.TestCase):
    def setUp(self):
        if "writing" not in slop_score.available_domains():
            self.skipTest("no writing rules yet")

    def run_cli(self, *argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = slop_score.main(list(argv))
        return code, buffer.getvalue()

    def test_clean_file_passes_and_sloppy_file_fails_the_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            clean = Path(folder, "clean.md")
            clean.write_text("The build takes four minutes. Caching the vendor folder cuts it to one.\n" * 20)
            sloppy = Path(folder, "sloppy.md")
            sloppy.write_text("In today's fast-paced world, let's delve into the rich tapestry of "
                              "innovation. It's not just a tool, it's a game-changer.\n" * 5)
            self.assertEqual(self.run_cli(str(clean), "--max-score", "5")[0], 0)
            code, output = self.run_cli(str(sloppy), "--max-score", "5")
            self.assertEqual(code, 1)
            self.assertIn("[writing]", output)

    def test_domain_is_guessed_from_extension(self):
        self.assertEqual(slop_score.detect_domains(Path("a.md"), "hello"), ["writing"])

    def test_code_files_also_get_the_shipping_checks(self):
        if "shipping" not in slop_score.available_domains():
            self.skipTest("no shipping rules")
        self.assertEqual(slop_score.detect_domains(Path("server.js"), "x"), ["code", "shipping"])
        self.assertEqual(slop_score.detect_domains(Path("Page.tsx"), "x"), ["code", "design", "shipping"])
        result = slop_score.score_text("app.use(cors());\n" + "const a = 1;\n" * 30, "shipping")
        self.assertEqual([f["id"] for f in result["findings"]], ["P001"])



SPANISH = ("El equipo revisó la propuesta durante la mañana y decidió que la versión nueva saldrá en marzo. "
           "Los cambios son pequeños, pero corrigen dos errores que los usuarios habían señalado. ")
ENGLISH = ("The team read the proposal in the morning and decided that the new version will ship in March. "
           "The changes are small, but they fix two bugs that users had reported. ")


OTHER_LANGUAGES = {
    "fr": ("L'équipe a lu la proposition dans la matinée et a décidé que la nouvelle version sortira en mars. "
           "Les changements sont petits, mais ils corrigent deux erreurs que les utilisateurs avaient signalées. "),
    "de": ("Das Team hat den Vorschlag am Morgen gelesen und entschieden, dass die neue Version im März erscheint. "
           "Die Änderungen sind klein, aber sie beheben zwei Fehler, die von den Nutzern gemeldet wurden. "),
    "it": ("Il gruppo ha letto la proposta durante la mattina e ha deciso che la nuova versione uscirà a marzo. "
           "Le modifiche sono piccole, ma correggono due errori che gli utenti avevano segnalato. "),
    "pt": ("A equipe leu a proposta pela manhã e decidiu que a nova versão sai em março. "
           "As mudanças são pequenas, mas corrigem dois erros que os usuários tinham apontado e não pedem mais trabalho. "),
    "nl": ("Het team heeft het voorstel in de ochtend gelezen en besloten dat de nieuwe versie in maart uitkomt. "
           "De wijzigingen zijn klein, maar ze lossen twee fouten op die door gebruikers zijn gemeld. "),
    "pl": ("Zespół przeczytał propozycję rano i zdecydował, że nowa wersja ukaże się w marcu. "
           "Zmiany są niewielkie, ale poprawiają dwa błędy, które zgłosili użytkownicy, i nie jest to duża praca. "),
    "ca": ("L'equip va llegir la proposta al matí i va decidir que la versió nova sortirà al març. "
           "Els canvis són petits, però corregeixen dos errors que els usuaris havien assenyalat. "),
    "cs": ("Tým si návrh přečetl ráno a rozhodl, že nová verze vyjde v březnu. "
           "Změny jsou malé, ale opravují dvě chyby, které nahlásili uživatelé, a není to velká práce. "),
    "sl": ("Ekipa je predlog prebrala zjutraj in se odločila, da bo nova različica izšla marca. "
           "Spremembe so majhne, vendar odpravljajo dve napaki, ki so jih prijavili uporabniki. "),
    "ms": ("Pasukan itu membaca cadangan pada waktu pagi dan memutuskan bahawa versi baharu akan dikeluarkan "
           "pada bulan Mac. Perubahan ini kecil, tetapi ia membaiki dua ralat kerana ia boleh mengganggu kerja. "),
    "lt": ("Komanda ryte perskaitė pasiūlymą ir nusprendė, kad nauja versija bus išleista kovo mėnesį. "
           "Pakeitimai nedideli, bet jie ištaiso dvi klaidas, apie kurias pranešė naudotojai. "),
    "ru": ("Команда прочитала предложение утром и решила, что новая версия выйдет в марте. "
           "Изменения небольшие, но они исправляют две ошибки, о которых сообщили пользователи. "),
    "zh": "团队在上午读完了提案，决定新版本在三月发布。改动不大，但修复了用户报告的两个错误。",
    "ja": "チームは午前中に提案を読み、新しいバージョンを三月に出すと決めた。変更は小さいが、利用者が報告した二つの不具合を直す。",
    "uk": ("Команда прочитала пропозицію вранці й вирішила, що нова версія вийде в березні. "
           "Зміни невеликі, але вони виправляють дві помилки, про які повідомили користувачі. "),
    "bg": ("Екипът прочете предложението сутринта и реши, че новата версия ще излезе през март. "
           "Промените са малки, но поправят две грешки, за които съобщиха потребителите. "),
    "el": ("Η ομάδα διάβασε την πρόταση το πρωί και αποφάσισε ότι η νέα έκδοση θα κυκλοφορήσει τον Μάρτιο. "
           "Οι αλλαγές είναι μικρές, αλλά διορθώνουν δύο σφάλματα που ανέφεραν οι χρήστες. "),
    "he": "הצוות קרא את ההצעה בבוקר והחליט שהגרסה החדשה תצא במרץ. השינויים קטנים, אבל הם מתקנים שתי שגיאות שהמשתמשים דיווחו עליהן. ",
    "ar": "قرأ الفريق الاقتراح في الصباح وقرر أن الإصدار الجديد سيصدر في مارس. التغييرات صغيرة، لكنها تصلح خطأين أبلغ عنهما المستخدمون. ",
    "fa": "تیم پیشنهاد را صبح خواند و تصمیم گرفت که نسخه جدید در ماه مارس منتشر شود. تغییرات کوچک است، اما دو خطایی را که کاربران گزارش کرده بودند برطرف می‌کند. ",
    "ko": "팀은 오전에 제안서를 읽고 새 버전을 3월에 내기로 했다. 변경은 작지만 사용자가 보고한 두 가지 오류를 고친다. ",
    "th": "ทีมอ่านข้อเสนอในตอนเช้าและตัดสินใจว่าเวอร์ชันใหม่จะออกในเดือนมีนาคม การเปลี่ยนแปลงมีไม่มาก แต่แก้ข้อผิดพลาดสองข้อที่ผู้ใช้แจ้งมา ",
    "nb": ("Teamet leste forslaget om morgenen og bestemte at den nye versjonen kommer i mars. Endringene er "
           "små, men de retter to feil som brukerne meldte inn. Det blir ikke mye arbeid, og vi har gått "
           "gjennom det meste allerede. "),
    "da": ("Holdet læste forslaget om morgenen og besluttede, at den nye version kommer i marts. Ændringerne "
           "er små, men de retter to fejl, som brugerne havde meldt. Det bliver ikke meget arbejde, og vi har "
           "set på det meste allerede. "),
    "sv": ("Teamet läste förslaget på morgonen och bestämde att den nya versionen kommer ut i mars. Ändringarna "
           "är små, men de rättar två fel som användarna har rapporterat, och det är inte mycket arbete. "),
    "fi": ("Tiimi luki ehdotuksen aamulla ja päätti, että uusi versio julkaistaan maaliskuussa. Muutokset ovat "
           "pieniä, mutta ne korjaavat kaksi virhettä, jotka käyttäjät ilmoittivat, ja se on myös helppo testata. "),
    "hu": ("A csapat reggel elolvasta a javaslatot, és úgy döntött, hogy az új verzió márciusban jelenik meg. "
           "A változások kicsik, de két hibát is kijavítanak, amelyet a felhasználók jelentettek, és ez nem sok munka. "),
    "ro": ("Echipa a citit propunerea dimineața și a hotărât că noua versiune va apărea în martie. Modificările "
           "sunt mici, dar corectează două erori pe care le-au semnalat utilizatorii, și nu este multă muncă. "),
    "sk": ("Tím si návrh prečítal ráno a rozhodol, že nová verzia vyjde v marci. Zmeny sú malé, ale opravujú "
           "dve chyby, ktoré nahlásili používatelia, a nie je to veľká práca. "),
    "hr": ("Tim je ujutro pročitao prijedlog i odlučio da nova verzija izlazi u ožujku. Promjene su male, ali "
           "ispravljaju dvije pogreške koje su prijavili korisnici, i to nije velik posao. "),
    "tr": ("Ekip öneriyi sabah okudu ve yeni sürümün mart ayında çıkmasına karar verdi. Değişiklikler küçük, "
           "ancak kullanıcıların bildirdiği iki hatayı düzeltiyor ve bu çok fazla iş değil. "),
    "id": ("Tim membaca usulan itu pada pagi hari dan memutuskan bahwa versi baru akan dirilis pada bulan Maret. "
           "Perubahannya kecil, tetapi memperbaiki dua kesalahan yang dilaporkan oleh pengguna, dan ini tidak sulit. "),
    "vi": ("Nhóm đã đọc đề xuất vào buổi sáng và quyết định rằng phiên bản mới sẽ ra mắt vào tháng Ba. Các thay "
           "đổi không lớn, nhưng chúng sửa hai lỗi mà người dùng đã báo cáo, và đây là việc không khó. "),
}
# Languages that share a script with a language the guesser names, and must not get its rules.
UNNAMED_LANGUAGES = {
    "be": ("Каманда прачытала прапанову раніцай і вырашыла, што новая версія выйдзе ў сакавіку. "
           "Змены невялікія, але яны выпраўляюць дзве памылкі, пра якія паведамілі карыстальнікі. "),
    "sr": ("Тим је ујутру прочитао предлог и одлучио да нова верзија изађе у марту. "
           "Измене су мале, али исправљају две грешке које су пријавили корисници. "),
    "ur": "ٹیم نے صبح تجویز پڑھی اور فیصلہ کیا کہ نیا ورژن مارچ میں جاری ہوگا۔ تبدیلیاں چھوٹی ہیں، لیکن یہ صارفین کی بتائی ہوئی دو غلطیاں ٹھیک کرتی ہیں۔ ",
}
SLIDE_BULLETS = "\n".join(["- Revenue up 12% in Q3", "- Churn down to 2.1%", "- Two new regions live",
                            "- Hiring plan on track", "- Next: pricing review", "- Risks: supplier delay"] * 4)


class LanguageGuess(unittest.TestCase):
    def setUp(self):
        if "writing-es" not in slop_score.available_domains():
            self.skipTest("no Spanish writing rules")

    def test_spanish_prose_gets_the_spanish_rules(self):
        self.assertEqual(slop_score.guess_language(SPANISH * 3), "es")
        self.assertEqual(slop_score.detect_domains(Path("a.md"), SPANISH * 3), ["writing-es"])

    def test_english_prose_and_short_texts_keep_the_english_rules(self):
        self.assertEqual(slop_score.detect_domains(Path("a.md"), ENGLISH * 3), ["writing"])
        self.assertEqual(slop_score.detect_domains(Path("a.md"), SPANISH[:120]), ["writing"])

    def test_a_spanish_page_with_english_code_is_still_spanish(self):
        text = SPANISH * 3 + "\n```\n" + "the value of the key is in the table and it is not set\n" * 10 + "```\n"
        self.assertEqual(slop_score.guess_language(text), "es")

    def test_areas_without_a_spanish_file_are_left_alone(self):
        self.assertEqual(slop_score.detect_domains(Path("a.py"), SPANISH * 3), ["code", "shipping"])

    def test_an_explicit_domain_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "nota.md")
            path.write_text(SPANISH * 3)
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                slop_score.main([str(path), "--domain", "writing"])
            self.assertIn("[writing]", buffer.getvalue())
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                slop_score.main([str(path)])
            self.assertIn("[writing-es]", buffer.getvalue())


class Notices(unittest.TestCase):
    def test_an_unscored_rule_is_listed_and_does_not_count(self):
        rules = ruleset("words",
                        {"id": "T1", "regex": r"\[gap\]", "scored": False},
                        {"id": "T2", "regex": r"\bdelve\b", "weight": 2})
        result = slop_score.score_text("We delve into it. Fill in [gap] and [gap].", "test", rules)
        self.assertEqual([f["id"] for f in result["findings"]], ["T2"])
        self.assertEqual(result["notices"][0]["id"], "T1")
        self.assertEqual(result["notices"][0]["hits"], 2)
        alone = slop_score.score_text("Fill in [gap] and [gap].", "test", rules)
        self.assertEqual(alone["score"], 0)
        self.assertIn("(not scored)", slop_score.format_report("x.md", alone, 12))


class IgnorePattern(unittest.TestCase):
    def test_a_hit_inside_an_ignore_match_does_not_count(self):
        rule = {"id": "T1", "regex": "\u2014", "ignore": "^Term[^\\n]*$"}
        rules = ruleset("words", rule)
        text = "Term \u2014 what it means\nIt works \u2014 mostly."
        hits = slop_score.find_hits(text, rule, "words")
        self.assertEqual([text.count("\n", 0, h.start()) for h in hits], [1])
        self.assertEqual(slop_score.score_text(text, "test", rules)["findings"][0]["hits"], 1)

    def test_a_bad_ignore_pattern_fails_when_the_rule_is_compiled(self):
        with self.assertRaises(Exception):
            slop_score.compile_rule({"id": "T1", "regex": "x", "ignore": "("})


if __name__ == "__main__":
    unittest.main()


class OtherLanguages(unittest.TestCase):
    def test_prose_in_another_language_gets_its_own_rules_or_the_checks_that_hold_everywhere(self):
        have = set(slop_score.available_domains())
        for code, text in OTHER_LANGUAGES.items():
            with self.subTest(language=code):
                repeats = 3 if code not in ("zh", "ja") else 4
                self.assertEqual(slop_score.guess_language(text * repeats), code)
                domain = f"writing-{code}" if f"writing-{code}" in have else "writing-any"
                self.assertEqual(slop_score.detect_domains(Path("a.md"), text * repeats), [domain])

    def test_a_language_that_shares_a_script_does_not_get_its_neighbours_rules(self):
        for code, text in UNNAMED_LANGUAGES.items():
            with self.subTest(language=code):
                self.assertEqual(slop_score.guess_language(text * 3), "other")
                self.assertEqual(slop_score.detect_domains(Path("a.md"), text * 3), ["writing-any"])

    def test_text_in_decomposed_form_matches_the_same_rules(self):
        import unicodedata
        for domain in slop_score.available_domains():
            rules = slop_score.load_rules(domain)
            for rule in rules["rules"]:
                for example in rule.get("should_match", []):
                    decomposed = unicodedata.normalize("NFD", example)
                    if decomposed == example:
                        continue
                    with self.subTest(rule=rule["id"], example=example):
                        found = {f["id"] for f in slop_score.score_text(decomposed, domain, rules)["findings"]}
                        found |= {n["id"] for n in slop_score.score_text(decomposed, domain, rules)["notices"]}
                        self.assertIn(rule["id"], found)

    def test_english_full_of_words_other_languages_share_stays_english(self):
        text = ("I want to do it today and then go to the shop, so I need to leave now. Do you want to "
                "come too? I think it is a good idea to go in the morning, and I can do the rest on Monday. ") * 3
        self.assertEqual(slop_score.guess_language(text), "en")

    def test_terse_english_stays_english(self):
        self.assertEqual(slop_score.guess_language(SLIDE_BULLETS), "en")
        self.assertEqual(slop_score.guess_language(ENGLISH * 3), "en")

    def test_spanish_stays_spanish(self):
        self.assertEqual(slop_score.guess_language(SPANISH * 3), "es")

    def test_each_chinese_or_japanese_character_counts_as_a_word(self):
        self.assertEqual(slop_score.count_words("团队在上午"), 5)
        self.assertEqual(slop_score.count_words("新しいバージョン v2 release"), 8 + 2)
        self.assertEqual(slop_score.count_words("plain English words"), 3)

    def test_marks_inside_a_word_do_not_split_it(self):
        self.assertEqual(slop_score.count_words("שָׁלוֹם עוֹלָם"), 2)
        self.assertEqual(slop_score.count_words("café"), slop_score.count_words("cafe\u0301"))

    def test_each_thai_letter_counts_as_a_word_and_its_marks_do_not(self):
        # ที่ is a consonant with two marks above it; น้ำ a consonant, a mark and a vowel.
        self.assertEqual(slop_score.count_words("ที่"), 1)
        self.assertEqual(slop_score.count_words("น้ำ"), 2)

    def test_a_bold_label_list_in_chinese_is_counted(self):
        text = "\n".join(f"- **要点{i}**：说明内容。" for i in range(8)) + "\n" + OTHER_LANGUAGES["zh"] * 4
        result = slop_score.score_text(text, "writing-any")
        self.assertEqual([f["id"] for f in result["findings"]], ["L002"])
