"""Multi-subject curriculum definitions: 5 subjects, 16 topics, 13 new concepts, 52 new verified questions.

Combined with the 6 existing Mathematics concepts (36 questions) in seed.py, this seeds:
  - 5 Subjects: Mathematics, Science, English, Social Studies, Computer Science
  - 16 Topics (4 Math, 3 Science, 3 English, 3 Social Studies, 3 Computer Science)
  - 19 Concepts (7 Math, 3 Science, 3 English, 3 Social Studies, 3 Computer Science)
  - 88+ Diagnostic Multiple-Choice Questions (40 Math, 12 Science, 12 English, 12 Social Studies, 12 CS)
"""

SUBJECTS_DATA = [
    {
        "code": "MATH",
        "name": "Mathematics",
        "description": "Fractions, arithmetic operations, geometry, and foundational algebra.",
        "accent_color": "blue",
        "display_order": 1,
    },
    {
        "code": "SCI",
        "name": "Science",
        "description": "Forces and motion in physics, matter and reactions in chemistry, and living systems in biology.",
        "accent_color": "emerald",
        "display_order": 2,
    },
    {
        "code": "ENG",
        "name": "English",
        "description": "Sentence grammar, contextual vocabulary, and reading comprehension skills.",
        "accent_color": "violet",
        "display_order": 3,
    },
    {
        "code": "SOC",
        "name": "Social Studies",
        "description": "World history foundations, physical and human geography, and civic governance.",
        "accent_color": "amber",
        "display_order": 4,
    },
    {
        "code": "CS",
        "name": "Computer Science",
        "description": "Algorithmic logic, binary data representation, and core programming concepts.",
        "accent_color": "indigo",
        "display_order": 5,
    },
]

TOPICS_DATA = [
    # Mathematics (4 topics)
    {"code": "MATH_FRACTIONS", "subject_code": "MATH", "name": "Fractions", "description": "Adding, subtracting, and finding fractional parts of quantities.", "display_order": 1},
    {"code": "MATH_ARITHMETIC", "subject_code": "MATH", "name": "Arithmetic", "description": "Multi-digit multiplication, division, and place value.", "display_order": 2},
    {"code": "MATH_ALGEBRA", "subject_code": "MATH", "name": "Algebra", "description": "Solving one-step and two-step linear equations.", "display_order": 3},
    {"code": "MATH_GEOMETRY", "subject_code": "MATH", "name": "Geometry", "description": "Perimeter, area, and angle relationships in 2D shapes.", "display_order": 4},
    # Science (3 topics)
    {"code": "SCI_PHYSICS", "subject_code": "SCI", "name": "Physics", "description": "Forces, speed, energy, and basic electrical circuits.", "display_order": 1},
    {"code": "SCI_CHEMISTRY", "subject_code": "SCI", "name": "Chemistry", "description": "States of matter, elements, mixtures, and chemical changes.", "display_order": 2},
    {"code": "SCI_BIOLOGY", "subject_code": "SCI", "name": "Biology", "description": "Cells, photosynthesis, food chains, and human organ systems.", "display_order": 3},
    # English (3 topics)
    {"code": "ENG_GRAMMAR", "subject_code": "ENG", "name": "Grammar", "description": "Subject-verb agreement, tenses, punctuation, and sentence structure.", "display_order": 1},
    {"code": "ENG_VOCAB", "subject_code": "ENG", "name": "Vocabulary", "description": "Synonyms, antonyms, prefixes, and context clues.", "display_order": 2},
    {"code": "ENG_READING", "subject_code": "ENG", "name": "Reading Comprehension", "description": "Main idea, inference, tone, and evidence from short passages.", "display_order": 3},
    # Social Studies (3 topics)
    {"code": "SOC_HISTORY", "subject_code": "SOC", "name": "History", "description": "Ancient civilizations, revolutions, and turning points in world history.", "display_order": 1},
    {"code": "SOC_GEOGRAPHY", "subject_code": "SOC", "name": "Geography", "description": "Continents, climate zones, latitude/longitude, and landforms.", "display_order": 2},
    {"code": "SOC_CIVICS", "subject_code": "SOC", "name": "Civics", "description": "Branches of government, democracy, rights, and responsibilities.", "display_order": 3},
    # Computer Science (3 topics)
    {"code": "CS_ALGORITHMS", "subject_code": "CS", "name": "Algorithms & Logic", "description": "Step-by-step problem solving, conditionals, and Boolean logic.", "display_order": 1},
    {"code": "CS_BINARY", "subject_code": "CS", "name": "Binary & Data", "description": "Binary numbers, bits/bytes, and basic data representation.", "display_order": 2},
    {"code": "CS_PROGRAMMING", "subject_code": "CS", "name": "Programming Basics", "description": "Variables, loops, functions, and debugging fundamentals.", "display_order": 3},
]

# Maps the 6 legacy Math concept codes from seed.py to their topic
MATH_CONCEPT_TOPIC_MAP = {
    "FRAC_ADD": "MATH_FRACTIONS",
    "FRAC_SUB": "MATH_FRACTIONS",
    "FRAC_QTY": "MATH_FRACTIONS",
    "MULT": "MATH_ARITHMETIC",
    "DIV": "MATH_ARITHMETIC",
    "BASIC_ALG": "MATH_ALGEBRA",
}

EXTRA_CONCEPTS_DATA = [
    # Math: Geometry
    {"code": "GEOM_BASICS", "subject_code": "MATH", "topic_code": "MATH_GEOMETRY", "name": "Area, Perimeter & Angles", "description": "Distinguishing perimeter from area and using triangle/line angle sums.", "p_l0": 0.36, "p_t": 0.14, "p_g": 0.20, "p_s": 0.08, "display_order": 7},
    # Science
    {"code": "PHYS_MOTION", "subject_code": "SCI", "topic_code": "SCI_PHYSICS", "name": "Forces, Speed & Energy", "description": "Applying speed = distance/time, net force, and energy conservation.", "p_l0": 0.34, "p_t": 0.14, "p_g": 0.20, "p_s": 0.09, "display_order": 1},
    {"code": "CHEM_MATTER", "subject_code": "SCI", "topic_code": "SCI_CHEMISTRY", "name": "Matter & Chemical Change", "description": "States of matter, mixtures vs compounds, and physical vs chemical changes.", "p_l0": 0.35, "p_t": 0.14, "p_g": 0.20, "p_s": 0.09, "display_order": 2},
    {"code": "BIO_SYSTEMS", "subject_code": "SCI", "topic_code": "SCI_BIOLOGY", "name": "Cells & Living Systems", "description": "Cell structures, photosynthesis, and energy flow in ecosystems.", "p_l0": 0.38, "p_t": 0.14, "p_g": 0.20, "p_s": 0.08, "display_order": 3},
    # English
    {"code": "GRAM_RULES", "subject_code": "ENG", "topic_code": "ENG_GRAMMAR", "name": "Grammar & Agreement", "description": "Subject-verb agreement, verb tense consistency, and apostrophe usage.", "p_l0": 0.38, "p_t": 0.15, "p_g": 0.20, "p_s": 0.08, "display_order": 1},
    {"code": "VOCAB_CONTEXT", "subject_code": "ENG", "topic_code": "ENG_VOCAB", "name": "Vocabulary & Word Parts", "description": "Using prefixes, roots, synonyms, and context clues to determine meaning.", "p_l0": 0.40, "p_t": 0.15, "p_g": 0.20, "p_s": 0.08, "display_order": 2},
    {"code": "READ_INFER", "subject_code": "ENG", "topic_code": "ENG_READING", "name": "Inference & Main Idea", "description": "Identifying central ideas and making evidence-based inferences from text.", "p_l0": 0.36, "p_t": 0.14, "p_g": 0.20, "p_s": 0.09, "display_order": 3},
    # Social Studies
    {"code": "HIST_FOUND", "subject_code": "SOC", "topic_code": "SOC_HISTORY", "name": "World History Foundations", "description": "Chronology, cause and effect, and key historical turning points.", "p_l0": 0.36, "p_t": 0.14, "p_g": 0.20, "p_s": 0.09, "display_order": 1},
    {"code": "GEO_MAPS", "subject_code": "SOC", "topic_code": "SOC_GEOGRAPHY", "name": "Geography & Coordinates", "description": "Latitude, longitude, climate zones, and human-environment interaction.", "p_l0": 0.35, "p_t": 0.14, "p_g": 0.20, "p_s": 0.09, "display_order": 2},
    {"code": "CIV_GOV", "subject_code": "SOC", "topic_code": "SOC_CIVICS", "name": "Civics & Governance", "description": "Separation of powers, constitutional rights, and democratic participation.", "p_l0": 0.38, "p_t": 0.14, "p_g": 0.20, "p_s": 0.08, "display_order": 3},
    # Computer Science
    {"code": "CS_LOGIC", "subject_code": "CS", "topic_code": "CS_ALGORITHMS", "name": "Algorithms & Boolean Logic", "description": "Conditionals, AND/OR/NOT truth tables, and search efficiency.", "p_l0": 0.34, "p_t": 0.15, "p_g": 0.20, "p_s": 0.08, "display_order": 1},
    {"code": "CS_BIN_DATA", "subject_code": "CS", "topic_code": "CS_BINARY", "name": "Binary & Data Units", "description": "Converting between binary and decimal and understanding bits and bytes.", "p_l0": 0.31, "p_t": 0.15, "p_g": 0.20, "p_s": 0.09, "display_order": 2},
    {"code": "CS_PROG_FUND", "subject_code": "CS", "topic_code": "CS_PROGRAMMING", "name": "Variables, Loops & Functions", "description": "Tracing loop iterations, variable assignment, and function return values.", "p_l0": 0.33, "p_t": 0.15, "p_g": 0.20, "p_s": 0.09, "display_order": 3},
]

EXTRA_MISCONCEPTIONS_DATA = [
    # Math Geometry
    {"code": "GEO_AREA_PERIM_SWAP", "concept_code": "GEOM_BASICS", "name": "Confuses area and perimeter formulas", "description": "Applies perimeter when asked for area or vice versa.", "remediation_hint": "Remember perimeter measures the boundary (units) while area covers the inside (square units)."},
    {"code": "GEO_ANGLE_SUM_ERR", "concept_code": "GEOM_BASICS", "name": "Uses wrong angle-sum rule", "description": "Confuses 180° (triangle/straight line) with 360° or 90°.", "remediation_hint": "Check whether the angles form a straight line (180°), triangle (180°), or right angle (90°)."},
    # Science
    {"code": "PHYS_FORMULA_INV", "concept_code": "PHYS_MOTION", "name": "Inverts speed/distance/time formula", "description": "Multiplies instead of dividing (or vice versa) when solving speed problems.", "remediation_hint": "Use units as a guide: speed is distance per unit time (km/h or m/s)."},
    {"code": "PHYS_FORCE_CONF", "concept_code": "PHYS_MOTION", "name": "Confuses mass, weight, or net force", "description": "Assumes motion requires unbalanced force at constant velocity or ignores opposing forces.", "remediation_hint": "Draw a free-body arrow diagram and sum opposing forces before deciding motion."},
    {"code": "CHEM_PHYS_VS_CHEM", "concept_code": "CHEM_MATTER", "name": "Confuses physical and chemical changes", "description": "Treats phase changes like melting or boiling as chemical reactions.", "remediation_hint": "Ask whether a brand-new substance with different properties was formed."},
    {"code": "CHEM_MIX_COMP", "concept_code": "CHEM_MATTER", "name": "Confuses mixtures, elements, and compounds", "description": "Labels a physical mixture as a compound or an element as a compound.", "remediation_hint": "Mixtures can be separated physically; compounds have elements chemically bonded in fixed ratios."},
    {"code": "BIO_CELL_PART", "concept_code": "BIO_CELLS" if False else "BIO_SYSTEMS", "name": "Mixes up plant and animal cell organelles", "description": "Confuses the function of mitochondria, chloroplasts, nucleus, and cell wall.", "remediation_hint": "Pair each organelle with one core job (e.g., chloroplast = photosynthesis in plant cells)."},
    {"code": "BIO_ENERGY_FLOW", "concept_code": "BIO_SYSTEMS", "name": "Misunderstands photosynthesis or food web direction", "description": "Assumes plants breathe in oxygen for photosynthesis or reverses arrow direction in food chains.", "remediation_hint": "Food-chain arrows point in the direction energy flows—from organism eaten to the consumer."},
    # English
    {"code": "GRAM_SVA_ERR", "concept_code": "GRAM_RULES", "name": "Subject-verb disagreement across intervening words", "description": "Matches the verb to a nearby noun instead of the true singular/plural subject.", "remediation_hint": "Cross out prepositional phrases first so the true subject sits right beside the verb."},
    {"code": "GRAM_APOS_ERR", "concept_code": "GRAM_RULES", "name": "Confuses possessive and contraction forms", "description": "Confuses its/it's, their/there/they're, or adds apostrophes to simple plurals.", "remediation_hint": "Test contractions by expanding them (e.g., 'it's' = 'it is')."},
    {"code": "VOCAB_PREFIX_ERR", "concept_code": "VOCAB_CONTEXT", "name": "Misreads prefix or root meaning", "description": "Treats a negative prefix as positive or ignores the word root.", "remediation_hint": "Break unfamiliar words into prefix + root + suffix before choosing a definition."},
    {"code": "VOCAB_SYN_ANT_SWAP", "concept_code": "VOCAB_CONTEXT", "name": "Selects antonym or look-alike instead of context match", "description": "Confuses opposite meanings or visually similar words.", "remediation_hint": "Substitute your chosen word back into the sentence to verify the meaning fits."},
    {"code": "READ_DETAIL_VS_MAIN", "concept_code": "READ_INFER", "name": "Confuses a minor detail with the main idea", "description": "Chooses a narrow fact mentioned once instead of the overarching message.", "remediation_hint": "Ask which statement is supported by the entire passage rather than one sentence."},
    {"code": "READ_OVER_INFER", "concept_code": "READ_INFER", "name": "Makes unsupported assumption beyond the text", "description": "Selects an extreme or unstated claim not backed by textual evidence.", "remediation_hint": "Underline the exact phrase in the passage that proves your inference."},
    # Social Studies
    {"code": "HIST_CHRONO_ERR", "concept_code": "HIST_FOUND", "name": "Confuses historical era or cause/effect", "description": "Places events in the wrong century/period or reverses cause and consequence.", "remediation_hint": "Anchor key events on a simple timeline before linking cause to effect."},
    {"code": "GEO_LAT_LON_SWAP", "concept_code": "GEO_MAPS", "name": "Swaps latitude and longitude", "description": "Confuses horizontal east-west lines (latitude) with vertical north-south lines (longitude).", "remediation_hint": "Remember 'lat is flat'—latitude lines run horizontally and measure north/south of the Equator."},
    {"code": "GEO_CLIMATE_ERR", "concept_code": "GEO_MAPS", "name": "Misinterprets hemisphere or climate zone", "description": "Assumes higher latitude means warmer climate or forgets seasonal hemisphere reversal.", "remediation_hint": "Check distance from the Equator: closer generally receives more direct sunlight year-round."},
    {"code": "CIV_BRANCH_CONF", "concept_code": "CIV_GOV", "name": "Confuses branches of government", "description": "Mixes up legislative (make laws), executive (enforce laws), and judicial (interpret laws).", "remediation_hint": "Link each branch to one verb: Legislative = Make, Executive = Enforce, Judicial = Interpret."},
    # Computer Science
    {"code": "CS_BOOL_OP_SWAP", "concept_code": "CS_LOGIC", "name": "Confuses AND / OR / NOT Boolean logic", "description": "Treats AND as true when only one condition holds, or misses NOT negation.", "remediation_hint": "AND requires ALL inputs true; OR requires AT LEAST ONE input true."},
    {"code": "CS_BIN_POS_ERR", "concept_code": "CS_BIN_DATA", "name": "Uses wrong place values in binary conversion", "description": "Adds decimal powers of 10 or skips powers of 2 when converting binary digits.", "remediation_hint": "Write binary place values from right to left: 1, 2, 4, 8, 16, ... and add the columns with 1s."},
    {"code": "CS_LOOP_OFF_BY_ONE", "concept_code": "CS_PROG_FUND", "name": "Off-by-one error in loop or trace", "description": "Stops one iteration early or counts an extra iteration when tracing a loop condition.", "remediation_hint": "Make a small trace table tracking the loop variable value after every single iteration."},
    {"code": "CS_VAR_ASSIGN_ERR", "concept_code": "CS_PROG_FUND", "name": "Misunderstands sequential variable reassignment", "description": "Treats '=' as algebraic equality or forgets that reassignment overwrites the previous value.", "remediation_hint": "Evaluate the right-hand side first, then store that new value into the left-hand variable."},
]

EXTRA_QUESTIONS_DATA = [
    # ---- MATH: GEOMETRY (4) ----
    {
        "code": "GEO_01", "subject_code": "MATH", "topic_code": "MATH_GEOMETRY", "concept_code": "GEOM_BASICS",
        "prompt": "What is the area of a rectangle with length 8 cm and width 5 cm?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.06,
        "explanation": "Area of a rectangle = length × width = 8 × 5 = 40 sq cm.",
        "options": [
            ("A", "40 sq cm", True, None, "Correct! 8 × 5 = 40 sq cm."),
            ("B", "26 cm", False, "GEO_AREA_PERIM_SWAP", "26 cm is the perimeter 2(8 + 5), not the area."),
            ("C", "13 cm", False, "GEO_AREA_PERIM_SWAP", "13 is length + width, not the area."),
            ("D", "20 sq cm", False, "GEO_ANGLE_SUM_ERR", "20 sq cm is half the rectangle (triangle area)."),
        ],
    },
    {
        "code": "GEO_02", "subject_code": "MATH", "topic_code": "MATH_GEOMETRY", "concept_code": "GEOM_BASICS",
        "prompt": "What is the perimeter of a square with side length 7 m?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.06,
        "explanation": "A square has 4 equal sides, so perimeter = 4 × 7 = 28 m.",
        "options": [
            ("A", "49 sq m", False, "GEO_AREA_PERIM_SWAP", "49 sq m is the area (7 × 7), not the perimeter."),
            ("B", "28 m", True, None, "Correct! 4 × 7 = 28 m."),
            ("C", "14 m", False, "GEO_AREA_PERIM_SWAP", "14 m counts only two sides; a square has four."),
            ("D", "21 m", False, "GEO_AREA_PERIM_SWAP", "21 m counts only three sides."),
        ],
    },
    {
        "code": "GEO_03", "subject_code": "MATH", "topic_code": "MATH_GEOMETRY", "concept_code": "GEOM_BASICS",
        "prompt": "Two angles of a triangle measure 50° and 65°. What is the third angle?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Interior angles of a triangle sum to 180°. 180 - (50 + 65) = 65°.",
        "options": [
            ("A", "115°", False, "GEO_ANGLE_SUM_ERR", "115° is the sum of the first two angles, not the missing angle."),
            ("B", "245°", False, "GEO_ANGLE_SUM_ERR", "Triangle angles sum to 180°, not 360°."),
            ("C", "65°", True, None, "Correct! 180° - 115° = 65°."),
            ("D", "75°", False, "GEO_ANGLE_SUM_ERR", "Check the subtraction: 50 + 65 = 115, and 180 - 115 = 65."),
        ],
    },
    {
        "code": "GEO_04", "subject_code": "MATH", "topic_code": "MATH_GEOMETRY", "concept_code": "GEOM_BASICS",
        "prompt": "What is the area of a triangle with base 10 cm and height 6 cm?", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "Area of a triangle = (1/2) × base × height = 0.5 × 10 × 6 = 30 sq cm.",
        "options": [
            ("A", "60 sq cm", False, "GEO_AREA_PERIM_SWAP", "60 sq cm is base × height; remember to divide by 2 for a triangle."),
            ("B", "16 cm", False, "GEO_AREA_PERIM_SWAP", "Adding base and height does not give the area."),
            ("C", "32 sq cm", False, "GEO_AREA_PERIM_SWAP", "32 is the perimeter of a 10×6 rectangle, not triangle area."),
            ("D", "30 sq cm", True, None, "Correct! (10 × 6) ÷ 2 = 30 sq cm."),
        ],
    },
    # ---- SCIENCE: PHYSICS (4) ----
    {
        "code": "PHY_01", "subject_code": "SCI", "topic_code": "SCI_PHYSICS", "concept_code": "PHYS_MOTION",
        "prompt": "A cyclist travels 60 km in 3 hours. What is their average speed?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Average speed = distance ÷ time = 60 ÷ 3 = 20 km/h.",
        "options": [
            ("A", "20 km/h", True, None, "Correct! 60 km ÷ 3 h = 20 km/h."),
            ("B", "180 km/h", False, "PHYS_FORMULA_INV", "Divide distance by time rather than multiplying."),
            ("C", "63 km/h", False, "PHYS_FORMULA_INV", "Do not add distance and time."),
            ("D", "57 km/h", False, "PHYS_FORMULA_INV", "Speed is a ratio (distance/time), not a difference."),
        ],
    },
    {
        "code": "PHY_02", "subject_code": "SCI", "topic_code": "SCI_PHYSICS", "concept_code": "PHYS_MOTION",
        "prompt": "A box is pushed right with 15 N and left with 9 N. What is the net force?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Opposite forces subtract: 15 N - 9 N = 6 N to the right.",
        "options": [
            ("A", "24 N right", False, "PHYS_FORCE_CONF", "Forces in opposite directions subtract rather than add."),
            ("B", "6 N right", True, None, "Correct! 15 N - 9 N = 6 N in the direction of the stronger force."),
            ("C", "6 N left", False, "PHYS_FORCE_CONF", "The stronger force pushes to the right."),
            ("D", "0 N", False, "PHYS_FORCE_CONF", "Net force is zero only when opposing forces are equal."),
        ],
    },
    {
        "code": "PHY_03", "subject_code": "SCI", "topic_code": "SCI_PHYSICS", "concept_code": "PHYS_MOTION",
        "prompt": "A car moves at a steady 50 km/h for 2.5 hours. How far does it travel?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Distance = speed × time = 50 × 2.5 = 125 km.",
        "options": [
            ("A", "20 km", False, "PHYS_FORMULA_INV", "Use distance = speed × time, not speed ÷ time."),
            ("B", "52.5 km", False, "PHYS_FORMULA_INV", "Multiply speed by time instead of adding."),
            ("C", "125 km", True, None, "Correct! 50 × 2.5 = 125 km."),
            ("D", "100 km", False, "PHYS_FORMULA_INV", "Remember to include the extra 0.5 hour (25 km)."),
        ],
    },
    {
        "code": "PHY_04", "subject_code": "SCI", "topic_code": "SCI_PHYSICS", "concept_code": "PHYS_MOTION",
        "prompt": "An object slides across a frictionless surface with zero net force acting on it. What happens?", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "By Newton's First Law, zero net force means constant velocity (same speed and direction).",
        "options": [
            ("A", "It immediately stops", False, "PHYS_FORCE_CONF", "Objects do not stop unless a net opposing force slows them."),
            ("B", "It gradually slows down", False, "PHYS_FORCE_CONF", "Without friction or opposing force, speed does not drop."),
            ("C", "It accelerates continuously", False, "PHYS_FORCE_CONF", "Acceleration requires a non-zero net force."),
            ("D", "It continues at constant velocity", True, None, "Correct! Zero net force maintains constant velocity."),
        ],
    },
    # ---- SCIENCE: CHEMISTRY (4) ----
    {
        "code": "CHM_01", "subject_code": "SCI", "topic_code": "SCI_CHEMISTRY", "concept_code": "CHEM_MATTER",
        "prompt": "Which of the following is a chemical change?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Burning wood forms new substances (ash, smoke, gases), making it a chemical change.",
        "options": [
            ("A", "Melting ice", False, "CHEM_PHYS_VS_CHEM", "Melting only changes state from solid to liquid H₂O."),
            ("B", "Burning wood", True, None, "Correct! Burning produces new substances."),
            ("C", "Dissolving salt in water", False, "CHEM_PHYS_VS_CHEM", "Salt can be recovered by evaporating the water."),
            ("D", "Cutting paper", False, "CHEM_PHYS_VS_CHEM", "Cutting changes shape, not chemical composition."),
        ],
    },
    {
        "code": "CHM_02", "subject_code": "SCI", "topic_code": "SCI_CHEMISTRY", "concept_code": "CHEM_MATTER",
        "prompt": "How is saltwater classified?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Salt and water retain their properties and can be separated physically, so saltwater is a mixture.",
        "options": [
            ("A", "Element", False, "CHEM_MIX_COMP", "An element contains only one type of atom."),
            ("B", "Compound", False, "CHEM_MIX_COMP", "Salt and water are not chemically bonded in a fixed ratio."),
            ("C", "Mixture", True, None, "Correct! Saltwater is a homogeneous mixture."),
            ("D", "Pure gas", False, "CHEM_MIX_COMP", "Saltwater is a liquid mixture, not a gas."),
        ],
    },
    {
        "code": "CHM_03", "subject_code": "SCI", "topic_code": "SCI_CHEMISTRY", "concept_code": "CHEM_MATTER",
        "prompt": "Which substance is a pure compound?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Water (H₂O) consists of hydrogen and oxygen chemically bonded in a fixed 2:1 ratio.",
        "options": [
            ("A", "Air", False, "CHEM_MIX_COMP", "Air is a mixture of nitrogen, oxygen, and other gases."),
            ("B", "Oxygen gas (O₂)", False, "CHEM_MIX_COMP", "O₂ contains only oxygen atoms, so it is an element."),
            ("C", "Sand and iron filings", False, "CHEM_MIX_COMP", "Sand and iron can be separated with a magnet—a mixture."),
            ("D", "Water (H₂O)", True, None, "Correct! H₂O is a chemical compound."),
        ],
    },
    {
        "code": "CHM_04", "subject_code": "SCI", "topic_code": "SCI_CHEMISTRY", "concept_code": "CHEM_MATTER",
        "prompt": "Water boiling into steam is best described as which type of change?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Boiling changes state from liquid to gas without altering H₂O molecules—a physical change.",
        "options": [
            ("A", "Physical change", True, None, "Correct! Both liquid water and steam are H₂O."),
            ("B", "Chemical reaction", False, "CHEM_PHYS_VS_CHEM", "No new chemical bonds are formed; it is a phase change."),
            ("C", "Combustion", False, "CHEM_PHYS_VS_CHEM", "Boiling does not involve reacting with oxygen to burn."),
            ("D", "Neutralization", False, "CHEM_PHYS_VS_CHEM", "Neutralization happens between acids and bases."),
        ],
    },
    # ---- SCIENCE: BIOLOGY (4) ----
    {
        "code": "BIO_01", "subject_code": "SCI", "topic_code": "SCI_BIOLOGY", "concept_code": "BIO_SYSTEMS",
        "prompt": "Which cell organelle carries out photosynthesis in plant cells?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Chloroplasts capture light energy to convert CO₂ and water into glucose and oxygen.",
        "options": [
            ("A", "Mitochondrion", False, "BIO_CELL_PART", "Mitochondria release energy via cellular respiration."),
            ("B", "Chloroplast", True, None, "Correct! Chloroplasts perform photosynthesis."),
            ("C", "Nucleus", False, "BIO_CELL_PART", "The nucleus stores genetic material (DNA)."),
            ("D", "Ribosome", False, "BIO_CELL_PART", "Ribosomes synthesize proteins."),
        ],
    },
    {
        "code": "BIO_02", "subject_code": "SCI", "topic_code": "SCI_BIOLOGY", "concept_code": "BIO_SYSTEMS",
        "prompt": "In the food chain Grass → Rabbit → Fox, what do the arrows represent?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Arrows point from the organism being eaten to the consumer, showing energy transfer.",
        "options": [
            ("A", "Which organism hunts the other", False, "BIO_ENERGY_FLOW", "If arrows meant 'eats', Grass would eat Rabbits."),
            ("B", "Direction of energy flow", True, None, "Correct! Energy flows from Grass to Rabbit to Fox."),
            ("C", "Population size order", False, "BIO_ENERGY_FLOW", "Arrows do not compare population counts."),
            ("D", "Alphabetical order", False, "BIO_ENERGY_FLOW", "Arrows represent energy transfer, not naming."),
        ],
    },
    {
        "code": "BIO_03", "subject_code": "SCI", "topic_code": "SCI_BIOLOGY", "concept_code": "BIO_SYSTEMS",
        "prompt": "Which structure is found in plant cells but NOT in typical animal cells?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Plant cells have a rigid outer cell wall (and chloroplasts) that animal cells lack.",
        "options": [
            ("A", "Cell membrane", False, "BIO_CELL_PART", "Both plant and animal cells have a cell membrane."),
            ("B", "Cytoplasm", False, "BIO_CELL_PART", "Both cell types contain cytoplasm."),
            ("C", "Cell wall", True, None, "Correct! Plant cells have a rigid cell wall."),
            ("D", "Nucleus", False, "BIO_CELL_PART", "Both plant and animal cells have a nucleus."),
        ],
    },
    {
        "code": "BIO_04", "subject_code": "SCI", "topic_code": "SCI_BIOLOGY", "concept_code": "BIO_SYSTEMS",
        "prompt": "Which gas do plants absorb from the air as a reactant for photosynthesis?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Photosynthesis uses carbon dioxide (CO₂) and water in sunlight to produce glucose and O₂.",
        "options": [
            ("A", "Oxygen", False, "BIO_ENERGY_FLOW", "Oxygen is released as a product of photosynthesis, not absorbed as its input."),
            ("B", "Nitrogen", False, "BIO_ENERGY_FLOW", "Plants do not absorb N₂ gas directly for photosynthesis."),
            ("C", "Carbon dioxide", True, None, "Correct! Plants take in CO₂ for photosynthesis."),
            ("D", "Helium", False, "BIO_ENERGY_FLOW", "Helium is an inert gas unused in photosynthesis."),
        ],
    },
    # ---- ENGLISH: GRAMMAR (4) ----
    {
        "code": "GRM_01", "subject_code": "ENG", "topic_code": "ENG_GRAMMAR", "concept_code": "GRAM_RULES",
        "prompt": "Choose the grammatically correct sentence: 'The stack of books ___ on the table.'", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "The singular subject is 'stack' (not 'books'), so it takes the singular verb 'is'.",
        "options": [
            ("A", "are", False, "GRAM_SVA_ERR", "Ignore the phrase 'of books'; the true subject is singular ('stack')."),
            ("B", "is", True, None, "Correct! 'The stack ... is on the table.'"),
            ("C", "were", False, "GRAM_SVA_ERR", "'Stack' is singular, not plural."),
            ("D", "have been", False, "GRAM_SVA_ERR", "'Stack' requires a singular verb ('has been' or 'is')."),
        ],
    },
    {
        "code": "GRM_02", "subject_code": "ENG", "topic_code": "ENG_GRAMMAR", "concept_code": "GRAM_RULES",
        "prompt": "Select the correct word: 'The dog wagged ___ tail happily.'", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Possessive 'its' has no apostrophe. 'It's' always means 'it is' or 'it has'.",
        "options": [
            ("A", "it's", False, "GRAM_APOS_ERR", "Expand it: 'The dog wagged it is tail' does not make sense."),
            ("B", "its", True, None, "Correct! 'its' is the possessive pronoun."),
            ("C", "its'", False, "GRAM_APOS_ERR", "'its'' is not a standard English word."),
            ("D", "it", False, "GRAM_APOS_ERR", "A possessive form is needed before 'tail'."),
        ],
    },
    {
        "code": "GRM_03", "subject_code": "ENG", "topic_code": "ENG_GRAMMAR", "concept_code": "GRAM_RULES",
        "prompt": "Choose the correct verb: 'Neither the teacher nor the students ___ ready yet.'", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "With 'neither...nor', the verb agrees with the nearer subject ('students' → 'are').",
        "options": [
            ("A", "is", False, "GRAM_SVA_ERR", "In 'neither...nor', match the verb to the closer subject ('students')."),
            ("B", "was", False, "GRAM_SVA_ERR", "'Students' is plural and 'yet' suggests present tense."),
            ("C", "are", True, None, "Correct! The verb agrees with 'students'."),
            ("D", "has been", False, "GRAM_SVA_ERR", "'Students' takes a plural verb."),
        ],
    },
    {
        "code": "GRM_04", "subject_code": "ENG", "topic_code": "ENG_GRAMMAR", "concept_code": "GRAM_RULES",
        "prompt": "Which sentence uses 'their / there / they're' correctly?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "'They're' = they are, 'their' = possessive, 'there' = place.",
        "options": [
            ("A", "Their going to the library now.", False, "GRAM_APOS_ERR", "Use 'They're' (they are) instead of possessive 'Their'."),
            ("B", "Put your notebooks over they're.", False, "GRAM_APOS_ERR", "Use 'there' to indicate location."),
            ("C", "They're leaving their bags over there.", True, None, "Correct! All three forms match their roles."),
            ("D", "There forgetting there jackets.", False, "GRAM_APOS_ERR", "Needs 'They're' and 'their'."),
        ],
    },
    # ---- ENGLISH: VOCABULARY (4) ----
    {
        "code": "VOC_01", "subject_code": "ENG", "topic_code": "ENG_VOCAB", "concept_code": "VOCAB_CONTEXT",
        "prompt": "What does the prefix 'un-' mean in the word 'predictable' → 'unpredictable'?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "The prefix 'un-' reverses the meaning to 'not'.",
        "options": [
            ("A", "Very", False, "VOCAB_PREFIX_ERR", "'un-' negates a word rather than intensifying it."),
            ("B", "Not", True, None, "Correct! Unpredictable means not predictable."),
            ("C", "Again", False, "VOCAB_PREFIX_ERR", "'re-' means again, not 'un-'."),
            ("D", "Before", False, "VOCAB_PREFIX_ERR", "'pre-' means before."),
        ],
    },
    {
        "code": "VOC_02", "subject_code": "ENG", "topic_code": "ENG_VOCAB", "concept_code": "VOCAB_CONTEXT",
        "prompt": "In 'The arid desert received almost no rain for years', what does 'arid' mean?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "The context clue 'almost no rain' shows 'arid' means extremely dry.",
        "options": [
            ("A", "Extremely dry", True, None, "Correct! The clue 'almost no rain' matches 'dry'."),
            ("B", "Lush and wet", False, "VOCAB_SYN_ANT_SWAP", "Lush and wet is the opposite (antonym) of arid."),
            ("C", "Freezing cold", False, "VOCAB_SYN_ANT_SWAP", "The sentence highlights lack of rain, not temperature."),
            ("D", "Crowded", False, "VOCAB_SYN_ANT_SWAP", "Arid describes moisture, not population."),
        ],
    },
    {
        "code": "VOC_03", "subject_code": "ENG", "topic_code": "ENG_VOCAB", "concept_code": "VOCAB_CONTEXT",
        "prompt": "Which word is a synonym for 'reluctant'?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Reluctant means unwilling or hesitant.",
        "options": [
            ("A", "Eager", False, "VOCAB_SYN_ANT_SWAP", "Eager is an antonym of reluctant."),
            ("B", "Hesitant", True, None, "Correct! Hesitant is close in meaning to reluctant."),
            ("C", "Enthusiastic", False, "VOCAB_SYN_ANT_SWAP", "Enthusiastic means very willing—the opposite."),
            ("D", "Careless", False, "VOCAB_SYN_ANT_SWAP", "Reluctant describes unwillingness, not carelessness."),
        ],
    },
    {
        "code": "VOC_04", "subject_code": "ENG", "topic_code": "ENG_VOCAB", "concept_code": "VOCAB_CONTEXT",
        "prompt": "The Greek root 'bio' in 'biography' and 'biology' means:", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "'Bio' comes from the Greek word for 'life'.",
        "options": [
            ("A", "Water", False, "VOCAB_PREFIX_ERR", "'Hydro' or 'aqua' means water."),
            ("B", "Earth", False, "VOCAB_PREFIX_ERR", "'Geo' means earth."),
            ("C", "Time", False, "VOCAB_PREFIX_ERR", "'Chron' means time."),
            ("D", "Life", True, None, "Correct! 'Bio' means life."),
        ],
    },
    # ---- ENGLISH: READING COMPREHENSION (4) ----
    {
        "code": "RDC_01", "subject_code": "ENG", "topic_code": "ENG_READING", "concept_code": "READ_INFER",
        "prompt": "Passage: 'Maya checked her umbrella, tightened her coat, and stepped into the grey street.' What can you infer?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Carrying an umbrella, tightening a coat, and a grey sky suggest cool, rainy, or stormy weather.",
        "options": [
            ("A", "It is likely rainy or cold outside", True, None, "Correct! All clues point to cold/wet weather."),
            ("B", "Maya is heading to the beach", False, "READ_OVER_INFER", "Nothing in the sentence mentions the beach."),
            ("C", "It is a sunny summer afternoon", False, "READ_OVER_INFER", "Grey street + coat + umbrella contradict a sunny summer day."),
            ("D", "Maya forgot her keys", False, "READ_OVER_INFER", "No keys are mentioned."),
        ],
    },
    {
        "code": "RDC_02", "subject_code": "ENG", "topic_code": "ENG_READING", "concept_code": "READ_INFER",
        "prompt": "Passage: 'Recycling reduces landfill waste, saves energy, and preserves natural resources like timber and metals.' What is the main idea?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "The sentence lists multiple environmental benefits of recycling.",
        "options": [
            ("A", "Timber is a natural resource", False, "READ_DETAIL_VS_MAIN", "That is only one small detail, not the main idea."),
            ("B", "Recycling offers several important environmental benefits", True, None, "Correct! It summarizes the entire sentence."),
            ("C", "All landfills are completely full", False, "READ_OVER_INFER", "The passage never claims landfills are full."),
            ("D", "Metals cannot be mined anymore", False, "READ_OVER_INFER", "That goes beyond the text."),
        ],
    },
    {
        "code": "RDC_03", "subject_code": "ENG", "topic_code": "ENG_READING", "concept_code": "READ_INFER",
        "prompt": "Passage: 'Although the robot failed three trials, the team revised the sensor code and celebrated when it crossed the finish line.' Which trait describes the team?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Improving after three failures shows persistence.",
        "options": [
            ("A", "Impatient", False, "READ_OVER_INFER", "An impatient team would quit after failing."),
            ("B", "Persistent", True, None, "Correct! They kept refining until it succeeded."),
            ("C", "Indifferent", False, "READ_OVER_INFER", "They celebrated, so they clearly cared."),
            ("D", "Unprepared", False, "READ_DETAIL_VS_MAIN", "The focus is on their recovery after setbacks."),
        ],
    },
    {
        "code": "RDC_04", "subject_code": "ENG", "topic_code": "ENG_READING", "concept_code": "READ_INFER",
        "prompt": "Passage: 'City planners added shaded walkways and extra bus lanes to lower summer heat and reduce traffic congestion.' Which statement is directly supported?", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "The passage explicitly states two goals: lowering summer heat and reducing traffic congestion.",
        "options": [
            ("A", "Car ownership became illegal", False, "READ_OVER_INFER", "The text never mentions banning cars."),
            ("B", "Bus fares were doubled", False, "READ_OVER_INFER", "No ticket prices are mentioned."),
            ("C", "Planners targeted both heat and traffic with infrastructure changes", True, None, "Correct! Directly backed by the passage."),
            ("D", "Shaded walkways ended summer", False, "READ_DETAIL_VS_MAIN", "Walkways lower heat; they cannot end summer."),
        ],
    },
    # ---- SOCIAL STUDIES: HISTORY (4) ----
    {
        "code": "HIS_01", "subject_code": "SOC", "topic_code": "SOC_HISTORY", "concept_code": "HIST_FOUND",
        "prompt": "Which ancient river-valley civilization developed along the Nile River?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Ancient Egypt flourished along the fertile banks of the Nile River.",
        "options": [
            ("A", "Mesopotamia", False, "HIST_CHRONO_ERR", "Mesopotamia developed between the Tigris and Euphrates rivers."),
            ("B", "Ancient Egypt", True, None, "Correct! The Nile sustained Ancient Egypt."),
            ("C", "Indus Valley Civilization", False, "HIST_CHRONO_ERR", "Developed along the Indus River."),
            ("D", "Shang Dynasty", False, "HIST_CHRONO_ERR", "Developed along the Yellow River (Huang He)."),
        ],
    },
    {
        "code": "HIS_02", "subject_code": "SOC", "topic_code": "SOC_HISTORY", "concept_code": "HIST_FOUND",
        "prompt": "What was a major direct effect of the invention of the printing press in Europe?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Printing made books cheaper and faster to produce, rapidly spreading knowledge and literacy.",
        "options": [
            ("A", "Books became affordable and ideas spread faster", True, None, "Correct! Mass printing accelerated literacy."),
            ("B", "Writing was abandoned completely", False, "HIST_CHRONO_ERR", "Printing expanded written communication."),
            ("C", "Trade routes shut down", False, "HIST_CHRONO_ERR", "Trade actually expanded alongside printed maps and records."),
            ("D", "Feudalism began for the first time", False, "HIST_CHRONO_ERR", "Feudalism preceded the printing press by centuries."),
        ],
    },
    {
        "code": "HIS_03", "subject_code": "SOC", "topic_code": "SOC_HISTORY", "concept_code": "HIST_FOUND",
        "prompt": "The Industrial Revolution first began in which country during the 18th century?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Great Britain led the Industrial Revolution due to coal, iron, capital, and textile innovations.",
        "options": [
            ("A", "Great Britain", True, None, "Correct! It started in Great Britain."),
            ("B", "Australia", False, "HIST_CHRONO_ERR", "Australia was not the birthplace of the Industrial Revolution."),
            ("C", "Brazil", False, "HIST_CHRONO_ERR", "Industrialization occurred later in South America."),
            ("D", "Egypt", False, "HIST_CHRONO_ERR", "It began in Western Europe, specifically Britain."),
        ],
    },
    {
        "code": "HIS_04", "subject_code": "SOC", "topic_code": "SOC_HISTORY", "concept_code": "HIST_FOUND",
        "prompt": "Put these events in correct chronological order: (1) Renaissance (2) Agricultural Revolution (3) Internet.", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Farming began millennia ago, the Renaissance in the 14th–17th centuries, and the Internet in the late 20th century.",
        "options": [
            ("A", "1, 2, 3", False, "HIST_CHRONO_ERR", "The Agricultural Revolution happened thousands of years before the Renaissance."),
            ("B", "2, 1, 3", True, None, "Correct! Agricultural Revolution → Renaissance → Internet."),
            ("C", "2, 3, 1", False, "HIST_CHRONO_ERR", "The Renaissance came centuries before the Internet."),
            ("D", "3, 1, 2", False, "HIST_CHRONO_ERR", "That order is reversed."),
        ],
    },
    # ---- SOCIAL STUDIES: GEOGRAPHY (4) ----
    {
        "code": "GGP_01", "subject_code": "SOC", "topic_code": "SOC_GEOGRAPHY", "concept_code": "GEO_MAPS",
        "prompt": "Which imaginary line divides the Earth into Northern and Southern Hemispheres?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "The Equator sits at 0° latitude and splits North from South.",
        "options": [
            ("A", "Prime Meridian", False, "GEO_LAT_LON_SWAP", "The Prime Meridian (0° longitude) splits East and West."),
            ("B", "Equator", True, None, "Correct! 0° latitude is the Equator."),
            ("C", "Tropic of Cancer", False, "GEO_LAT_LON_SWAP", "The Tropic of Cancer lies north of the Equator (~23.5° N)."),
            ("D", "International Date Line", False, "GEO_LAT_LON_SWAP", "That runs north-south near 180° longitude."),
        ],
    },
    {
        "code": "GGP_02", "subject_code": "SOC", "topic_code": "SOC_GEOGRAPHY", "concept_code": "GEO_MAPS",
        "prompt": "Lines of latitude measure distance in degrees:", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Latitude lines run east-west but measure how far North or South a location is from the Equator.",
        "options": [
            ("A", "East or West of the Prime Meridian", False, "GEO_LAT_LON_SWAP", "That describes longitude, not latitude."),
            ("B", "North or South of the Equator", True, None, "Correct! Latitude measures North/South."),
            ("C", "Above or below sea level", False, "GEO_LAT_LON_SWAP", "That describes elevation."),
            ("D", "From the nearest ocean", False, "GEO_LAT_LON_SWAP", "Latitude is measured from the Equator."),
        ],
    },
    {
        "code": "GGP_03", "subject_code": "SOC", "topic_code": "SOC_GEOGRAPHY", "concept_code": "GEO_MAPS",
        "prompt": "Which region generally receives the most direct sunlight throughout the year?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Areas near the Equator (low latitudes) receive direct solar rays all year.",
        "options": [
            ("A", "Polar regions near 90°", False, "GEO_CLIMATE_ERR", "High latitudes receive slanted sunlight and are cold."),
            ("B", "Regions near the Equator (0°)", True, None, "Correct! Tropical regions near 0° get direct sunlight."),
            ("C", "Tundra zones at 70° N", False, "GEO_CLIMATE_ERR", "Tundra zones are cold due to high latitude."),
            ("D", "High mountain peaks only", False, "GEO_CLIMATE_ERR", "Higher elevation is actually cooler."),
        ],
    },
    {
        "code": "GGP_04", "subject_code": "SOC", "topic_code": "SOC_GEOGRAPHY", "concept_code": "GEO_MAPS",
        "prompt": "When it is summer in the Northern Hemisphere, which season occurs in the Southern Hemisphere?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Because Earth's axis is tilted, seasons are opposite in the Northern and Southern Hemispheres.",
        "options": [
            ("A", "Summer", False, "GEO_CLIMATE_ERR", "The two hemispheres tilt differently toward the Sun."),
            ("B", "Winter", True, None, "Correct! Seasons are reversed across hemispheres."),
            ("C", "No seasons exist south of the Equator", False, "GEO_CLIMATE_ERR", "Temperate southern regions experience distinct seasons."),
            ("D", "Monsoon everywhere", False, "GEO_CLIMATE_ERR", "Monsoons are regional wind systems, not global seasons."),
        ],
    },
    # ---- SOCIAL STUDIES: CIVICS (4) ----
    {
        "code": "CIV_01", "subject_code": "SOC", "topic_code": "SOC_CIVICS", "concept_code": "CIV_GOV",
        "prompt": "Which branch of government is primarily responsible for making laws?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "The legislative branch (parliament/congress) drafts and passes laws.",
        "options": [
            ("A", "Legislative", True, None, "Correct! Legislatures make laws."),
            ("B", "Executive", False, "CIV_BRANCH_CONF", "The executive enforces and administers laws."),
            ("C", "Judicial", False, "CIV_BRANCH_CONF", "The judiciary interprets laws and settles disputes."),
            ("D", "Municipal utility", False, "CIV_BRANCH_CONF", "Utilities provide services, not national legislation."),
        ],
    },
    {
        "code": "CIV_02", "subject_code": "SOC", "topic_code": "SOC_CIVICS", "concept_code": "CIV_GOV",
        "prompt": "Which branch interprets laws and checks whether they follow the constitution?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Courts in the judicial branch interpret laws and review constitutionality.",
        "options": [
            ("A", "Executive", False, "CIV_BRANCH_CONF", "The executive enforces laws."),
            ("B", "Legislative", False, "CIV_BRANCH_CONF", "The legislative branch writes laws."),
            ("C", "Judicial", True, None, "Correct! Courts interpret laws."),
            ("D", "Military", False, "CIV_BRANCH_CONF", "The military does not interpret constitutional law."),
        ],
    },
    {
        "code": "CIV_03", "subject_code": "SOC", "topic_code": "SOC_CIVICS", "concept_code": "CIV_GOV",
        "prompt": "Why do democratic constitutions use 'separation of powers'?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Dividing authority across branches creates checks and balances to prevent abuse of power.",
        "options": [
            ("A", "To give one leader complete control", False, "CIV_BRANCH_CONF", "Separation of powers prevents concentrated control."),
            ("B", "To prevent any single branch from becoming too powerful", True, None, "Correct! Checks and balances protect democracy."),
            ("C", "To stop citizens from voting", False, "CIV_BRANCH_CONF", "Voting rights remain central to democracy."),
            ("D", "To remove the need for courts", False, "CIV_BRANCH_CONF", "Courts are one of the three independent branches."),
        ],
    },
    {
        "code": "CIV_04", "subject_code": "SOC", "topic_code": "SOC_CIVICS", "concept_code": "CIV_GOV",
        "prompt": "Which branch is led by a president or prime minister to enforce passed laws?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "The executive branch administers government departments and enforces laws.",
        "options": [
            ("A", "Judicial", False, "CIV_BRANCH_CONF", "Judges interpret laws."),
            ("B", "Legislative", False, "CIV_BRANCH_CONF", "Lawmakers draft and vote on laws."),
            ("C", "Executive", True, None, "Correct! The executive enforces laws."),
            ("D", "Editorial", False, "CIV_BRANCH_CONF", "Media is independent, not a branch of government."),
        ],
    },
    # ---- COMPUTER SCIENCE: ALGORITHMS & LOGIC (4) ----
    {
        "code": "CSL_01", "subject_code": "CS", "topic_code": "CS_ALGORITHMS", "concept_code": "CS_LOGIC",
        "prompt": "What is the result of the Boolean expression: True AND False?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.06,
        "explanation": "AND returns True only when BOTH operands are True.",
        "options": [
            ("A", "True", False, "CS_BOOL_OP_SWAP", "That would be True OR False. AND requires both sides True."),
            ("B", "False", True, None, "Correct! Both sides must be True for AND."),
            ("C", "1", False, "CS_BOOL_OP_SWAP", "In Boolean truth values, True AND False is False."),
            ("D", "Undefined", False, "CS_BOOL_OP_SWAP", "Boolean AND is always defined."),
        ],
    },
    {
        "code": "CSL_02", "subject_code": "CS", "topic_code": "CS_ALGORITHMS", "concept_code": "CS_LOGIC",
        "prompt": "What is the result of: NOT (False OR False)?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "False OR False is False; NOT False is True.",
        "options": [
            ("A", "False", False, "CS_BOOL_OP_SWAP", "Don't forget to apply the outer NOT to negate False."),
            ("B", "True", True, None, "Correct! NOT (False) evaluates to True."),
            ("C", "Null", False, "CS_BOOL_OP_SWAP", "Boolean expressions evaluate to True or False."),
            ("D", "Error", False, "CS_BOOL_OP_SWAP", "This is a valid Boolean expression."),
        ],
    },
    {
        "code": "CSL_03", "subject_code": "CS", "topic_code": "CS_ALGORITHMS", "concept_code": "CS_LOGIC",
        "prompt": "Which searching algorithm checks a sorted list by repeatedly cutting the search range in half?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "Binary search halves the sorted search interval each step.",
        "options": [
            ("A", "Linear search", False, "CS_BOOL_OP_SWAP", "Linear search checks every element one by one."),
            ("B", "Binary search", True, None, "Correct! Binary search halves the sorted list each step."),
            ("C", "Random guess", False, "CS_BOOL_OP_SWAP", "Random guessing does not systematically halve the range."),
            ("D", "Bubble sort", False, "CS_BOOL_OP_SWAP", "Bubble sort is a sorting algorithm, not a search."),
        ],
    },
    {
        "code": "CSL_04", "subject_code": "CS", "topic_code": "CS_ALGORITHMS", "concept_code": "CS_LOGIC",
        "prompt": "Which expression is True when x = 5?", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "(5 > 3) is True and (5 < 10) is True, so (x > 3) AND (x < 10) is True.",
        "options": [
            ("A", "(x > 6) AND (x < 10)", False, "CS_BOOL_OP_SWAP", "5 > 6 is False, so AND makes the whole expression False."),
            ("B", "(x > 3) AND (x < 10)", True, None, "Correct! Both comparisons are True."),
            ("C", "(x == 5) AND NOT (x > 2)", False, "CS_BOOL_OP_SWAP", "NOT (5 > 2) is False."),
            ("D", "(x < 4) OR (x > 8)", False, "CS_BOOL_OP_SWAP", "Both parts are False for x = 5."),
        ],
    },
    # ---- COMPUTER SCIENCE: BINARY & DATA (4) ----
    {
        "code": "CSB_01", "subject_code": "CS", "topic_code": "CS_BINARY", "concept_code": "CS_BIN_DATA",
        "prompt": "How many bits are in 1 byte?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.06,
        "explanation": "1 standard byte consists of 8 bits.",
        "options": [
            ("A", "4 bits", False, "CS_BIN_POS_ERR", "4 bits is a nibble, not a byte."),
            ("B", "8 bits", True, None, "Correct! 1 byte = 8 bits."),
            ("C", "10 bits", False, "CS_BIN_POS_ERR", "Bytes follow base-2 (8), not base-10."),
            ("D", "16 bits", False, "CS_BIN_POS_ERR", "16 bits is 2 bytes."),
        ],
    },
    {
        "code": "CSB_02", "subject_code": "CS", "topic_code": "CS_BINARY", "concept_code": "CS_BIN_DATA",
        "prompt": "What is the decimal value of the binary number 101?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "1×4 + 0×2 + 1×1 = 5.",
        "options": [
            ("A", "5", True, None, "Correct! 4 + 0 + 1 = 5."),
            ("B", "101", False, "CS_BIN_POS_ERR", "101 is the base-10 reading; use binary powers 4, 2, 1."),
            ("C", "3", False, "CS_BIN_POS_ERR", "Use place values 4, 2, 1 (not counting only 1s + 1)."),
            ("D", "6", False, "CS_BIN_POS_ERR", "The middle bit (2s place) is 0."),
        ],
    },
    {
        "code": "CSB_03", "subject_code": "CS", "topic_code": "CS_BINARY", "concept_code": "CS_BIN_DATA",
        "prompt": "What is the decimal value of the binary number 1010?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "1×8 + 0×4 + 1×2 + 0×1 = 10.",
        "options": [
            ("A", "12", False, "CS_BIN_POS_ERR", "Check place values: 8 + 2 = 10, not 8 + 4."),
            ("B", "10", True, None, "Correct! 8 + 0 + 2 + 0 = 10."),
            ("C", "6", False, "CS_BIN_POS_ERR", "The leftmost 1 is in the 8s place, not 4s."),
            ("D", "20", False, "CS_BIN_POS_ERR", "Check each power of 2: 8, 4, 2, 1."),
        ],
    },
    {
        "code": "CSB_04", "subject_code": "CS", "topic_code": "CS_BINARY", "concept_code": "CS_BIN_DATA",
        "prompt": "How is the decimal number 13 written in 4-bit binary?", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "13 = 8 + 4 + 0 + 1 → 1101.",
        "options": [
            ("A", "1011", False, "CS_BIN_POS_ERR", "1011 equals 8 + 2 + 1 = 11."),
            ("B", "1110", False, "CS_BIN_POS_ERR", "1110 equals 8 + 4 + 2 = 14."),
            ("C", "1101", True, None, "Correct! 8 + 4 + 0 + 1 = 13."),
            ("D", "1100", False, "CS_BIN_POS_ERR", "1100 equals 8 + 4 = 12."),
        ],
    },
    # ---- COMPUTER SCIENCE: PROGRAMMING BASICS (4) ----
    {
        "code": "CSP_01", "subject_code": "CS", "topic_code": "CS_PROGRAMMING", "concept_code": "CS_PROG_FUND",
        "prompt": "After running: x = 4; x = x + 3; what is the value of x?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.06,
        "explanation": "The right-hand side computes 4 + 3 = 7 and assigns 7 back into x.",
        "options": [
            ("A", "4", False, "CS_VAR_ASSIGN_ERR", "The second assignment overwrites x with the new value 7."),
            ("B", "7", True, None, "Correct! x becomes 4 + 3 = 7."),
            ("C", "3", False, "CS_VAR_ASSIGN_ERR", "3 is added to x, not assigned directly."),
            ("D", "Invalid equation", False, "CS_VAR_ASSIGN_ERR", "In programming, '=' assigns a new value rather than testing equality."),
        ],
    },
    {
        "code": "CSP_02", "subject_code": "CS", "topic_code": "CS_PROGRAMMING", "concept_code": "CS_PROG_FUND",
        "prompt": "How many times does a loop run if it starts at i = 0 and repeats while i < 5 (adding 1 each step)?", "difficulty": 2, "p_guess": 0.18, "p_slip": 0.08,
        "explanation": "i takes values 0, 1, 2, 3, 4 — exactly 5 iterations.",
        "options": [
            ("A", "4 times", False, "CS_LOOP_OFF_BY_ONE", "Count starting at 0: 0, 1, 2, 3, 4 is 5 iterations."),
            ("B", "5 times", True, None, "Correct! 0, 1, 2, 3, and 4."),
            ("C", "6 times", False, "CS_LOOP_OFF_BY_ONE", "i < 5 stops before i = 5."),
            ("D", "Infinite loop", False, "CS_LOOP_OFF_BY_ONE", "i increases by 1 each step, so it reaches 5 and stops."),
        ],
    },
    {
        "code": "CSP_03", "subject_code": "CS", "topic_code": "CS_PROGRAMMING", "concept_code": "CS_PROG_FUND",
        "prompt": "What is the main advantage of wrapping repeated logic inside a function?", "difficulty": 1, "p_guess": 0.20, "p_slip": 0.07,
        "explanation": "Functions allow code reuse, clearer organization, and easier maintenance.",
        "options": [
            ("A", "Reusability and cleaner structure", True, None, "Correct! Define once and call wherever needed."),
            ("B", "Prevents all runtime bugs automatically", False, "CS_VAR_ASSIGN_ERR", "Functions help isolate code, but logic bugs are still possible."),
            ("C", "Deletes all variables after booting", False, "CS_VAR_ASSIGN_ERR", "Functions manage scope, not computer boot."),
            ("D", "Doubles CPU clock speed", False, "CS_VAR_ASSIGN_ERR", "Functions organize code; they do not alter hardware speed."),
        ],
    },
    {
        "code": "CSP_04", "subject_code": "CS", "topic_code": "CS_PROGRAMMING", "concept_code": "CS_PROG_FUND",
        "prompt": "Trace: total = 0; for i in [1, 2, 3]: total = total + i * 2. What is total?", "difficulty": 3, "p_guess": 0.16, "p_slip": 0.09,
        "explanation": "Adds 1×2 (2) + 2×2 (4) + 3×2 (6) = 12.",
        "options": [
            ("A", "6", False, "CS_LOOP_OFF_BY_ONE", "6 is 1+2+3 without multiplying each i by 2 (or only the last iteration)."),
            ("B", "10", False, "CS_LOOP_OFF_BY_ONE", "Check the final iteration: 2 + 4 + 6 = 12."),
            ("C", "12", True, None, "Correct! 2 + 4 + 6 = 12."),
            ("D", "14", False, "CS_VAR_ASSIGN_ERR", "Check arithmetic: 2 + 4 = 6, 6 + 6 = 12."),
        ],
    },
]
