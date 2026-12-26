from legenda.paging import current_page, current_page_chars

NINE = "um dois três quatro cinco seis sete oito nove"


def test_short_text_shown_whole():
    assert current_page("Olá, tudo bem?", 9) == "Olá, tudo bem?"


def test_exactly_limit_stays():
    assert current_page(NINE, 9) == NINE


def test_tenth_word_clears_and_starts_new_page():
    assert current_page(NINE + " dez", 9) == "dez"


def test_shows_only_the_current_page():
    words = " ".join(f"p{i}" for i in range(1, 21))  # 20 words
    assert current_page(words, 9) == "p19 p20"


def test_zero_or_negative_limit_means_no_limit():
    assert current_page(NINE + " dez", 0) == NINE + " dez"


def test_empty():
    assert current_page("   ", 9) == ""


def test_new_sentence_starts_new_subtitle():
    text = "Olá, meu nome é John e acabei de me mudar para a cidade. O tempo aqui está muito bom."
    assert current_page(text, 9) == "O tempo aqui está muito bom."


def test_long_sentence_still_paged_by_words():
    text = "Primeira. " + " ".join(f"p{i}" for i in range(1, 12))
    assert current_page(text, 9) == "p10 p11"


def test_text_ending_in_period_keeps_that_sentence():
    assert current_page("Oi. Tudo bem?", 9) == "Tudo bem?"


from legenda.paging import page_key


def test_growing_text_keeps_page():
    assert page_key("Olá, meu", 9) == page_key("Olá, meu nome é", 9) == (1, 0)


def test_correction_inside_sentence_keeps_page():
    assert page_key("O tempo aqui é muito", 9) == page_key("O clima aqui é muito frio", 9)


def test_tenth_word_is_next_page():
    assert page_key(NINE + " dez", 9) == (1, 1)


def test_new_sentence_is_next_page():
    assert page_key("Oi. Tudo", 9) == (2, 0)


def test_empty_has_no_page():
    assert page_key("  ", 9) is None


def test_page_by_chars():
    assert current_page_chars("前の文。今日はとても天気ですね", 6) == "天気ですね"
    assert current_page_chars("短い。", 6) == "短い。"
    assert current_page_chars("ABCDEFG", 0) == "ABCDEFG"
    assert current_page_chars("", 6) == ""


def test_char_pages_never_start_with_a_combining_mark():
    import unicodedata

    text = "สวัสดีครับยินดีต้อนรับสู่ภาพยนตร์ที่นี่"
    n = 4
    assert any(unicodedata.category(text[i]).startswith("M")
               for i in range(n, len(text), n))  # the plain cut would land on a mark
    starts = []
    for end in range(1, len(text) + 1):  # the text grows as it is recognized
        start = end - len(current_page_chars(text[:end], n))
        if start not in starts:
            starts.append(start)
    pages = [text[a:b] for a, b in zip(starts, starts[1:] + [len(text)])]
    assert "".join(pages) == text
    assert not [p for p in pages if unicodedata.category(p[0]).startswith("M")]


def test_thai_marks_do_not_count_toward_page_size():
    # 23 code points but only 17 letters: vowel and tone marks take no width
    text = "สถานีรถไฟอยู่ที่ไหนครับ"
    assert current_page_chars(text, 18) == text


def test_thai_leading_vowel_stays_with_its_consonant():
    # เ แ โ ใ ไ are written before the consonant they belong to
    assert current_page_chars("กกกไห", 4) == "ไห"


def test_arabic_and_devanagari_marks_end_a_sentence():
    assert current_page("أين محطة القطار؟ لا أعرف", 9) == "لا أعرف"
    assert current_page("मैं नहीं जानता। धन्यवाद", 9) == "धन्यवाद"
    assert page_key("أين محطة القطار؟ لا", 9) == (2, 0)
