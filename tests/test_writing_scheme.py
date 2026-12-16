"""Written answers against a mark scheme: weighted points, key terms in a sentence, padding, per-point feedback, metadata.
Made-up rubric lines only."""
from lifeos import writing

LINE = ("flute | 10 | Explain how a reed works and how to keep it. | vibration=4: vibrates, oscillates; moisture=3: wet, soak; "
        "storage=3: case, dry place | L: fl-02 | model: The reed vibrates against the mouthpiece. Soak it before playing. "
        "Keep it in a case. | src: flute-paper-01#15")


def _task():
    return writing.parse(LINE)[0]


def test_metadata_fields_are_read_and_not_taken_as_concepts():
    t = _task()
    assert [c["label"] for c in t["concepts"]] == ["vibration", "moisture", "storage"]
    assert [c["weight"] for c in t["concepts"]] == [4, 3, 3]
    assert t["lesson"] == "fl-02" and t["src"] == "flute-paper-01#15" and t["model"].startswith("The reed vibrates")


def test_points_follow_the_weights_of_the_scheme():
    got, hit, missing = writing.mark(_task(), "The thin reed vibrates against the mouthpiece when you blow. Soak the reed until it is wet.")
    assert hit == ["vibration", "moisture"] and missing == ["storage"] and got == 7


def test_a_key_term_outside_a_sentence_earns_nothing():
    bare = "- vibrates\n- soak\n- case"
    assert writing.mark(_task(), bare)[0] == 0
    detail = writing.mark_detail(_task(), bare)
    assert any("not in a full sentence" in line for line in detail["lines"])


def test_padding_and_repeated_sentences_do_not_pay():
    good = "The reed vibrates against the mouthpiece when you blow. Soak the reed in water so it is wet. Keep the reed in a case."
    filler = " I really like music and practise every day with my friends at school." * 12
    assert writing.mark(_task(), good)[0] == 10
    padded = writing.mark_detail(_task(), good + filler)
    assert padded["earned"] < 10 and any("padding" in line for line in padded["lines"])
    repeated = writing.mark_detail(_task(), "The reed vibrates against the mouthpiece when you blow. " * 6)
    assert repeated["earned"] == 3 and any("padding" in line for line in repeated["lines"])


def test_feedback_names_each_point_with_its_marks_and_a_hint():
    detail = writing.mark_detail(_task(), "The reed vibrates against the mouthpiece when you blow.")
    text = "\n".join(detail["lines"])
    assert "✓ vibration 4/4" in text and "✗ moisture 0/3" in text and "wet" in text
    assert writing.report(_task(), "The reed vibrates against the mouthpiece when you blow.").startswith("4/10")


def test_old_rubric_lines_keep_equal_shares():
    t = writing.parse("db | 6 | Explain WHERE. | rows: single rows; groups: group by")[0]
    assert [c["weight"] for c in t["concepts"]] == [1, 1] and t["lesson"] is None and t["model"] == ""
    assert writing.mark(t, "WHERE filters single rows before any grouping happens.")[0] == 3


def test_numbers_with_thousands_commas_match_plain_keywords():
    t = writing.parse("flute | 2 | Compute the reserve. | amount: 13500")[0]
    assert writing.mark(t, "The contingency reserve is 13,500 EUR in total.")[0] == 2
    assert writing.mark(t, "The contingency reserve is 13500 EUR in total.")[0] == 2
    assert writing.mark(t, "The contingency reserve is 1,350 EUR in total.")[0] == 0


def test_a_numeric_point_needs_the_number_not_the_word():
    t = writing.parse("flute | 2 | Compute the MTBF. | mtbf: 16.5")[0]
    assert writing.mark(t, "The MTBF is the operational time divided by failures, about 18 h.")[0] == 0
    assert writing.mark(t, "The MTBF is 66 divided by 4, which is 16.5 h.")[0] == 2
