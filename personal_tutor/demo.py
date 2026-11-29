"""
Demonstration script showing a multi-turn conversation with the Personal Tutor.
"""

from personal_tutor import PersonalTutorSession


def run_demo():
    print("Initializing Personal Tutor Demo...\n")
    session = PersonalTutorSession()

    # Step 1: Student presents a problem
    turn_1 = "I need help with this math problem: 2x + 7 = 19. I don't know where to start."
    print(f"Student: {turn_1}\n")
    reply_1 = session.send_message(turn_1)
    print(f"Tutor:\n{reply_1}\n")
    print("-" * 60)

    # Step 2: Student attempts the first step guided by the tutor
    turn_2 = "Subtract 7 from both sides, so 2x = 12?"
    print(f"\nStudent: {turn_2}\n")
    reply_2 = session.send_message(turn_2)
    print(f"Tutor:\n{reply_2}\n")
    print("-" * 60)


if __name__ == "__main__":
    run_demo()
