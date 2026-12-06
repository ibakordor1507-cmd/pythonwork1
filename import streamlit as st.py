import streamlit as st
import numpy as np
import io
import contextlib
import json
import os
import hashlib
import re
import secrets
import string

# Set page layout and title
st.set_page_config(page_title="Python Helper", page_icon="🐍", layout="wide")

DATA_FILE = "user_progress.json"

# ---------------------------------------------------------
# HELPER FUNCTIONS FOR VALIDATION, LOGIN & PROGRESS SAVING
# ---------------------------------------------------------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def is_valid_gmail(email):
    pattern = r"^[a-zA-Z0-9._%+-]+@gmail\.com$"
    return bool(re.match(pattern, email.strip().lower()))

def check_password_strength(password):
    weak_passwords = {
        "password", "12345678", "123456789", "qwerty123",
        "admin123", "welcome1", "python123", "iloveyou", "pass@123"
    }
    errors = []
    if len(password) < 8:
        errors.append("At least 8 characters long")
    if not re.search(r"[A-Z]", password):
        errors.append("At least one uppercase letter (A–Z)")
    if not re.search(r"[a-z]", password):
        errors.append("At least one lowercase letter (a–z)")
    if not re.search(r"\d", password):
        errors.append("At least one number (0–9)")
    if not re.search(r"[!@#$%^&*(),.?\":{}|<>_\-+=/\\[\]~`]", password):
        errors.append("At least one special character (!@#$%^&*)")
    if password.lower() in weak_passwords:
        errors.append("Cannot be a common or easily guessed password")
    return errors

def suggest_strong_password():
    words = ["Py", "Code", "Data", "Logic", "Loop", "Num", "Algo", "Byte"]
    specials = "!@#$%&*"
    part1 = secrets.choice(words)
    part2 = secrets.choice(words).lower()
    digits = "".join(secrets.choice(string.digits) for _ in range(3))
    sym = secrets.choice(specials)
    return f"{part1}{sym}{part2}{digits}"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def mark_topic_completed(topic_id):
    email = st.session_state.get("user_email")
    if email:
        data = load_data()
        if email in data:
            if topic_id not in data[email]["completed_topics"]:
                data[email]["completed_topics"].append(topic_id)
                save_data(data)

def save_quiz_score(score, total):
    email = st.session_state.get("user_email")
    if email:
        data = load_data()
        if email in data:
            if score > data[email].get("best_quiz_score", 0):
                data[email]["best_quiz_score"] = score
            data[email]["quiz_total"] = total
            save_data(data)

# Initialize session state
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_email" not in st.session_state:
    st.session_state.user_email = ""
if "username" not in st.session_state:
    st.session_state.username = ""
if "suggested_pw" not in st.session_state:
    st.session_state.suggested_pw = suggest_strong_password()

# ---------------------------------------------------------
# LOGIN / SIGN UP SCREEN
# ---------------------------------------------------------
if not st.session_state.logged_in:
    st.title("🐍 Python Study Companion & Coding Lab")
    st.subheader("🔐 Student Login & Progress Tracker")
    st.write("Sign in with your **@gmail.com** account to save your coding progress and quiz scores.")

    tab_login, tab_register = st.tabs(["Login", "Create Account"])

    with tab_login:
        login_email = st.text_input("Gmail Address", placeholder="yourname@gmail.com", key="login_email").strip().lower()
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            data = load_data()
            if not is_valid_gmail(login_email):
                st.error("Please enter a valid @gmail.com address.")
            elif login_email in data and data[login_email]["password"] == hash_password(login_pass):
                st.session_state.logged_in = True
                st.session_state.user_email = login_email
                st.session_state.username = data[login_email]["username"]
                st.rerun()
            else:
                st.error("Invalid Gmail address or password.")

    with tab_register:
        new_name = st.text_input("Username (Your Display Name)", placeholder="e.g., Ibakordor", key="reg_name").strip()
        new_email = st.text_input("Gmail Account (Only @gmail.com allowed)", placeholder="yourname@gmail.com", key="reg_email").strip().lower()
        new_pass = st.text_input("Create Strong Password", type="password", key="reg_pass")
        confirm_pass = st.text_input("Confirm Password", type="password", key="reg_confirm")

        # Strong Password Suggestion Box
        col_sug1, col_sug2 = st.columns([3, 1])
        with col_sug1:
            st.info(f"💡 **Strong Password Suggestion:** `{st.session_state.suggested_pw}`")
        with col_sug2:
            if st.button("🔄 New Suggestion"):
                st.session_state.suggested_pw = suggest_strong_password()
                st.rerun()

        st.caption(
            "Password rules: Minimum **8 characters**, with at least **1 uppercase**, **1 lowercase**, "
            "**1 number**, and **1 special character** (`!@#$%^&*`)."
        )

        if st.button("Create Account"):
            data = load_data()
            pw_errors = check_password_strength(new_pass)

            if not new_name:
                st.warning("Please enter your username.")
            elif not is_valid_gmail(new_email):
                st.error("Only valid **@gmail.com** accounts are accepted (e.g., `student@gmail.com`).")
            elif new_email in data:
                st.error("This Gmail account is already registered. Please log in instead.")
            elif pw_errors:
                st.error("Your password is too weak! Please include:\n- " + "\n- ".join(pw_errors))
            elif new_pass != confirm_pass:
                st.error("Passwords do not match.")
            else:
                data[new_email] = {
                    "username": new_name,
                    "password": hash_password(new_pass),
                    "completed_topics": [],
                    "best_quiz_score": 0,
                    "quiz_total": 10
                }
                save_data(data)
                st.success(f"Account created for **{new_name}** (`{new_email}`)! Switch to the Login tab to sign in.")

    st.stop()

# ---------------------------------------------------------
# LOGGED-IN APPLICATION
# ---------------------------------------------------------
current_email = st.session_state.user_email
current_user = st.session_state.username
all_users_data = load_data()
user_record = all_users_data.get(
    current_email,
    {"username": current_user, "completed_topics": [], "best_quiz_score": 0, "quiz_total": 10}
)
completed_list = user_record.get("completed_topics", [])
TOTAL_TOPICS = 28

st.title("🐍 Python Study Companion & Coding Lab")

# Sidebar User Profile & Progress Tracker
st.sidebar.markdown(f"### 👤 Welcome, **{current_user}**!")
st.sidebar.caption(f"📧 {current_email}")
progress_pct = min(len(completed_list) / TOTAL_TOPICS, 1.0)
st.sidebar.progress(progress_pct)
st.sidebar.caption(f"Topics Practiced: **{len(completed_list)} / {TOTAL_TOPICS}**")
st.sidebar.caption(f"Best Quiz Score: **{user_record.get('best_quiz_score', 0)} / {user_record.get('quiz_total', 10)}**")

if st.sidebar.button("🚪 Logout"):
    st.session_state.logged_in = False
    st.session_state.user_email = ""
    st.session_state.username = ""
    st.rerun()

st.sidebar.markdown("---")

choice = st.sidebar.radio(
    "Choose a Module:",
    [
        "Unit I: Introduction and the different Data Types",
        "Unit II: Control structure and exceptional handling",
        "Unit III: Functions, Scope of variables Recursion",
        "Unit IV: Introduction to NumPy",
        "Interactive Syllabus Quiz"
    ]
)

def learn_and_code(title, definition, example_code, key_id=None):
    if key_id is None:
        key_id = title
    is_done = key_id in completed_list
    badge = "✅ " if is_done else "📘 "

    with st.expander(f"{badge}{title}", expanded=False):
        st.write(definition)
        st.markdown("**Example:**")
        st.code(example_code, language="python")
        
        st.markdown("**💻 Try Coding It Yourself:**")
        user_code = st.text_area(
            "Write your Python code below:",
            value="",
            height=110,
            key=f"code_{key_id}"
        )
        if st.button("▶ Run Code", key=f"btn_{key_id}"):
            if not user_code.strip():
                st.warning("Please write some Python code first before running!")
            else:
                output_buffer = io.StringIO()
                try:
                    with contextlib.redirect_stdout(output_buffer):
                        exec(user_code, {"np": np})
                    res = output_buffer.getvalue()
                    st.code(res if res else "(Executed with no print output)", language="text")
                    mark_topic_completed(key_id)
                    st.toast(f"Progress saved for: {title}!")
                except Exception as e:
                    st.error(f"{type(e).__name__}: {e}")

# ---------------------------------------------------------
# UNIT I
# ---------------------------------------------------------
if choice == "Unit I: Introduction and the different Data Types":
    st.header("Unit I: Introduction & Data Types")
    st.subheader("1. What is Python?")
    st.write(
        "**Python** is a high-level, interpreted, general-purpose programming language known for its simple, "
        "English-like syntax. It uses **dynamic typing**, meaning you don't have to declare a variable's data type "
        "before using it because Python detects it automatically."
    )
    st.markdown("---")
    st.subheader("2. Python Data Types")
    tab1, tab2, tab3 = st.tabs([
        "Basic Data Types", 
        "Collection Data Types", 
        "Other Data Types"
    ])
    with tab1:
        learn_and_code(
            "String (str)",
            "An immutable sequence of characters enclosed in single, double, or triple quotes.",
            'z = "Hello, Python!"\nprint(z)'
        )
        learn_and_code(
            "Integer (int)",
            "Whole numbers (positive, negative, or zero) without any decimal point.",
            'age = 18\nprint(age + 2)'
        )
        learn_and_code(
            "Float (float)",
            "Real numbers that contain a decimal point or use scientific notation.",
            'pi = 3.14\nprint(pi * 2)'
        )
        learn_and_code(
            "Boolean (bool)",
            "Represents logical truth values and can only be `True` or `False`.",
            'is_student = True\nprint(is_student)'
        )
    with tab2:
        learn_and_code(
            "List (list)",
            "An ordered, mutable collection that allows duplicate items, written with square brackets `[]`.",
            'fruits = ["apple", "banana", "apple"]\nfruits.append("cherry")\nprint(fruits)',
            "list"
        )
        learn_and_code(
            "Tuple (tuple)",
            "An ordered, immutable (unchangeable) collection that allows duplicates, written with parentheses `()`.",
            'coords = (10, 20)\nprint(coords[0])'
        )
        learn_and_code(
            "Set (set)",
            "An unordered, mutable collection of unique items (automatically removes duplicates), written with `{}`.",
            'nums = {1, 2, 2, 3}\nprint(nums)'
        )
        learn_and_code(
            "Dictionary (dict)",
            "An ordered (Python 3.7+), mutable collection of `key: value` pairs with unique keys, written with `{}`.",
            'student = {"name": "Riya", "age": 18}\nprint(student["name"])',
            "dict"
        )
    with tab3:
        learn_and_code(
            "NoneType (None)",
            "Represents the intentional absence of a value or a null object.",
            'result = None\nprint(result)\nprint(type(result))',
            "none"
        )
        learn_and_code(
            "Range (range)",
            "Represents an immutable sequence of numbers, commonly used in loops.",
            'r = range(1, 5)\nprint(list(r))',
        )

# ---------------------------------------------------------
# UNIT II
# ---------------------------------------------------------
elif choice == "Unit II: Control structure and exceptional handling":
    st.header("Unit II: Control Structures & Exception Handling")
    st.write(
        "Control structures decide the flow of execution in a Python program, while exception handling "
        "prevents runtime errors from crashing your code."
    )
    st.markdown("---")
    tab1, tab2 = st.tabs([
        "Control Structures (Conditionals & Loops)",
        "Exception Handling"
    ])
    with tab1:
        learn_and_code(
            "Conditional Statements (if / elif / else)",
            "Executes different blocks of code depending on whether a condition evaluates to `True` or `False`.",
            'marks = 85\nif marks >= 80:\n    print("Distinction")\nelif marks >= 40:\n    print("Pass")\nelse:\n    print("Fail")',
        )
        learn_and_code(
            "For Loop (for)",
            "Repeats an action once for each item in a sequence",
            'fruits = ["apple", "banana", "mango"]\nfor fruit in fruits:\n    print(fruit)\n\nfor number in range(1, 6):\n    print(number)',
        )
        learn_and_code(
            "While Loop (while)",
            "Repeats a block of code as long as a specified condition remains `True`.",
            'count = 1\nwhile count <= 3:\n    print("Count:", count)\n    count += 1',
        )
        learn_and_code(
            "Loop Control Statements (break & continue)",
            "`break` exits the loop immediately, while `continue` skips the current iteration and moves to the next one.",
            'for n in range(1, 6):\n    if n == 3:\n        continue  # skips 3\n    if n == 5:\n        break     # stops at 5\n    print(n)',
        )
    with tab2:
        st.markdown("#### Exception Handling Structure (`try` / `except` / `else` / `finally`)")
        learn_and_code(
            "How try, except, else & finally Work Together",
            "`try` tests risky code, `except` catches errors, `else` runs only if no error occurred, and `finally` always executes at the end.",
            'try:\n    x = 10 / 2\nexcept ZeroDivisionError:\n    print("Error!")\nelse:\n    print("Success:", x)\nfinally:\n    print("Execution finished.")',
            "try_else_finally"
        )
        st.markdown("#### Common Built-in Python Exceptions (Click any error to learn & code)")
        learn_and_code(
            "1. ZeroDivisionError",
            "Raised when a number is divided or modulo-divided by zero (`0`).",
            'try:\n    print(10 / 0)\nexcept ZeroDivisionError:\n    print("Cannot divide by zero!")'
        )
        learn_and_code(
            "2. ValueError",
            "Raised when a function receives an argument of the right data type, but an inappropriate value (e.g., converting `'abc'` to `int`).",
            'try:\n    age = int("twenty")\nexcept ValueError:\n    print("Invalid value! Enter digits only.")',
        )
        learn_and_code(
            "3. TypeError",
            "Raised when an operation or function is applied to an object of an incompatible type (e.g., adding a `str` and an `int`).",
            'try:\n    print("Age: " + 18)\nexcept TypeError:\n    print("Cannot add string and integer!")',
        )
        learn_and_code(
            "4. IndexError",
            "Raised when trying to access an index that is out of range in a sequence like a `list`, `tuple`, or `str`.",
            'items = ["pen", "book"]\ntry:\n    print(items[5])\nexcept IndexError:\n    print("Index out of range!")',
        )
        learn_and_code(
            "5. KeyError",
            "Raised when trying to access a dictionary key that does not exist.",
            'student = {"name": "Asha"}\ntry:\n    print(student["grade"])\nexcept KeyError:\n    print("Key not found in dictionary!")',
        )
        learn_and_code(
            "6. NameError",
            "Raised when trying to use a variable or function name that has not been defined yet.",
            'try:\n    print(undeclared_var)\nexcept NameError:\n    print("Variable is not defined!")',
        )
        learn_and_code(
            "7. AttributeError",
            "Raised when an invalid attribute or method is accessed on an object (e.g., calling `.append()` on an integer).",
            'num = 10\ntry:\n    num.append(5)\nexcept AttributeError:\n    print("Integers do not have an append() method!")',
        )
        learn_and_code(
            "8. FileNotFoundError",
            "Raised when trying to open a file that does not exist in the specified path.",
            'try:\n    f = open("missing_file.txt", "r")\nexcept FileNotFoundError:\n    print("File does not exist!")',
        )
        learn_and_code(
            "9. ModuleNotFoundError (ImportError)",
            "Raised when Python cannot find the module you are trying to `import`.",
            'try:\n    import non_existent_library\nexcept ModuleNotFoundError:\n    print("Module is not installed!")',
        )

# ---------------------------------------------------------
# UNIT III
# ---------------------------------------------------------
elif choice == "Unit III: Functions, Scope of variables Recursion":
    st.header("Unit III: Modular Programming — Functions, Scope of variables & Recursion")
    st.subheader("1. Definitions")
    st.markdown("""
    * **Function:** A self-contained, reusable block of organized code that performs a specific task. Functions help break large programs into smaller modules and only run when called.
    * **Parameter vs. Argument:** A **parameter** is the variable listed inside the parentheses in the function definition, whereas an **argument** is the actual value sent to the function when it is called.
    * **Variable Scope:** The region of a program where a variable is recognized and can be accessed. Python resolves variable names using the **LEGB Rule** (*Local → Enclosing → Global → Built-in*).
    * **Recursion:** A programming technique in which a function calls itself to solve a smaller instance of the same problem until it reaches a stopping condition called the **base case**.
    """)
    st.markdown("---")
    st.subheader("2. Concepts")
    tab1, tab2, tab3 = st.tabs([
        "Functions & Arguments",
        "Variable Scope (LEGB)",
        "Recursion"
    ])
    with tab1:
        st.markdown(
            "**How Functions Work:** Every Python function starts with the `def` keyword, followed by the function name, "
            "parentheses `()`, and a colon `:`. Inside the indented block, `return` sends a computed value back to the caller."
        )
        learn_and_code(
            "Defining & Calling a Function (def & return)",
            "A function is defined using `def` and sends a result back using `return`. Without `return`, a function returns `None` by default.",
            'def greet(name):\n    return f"Hello, {name}!"\n\nprint(greet("Asha"))',
        )
        learn_and_code(
            "Default & Keyword Arguments",
            "**Default arguments** assign a fallback value to a parameter if none is provided during the call. **Keyword arguments** pass values explicitly using `parameter=value`, regardless of order.",
            'def student_info(name, course="B.Sc. LL.B."):\n    print(f"{name} is enrolled in {course}")\n\nstudent_info("Riya")\nstudent_info(course="Data Science", name="Kabir")',
        )
        learn_and_code(
            "Lambda (Anonymous) Functions",
            "A **lambda function** is a compact, single-expression anonymous function (a function without a name) defined using the `lambda` keyword.",
            'square = lambda x: x * x\nprint(square(6))',
        )
    with tab2:
        st.markdown(
            "**Understanding Scope:** **Local variables** exist only inside the function where they are created, "
            "while **Global variables** are declared in the main body of the script and persist throughout the program."
        )

        learn_and_code(
            "Local vs. Global Scope",
            "If a local variable inside a function has the same name as a global variable, Python treats them as two separate variables—the local one only affects code inside the function.",
            'x = "Global Variable"\n\ndef scope_demo():\n    x = "Local Variable"\n    print("Inside function:", x)\n\nscope_demo()\nprint("Outside function:", x)',
        )
    with tab3:
        st.markdown(
            "**Two Essential Parts of Recursion:**\n"
            "1. **Base Case:** The condition under which the function stops calling itself (prevents infinite loops and `RecursionError`).\n"
            "2. **Recursive Case:** The part where the function calls itself with a modified input moving closer to the base case."
        )

        learn_and_code(
            "Recursive Factorial (n!)",
            "Factorial multiplies a positive integer by all positive integers below it (`5! = 5 × 4 × 3 × 2 × 1`). Here, `n <= 1` is the **base case**.",
            'def factorial(n):\n    if n <= 1:  # Base case\n        return 1\n    return n * factorial(n - 1)  # Recursive step\n\nprint("5! =", factorial(5))',
        )
        learn_and_code(
            "Recursive Fibonacci Sequence",
            "In the Fibonacci sequence (`0, 1, 1, 2, 3, 5...`), each term is the sum of the two previous terms (`fib(n) = fib(n-1) + fib(n-2)`).",
            'def fib(n):\n    if n <= 1:\n        return n\n    return fib(n - 1) + fib(n - 2)\n\nprint([fib(i) for i in range(6)])',
        )

# ---------------------------------------------------------
# UNIT IV
# ---------------------------------------------------------
elif choice == "Unit IV: Introduction to NumPy":
    st.header("Unit IV: Numerical Computing with NumPy")
    st.subheader("1. What is NumPy?")
    st.markdown("""
    * **NumPy (Numerical Python):** An open-source Python library used for scientific and numerical computing. It provides support for large, multi-dimensional arrays and matrices along with high-level mathematical functions.
    * **NumPy Array (`ndarray`):** The core data structure of NumPy—an N-dimensional, homogeneous grid of values (all elements must be of the same data type) stored in contiguous memory, making it much faster and more memory-efficient than standard Python lists.
    * **Shape & Dimensions (`ndim` / `shape`):** **Dimensions (`ndim`)** indicate the number of axes (e.g., 1D vector, 2D matrix), while **shape** is a tuple showing the exact number of elements along each axis (e.g., `(2, 3)` means 2 rows and 3 columns).
    """)
    st.markdown("---")
    st.subheader("2. Explore NumPy & Practice Coding")
    learn_and_code(
        "Creating 1D & 2D Arrays (np.array)",
        "Use `np.array()` to convert a Python list into a 1D array or a list of lists into a 2D matrix.",
        'import numpy as np\n\narr_1d = np.array([10, 20, 30])\narr_2d = np.array([[1, 2, 3], [4, 5, 6]])\nprint("1D:", arr_1d)\nprint("2D:\\n", arr_2d)',
    )
    learn_and_code(
        "Built-in Array Generators (zeros, ones, arange)",
        "NumPy includes helper functions to generate arrays automatically: `np.zeros()` fills with `0`s, `np.ones()` fills with `1`s, and `np.arange(start, stop, step)` works like Python's `range()`.",
        'import numpy as np\n\nprint("Zeros:", np.zeros(4))\nprint("Range:", np.arange(0, 10, 2))',
    )
    learn_and_code(
        "Array Attributes (ndim, shape, size, dtype)",
        "Inspect an array's structure using `.ndim` (number of dimensions), `.shape` (rows, columns), `.size` (total elements), and `.dtype` (data type).",
        'import numpy as np\n\narr = np.array([[10, 20, 30], [40, 50, 60]])\nprint("Dimensions:", arr.ndim)\nprint("Shape:", arr.shape)\nprint("Data Type:", arr.dtype)',
        "u4_attrs"
    )
    learn_and_code(
        "Indexing & Slicing Arrays",
        "Just like lists, NumPy arrays use zero-based indexing (`arr[0]`) and slicing (`arr[start:stop]`). For 2D arrays, use `arr[row, col]`.",
        'import numpy as np\n\narr = np.array([10, 20, 30, 40, 50])\nprint("First:", arr[0])\nprint("Slice [1:4]:", arr[1:4])',
    )

# ---------------------------------------------------------
# INTERACTIVE QUIZ MODULE (10 QUESTIONS)
# ---------------------------------------------------------
elif choice == "Interactive Syllabus Quiz":
    st.header("📝 Python Knowledge Check (10 Questions)")
    st.write("Answer all 10 questions across Units I–IV. Your highest score is saved automatically!")

    questions = [
        {
            "q": "1. [Unit I] Which built-in function is used to find the data type of a variable?",
            "options": ["find()", "datatype()", "type()", "check()"],
            "answer": "type()",
            "explanation": "`type()` returns the class/data type of an object."
        },
        {
            "q": "2. [Unit I] Which collection data type is ordered, immutable (unchangeable), and written with parentheses `()`?",
            "options": ["list", "tuple", "set", "dict"],
            "answer": "tuple",
            "explanation": "Tuples use `()` and cannot be modified after creation."
        },
        {
            "q": "3. [Unit I] What happens when you store duplicate values in a Python `set` like `{1, 2, 2, 3}`?",
            "options": ["It raises a ValueError", "It keeps all duplicates", "It automatically removes duplicates", "It converts into a list"],
            "answer": "It automatically removes duplicates",
            "explanation": "Sets only store unique items, so `{1, 2, 2, 3}` becomes `{1, 2, 3}`."
        },
        {
            "q": "4. [Unit II] Which keyword pair is used in Python to catch and handle runtime exceptions?",
            "options": ["try / except", "do / catch", "if / else", "error / handle"],
            "answer": "try / except",
            "explanation": "Python uses `try` to test risky code and `except` to catch errors."
        },
        {
            "q": "5. [Unit II] Which loop control statement skips the current iteration and jumps to the next iteration?",
            "options": ["break", "stop", "continue", "pass"],
            "answer": "continue",
            "explanation": "`continue` skips the rest of the current loop iteration, whereas `break` exits the loop completely."
        },
        {
            "q": "6. [Unit II] Which exception is raised when you try to access a dictionary key that does not exist?",
            "options": ["IndexError", "KeyError", "NameError", "AttributeError"],
            "answer": "KeyError",
            "explanation": "`KeyError` occurs when a missing key is looked up in a dictionary."
        },
        {
            "q": "7. [Unit III] What is required to stop a recursive function from calling itself infinitely?",
            "options": ["A global variable", "A base case", "A lambda function", "A loop counter"],
            "answer": "A base case",
            "explanation": "A base case provides the stopping condition so recursion terminates safely."
        },
        {
            "q": "8. [Unit III] In what order does Python resolve variable names (the LEGB rule)?",
            "options": [
                "Local → Enclosing → Global → Built-in",
                "Global → Local → Built-in → Enclosing",
                "Local → Global → Enclosing → Built-in",
                "Built-in → Global → Local → Enclosing"
            ],
            "answer": "Local → Enclosing → Global → Built-in",
            "explanation": "Python checks Local scope first, then Enclosing, Global, and finally Built-in names."
        },
        {
            "q": "9. [Unit IV] Which Python library is designed for fast multi-dimensional numerical arrays and matrices?",
            "options": ["NumPy", "math", "random", "csv"],
            "answer": "NumPy",
            "explanation": "NumPy provides the `ndarray` structure for fast numerical computing."
        },
        {
            "q": "10. [Unit IV] Which NumPy attribute returns a tuple showing the number of rows and columns in an array?",
            "options": [".ndim", ".size", ".shape", ".dtype"],
            "answer": ".shape",
            "explanation": "`.shape` returns the dimensions as a tuple (e.g., `(2, 3)` for 2 rows and 3 columns)."
        }
    ]

    user_answers = []
    for idx, item in enumerate(questions):
        ans = st.radio(item["q"], item["options"], index=None, key=f"quiz_q_{idx}")
        user_answers.append(ans)

    if st.button("Submit Answers"):
        if None in user_answers:
            st.warning("Please answer all 10 questions before submitting!")
        else:
            score = 0
            st.markdown("---")
            for idx, item in enumerate(questions):
                if user_answers[idx] == item["answer"]:
                    score += 1
                    st.success(f"Q{idx + 1}: Correct! {item['explanation']}")
                else:
                    st.error(f"Q{idx + 1}: Incorrect (Correct answer: `{item['answer']}`). {item['explanation']}")

            save_quiz_score(score, len(questions))
            st.subheader(f"Final Score: {score} / {len(questions)}")
            if score == len(questions):
                st.balloons()