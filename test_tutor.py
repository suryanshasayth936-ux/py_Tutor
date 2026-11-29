"""
Test suite demonstrating the Student Tutor functionality and constraints.
"""

import json
from tutor import StudentTutor


def test_student_tutor():
    tutor = StudentTutor()

    test_cases = [
        "2+2=",
        "Latest PM of India",
        "Chemical formula of water",
        "Capital of Japan",
    ]

    print("Running Student Tutor verification tests...\n")
    for q in test_cases:
        result = tutor.ask(q)
        print(f"Question : {q}")
        print(f"Response : {json.dumps(result)}")
        print(f"Valid dict: {isinstance(result, dict)}")
        print(f"Has answer: {'answer' in result}")
        # Verify single line constraint
        answer_lines = result["answer"].strip().splitlines()
        print(f"Line count: {len(answer_lines)} (Constraint <= 1 line: {len(answer_lines) <= 1})")
        print("-" * 50)


if __name__ == "__main__":
    test_student_tutor()
