import streamlit as st
import json
from datetime import datetime
from pathlib import Path

# -----------------------------
# REQUIRED VARIABLE TYPES
# -----------------------------
version_float = 1.0                  # float
allowed_file_types = frozenset({".json"})   # frozenset
used_files = set()                   # set
student_record = {}                  # dict
is_valid = False                     # bool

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
    allowed_specials = set([" ", "-", "'"])   # set
    if len(name.strip()) == 0:
        return False

    # for loop for validation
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
    # while loop for validation idea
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

    average_score = total_score / len(questions)   # float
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

def load_existing_result(uploaded_file):
    try:
        return json.load(uploaded_file)
    except Exception:
        return None

# -----------------------------
# STREAMLIT PAGE
# -----------------------------
st.set_page_config(page_title="Growth Mindset Survey", page_icon="🧠", layout="centered")
st.title("🧠 Growth Mindset Beliefs and Response to Academic Challenges Survey")

# -----------------------------
# LOAD EXTERNAL SURVEY FILE
# -----------------------------
try:
    survey_data = load_survey_data("questions.json")
except Exception as e:
    st.error(f"Error loading questions.json: {e}")
    st.stop()

survey_title = survey_data["title"]          # str
answer_scale = survey_data["answer_scale"]   # list
questions = survey_data["questions"]         # list
result_categories = survey_data["result_categories"]  # list

# tuple example
score_range_tuple = (0, len(questions) * 4)  # tuple

st.write(f"**Survey loaded from external file:** questions.json")
st.write(f"**Possible total score range:** {score_range_tuple[0]} to {score_range_tuple[1]}")

# -----------------------------
# START OPTION
# -----------------------------
menu_choice = st.radio(
    "Choose an option:",
    ["Start New Questionnaire", "Load Existing Result"]
)

# -----------------------------
# OPTION 1: LOAD EXISTING RESULT
# -----------------------------
if menu_choice == "Load Existing Result":
    uploaded_result = st.file_uploader("Upload a saved JSON result file", type=["json"])

    if uploaded_result is not None:
        loaded_data = load_existing_result(uploaded_result)

        if loaded_data:
            st.success("Result file loaded successfully.")
            st.subheader("Saved Result")
            st.json(loaded_data)
        else:
            st.error("Could not read the uploaded JSON file.")

# -----------------------------
# OPTION 2: START NEW QUESTIONNAIRE
# -----------------------------
elif menu_choice == "Start New Questionnaire":
    st.subheader("Student Information")

    given_name = st.text_input("Given Name")
    surname = st.text_input("Surname")
    dob = st.text_input("Date of Birth (YYYY-MM-DD)")
    student_id = st.text_input("Student ID (digits only)")

    st.subheader("Survey Questions")

    answers_dict = {}

    option_labels = [item["label"] for item in answer_scale]

    # range usage
    for i in range(len(questions)):
        q = questions[i]
        choice_label = st.radio(
            f"Q{q['id']}. {q['text']}",
            option_labels,
            key=f"q_{q['id']}"
        )

        # find selected score
        selected_score = None
        for item in answer_scale:
            if item["label"] == choice_label:
                selected_score = item["score"]
                break

        answers_dict[str(q["id"])] = {
            "label": choice_label,
            "score": selected_score
        }

    if st.button("Submit Survey"):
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
            for err in errors:
                st.error(err)
        else:
            is_valid = True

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

            st.success("Survey completed successfully.")
            st.subheader("Final Result")
            st.write(f"**Total Score:** {total_score}")
            st.write(f"**Average Score:** {average_score:.2f}")
            st.write(f"**Category:** {result_label}")
            st.write(f"**Description:** {result_description}")

            json_text = json.dumps(student_record, indent=2)

            save_file_name = f"{student_id}_growth_mindset_result.json"
            save_result_json(save_file_name, student_record)

            st.download_button(
                label="Download Result as JSON",
                data=json_text,
                file_name=save_file_name,
                mime="application/json"
            )

            with st.expander("See detailed answers"):
                st.json(student_record)