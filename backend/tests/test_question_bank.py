"""Integrity & mathematical verification test for all 36 seeded math questions."""

import re
from fractions import Fraction

from app.database.seed import CONCEPTS_DATA, MISCONCEPTIONS_DATA, QUESTIONS_DATA


def test_question_bank_size_and_structure():
    assert len(CONCEPTS_DATA) == 6
    assert len(QUESTIONS_DATA) >= 30
    concept_codes = {c["code"] for c in CONCEPTS_DATA}
    misc_codes = {m["code"] for m in MISCONCEPTIONS_DATA}

    seen_q_codes = set()
    for q in QUESTIONS_DATA:
        assert q["code"] not in seen_q_codes
        seen_q_codes.add(q["code"])
        assert q["concept_code"] in concept_codes
        assert q["difficulty"] in (1, 2, 3)
        assert 0.0 <= q["p_guess"] < 0.5
        assert 0.0 <= q["p_slip"] < 0.5
        assert q["p_guess"] + q["p_slip"] < 1.0

        options = q["options"]
        assert len(options) == 4
        correct_opts = [o for o in options if o[2] is True]
        assert len(correct_opts) == 1, f"{q['code']} must have exactly one correct option"

        option_texts = [o[1] for o in options]
        assert len(set(option_texts)) == 4, f"{q['code']} has duplicate option text"

        for label, text, is_correct, misc_code, feedback in options:
            assert label in ("A", "B", "C", "D")
            if is_correct:
                assert misc_code is None
            else:
                assert misc_code in misc_codes, f"Unknown misconception {misc_code} in {q['code']}"


def test_every_question_answer_is_mathematically_correct():
    """Programmatically verify arithmetic & algebra answers for all 36 questions."""
    for q in QUESTIONS_DATA:
        prompt = q["prompt"]
        correct_text = next(o[1] for o in q["options"] if o[2] is True)

        if q["concept_code"] == "FRAC_ADD":
            m = re.search(r"(\d+/\d+)\s*\+\s*(\d+/\d+)", prompt)
            assert m, f"Could not parse FRAC_ADD prompt: {prompt}"
            expected = Fraction(m.group(1)) + Fraction(m.group(2))
            assert Fraction(correct_text) == expected, f"{q['code']}: {correct_text} != {expected}"

        elif q["concept_code"] == "FRAC_SUB":
            m = re.search(r"(\d+/\d+)\s*-\s*(\d+/\d+)", prompt)
            assert m, f"Could not parse FRAC_SUB prompt: {prompt}"
            expected = Fraction(m.group(1)) - Fraction(m.group(2))
            assert Fraction(correct_text) == expected, f"{q['code']}: {correct_text} != {expected}"

        elif q["concept_code"] == "MULT":
            m = re.search(r"(\d+)\s*×\s*(\d+)", prompt)
            assert m, f"Could not parse MULT prompt: {prompt}"
            expected = int(m.group(1)) * int(m.group(2))
            assert int(correct_text) == expected, f"{q['code']}: {correct_text} != {expected}"

        elif q["concept_code"] == "DIV":
            m = re.search(r"(\d+)\s*÷\s*(\d+)", prompt)
            assert m, f"Could not parse DIV prompt: {prompt}"
            expected = Fraction(int(m.group(1)), int(m.group(2)))
            assert Fraction(correct_text) == expected, f"{q['code']}: {correct_text} != {expected}"

        elif q["concept_code"] == "FRAC_QTY":
            if "48 students" in prompt:
                expected = Fraction(5, 8) * 48
            else:
                m = re.search(r"(\d+/\d+)\s+of\s+(\d+)", prompt)
                assert m, f"Could not parse FRAC_QTY prompt: {prompt}"
                expected = Fraction(m.group(1)) * int(m.group(2))
            assert Fraction(correct_text) == expected, f"{q['code']}: {correct_text} != {expected}"

        elif q["concept_code"] == "BASIC_ALG":
            x = Fraction(correct_text)
            eq = prompt.split(":")[1].strip()
            lhs, rhs = [side.strip() for side in eq.split("=")]
            rhs_val = Fraction(rhs)
            # Parse ax + b, ax - b, x + b, x - b, or ax
            m_full = re.fullmatch(r"(\d*)x\s*([+-])\s*(\d+)", lhs)
            m_coef = re.fullmatch(r"(\d+)x", lhs)
            if m_full:
                a = int(m_full.group(1)) if m_full.group(1) else 1
                sign = 1 if m_full.group(2) == "+" else -1
                b = int(m_full.group(3))
                assert a * x + sign * b == rhs_val, f"{q['code']} failed substitution"
            elif m_coef:
                a = int(m_coef.group(1))
                assert a * x == rhs_val, f"{q['code']} failed substitution"
            else:
                raise AssertionError(f"Unparsed algebra equation: {lhs}")


def test_multi_subject_seed_integrity():
    from app.database.seed_multi_subject import (
        EXTRA_CONCEPTS_DATA,
        EXTRA_MISCONCEPTIONS_DATA,
        EXTRA_QUESTIONS_DATA,
        MATH_CONCEPT_TOPIC_MAP,
        SUBJECTS_DATA,
        TOPICS_DATA,
    )

    assert len(SUBJECTS_DATA) == 5
    subject_codes = {s["code"] for s in SUBJECTS_DATA}
    assert subject_codes == {"MATH", "SCI", "ENG", "SOC", "CS"}

    topic_codes = {t["code"] for t in TOPICS_DATA}
    for t in TOPICS_DATA:
        assert t["subject_code"] in subject_codes
    for t_code in MATH_CONCEPT_TOPIC_MAP.values():
        assert t_code in topic_codes

    all_concept_codes = {c["code"] for c in CONCEPTS_DATA} | {c["code"] for c in EXTRA_CONCEPTS_DATA}
    for c in EXTRA_CONCEPTS_DATA:
        assert c["subject_code"] in subject_codes
        assert c["topic_code"] in topic_codes
        assert c["p_g"] + c["p_s"] < 1.0

    all_misc_codes = {m["code"] for m in MISCONCEPTIONS_DATA} | {m["code"] for m in EXTRA_MISCONCEPTIONS_DATA}
    for m in EXTRA_MISCONCEPTIONS_DATA:
        assert m["concept_code"] in all_concept_codes

    seen_q_codes = {q["code"] for q in QUESTIONS_DATA}
    for q in EXTRA_QUESTIONS_DATA:
        assert q["code"] not in seen_q_codes
        seen_q_codes.add(q["code"])
        assert q["subject_code"] in subject_codes
        assert q["topic_code"] in topic_codes
        assert q["concept_code"] in all_concept_codes
        assert q["difficulty"] in (1, 2, 3)
        assert len(q["options"]) == 4
        assert sum(1 for o in q["options"] if o[2] is True) == 1
        assert len({o[1] for o in q["options"]}) == 4
        for _, _, is_correct, misc_code, _ in q["options"]:
            if is_correct:
                assert misc_code is None
            else:
                assert misc_code in all_misc_codes
