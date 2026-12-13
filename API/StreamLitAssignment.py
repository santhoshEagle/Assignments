import streamlit as st


def get_grade(mark):
    if mark >= 90:
        return "A"
    elif mark >= 80:
        return "B"
    elif mark >= 70:
        return "C"
    elif mark >= 60:
        return "D"
    else:
        return "E"


# Initialize persistent storage across Streamlit reruns
if "students" not in st.session_state:
    st.session_state.students = []

st.title("Student Grade Manager")

# Form to add a student
with st.form("add_student_form", clear_on_submit=True):
    name = st.text_input("Student Name", placeholder="e.g., Priya")
    mark = st.number_input(
        "Mark (0 - 100)",
        min_value=0,
        max_value=100,
        step=1,
        value=None,
        placeholder="Enter a whole number between 0 and 100",
    )
    submitted = st.form_submit_button("Add Student")

    if submitted:
        clean_name = name.strip()
        if not clean_name:
            st.error("Name cannot be empty.")
        elif mark is None or not (0 <= mark <= 100):
            st.error("Please enter a valid mark between 0 and 100.")
        else:
            grade = get_grade(mark)
            st.session_state.students.append(
                {"Name": clean_name, "Mark": int(mark), "Grade": grade}
            )
            st.success(f"Added {clean_name} (Mark: {int(mark)}, Grade: {grade})")

# Display results table and class metrics
if st.session_state.students:
    st.subheader("Student Results")
    st.table(st.session_state.students)

    marks = [student["Mark"] for student in st.session_state.students]
    average = sum(marks) / len(marks)
    highest = max(marks)
    lowest = min(marks)

    col1, col2, col3 = st.columns(3)
    col1.metric("Class Average", f"{average:.1f}")
    col2.metric("Highest Mark", highest)
    col3.metric("Lowest Mark", lowest)
else:
    st.info("No students added yet. Use the form above to add your first student.")