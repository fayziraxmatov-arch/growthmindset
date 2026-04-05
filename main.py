import json
from datetime import datetime
from pathlib import Path

# -----------------------------
# REQUIRED VARIABLE TYPES
# -----------------------------
version_float = 1.0
allowed_file_types = frozenset({".json"})
used_files = set()
student_record = {}
is_valid = False

# -----------------------------
# LOAD QUESTIONS FROM EXTERNAL FILE
# -----------------------------
def load_survey_data(file_path: str) -> dict:
    path = Path(file_path)
    if path.suffix not in allowed_file_types:
        raise ValueError("Only JSON files are allowed.")
    used_files.add(str(path))
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

# -----------------------------
# VALIDATION FUNCTIONS
# -----------------------------
def validate_name(name: str) -> bool:
    allowed_specials = set([" ", "-", "'"])
    if len(name.strip()) == 0:
        return False

    for ch in name:
        if not (ch.isalpha() or ch in allowed_specials):
            return False
    return True

def validate_dob(dob: str) -> bool:
    try:
        datetime.strptime(dob, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def validate_student_id(student_id: str) -> bool:
    i = 0
    while i < len(student_id):
        if not student_id[i].isdigit():
            return False
        i += 1
    return len(student_id) > 0

# -----------------------------
# SCORE FUNCTIONS
# -----------------------------
def apply_reverse_scoring(score: int) -> int:
    return 4 - score

def calculate_result(questions: list, answers_dict: dict) -> tuple:
    total_score = 0
    answer_details = []

    for q in questions:
        qid = str(q["id"])
        selected_label = answers_dict[qid]["label"]
        selected_score = answers_dict[qid]["score"]

        final_score = apply_reverse_scoring(selected_score) if q["reverse"] else selected_score
        total_score += final_score

        answer_details.append({
            "question_id": q["id"],
            "question_text": q["text"],
            "selected_option": selected_label,
            "original_score": selected_score,
            "reverse_scored": q["reverse"],
            "final_score_used": final_score
        })

    average_score = total_score / len(questions)
    return total_score, average_score, answer_details

def interpret_score(score: int, result_categories: list) -> tuple:
    for category in result_categories:
        if category["min_score"] <= score <= category["max_score"]:
            return category["label"], category["description"]
    return "Unknown", "No matching category found."

# -----------------------------
# SAVE / LOAD FUNCTIONS
# -----------------------------
def save_result_json(file_name: str, data: dict):
    with open(file_name, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def load_existing_result():
    student_id = input("Enter Student ID to load result: ").strip()
    file_name = f"{student_id}_growth_mindset_result.json"

    try:
        with open(file_name, "r", encoding="utf-8") as f:
            loaded_data = json.load(f)

        print("\n========== SAVED RESULT ==========")
        print(f"Given Name        : {loaded_data['given_name']}")
        print(f"Surname           : {loaded_data['surname']}")
        print(f"Date of Birth     : {loaded_data['date_of_birth']}")
        print(f"Student ID        : {loaded_data['student_id']}")
        print(f"Survey Title      : {loaded_data['survey_title']}")
        print(f"Total Score       : {loaded_data['total_score']}")
        print(f"Average Score     : {loaded_data['average_score']:.2f}")
        print(f"Result Category   : {loaded_data['result_label']}")
        print(f"Description       : {loaded_data['result_description']}")
        print("==================================")
    except FileNotFoundError:
        print("No saved result file found for this Student ID.")
    except Exception as e:
        print(f"Error loading file: {e}")

# -----------------------------
# START NEW QUESTIONNAIRE
# -----------------------------
def start_new_questionnaire(survey_data: dict):
    global is_valid
    global student_record

    survey_title = survey_data["title"]
    answer_scale = survey_data["answer_scale"]
    questions = survey_data["questions"]
    result_categories = survey_data["result_categories"]

    print("\n==========================================")
    print(survey_title)
    print("==========================================")
    print("Please enter student information below.")

    given_name = input("Given Name: ").strip()
    surname = input("Surname: ").strip()
    dob = input("Date of Birth (YYYY-MM-DD): ").strip()
    student_id = input("Student ID (digits only): ").strip()

    errors = []

    if not validate_name(given_name):
        errors.append("Given Name is invalid. Use only letters, spaces, hyphens, and apostrophes.")
    if not validate_name(surname):
        errors.append("Surname is invalid. Use only letters, spaces, hyphens, and apostrophes.")
    if not validate_dob(dob):
        errors.append("Date of Birth is invalid. Use correct YYYY-MM-DD format.")
    if not validate_student_id(student_id):
        errors.append("Student ID must contain digits only.")

    if len(errors) > 0:
        print("\nValidation Errors:")
        for err in errors:
            print(f"- {err}")
        return
    else:
        is_valid = True

    print("\nAnswer Scale:")
    for item in answer_scale:
        print(f"{item['score']} = {item['label']}")

    answers_dict = {}
    score_to_label = {item["score"]: item["label"] for item in answer_scale}

    for q in questions:
        while True:
            try:
                print(f"\nQ{q['id']}. {q['text']}")
                answer = int(input("Enter your answer (0-4): "))

                if answer in score_to_label:
                    answers_dict[str(q["id"])] = {
                        "label": score_to_label[answer],
                        "score": answer
                    }
                    break
                else:
                    print("Invalid choice. Please enter a number between 0 and 4.")
            except ValueError:
                print("Invalid input. Please enter a valid number.")

    if is_valid:
        total_score, average_score, answer_details = calculate_result(questions, answers_dict)
        result_label, result_description = interpret_score(total_score, result_categories)

        student_record = {
            "given_name": given_name,
            "surname": surname,
            "date_of_birth": dob,
            "student_id": student_id,
            "survey_title": survey_title,
            "total_score": total_score,
            "average_score": average_score,
            "result_label": result_label,
            "result_description": result_description,
            "answers": answer_details,
            "version": version_float
        }

        print("\n========== FINAL RESULT ==========")
        print(f"Total Score       : {total_score} / {len(questions) * 4}")
        print(f"Average Score     : {average_score:.2f}")
        print(f"Result Category   : {result_label}")
        print(f"Description       : {result_description}")
        print("==================================")

        save_file_name = f"{student_id}_growth_mindset_result.json"
        save_result_json(save_file_name, student_record)
        print(f"Result saved successfully as: {save_file_name}")

# -----------------------------
# MAIN MENU
# -----------------------------
def main():
    try:
        survey_data = load_survey_data("questions.json")
    except Exception as e:
        print(f"Error loading questions.json: {e}")
        return

    questions = survey_data["questions"]
    score_range_tuple = (0, len(questions) * 4)

    while True:
        print("\n====================================")
        print("      GROWTH MINDSET SURVEY APP     ")
        print("====================================")
        print(f"Survey loaded from external file: questions.json")
        print(f"Possible total score range: {score_range_tuple[0]} to {score_range_tuple[1]}")
        print("------------------------------------")
        print("1. Start New Questionnaire")
        print("2. Load Existing Result")
        print("3. Exit")

        choice = input("Choose an option (1-3): ").strip()

        if choice == "1":
            start_new_questionnaire(survey_data)
        elif choice == "2":
            load_existing_result()
        elif choice == "3":
            print("Thank you for using the program. Goodbye!")
            break
        else:
            print("Invalid choice. Please choose 1, 2, or 3.")

if __name__ == "__main__":
    main()