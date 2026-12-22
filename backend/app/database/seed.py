"""Idempotent database seed script for PS-4 Intelligent Learning System.

Seeds:
  - 6 core mathematics concepts with validated BKT parameters
  - 18 misconception tags linked to concepts
  - 36 mathematically verified multiple-choice questions (6 per concept)
  - Optional development teacher and student accounts ONLY when password env vars are provided
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.seed_multi_subject import (
    EXTRA_CONCEPTS_DATA,
    EXTRA_MISCONCEPTIONS_DATA,
    EXTRA_QUESTIONS_DATA,
    MATH_CONCEPT_TOPIC_MAP,
    SUBJECTS_DATA,
    TOPICS_DATA,
)
from app.database.session import SessionLocal
from app.models.assessment import StudentMastery
from app.models.curriculum import AnswerOption, Concept, MisconceptionTag, Question, Subject, Topic
from app.models.user import Student, Teacher, User, UserRole
from app.services.security import hash_password

CONCEPTS_DATA = [
    {
        "code": "FRAC_ADD",
        "name": "Fraction Addition",
        "description": "Adding fractions with like and unlike denominators using equivalent fractions.",
        "p_l0": 0.35,
        "p_t": 0.14,
        "p_g": 0.20,
        "p_s": 0.08,
        "display_order": 1,
    },
    {
        "code": "FRAC_SUB",
        "name": "Fraction Subtraction",
        "description": "Subtracting fractions with unlike denominators by finding a common denominator.",
        "p_l0": 0.32,
        "p_t": 0.14,
        "p_g": 0.20,
        "p_s": 0.09,
        "display_order": 2,
    },
    {
        "code": "MULT",
        "name": "Multiplication",
        "description": "Multi-digit whole number multiplication using place value and regrouping.",
        "p_l0": 0.44,
        "p_t": 0.15,
        "p_g": 0.18,
        "p_s": 0.07,
        "display_order": 3,
    },
    {
        "code": "DIV",
        "name": "Division",
        "description": "Whole number division including zero placeholders and multi-digit quotients.",
        "p_l0": 0.38,
        "p_t": 0.14,
        "p_g": 0.19,
        "p_s": 0.08,
        "display_order": 4,
    },
    {
        "code": "FRAC_QTY",
        "name": "Fractions of Quantities",
        "description": "Calculating a fractional part of a whole quantity using division and multiplication.",
        "p_l0": 0.30,
        "p_t": 0.14,
        "p_g": 0.20,
        "p_s": 0.09,
        "display_order": 5,
    },
    {
        "code": "BASIC_ALG",
        "name": "Basic Algebra",
        "description": "Solving one-step and two-step linear equations using inverse operations.",
        "p_l0": 0.33,
        "p_t": 0.15,
        "p_g": 0.18,
        "p_s": 0.09,
        "display_order": 6,
    },
]

MISCONCEPTIONS_DATA = [
    # Fraction Addition
    {
        "code": "FA_ADD_NUM_DEN",
        "concept_code": "FRAC_ADD",
        "name": "Adds numerators and denominators directly",
        "description": "Treats numerator and denominator as separate whole numbers and adds across.",
        "remediation_hint": "Use fraction strips or a common denominator before adding only the numerators.",
    },
    {
        "code": "FA_NO_SCALE_NUM",
        "concept_code": "FRAC_ADD",
        "name": "Finds common denominator without scaling numerators",
        "description": "Changes the denominator to a common multiple but forgets to multiply the numerator by the same factor.",
        "remediation_hint": "Practice rewriting each fraction as an equivalent fraction before adding.",
    },
    {
        "code": "FA_MULTIPLIED_INSTEAD",
        "concept_code": "FRAC_ADD",
        "name": "Multiplies fractions instead of adding",
        "description": "Applies the fraction multiplication rule (multiply top and bottom) to an addition problem.",
        "remediation_hint": "Highlight the operation symbol first and contrast addition with multiplication rules.",
    },
    # Fraction Subtraction
    {
        "code": "FS_SUB_NUM_DEN",
        "concept_code": "FRAC_SUB",
        "name": "Subtracts numerators and denominators directly",
        "description": "Subtracts top from top and bottom from bottom without finding a common denominator.",
        "remediation_hint": "Convert both fractions to the same denominator, then subtract only the numerators.",
    },
    {
        "code": "FS_NO_SCALE_NUM",
        "concept_code": "FRAC_SUB",
        "name": "Finds common denominator without scaling numerators",
        "description": "Replaces the denominator with a common multiple without adjusting the numerators proportionally.",
        "remediation_hint": "Check that each rewritten fraction equals the original value before subtracting.",
    },
    {
        "code": "FS_WRONG_OP",
        "concept_code": "FRAC_SUB",
        "name": "Applies wrong operation on fractions",
        "description": "Adds or multiplies the fractions instead of subtracting them.",
        "remediation_hint": "Circle the minus sign and estimate whether the result should be smaller than the first fraction.",
    },
    # Multiplication
    {
        "code": "MULT_CARRY_ERROR",
        "concept_code": "MULT",
        "name": "Regrouping or carry error",
        "description": "Drops or misapplies the carried tens digit during multiplication.",
        "remediation_hint": "Use partial products or write the carried digit clearly above the next column.",
    },
    {
        "code": "MULT_PLACE_VALUE",
        "concept_code": "MULT",
        "name": "Omits tens place value shift",
        "description": "Multiplies by the tens digit as if it were ones, forgetting the placeholder zero.",
        "remediation_hint": "Use an area model to separate tens and ones partial products explicitly.",
    },
    {
        "code": "MULT_PARTIAL_ONLY",
        "concept_code": "MULT",
        "name": "Multiplies tens-by-tens and ones-by-ones only",
        "description": "Omits the cross partial products in two-digit by two-digit multiplication.",
        "remediation_hint": "Draw a 2x2 box (area model) so all four partial products are included.",
    },
    # Division
    {
        "code": "DIV_ZERO_PLACEHOLDER",
        "concept_code": "DIV",
        "name": "Omits internal zero placeholder in quotient",
        "description": "Skips writing 0 in the tens place when a partial dividend is smaller than the divisor.",
        "remediation_hint": "Estimate the quotient magnitude first and multiply back to check every answer.",
    },
    {
        "code": "DIV_SUBTRACT_INSTEAD",
        "concept_code": "DIV",
        "name": "Subtracts instead of dividing",
        "description": "Computes dividend minus divisor rather than finding equal groups.",
        "remediation_hint": "Frame division as equal sharing or repeated subtraction count, not one subtraction.",
    },
    {
        "code": "DIV_DIGIT_REVERSAL",
        "concept_code": "DIV",
        "name": "Reverses or misplaces quotient digits",
        "description": "Obtains the right digits in the wrong place value order or swaps tens and ones.",
        "remediation_hint": "Check every quotient by multiplying quotient x divisor to verify it equals the dividend.",
    },
    # Fractions of Quantities
    {
        "code": "FQ_DIV_ONLY",
        "concept_code": "FRAC_QTY",
        "name": "Finds unit fraction only (forgets numerator)",
        "description": "Divides the quantity by the denominator but forgets to multiply by the numerator.",
        "remediation_hint": "Follow two steps: divide by the denominator (1 part), then multiply by the numerator.",
    },
    {
        "code": "FQ_INVERT_OR_COMP",
        "concept_code": "FRAC_QTY",
        "name": "Inverts fraction or calculates complement",
        "description": "Finds the remaining fraction instead of the requested part, or swaps numerator and denominator.",
        "remediation_hint": "Underline the exact part asked for and verify the answer is smaller than the whole when the fraction < 1.",
    },
    {
        "code": "FQ_WRONG_SCALING",
        "concept_code": "FRAC_QTY",
        "name": "Incorrect scaling of whole quantity",
        "description": "Multiplies the wrong pair of numbers instead of multiplying the unit fraction by the numerator.",
        "remediation_hint": "Draw a bar model divided into equal denominator-sized pieces to visualize the target parts.",
    },
    # Basic Algebra
    {
        "code": "ALG_INVERSE_SIGN",
        "concept_code": "BASIC_ALG",
        "name": "Uses same operation instead of inverse",
        "description": "Adds when subtracting is needed (or subtracts when adding is needed) while isolating x.",
        "remediation_hint": "Always verify by substituting your answer back into the original equation.",
    },
    {
        "code": "ALG_INCOMPLETE_SOLVE",
        "concept_code": "BASIC_ALG",
        "name": "Stops after one step or ignores coefficient",
        "description": "Performs only one inverse operation in a two-step equation, leaving x unisolated.",
        "remediation_hint": "Check that the variable x stands completely alone with coefficient 1.",
    },
    {
        "code": "ALG_ORDER_ERROR",
        "concept_code": "BASIC_ALG",
        "name": "Reverses inverse operation order or applies wrong op",
        "description": "Divides before undoing addition/subtraction or uses the wrong inverse operation on the coefficient.",
        "remediation_hint": "Undo addition/subtraction first, then undo multiplication/division, and substitute to check.",
    },
]

# 36 carefully verified mathematics questions (6 per concept)
QUESTIONS_DATA = [
    # ---- FRACTION ADDITION (6) ----
    {
        "code": "FA_01",
        "concept_code": "FRAC_ADD",
        "prompt": "What is 1/2 + 1/3?",
        "difficulty": 1,
        "p_guess": 0.22,
        "p_slip": 0.06,
        "explanation": "Use common denominator 6: 1/2 = 3/6 and 1/3 = 2/6, so 3/6 + 2/6 = 5/6.",
        "options": [
            ("A", "5/6", True, None, "Correct! Converting to sixths gives 3/6 + 2/6 = 5/6."),
            ("B", "2/5", False, "FA_ADD_NUM_DEN", "It looks like numerators and denominators were added across. Find a common denominator first."),
            ("C", "1/6", False, "FA_MULTIPLIED_INSTEAD", "1/6 is the product (1/2 × 1/3), not the sum."),
            ("D", "2/6", False, "FA_NO_SCALE_NUM", "Denominator 6 works, but 1/2 must be scaled to 3/6 and 1/3 to 2/6."),
        ],
    },
    {
        "code": "FA_02",
        "concept_code": "FRAC_ADD",
        "prompt": "What is 1/4 + 1/2?",
        "difficulty": 1,
        "p_guess": 0.22,
        "p_slip": 0.06,
        "explanation": "Rewrite 1/2 as 2/4. Then 1/4 + 2/4 = 3/4.",
        "options": [
            ("A", "2/6", False, "FA_ADD_NUM_DEN", "Remember not to add denominators directly; find a common denominator."),
            ("B", "3/4", True, None, "Correct! 1/2 equals 2/4, and 1/4 + 2/4 = 3/4."),
            ("C", "2/4", False, "FA_NO_SCALE_NUM", "1/2 needs to be rewritten as 2/4 before adding."),
            ("D", "1/8", False, "FA_MULTIPLIED_INSTEAD", "1/8 is 1/4 × 1/2, not the sum."),
        ],
    },
    {
        "code": "FA_03",
        "concept_code": "FRAC_ADD",
        "prompt": "Calculate 2/3 + 1/6.",
        "difficulty": 2,
        "p_guess": 0.18,
        "p_slip": 0.08,
        "explanation": "Convert 2/3 to 4/6. Then 4/6 + 1/6 = 5/6.",
        "options": [
            ("A", "3/9", False, "FA_ADD_NUM_DEN", "Do not add numerators and denominators separately."),
            ("B", "3/6", False, "FA_NO_SCALE_NUM", "When changing 3 to 6, multiply the numerator 2 by 2 as well to get 4/6."),
            ("C", "5/6", True, None, "Correct! 2/3 = 4/6, so 4/6 + 1/6 = 5/6."),
            ("D", "2/18", False, "FA_MULTIPLIED_INSTEAD", "2/18 is the product, not the sum."),
        ],
    },
    {
        "code": "FA_04",
        "concept_code": "FRAC_ADD",
        "prompt": "What is 3/4 + 1/5?",
        "difficulty": 2,
        "p_guess": 0.16,
        "p_slip": 0.09,
        "explanation": "Common denominator is 20: 3/4 = 15/20 and 1/5 = 4/20, so 15/20 + 4/20 = 19/20.",
        "options": [
            ("A", "4/9", False, "FA_ADD_NUM_DEN", "Adding tops and bottoms gives 4/9, which is smaller than 3/4 alone."),
            ("B", "4/20", False, "FA_NO_SCALE_NUM", "Good common denominator (20), but both numerators must be scaled too."),
            ("C", "3/20", False, "FA_MULTIPLIED_INSTEAD", "3/20 is 3/4 × 1/5, not addition."),
            ("D", "19/20", True, None, "Correct! 15/20 + 4/20 = 19/20."),
        ],
    },
    {
        "code": "FA_05",
        "concept_code": "FRAC_ADD",
        "prompt": "Find the sum of 2/5 + 3/4.",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.10,
        "explanation": "Common denominator is 20: 2/5 = 8/20 and 3/4 = 15/20. Adding gives 23/20.",
        "options": [
            ("A", "5/9", False, "FA_ADD_NUM_DEN", "Convert both fractions to twentieths rather than adding across."),
            ("B", "23/20", True, None, "Correct! 8/20 + 15/20 = 23/20 (or 1 3/20)."),
            ("C", "5/20", False, "FA_NO_SCALE_NUM", "Both numerators must be multiplied when converting to denominator 20."),
            ("D", "6/20", False, "FA_MULTIPLIED_INSTEAD", "6/20 is the product (2/5 × 3/4), not the sum."),
        ],
    },
    {
        "code": "FA_06",
        "concept_code": "FRAC_ADD",
        "prompt": "Calculate 5/6 + 1/4.",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.11,
        "explanation": "Least common denominator is 12: 5/6 = 10/12 and 1/4 = 3/12, giving 13/12.",
        "options": [
            ("A", "6/10", False, "FA_ADD_NUM_DEN", "6/10 is less than 5/6, which shows denominators cannot be added across."),
            ("B", "6/12", False, "FA_NO_SCALE_NUM", "After choosing denominator 12, scale 5/6 to 10/12 and 1/4 to 3/12."),
            ("C", "5/24", False, "FA_MULTIPLIED_INSTEAD", "5/24 is the product of 5/6 and 1/4."),
            ("D", "13/12", True, None, "Correct! 10/12 + 3/12 = 13/12 (or 1 1/12)."),
        ],
    },
    # ---- FRACTION SUBTRACTION (6) ----
    {
        "code": "FS_01",
        "concept_code": "FRAC_SUB",
        "prompt": "What is 3/4 - 1/2?",
        "difficulty": 1,
        "p_guess": 0.22,
        "p_slip": 0.07,
        "explanation": "Rewrite 1/2 as 2/4. Then 3/4 - 2/4 = 1/4.",
        "options": [
            ("A", "1/4", True, None, "Correct! 3/4 - 2/4 = 1/4."),
            ("B", "2/2", False, "FS_SUB_NUM_DEN", "Subtracting denominators directly gives 2/2 (=1), which is larger than 3/4."),
            ("C", "2/4", False, "FS_NO_SCALE_NUM", "Remember to convert 1/2 to 2/4 before subtracting."),
            ("D", "3/8", False, "FS_WRONG_OP", "3/8 is 3/4 × 1/2 rather than subtraction."),
        ],
    },
    {
        "code": "FS_02",
        "concept_code": "FRAC_SUB",
        "prompt": "What is 5/6 - 1/3?",
        "difficulty": 1,
        "p_guess": 0.21,
        "p_slip": 0.07,
        "explanation": "Rewrite 1/3 as 2/6. Then 5/6 - 2/6 = 3/6 = 1/2.",
        "options": [
            ("A", "4/3", False, "FS_SUB_NUM_DEN", "Do not subtract numerators and denominators independently."),
            ("B", "4/6", False, "FS_NO_SCALE_NUM", "Scale 1/3 to 2/6 before subtracting from 5/6."),
            ("C", "1/2", True, None, "Correct! 5/6 - 2/6 = 3/6, which simplifies to 1/2."),
            ("D", "5/18", False, "FS_WRONG_OP", "5/18 is the product, not the difference."),
        ],
    },
    {
        "code": "FS_03",
        "concept_code": "FRAC_SUB",
        "prompt": "Calculate 2/3 - 1/4.",
        "difficulty": 2,
        "p_guess": 0.18,
        "p_slip": 0.09,
        "explanation": "Common denominator 12: 2/3 = 8/12 and 1/4 = 3/12. So 8/12 - 3/12 = 5/12.",
        "options": [
            ("A", "1/1", False, "FS_SUB_NUM_DEN", "Subtracting tops and bottoms gives 1, which is too large."),
            ("B", "5/12", True, None, "Correct! 8/12 - 3/12 = 5/12."),
            ("C", "1/12", False, "FS_NO_SCALE_NUM", "Good common denominator (12), but scale both numerators first."),
            ("D", "11/12", False, "FS_WRONG_OP", "11/12 is the sum (8/12 + 3/12), not the difference."),
        ],
    },
    {
        "code": "FS_04",
        "concept_code": "FRAC_SUB",
        "prompt": "What is 7/8 - 1/2?",
        "difficulty": 2,
        "p_guess": 0.18,
        "p_slip": 0.09,
        "explanation": "Convert 1/2 to 4/8. Then 7/8 - 4/8 = 3/8.",
        "options": [
            ("A", "6/6", False, "FS_SUB_NUM_DEN", "Subtracting denominators across gives 6/6 (=1). Use common denominator 8."),
            ("B", "6/8", False, "FS_NO_SCALE_NUM", "1/2 must be scaled to 4/8 before subtracting."),
            ("C", "7/16", False, "FS_WRONG_OP", "7/16 is 7/8 × 1/2, not subtraction."),
            ("D", "3/8", True, None, "Correct! 7/8 - 4/8 = 3/8."),
        ],
    },
    {
        "code": "FS_05",
        "concept_code": "FRAC_SUB",
        "prompt": "Calculate 5/6 - 3/4.",
        "difficulty": 3,
        "p_guess": 0.15,
        "p_slip": 0.10,
        "explanation": "Least common denominator is 12: 5/6 = 10/12 and 3/4 = 9/12. So 10/12 - 9/12 = 1/12.",
        "options": [
            ("A", "1/12", True, None, "Correct! 10/12 - 9/12 = 1/12."),
            ("B", "2/2", False, "FS_SUB_NUM_DEN", "Avoid subtracting numerators and denominators independently."),
            ("C", "2/12", False, "FS_NO_SCALE_NUM", "Convert 5/6 to 10/12 and 3/4 to 9/12 before subtracting."),
            ("D", "19/12", False, "FS_WRONG_OP", "19/12 is the sum (10/12 + 9/12), not the difference."),
        ],
    },
    {
        "code": "FS_06",
        "concept_code": "FRAC_SUB",
        "prompt": "Find 5/8 - 1/3.",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.11,
        "explanation": "Common denominator 24: 5/8 = 15/24 and 1/3 = 8/24. Subtracting gives 7/24.",
        "options": [
            ("A", "4/5", False, "FS_SUB_NUM_DEN", "4/5 is larger than 5/8! Find a common denominator before subtracting."),
            ("B", "4/24", False, "FS_NO_SCALE_NUM", "Remember to scale the numerators to match denominator 24."),
            ("C", "7/24", True, None, "Correct! 15/24 - 8/24 = 7/24."),
            ("D", "23/24", False, "FS_WRONG_OP", "23/24 is the sum (15/24 + 8/24), not the difference."),
        ],
    },
    # ---- MULTIPLICATION (6) ----
    {
        "code": "M_01",
        "concept_code": "MULT",
        "prompt": "What is 14 × 6?",
        "difficulty": 1,
        "p_guess": 0.20,
        "p_slip": 0.05,
        "explanation": "10 × 6 = 60 and 4 × 6 = 24. Adding gives 60 + 24 = 84.",
        "options": [
            ("A", "84", True, None, "Correct! 14 × 6 = 84."),
            ("B", "64", False, "MULT_CARRY_ERROR", "Check the carried 2 tens from 4 × 6 = 24."),
            ("C", "624", False, "MULT_PLACE_VALUE", "24 should be regrouped into tens and ones, not concatenated next to 6."),
            ("D", "74", False, "MULT_CARRY_ERROR", "You may have carried 1 instead of 2 from 4 × 6 = 24."),
        ],
    },
    {
        "code": "M_02",
        "concept_code": "MULT",
        "prompt": "Calculate 23 × 4.",
        "difficulty": 1,
        "p_guess": 0.20,
        "p_slip": 0.05,
        "explanation": "20 × 4 = 80 and 3 × 4 = 12. Adding gives 80 + 12 = 92.",
        "options": [
            ("A", "82", False, "MULT_CARRY_ERROR", "Do not forget to add the carried 1 ten from 3 × 4 = 12."),
            ("B", "92", True, None, "Correct! 23 × 4 = 92."),
            ("C", "812", False, "MULT_PLACE_VALUE", "Regroup 12 ones into 1 ten and 2 ones before combining with 8 tens."),
            ("D", "102", False, "MULT_CARRY_ERROR", "Check the tens addition: 80 + 12 = 92."),
        ],
    },
    {
        "code": "M_03",
        "concept_code": "MULT",
        "prompt": "What is 15 × 12?",
        "difficulty": 2,
        "p_guess": 0.16,
        "p_slip": 0.07,
        "explanation": "15 × 10 = 150 and 15 × 2 = 30. Adding gives 180.",
        "options": [
            ("A", "45", False, "MULT_PLACE_VALUE", "The '1' in 12 represents 10, so 15 × 10 = 150, not 15."),
            ("B", "110", False, "MULT_PARTIAL_ONLY", "Make sure to include all four partial products (cross terms 10×2 and 5×10)."),
            ("C", "180", True, None, "Correct! 15 × 10 + 15 × 2 = 150 + 30 = 180."),
            ("D", "170", False, "MULT_CARRY_ERROR", "Check the carried tens when adding 150 and 30."),
        ],
    },
    {
        "code": "M_04",
        "concept_code": "MULT",
        "prompt": "Calculate 24 × 13.",
        "difficulty": 2,
        "p_guess": 0.15,
        "p_slip": 0.08,
        "explanation": "24 × 10 = 240 and 24 × 3 = 72. Adding gives 312.",
        "options": [
            ("A", "96", False, "MULT_PLACE_VALUE", "Shift 24 × 1 left one place to represent 24 × 10 = 240."),
            ("B", "212", False, "MULT_PARTIAL_ONLY", "Don't miss the cross partial products (20×3 and 4×10)."),
            ("C", "292", False, "MULT_CARRY_ERROR", "Check the regrouping in 240 + 72 = 312."),
            ("D", "312", True, None, "Correct! 240 + 72 = 312."),
        ],
    },
    {
        "code": "M_05",
        "concept_code": "MULT",
        "prompt": "What is 36 × 25?",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.09,
        "explanation": "36 × 20 = 720 and 36 × 5 = 180. Adding gives 720 + 180 = 900.",
        "options": [
            ("A", "252", False, "MULT_PLACE_VALUE", "Remember the '2' in 25 represents 20 (36 × 20 = 720)."),
            ("B", "900", True, None, "Correct! 720 + 180 = 900."),
            ("C", "630", False, "MULT_PARTIAL_ONLY", "Include all four partial products when multiplying two-digit numbers."),
            ("D", "800", False, "MULT_CARRY_ERROR", "720 + 180 regrouped carries 1 hundred to make 900."),
        ],
    },
    {
        "code": "M_06",
        "concept_code": "MULT",
        "prompt": "Calculate 47 × 32.",
        "difficulty": 3,
        "p_guess": 0.12,
        "p_slip": 0.10,
        "explanation": "47 × 30 = 1410 and 47 × 2 = 94. Adding gives 1504.",
        "options": [
            ("A", "235", False, "MULT_PLACE_VALUE", "Shift the partial product for 3 tens to 1410."),
            ("B", "1214", False, "MULT_PARTIAL_ONLY", "Include the cross terms 40×2 and 7×30 in the sum."),
            ("C", "1404", False, "MULT_CARRY_ERROR", "1410 + 94 regroups 10 tens into 1 hundred, giving 1504."),
            ("D", "1504", True, None, "Correct! 1410 + 94 = 1504."),
        ],
    },
    # ---- DIVISION (6) ----
    {
        "code": "D_01",
        "concept_code": "DIV",
        "prompt": "What is 84 ÷ 4?",
        "difficulty": 1,
        "p_guess": 0.21,
        "p_slip": 0.06,
        "explanation": "80 ÷ 4 = 20 and 4 ÷ 4 = 1. Together 20 + 1 = 21.",
        "options": [
            ("A", "21", True, None, "Correct! 21 × 4 = 84."),
            ("B", "12", False, "DIV_DIGIT_REVERSAL", "Check by multiplying: 12 × 4 = 48, not 84."),
            ("C", "80", False, "DIV_SUBTRACT_INSTEAD", "80 is 84 - 4. Division splits 84 into 4 equal groups."),
            ("D", "20", False, "DIV_ZERO_PLACEHOLDER", "Remember to divide the ones digit: 4 ÷ 4 = 1."),
        ],
    },
    {
        "code": "D_02",
        "concept_code": "DIV",
        "prompt": "Calculate 96 ÷ 8.",
        "difficulty": 1,
        "p_guess": 0.21,
        "p_slip": 0.06,
        "explanation": "80 ÷ 8 = 10 and 16 ÷ 8 = 2. Together 10 + 2 = 12.",
        "options": [
            ("A", "88", False, "DIV_SUBTRACT_INSTEAD", "88 is 96 - 8 rather than dividing into 8 equal parts."),
            ("B", "12", True, None, "Correct! 12 × 8 = 96."),
            ("C", "21", False, "DIV_DIGIT_REVERSAL", "Check by multiplying: 21 × 8 = 168."),
            ("D", "11", False, "DIV_ZERO_PLACEHOLDER", "After 80 ÷ 8 = 10, 16 remains and 16 ÷ 8 = 2."),
        ],
    },
    {
        "code": "D_03",
        "concept_code": "DIV",
        "prompt": "What is 105 ÷ 5?",
        "difficulty": 2,
        "p_guess": 0.18,
        "p_slip": 0.08,
        "explanation": "100 ÷ 5 = 20 and 5 ÷ 5 = 1. Together 20 + 1 = 21.",
        "options": [
            ("A", "100", False, "DIV_SUBTRACT_INSTEAD", "Division asks how many groups of 5 fit into 105."),
            ("B", "12", False, "DIV_DIGIT_REVERSAL", "Check: 12 × 5 = 60, much smaller than 105."),
            ("C", "201", False, "DIV_ZERO_PLACEHOLDER", "Check magnitude: 201 × 5 = 1005, ten times too large in the hundreds."),
            ("D", "21", True, None, "Correct! 21 × 5 = 105."),
        ],
    },
    {
        "code": "D_04",
        "concept_code": "DIV",
        "prompt": "Calculate 312 ÷ 3.",
        "difficulty": 2,
        "p_guess": 0.16,
        "p_slip": 0.09,
        "explanation": "300 ÷ 3 = 100, 1 ten is smaller than 3 so write 0 in the tens place, and 12 ÷ 3 = 4. Result: 104.",
        "options": [
            ("A", "14", False, "DIV_ZERO_PLACEHOLDER", "A zero placeholder is needed in the tens place: 14 × 3 = 42, not 312."),
            ("B", "140", False, "DIV_DIGIT_REVERSAL", "140 × 3 = 420. The 4 belongs in the ones place."),
            ("C", "104", True, None, "Correct! 104 × 3 = 312."),
            ("D", "309", False, "DIV_SUBTRACT_INSTEAD", "309 is 312 - 3, not 312 ÷ 3."),
        ],
    },
    {
        "code": "D_05",
        "concept_code": "DIV",
        "prompt": "What is 424 ÷ 4?",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.10,
        "explanation": "400 ÷ 4 = 100, 2 tens cannot make a group of 4 so place 0, then 24 ÷ 4 = 6. Result: 106.",
        "options": [
            ("A", "16", False, "DIV_ZERO_PLACEHOLDER", "Check by multiplying: 16 × 4 = 64. Keep the 0 in the tens place."),
            ("B", "106", True, None, "Correct! 106 × 4 = 424."),
            ("C", "160", False, "DIV_DIGIT_REVERSAL", "160 × 4 = 640. The 6 is in the ones place."),
            ("D", "420", False, "DIV_SUBTRACT_INSTEAD", "420 is 424 - 4 rather than division."),
        ],
    },
    {
        "code": "D_06",
        "concept_code": "DIV",
        "prompt": "Calculate 735 ÷ 7.",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.10,
        "explanation": "700 ÷ 7 = 100, 3 tens < 7 so write 0 in the tens place, and 35 ÷ 7 = 5. Result: 105.",
        "options": [
            ("A", "15", False, "DIV_ZERO_PLACEHOLDER", "Remember the zero in the tens place: 15 × 7 = 105, not 735."),
            ("B", "150", False, "DIV_DIGIT_REVERSAL", "150 × 7 = 1050. Place the 5 in the ones column."),
            ("C", "728", False, "DIV_SUBTRACT_INSTEAD", "728 is 735 - 7, not 735 ÷ 7."),
            ("D", "105", True, None, "Correct! 105 × 7 = 735."),
        ],
    },
    # ---- FRACTIONS OF QUANTITIES (6) ----
    {
        "code": "FQ_01",
        "concept_code": "FRAC_QTY",
        "prompt": "What is 2/3 of 18?",
        "difficulty": 1,
        "p_guess": 0.22,
        "p_slip": 0.07,
        "explanation": "First find 1/3 of 18 = 18 ÷ 3 = 6. Then multiply by 2: 6 × 2 = 12.",
        "options": [
            ("A", "6", False, "FQ_DIV_ONLY", "6 is 1/3 of 18. Don't forget to multiply by the numerator 2."),
            ("B", "12", True, None, "Correct! (18 ÷ 3) × 2 = 12."),
            ("C", "27", False, "FQ_INVERT_OR_COMP", "27 is larger than 18; check that you didn't invert 2/3 to 3/2."),
            ("D", "9", False, "FQ_WRONG_SCALING", "9 is 1/2 of 18, not 2/3."),
        ],
    },
    {
        "code": "FQ_02",
        "concept_code": "FRAC_QTY",
        "prompt": "Find 3/4 of 20.",
        "difficulty": 1,
        "p_guess": 0.21,
        "p_slip": 0.07,
        "explanation": "First find 1/4 of 20 = 20 ÷ 4 = 5. Then multiply by 3: 5 × 3 = 15.",
        "options": [
            ("A", "5", False, "FQ_DIV_ONLY", "5 is only 1/4 of 20. Multiply by 3 to get 3/4."),
            ("B", "12", False, "FQ_WRONG_SCALING", "Check the division: 20 ÷ 4 = 5, and 5 × 3 = 15."),
            ("C", "15", True, None, "Correct! (20 ÷ 4) × 3 = 15."),
            ("D", "24", False, "FQ_INVERT_OR_COMP", "3/4 of 20 must be less than 20."),
        ],
    },
    {
        "code": "FQ_03",
        "concept_code": "FRAC_QTY",
        "prompt": "What is 3/5 of 40?",
        "difficulty": 2,
        "p_guess": 0.18,
        "p_slip": 0.09,
        "explanation": "1/5 of 40 = 40 ÷ 5 = 8. Then 3/5 of 40 = 8 × 3 = 24.",
        "options": [
            ("A", "8", False, "FQ_DIV_ONLY", "8 is 1/5 of 40. Multiply by 3 for 3/5."),
            ("B", "16", False, "FQ_INVERT_OR_COMP", "16 is the remaining 2/5 of 40, not 3/5."),
            ("C", "15", False, "FQ_WRONG_SCALING", "3 × 5 = 15 ignores the whole quantity 40."),
            ("D", "24", True, None, "Correct! (40 ÷ 5) × 3 = 24."),
        ],
    },
    {
        "code": "FQ_04",
        "concept_code": "FRAC_QTY",
        "prompt": "Calculate 5/6 of 36.",
        "difficulty": 2,
        "p_guess": 0.17,
        "p_slip": 0.09,
        "explanation": "1/6 of 36 = 36 ÷ 6 = 6. Then 5/6 of 36 = 6 × 5 = 30.",
        "options": [
            ("A", "6", False, "FQ_DIV_ONLY", "6 is 1/6 of 36. Multiply by 5 to find 5/6."),
            ("B", "30", True, None, "Correct! (36 ÷ 6) × 5 = 30."),
            ("C", "25", False, "FQ_WRONG_SCALING", "Check the unit fraction: 36 ÷ 6 = 6, then 6 × 5 = 30."),
            ("D", "43", False, "FQ_INVERT_OR_COMP", "5/6 of 36 must be smaller than 36."),
        ],
    },
    {
        "code": "FQ_05",
        "concept_code": "FRAC_QTY",
        "prompt": "What is 4/7 of 42?",
        "difficulty": 3,
        "p_guess": 0.15,
        "p_slip": 0.10,
        "explanation": "1/7 of 42 = 42 ÷ 7 = 6. Then 4/7 of 42 = 6 × 4 = 24.",
        "options": [
            ("A", "6", False, "FQ_DIV_ONLY", "6 is 1/7 of 42; multiply by 4 to get 4/7."),
            ("B", "18", False, "FQ_INVERT_OR_COMP", "18 is the complementary 3/7 of 42, not 4/7."),
            ("C", "28", False, "FQ_WRONG_SCALING", "Check: 42 ÷ 7 = 6, and 6 × 4 = 24 (not 28)."),
            ("D", "24", True, None, "Correct! (42 ÷ 7) × 4 = 24."),
        ],
    },
    {
        "code": "FQ_06",
        "concept_code": "FRAC_QTY",
        "prompt": "A class has 48 students. 5/8 of them walk to school. How many students walk to school?",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.10,
        "explanation": "1/8 of 48 = 48 ÷ 8 = 6. Then 5/8 of 48 = 6 × 5 = 30 students.",
        "options": [
            ("A", "6", False, "FQ_DIV_ONLY", "6 is 1/8 of the class. Multiply by 5 to find 5/8."),
            ("B", "18", False, "FQ_INVERT_OR_COMP", "18 is the 3/8 who do NOT walk to school."),
            ("C", "30", True, None, "Correct! (48 ÷ 8) × 5 = 30 students."),
            ("D", "40", False, "FQ_WRONG_SCALING", "5 × 8 = 40 ignores the total class size of 48."),
        ],
    },
    # ---- BASIC ALGEBRA (6) ----
    {
        "code": "ALG_01",
        "concept_code": "BASIC_ALG",
        "prompt": "Solve for x: x + 7 = 15",
        "difficulty": 1,
        "p_guess": 0.21,
        "p_slip": 0.06,
        "explanation": "Subtract 7 from both sides: x = 15 - 7 = 8.",
        "options": [
            ("A", "8", True, None, "Correct! Check: 8 + 7 = 15."),
            ("B", "22", False, "ALG_INVERSE_SIGN", "To undo +7, subtract 7 from both sides instead of adding."),
            ("C", "15", False, "ALG_INCOMPLETE_SOLVE", "Remember to remove +7 from the left side."),
            ("D", "7", False, "ALG_ORDER_ERROR", "Check by substituting: 7 + 7 = 14, not 15."),
        ],
    },
    {
        "code": "ALG_02",
        "concept_code": "BASIC_ALG",
        "prompt": "Solve for x: x - 5 = 12",
        "difficulty": 1,
        "p_guess": 0.21,
        "p_slip": 0.06,
        "explanation": "Add 5 to both sides: x = 12 + 5 = 17.",
        "options": [
            ("A", "7", False, "ALG_INVERSE_SIGN", "To undo -5, add 5 to both sides instead of subtracting."),
            ("B", "17", True, None, "Correct! Check: 17 - 5 = 12."),
            ("C", "12", False, "ALG_INCOMPLETE_SOLVE", "You still need to undo the -5 on the left side."),
            ("D", "60", False, "ALG_ORDER_ERROR", "Multiplication does not undo subtraction; add 5 instead."),
        ],
    },
    {
        "code": "ALG_03",
        "concept_code": "BASIC_ALG",
        "prompt": "Solve for x: 3x = 21",
        "difficulty": 2,
        "p_guess": 0.18,
        "p_slip": 0.08,
        "explanation": "Divide both sides by 3: x = 21 ÷ 3 = 7.",
        "options": [
            ("A", "18", False, "ALG_ORDER_ERROR", "3x means 3 × x, so divide by 3 instead of subtracting 3."),
            ("B", "24", False, "ALG_INVERSE_SIGN", "Check: 3 × 24 = 72, not 21."),
            ("C", "7", True, None, "Correct! Check: 3 × 7 = 21."),
            ("D", "63", False, "ALG_INVERSE_SIGN", "Divide by 3 rather than multiplying by 3."),
        ],
    },
    {
        "code": "ALG_04",
        "concept_code": "BASIC_ALG",
        "prompt": "Solve for x: 2x + 4 = 14",
        "difficulty": 2,
        "p_guess": 0.16,
        "p_slip": 0.09,
        "explanation": "Subtract 4 from both sides to get 2x = 10, then divide by 2 to get x = 5.",
        "options": [
            ("A", "9", False, "ALG_INVERSE_SIGN", "Subtract 4 from 14 (giving 10) rather than adding 4."),
            ("B", "7", False, "ALG_ORDER_ERROR", "Undo +4 before dividing by 2."),
            ("C", "10", False, "ALG_INCOMPLETE_SOLVE", "Good first step (2x = 10)! Now divide both sides by 2."),
            ("D", "5", True, None, "Correct! Check: 2(5) + 4 = 14."),
        ],
    },
    {
        "code": "ALG_05",
        "concept_code": "BASIC_ALG",
        "prompt": "Solve for x: 4x - 6 = 18",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.10,
        "explanation": "Add 6 to both sides to get 4x = 24, then divide by 4 to get x = 6.",
        "options": [
            ("A", "3", False, "ALG_INVERSE_SIGN", "To undo -6, add 6 to 18 (giving 24) rather than subtracting 6."),
            ("B", "6", True, None, "Correct! Check: 4(6) - 6 = 18."),
            ("C", "24", False, "ALG_INCOMPLETE_SOLVE", "24 is equal to 4x. Now divide both sides by 4."),
            ("D", "12", False, "ALG_ORDER_ERROR", "Divide 24 by 4, not by 2."),
        ],
    },
    {
        "code": "ALG_06",
        "concept_code": "BASIC_ALG",
        "prompt": "Solve for x: 5x + 3 = 28",
        "difficulty": 3,
        "p_guess": 0.14,
        "p_slip": 0.10,
        "explanation": "Subtract 3 from both sides to get 5x = 25, then divide by 5 to get x = 5.",
        "options": [
            ("A", "5", True, None, "Correct! Check: 5(5) + 3 = 28."),
            ("B", "6.2", False, "ALG_INVERSE_SIGN", "Subtract 3 from 28 (giving 25) instead of adding 3."),
            ("C", "25", False, "ALG_INCOMPLETE_SOLVE", "25 equals 5x. Finish by dividing both sides by 5."),
            ("D", "4", False, "ALG_ORDER_ERROR", "Check: 5(4) + 3 = 23, not 28."),
        ],
    },
]


def seed_database(db: Session) -> dict[str, int]:
    """Idempotently populate subjects, topics, concepts, misconceptions, questions, and optional accounts."""
    counts = {
        "subjects": 0,
        "topics": 0,
        "concepts": 0,
        "misconceptions": 0,
        "questions": 0,
        "users": 0,
    }

    # 1. Subjects
    subject_by_code: dict[str, Subject] = {}
    for s_data in SUBJECTS_DATA:
        subject = db.query(Subject).filter_by(code=s_data["code"]).first()
        if not subject:
            subject = Subject(**s_data, is_active=True)
            db.add(subject)
            db.flush()
            counts["subjects"] += 1
        subject_by_code[s_data["code"]] = subject

    # 2. Topics
    topic_by_code: dict[str, Topic] = {}
    for t_data in TOPICS_DATA:
        topic = db.query(Topic).filter_by(code=t_data["code"]).first()
        if not topic:
            topic = Topic(
                subject_id=subject_by_code[t_data["subject_code"]].id,
                code=t_data["code"],
                name=t_data["name"],
                description=t_data["description"],
                display_order=t_data["display_order"],
            )
            db.add(topic)
            db.flush()
            counts["topics"] += 1
        topic_by_code[t_data["code"]] = topic

    # 3. Concepts (6 core Math + 13 multi-subject concepts)
    concept_by_code: dict[str, Concept] = {}
    for c_data in CONCEPTS_DATA:
        concept = db.query(Concept).filter_by(code=c_data["code"]).first()
        if not concept:
            t_code = MATH_CONCEPT_TOPIC_MAP[c_data["code"]]
            concept = Concept(
                subject_id=subject_by_code["MATH"].id,
                topic_id=topic_by_code[t_code].id,
                **c_data,
            )
            db.add(concept)
            db.flush()
            counts["concepts"] += 1
        concept_by_code[c_data["code"]] = concept

    for c_data in EXTRA_CONCEPTS_DATA:
        concept = db.query(Concept).filter_by(code=c_data["code"]).first()
        if not concept:
            concept = Concept(
                subject_id=subject_by_code[c_data["subject_code"]].id,
                topic_id=topic_by_code[c_data["topic_code"]].id,
                code=c_data["code"],
                name=c_data["name"],
                description=c_data["description"],
                p_l0=c_data["p_l0"],
                p_t=c_data["p_t"],
                p_g=c_data["p_g"],
                p_s=c_data["p_s"],
                display_order=c_data["display_order"],
            )
            db.add(concept)
            db.flush()
            counts["concepts"] += 1
        concept_by_code[c_data["code"]] = concept

    # 4. Misconception tags
    misc_by_code: dict[str, MisconceptionTag] = {}
    for m_data in list(MISCONCEPTIONS_DATA) + list(EXTRA_MISCONCEPTIONS_DATA):
        tag = db.query(MisconceptionTag).filter_by(code=m_data["code"]).first()
        if not tag:
            tag = MisconceptionTag(
                code=m_data["code"],
                name=m_data["name"],
                description=m_data["description"],
                remediation_hint=m_data["remediation_hint"],
                concept_id=concept_by_code[m_data["concept_code"]].id,
            )
            db.add(tag)
            db.flush()
            counts["misconceptions"] += 1
        misc_by_code[m_data["code"]] = tag

    # 5. Questions and Answer Options (36 Math + 52 multi-subject)
    for q_data in QUESTIONS_DATA:
        existing = db.query(Question).filter_by(code=q_data["code"]).first()
        if existing:
            continue
        concept = concept_by_code[q_data["concept_code"]]
        question = Question(
            code=q_data["code"],
            subject_id=concept.subject_id,
            topic_id=concept.topic_id,
            concept_id=concept.id,
            prompt=q_data["prompt"],
            difficulty=q_data["difficulty"],
            p_guess=q_data["p_guess"],
            p_slip=q_data["p_slip"],
            explanation=q_data["explanation"],
            is_active=True,
        )
        db.add(question)
        db.flush()
        for label, text, is_correct, misc_code, feedback in q_data["options"]:
            db.add(
                AnswerOption(
                    question_id=question.id,
                    label=label,
                    text=text,
                    is_correct=is_correct,
                    misconception_tag_id=misc_by_code[misc_code].id if misc_code else None,
                    feedback=feedback,
                )
            )
        counts["questions"] += 1

    for q_data in EXTRA_QUESTIONS_DATA:
        existing = db.query(Question).filter_by(code=q_data["code"]).first()
        if existing:
            continue
        question = Question(
            code=q_data["code"],
            subject_id=subject_by_code[q_data["subject_code"]].id,
            topic_id=topic_by_code[q_data["topic_code"]].id,
            concept_id=concept_by_code[q_data["concept_code"]].id,
            prompt=q_data["prompt"],
            difficulty=q_data["difficulty"],
            p_guess=q_data["p_guess"],
            p_slip=q_data["p_slip"],
            explanation=q_data["explanation"],
            is_active=True,
        )
        db.add(question)
        db.flush()
        for label, text, is_correct, misc_code, feedback in q_data["options"]:
            db.add(
                AnswerOption(
                    question_id=question.id,
                    label=label,
                    text=text,
                    is_correct=is_correct,
                    misconception_tag_id=misc_by_code[misc_code].id if misc_code else None,
                    feedback=feedback,
                )
            )
        counts["questions"] += 1

    # 6. Ensure existing students have StudentMastery rows for newly added multi-subject concepts
    existing_students = db.query(Student).all()
    for stu in existing_students:
        existing_cids = {
            row[0]
            for row in db.query(StudentMastery.concept_id)
            .filter(StudentMastery.student_id == stu.id)
            .all()
        }
        for concept in concept_by_code.values():
            if concept.id not in existing_cids:
                db.add(
                    StudentMastery(
                        student_id=stu.id,
                        concept_id=concept.id,
                        mastery_probability=concept.p_l0,
                    )
                )

    # 7. Optional environment-configured accounts (no hardcoded passwords!)
    settings = get_settings()
    if settings.SEED_TEACHER_EMAIL and settings.SEED_TEACHER_PASSWORD:
        email = settings.SEED_TEACHER_EMAIL.strip().lower()
        if not db.query(User).filter_by(email=email).first():
            user = User(
                email=email,
                password_hash=hash_password(settings.SEED_TEACHER_PASSWORD),
                full_name="Demo Teacher",
                role=UserRole.TEACHER,
                consent_given=True,
                consent_at=datetime.now(timezone.utc),
            )
            db.add(user)
            db.flush()
            db.add(Teacher(user_id=user.id, employee_code="TCH-001", department="Mathematics"))
            counts["users"] += 1

    if settings.SEED_STUDENT_EMAIL and settings.SEED_STUDENT_PASSWORD:
        email = settings.SEED_STUDENT_EMAIL.strip().lower()
        if not db.query(User).filter_by(email=email).first():
            user = User(
                email=email,
                password_hash=hash_password(settings.SEED_STUDENT_PASSWORD),
                full_name="Demo Student",
                role=UserRole.STUDENT,
                consent_given=True,
                consent_at=datetime.now(timezone.utc),
            )
            db.add(user)
            db.flush()
            student = Student(user_id=user.id, student_code="STU-001", grade_level="Grade 7")
            db.add(student)
            db.flush()
            for concept in concept_by_code.values():
                db.add(
                    StudentMastery(
                        student_id=student.id,
                        concept_id=concept.id,
                        mastery_probability=concept.p_l0,
                    )
                )
            counts["users"] += 1

    db.commit()
    return counts


if __name__ == "__main__":
    session = SessionLocal()
    try:
        summary = seed_database(session)
        print(f"Seed complete: {summary}")
    finally:
        session.close()
