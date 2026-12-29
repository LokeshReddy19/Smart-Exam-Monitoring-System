AI_DEMO_ANSWER_KEY = (0, 1, 1, 0, 0)
AI_DEMO_OPTION_COUNT = 4


def grade_ai_demo_answers(answers: list[int]) -> int:
    if len(answers) != len(AI_DEMO_ANSWER_KEY):
        raise ValueError(f"Submit exactly {len(AI_DEMO_ANSWER_KEY)} answers.")
    if any(answer < 0 or answer >= AI_DEMO_OPTION_COUNT for answer in answers):
        raise ValueError("Each answer must select a valid option.")
    return sum(
        answer == correct_answer
        for answer, correct_answer in zip(answers, AI_DEMO_ANSWER_KEY)
    )
