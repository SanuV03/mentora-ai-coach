import sqlite3


def seed_database():
    conn = sqlite3.connect("mentora.db")
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS questions")

    cursor.execute("""
    CREATE TABLE questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL,
        difficulty INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        correct_answer TEXT NOT NULL
    )
    """)

    # NOTE: each topic/difficulty pair now has 3+ questions instead of 1.
    # This is what actually fixes "easier question shows the same question" —
    # /api/questions/next can now exclude the just-seen id and still find
    # a different question in the same pool.
    questions_data = [
        # --- ALGEBRAIC EQUATIONS ---
        {"topic": "algebra", "difficulty": 1, "question_text": "Solve for $x$: $$3x - 7 = 11$$", "correct_answer": "6"},
        {"topic": "algebra", "difficulty": 1, "question_text": "Solve for $y$: $$5y + 12 = 32$$", "correct_answer": "4"},
        {"topic": "algebra", "difficulty": 1, "question_text": "Solve for $x$: $$2x + 9 = 19$$", "correct_answer": "5"},
        {"topic": "algebra", "difficulty": 1, "question_text": "Solve for $x$: $$4x - 3 = 13$$", "correct_answer": "4"},

        {"topic": "algebra", "difficulty": 2, "question_text": "Solve by expanding brackets: $$3(x - 2) + 4x = 8$$", "correct_answer": "2"},
        {"topic": "algebra", "difficulty": 2, "question_text": "Solve for $x$: $$2(x + 3) - 5 = 3x - 4$$", "correct_answer": "5"},
        {"topic": "algebra", "difficulty": 2, "question_text": "Solve the simultaneous equations: $$x + y = 10, \\quad x - y = 4$$", "correct_answer": "x=7, y=3"},
        {"topic": "algebra", "difficulty": 2, "question_text": "Solve for $x$: $$5(x - 1) = 2(x + 4)$$", "correct_answer": "x = 13/3"},

        {"topic": "algebra", "difficulty": 3, "question_text": "Solve the quadratic equation: $$x^2 - 5x + 6 = 0$$", "correct_answer": "2 or 3"},
        {"topic": "algebra", "difficulty": 3, "question_text": "Solve the quadratic equation: $$x^2 + 2x - 15 = 0$$", "correct_answer": "3 or -5"},
        {"topic": "algebra", "difficulty": 3, "question_text": "Solve using the quadratic formula: $$2x^2 - 3x - 5 = 0$$", "correct_answer": "5/2 or -1"},

        # --- ALGEBRAIC FRACTIONS ---
        {"topic": "fractions", "difficulty": 1, "question_text": "Solve for $x$: $$\\frac{x}{4} = 3$$", "correct_answer": "12"},
        {"topic": "fractions", "difficulty": 1, "question_text": "Solve for $x$: $$\\frac{x}{5} = 6$$", "correct_answer": "30"},
        {"topic": "fractions", "difficulty": 1, "question_text": "Simplify: $$\\frac{6x}{9}$$", "correct_answer": "2x/3"},

        {"topic": "fractions", "difficulty": 2, "question_text": "Solve for $x$: $$\\frac{x}{2} + \\frac{x}{3} = 5$$", "correct_answer": "6"},
        {"topic": "fractions", "difficulty": 2, "question_text": "Solve for $x$: $$\\frac{2x}{3} - \\frac{x}{4} = 5$$", "correct_answer": "12"},
        {"topic": "fractions", "difficulty": 2, "question_text": "Simplify: $$\\frac{x^2 - 4}{x + 2}$$", "correct_answer": "x - 2"},

        {"topic": "fractions", "difficulty": 3, "question_text": "Solve for $x$: $$\\frac{2x + 1}{3} - \\frac{x - 2}{4} = 2$$", "correct_answer": "2"},
        {"topic": "fractions", "difficulty": 3, "question_text": "Solve for $x$: $$\\frac{3}{x} + \\frac{2}{x + 1} = 1$$", "correct_answer": "x = 1 or x = -3"},
        {"topic": "fractions", "difficulty": 3, "question_text": "Simplify fully: $$\\frac{x^2 - 9}{x^2 + x - 6}$$", "correct_answer": "(x-3)/(x-2)"},

        # --- GEOMETRY ---
        {"topic": "geometry", "difficulty": 1, "question_text": "In a right-angled triangle, base = $3\\text{ cm}$ and height = $4\\text{ cm}$. Calculate the hypotenuse $c$.", "correct_answer": "5"},
        {"topic": "geometry", "difficulty": 1, "question_text": "In a right-angled triangle, the two shorter sides are $6\\text{ cm}$ and $8\\text{ cm}$. Find the hypotenuse.", "correct_answer": "10"},
        {"topic": "geometry", "difficulty": 1, "question_text": "A triangle has angles $50^\\circ$ and $70^\\circ$. Find the third angle.", "correct_answer": "60"},

        {"topic": "geometry", "difficulty": 2, "question_text": "In cyclic quadrilateral $ABCD$, interior angle $\\angle ABC = 105^\\circ$. Find opposite angle $\\angle ADC$.", "correct_answer": "75"},
        {"topic": "geometry", "difficulty": 2, "question_text": "Two angles on a straight line are in the ratio $2:3$. Find the smaller angle.", "correct_answer": "72"},
        {"topic": "geometry", "difficulty": 2, "question_text": "An exterior angle of a regular polygon is $40^\\circ$. How many sides does the polygon have?", "correct_answer": "9"},

        {"topic": "geometry", "difficulty": 3, "question_text": "A chord of length $16\\text{ cm}$ is in a circle of radius $10\\text{ cm}$. Find the perpendicular distance from the center to the chord.", "correct_answer": "6"},
        {"topic": "geometry", "difficulty": 3, "question_text": "Two tangents from an external point to a circle meet at $70^\\circ$. Find the angle subtended by the chord of contact at the centre.", "correct_answer": "110"},
        {"topic": "geometry", "difficulty": 3, "question_text": "A circle has radius $13\\text{ cm}$. A chord is $10\\text{ cm}$ from the centre. Find the chord's length.", "correct_answer": "24"},
        {"topic": "geometry", "difficulty": 3, "question_text": "In triangle $ABC$, $AB = AC$ and $\\angle BAC = 40^\\circ$. Find $\\angle ABC$.", "correct_answer": "70"},

        # --- INDICES & LOGARITHMS ---
        {"topic": "indices", "difficulty": 1, "question_text": "Simplify: $$2^3 \\times 2^4$$", "correct_answer": "128"},
        {"topic": "indices", "difficulty": 1, "question_text": "Simplify: $$5^6 \\div 5^4$$", "correct_answer": "25"},
        {"topic": "indices", "difficulty": 1, "question_text": "Evaluate: $$3^0 + 4^1$$", "correct_answer": "5"},
        {"topic": "indices", "difficulty": 1, "question_text": "Simplify: $$(x^3)^2$$", "correct_answer": "x^6"},

        {"topic": "indices", "difficulty": 2, "question_text": "Solve for $x$: $$2^x = 32$$", "correct_answer": "5"},
        {"topic": "indices", "difficulty": 2, "question_text": "Simplify: $$\\frac{x^5 \\times x^2}{x^4}$$", "correct_answer": "x^3"},
        {"topic": "indices", "difficulty": 2, "question_text": "Evaluate: $$27^{\\frac{1}{3}}$$", "correct_answer": "3"},
        {"topic": "indices", "difficulty": 2, "question_text": "Solve for $x$: $$3^{x+1} = 27$$", "correct_answer": "2"},

        {"topic": "indices", "difficulty": 3, "question_text": "Solve for $x$: $$4^{2x - 1} = 8^{x}$$", "correct_answer": "x = 3/2"},
        {"topic": "indices", "difficulty": 3, "question_text": "Simplify fully: $$\\left(\\frac{2x^2}{y}\\right)^3 \\div \\frac{4x^3}{y^2}$$", "correct_answer": "2x^3/y"},
        {"topic": "indices", "difficulty": 3, "question_text": "Evaluate: $$\\left(\\frac{1}{9}\\right)^{-\\frac{1}{2}}$$", "correct_answer": "3"},
    ]

    for q in questions_data:
        cursor.execute("""
        INSERT INTO questions (topic, difficulty, question_text, correct_answer)
        VALUES (?, ?, ?, ?)
        """, (q["topic"], q["difficulty"], q["question_text"], q["correct_answer"]))

    conn.commit()
    conn.close()
    print(f"Database successfully seeded with {len(questions_data)} questions across 3 topics.")


if __name__ == "__main__":
    seed_database()