from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from datetime import date
from functools import wraps
import sys
import os

# Add project root directory to Python path
sys.path.append(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from backend.database import get_db_connection
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
app = Flask(
    __name__,
    template_folder="../frontend/templates",
    static_folder="../frontend/static"
)

# LAB REPORT FILE UPLOAD SETTINGS

UPLOAD_FOLDER = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "uploads",
    "reports"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_REPORT_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

app.secret_key = "hospital_management_secret_key"


# Prevent browser caching of protected pages

@app.after_request
def prevent_page_caching(response):
    response.headers["Cache-Control"] = (
        "no-store, no-cache, must-revalidate, max-age=0"
    )
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# PASTE THE ROLE-BASED ACCESS CONTROL FUNCTION HERE

def role_required(required_role):

    role_sessions = {
    "admin": "admin_id",
    "doctor": "doctor_id",
    "staff": "staff_id",
    "patient": "patient_id"
}

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            session_key = role_sessions.get(required_role)

            if not session_key:
                return "Invalid user role", 403

            if session_key not in session:
                if required_role == "admin":
                    return redirect(url_for("admin_login"))

                elif required_role == "doctor":
                    return redirect(url_for("doctor_login"))

                elif required_role == "staff":
                    return redirect(url_for("staff_login"))

                elif required_role == "patient":
                   return redirect(url_for("patient_login"))

            return function(*args, **kwargs)

        return wrapper

    return decorator


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# ADMIN LOGIN
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM admin WHERE username = %s",
                (username,)
            )

            admin = cursor.fetchone()

            cursor.close()
            connection.close()

            if admin and check_password_hash(
                admin["password"], password
            ):
                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]

                return redirect("/admin/dashboard")

            return render_template(
                "admin_login.html",
                error="Invalid username or password!"
            )

        except Exception as error:
            return f"Login Error: {error}"

    return render_template("admin_login.html")


# ADMIN DASHBOARD
@app.route("/admin/dashboard")
@role_required("admin")
def admin_dashboard():

    if "admin_id" not in session:
        return redirect("/admin-login")

    return render_template("admin_dashboard.html")


# PATIENT MANAGEMENT
@app.route("/admin/patients", methods=["GET", "POST"])
def patient_management():

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # ADD NEW PATIENT
        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            date_of_birth = request.form.get("date_of_birth") or None
            gender = request.form.get("gender") or None
            phone = request.form.get("phone", "").strip()
            email = request.form.get("email", "").strip() or None
            address = request.form.get("address", "").strip() or None

            if not first_name or not last_name or not phone:
                flash("Please enter the patient's first name, last name and phone number.", "error")
            else:
                cursor.execute(
                    """
                    INSERT INTO patient
                    (first_name, last_name, date_of_birth, gender, phone, email, address)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        first_name,
                        last_name,
                        date_of_birth,
                        gender,
                        phone,
                        email,
                        address
                    )
                )

                connection.commit()
                flash("Patient added successfully!", "success")

            return redirect(url_for("patient_management"))

        # SEARCH PATIENTS
        search = request.args.get("search", "").strip()

        if search:
            search_value = f"%{search}%"

            cursor.execute(
                """
                SELECT * FROM patient
                WHERE CAST(patient_id AS CHAR) LIKE %s
                   OR first_name LIKE %s
                   OR last_name LIKE %s
                   OR phone LIKE %s
                   OR email LIKE %s
                ORDER BY patient_id DESC
                """,
                (
                    search_value,
                    search_value,
                    search_value,
                    search_value,
                    search_value
                )
            )
        else:
            cursor.execute(
                "SELECT * FROM patient ORDER BY patient_id DESC"
            )

        patients = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total FROM patient")
        total_patients = cursor.fetchone()["total"]

        return render_template(
            "patients.html",
            patients=patients,
            total_patients=total_patients,
            search=search
        )

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Patient Management Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# EDIT PATIENT
@app.route("/admin/patients/edit/<int:patient_id>", methods=["GET", "POST"])
def edit_patient(patient_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            date_of_birth = request.form.get("date_of_birth") or None
            gender = request.form.get("gender") or None
            phone = request.form.get("phone", "").strip()
            email = request.form.get("email", "").strip() or None
            address = request.form.get("address", "").strip() or None

            if not first_name or not last_name or not phone:
                flash("First name, last name and phone are required.", "error")
                return redirect(url_for("edit_patient", patient_id=patient_id))

            cursor.execute(
                """
                UPDATE patient
                SET first_name=%s, last_name=%s, date_of_birth=%s,
                    gender=%s, phone=%s, email=%s, address=%s
                WHERE patient_id=%s
                """,
                (
                    first_name,
                    last_name,
                    date_of_birth,
                    gender,
                    phone,
                    email,
                    address,
                    patient_id
                )
            )

            connection.commit()
            flash("Patient details updated successfully!", "success")
            return redirect(url_for("patient_management"))

        cursor.execute(
            "SELECT * FROM patient WHERE patient_id=%s",
            (patient_id,)
        )

        patient = cursor.fetchone()

        if not patient:
            return "Patient not found", 404

        return render_template("edit_patient.html", patient=patient)

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Edit Patient Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# DELETE PATIENT
@app.route("/admin/patients/delete/<int:patient_id>", methods=["POST"])
def delete_patient(patient_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM patient WHERE patient_id=%s",
            (patient_id,)
        )

        connection.commit()

        if cursor.rowcount:
            flash("Patient deleted successfully!", "success")
        else:
            flash("Patient record not found.", "error")

        return redirect(url_for("patient_management"))

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Delete Patient Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()



# DOCTOR MANAGEMENT
@app.route("/admin/doctors", methods=["GET", "POST"])
def doctor_management():

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # ADD NEW DOCTOR
        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            specialization = request.form.get("specialization", "").strip()
            phone = request.form.get("phone", "").strip() or None
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            department_id = request.form.get("department_id")

            if not all([
                first_name, last_name, specialization,
                email, password, department_id
            ]):
                flash("Please fill in all required doctor details.", "error")

            elif len(password) < 8:
                flash("Password must contain at least 8 characters.", "error")

            else:
                # Check duplicate email
                cursor.execute(
                    "SELECT doctor_id FROM doctor WHERE email = %s",
                    (email,)
                )

                existing_doctor = cursor.fetchone()

                if existing_doctor:
                    flash("This email address is already registered.", "error")

                else:
                    password_hash = generate_password_hash(password)

                    cursor.execute("""
                        INSERT INTO doctor
                        (first_name, last_name, specialization, phone,
                         email, department_id, password_hash)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (
                        first_name,
                        last_name,
                        specialization,
                        phone,
                        email,
                        department_id,
                        password_hash
                    ))

                    connection.commit()
                    flash(
                        "Doctor added successfully! They can now log in.",
                        "success"
                    )

            return redirect(url_for("doctor_management"))

        # GET DEPARTMENTS
        cursor.execute("""
            SELECT department_id, department_name
            FROM department
            ORDER BY department_name
        """)
        departments = cursor.fetchall()

        # SEARCH DOCTORS
        search = request.args.get("search", "").strip()

        if search:
            value = f"%{search}%"

            cursor.execute("""
                SELECT doctor.*, department.department_name
                FROM doctor
                JOIN department
                ON doctor.department_id = department.department_id
                WHERE CAST(doctor.doctor_id AS CHAR) LIKE %s
                   OR doctor.first_name LIKE %s
                   OR doctor.last_name LIKE %s
                   OR doctor.specialization LIKE %s
                   OR doctor.phone LIKE %s
                   OR doctor.email LIKE %s
                   OR department.department_name LIKE %s
                ORDER BY doctor.doctor_id DESC
            """, (value, value, value, value, value, value, value))

        else:
            cursor.execute("""
                SELECT doctor.*, department.department_name
                FROM doctor
                JOIN department
                ON doctor.department_id = department.department_id
                ORDER BY doctor.doctor_id DESC
            """)

        doctors = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total FROM doctor")
        total_doctors = cursor.fetchone()["total"]

        return render_template(
            "doctors.html",
            doctors=doctors,
            departments=departments,
            total_doctors=total_doctors,
            search=search
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("Doctor Management Error:", error)
        return "Unable to load Doctor Management. Please check the server terminal."

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

# EDIT DOCTOR
@app.route("/admin/doctors/edit/<int:doctor_id>", methods=["GET", "POST"])
def edit_doctor(doctor_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            specialization = request.form.get("specialization", "").strip()
            phone = request.form.get("phone", "").strip() or None
            email = request.form.get("email", "").strip() or None
            department_id = request.form.get("department_id")

            if not first_name or not last_name or not specialization or not department_id:
                flash("Please complete all required fields.", "error")
                return redirect(url_for("edit_doctor", doctor_id=doctor_id))

            cursor.execute("""
                UPDATE doctor
                SET first_name=%s, last_name=%s, specialization=%s,
                    phone=%s, email=%s, department_id=%s
                WHERE doctor_id=%s
            """, (
                first_name, last_name, specialization,
                phone, email, department_id, doctor_id
            ))

            connection.commit()
            flash("Doctor details updated successfully!", "success")
            return redirect(url_for("doctor_management"))

        cursor.execute(
            "SELECT * FROM doctor WHERE doctor_id=%s",
            (doctor_id,)
        )
        doctor = cursor.fetchone()

        if not doctor:
            return "Doctor not found", 404

        cursor.execute("""
            SELECT department_id, department_name
            FROM department
            ORDER BY department_name
        """)
        departments = cursor.fetchall()

        return render_template(
            "edit_doctor.html",
            doctor=doctor,
            departments=departments
        )

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Edit Doctor Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()



# DELETE DOCTOR
@app.route("/admin/doctors/delete/<int:doctor_id>", methods=["POST"])
def delete_doctor(doctor_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Check whether the doctor exists
        cursor.execute(
            "SELECT doctor_id, first_name, last_name FROM doctor WHERE doctor_id=%s",
            (doctor_id,)
        )
        doctor = cursor.fetchone()

        if not doctor:
            flash("Doctor record not found.", "error")
            return redirect(url_for("doctor_management"))

        # Check whether the doctor has appointments
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM appointment
            WHERE doctor_id = %s
            """,
            (doctor_id,)
        )

        appointment_count = cursor.fetchone()["total"]

        if appointment_count > 0:
            flash(
                f"Cannot delete Dr. {doctor['first_name']} "
                f"{doctor['last_name']}. This doctor is linked to "
                f"{appointment_count} appointment(s). "
                "Please preserve the appointment history.",
                "error"
            )
            return redirect(url_for("doctor_management"))

        # Delete only if no appointments exist
        cursor.execute(
            "DELETE FROM doctor WHERE doctor_id=%s",
            (doctor_id,)
        )

        connection.commit()

        flash("Doctor deleted successfully!", "success")

        return redirect(url_for("doctor_management"))

    except Exception as error:

        if connection:
            connection.rollback()

        flash(
            "Unable to delete doctor. Please try again.",
            "error"
        )

        print("Delete Doctor Error:", error)

        return redirect(url_for("doctor_management"))

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# STAFF MANAGEMENT
@app.route("/admin/staff", methods=["GET", "POST"])
def staff_management():

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

                # ADD NEW STAFF
        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            role = request.form.get("role", "").strip()
            phone = request.form.get("phone", "").strip() or None
            email = request.form.get("email", "").strip().lower() or None
            password = request.form.get("password", "")
            salary = request.form.get("salary") or None
            joining_date = request.form.get("joining_date") or None
            department_id = request.form.get("department_id") or None

            if not first_name or not last_name or not role or not email or not password:
                flash("Please complete all required staff details.", "error")

            elif len(password) < 8:
                flash("Password must contain at least 8 characters.", "error")

            else:
                cursor.execute(
                    "SELECT staff_id FROM staff WHERE email=%s",
                    (email,)
                )

                if cursor.fetchone():
                    flash("This email is already registered.", "error")

                else:
                    password_hash = generate_password_hash(password)

                    cursor.execute("""
                        INSERT INTO staff
                        (first_name, last_name, role, phone, email,
                         salary, joining_date, department_id, password_hash)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        first_name, last_name, role, phone, email,
                        salary, joining_date, department_id, password_hash
                    ))

                    connection.commit()
                    flash("Staff account created successfully!", "success")

            return redirect(url_for("staff_management"))

        # GET DEPARTMENTS
        cursor.execute("""
            SELECT department_id, department_name
            FROM department
            ORDER BY department_name
        """)
        departments = cursor.fetchall()

        # SEARCH STAFF
        search = request.args.get("search", "").strip()

        if search:
            value = f"%{search}%"

            cursor.execute("""
                SELECT staff.*, department.department_name
                FROM staff
                LEFT JOIN department
                ON staff.department_id = department.department_id
                WHERE CAST(staff.staff_id AS CHAR) LIKE %s
                   OR staff.first_name LIKE %s
                   OR staff.last_name LIKE %s
                   OR staff.role LIKE %s
                   OR staff.phone LIKE %s
                   OR staff.email LIKE %s
                   OR department.department_name LIKE %s
                ORDER BY staff.staff_id DESC
            """, (value, value, value, value, value, value, value))
        else:
            cursor.execute("""
                SELECT staff.*, department.department_name
                FROM staff
                LEFT JOIN department
                ON staff.department_id = department.department_id
                ORDER BY staff.staff_id DESC
            """)

        staff_members = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total FROM staff")
        total_staff = cursor.fetchone()["total"]

        return render_template(
            "staff.html",
            staff_members=staff_members,
            departments=departments,
            total_staff=total_staff,
            search=search
        )

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Staff Management Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# EDIT STAFF
@app.route("/admin/staff/edit/<int:staff_id>", methods=["GET", "POST"])
def edit_staff(staff_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            role = request.form.get("role", "").strip()
            phone = request.form.get("phone", "").strip() or None
            email = request.form.get("email", "").strip() or None
            salary = request.form.get("salary") or None
            joining_date = request.form.get("joining_date") or None
            department_id = request.form.get("department_id") or None

            if not first_name or not last_name or not role:
                flash("Please complete all required staff fields.", "error")
                return redirect(url_for("edit_staff", staff_id=staff_id))

            cursor.execute("""
                UPDATE staff
                SET first_name=%s, last_name=%s, role=%s,
                    phone=%s, email=%s, salary=%s,
                    joining_date=%s, department_id=%s
                WHERE staff_id=%s
            """, (
                first_name, last_name, role, phone, email,
                salary, joining_date, department_id, staff_id
            ))

            connection.commit()
            flash("Staff details updated successfully!", "success")
            return redirect(url_for("staff_management"))

        cursor.execute(
            "SELECT * FROM staff WHERE staff_id=%s",
            (staff_id,)
        )
        staff = cursor.fetchone()

        if not staff:
            return "Staff record not found", 404

        cursor.execute("""
            SELECT department_id, department_name
            FROM department
            ORDER BY department_name
        """)
        departments = cursor.fetchall()

        return render_template(
            "edit_staff.html",
            staff=staff,
            departments=departments
        )

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Edit Staff Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# DELETE STAFF
@app.route("/admin/staff/delete/<int:staff_id>", methods=["POST"])
def delete_staff(staff_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM staff WHERE staff_id=%s",
            (staff_id,)
        )

        connection.commit()

        if cursor.rowcount:
            flash("Staff member deleted successfully!", "success")
        else:
            flash("Staff record not found.", "error")

        return redirect(url_for("staff_management"))

    except Exception as error:
        if connection:
            connection.rollback()
        print("Delete Staff Error:", error)
        flash("Unable to delete staff member.", "error")
        return redirect(url_for("staff_management"))

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# DEPARTMENT MANAGEMENT
@app.route("/admin/departments", methods=["GET", "POST"])
def department_management():

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # ADD NEW DEPARTMENT
        if request.method == "POST":

            department_name = request.form.get(
                "department_name", ""
            ).strip()

            location = request.form.get(
                "location", ""
            ).strip() or None

            if not department_name:
                flash("Please enter the department name.", "error")
            else:
                # Prevent duplicate department names
                cursor.execute(
                    """
                    SELECT department_id
                    FROM department
                    WHERE LOWER(department_name) = LOWER(%s)
                    """,
                    (department_name,)
                )

                existing = cursor.fetchone()

                if existing:
                    flash("This department already exists.", "error")
                else:
                    cursor.execute(
                        """
                        INSERT INTO department
                        (department_name, location)
                        VALUES (%s, %s)
                        """,
                        (department_name, location)
                    )

                    connection.commit()
                    flash("Department added successfully!", "success")

            return redirect(url_for("department_management"))

        # SEARCH DEPARTMENTS
        search = request.args.get("search", "").strip()

        if search:
            value = f"%{search}%"

            cursor.execute(
                """
                SELECT department_id, department_name, location
                FROM department
                WHERE CAST(department_id AS CHAR) LIKE %s
                   OR department_name LIKE %s
                   OR location LIKE %s
                ORDER BY department_id ASC
                """,
                (value, value, value)
            )
        else:
            cursor.execute(
                """
                SELECT department_id, department_name, location
                FROM department
                ORDER BY department_id ASC
                """
            )

        departments = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total FROM department")
        total_departments = cursor.fetchone()["total"]

        return render_template(
            "departments.html",
            departments=departments,
            total_departments=total_departments,
            search=search
        )

    except Exception as error:
        if connection:
            connection.rollback()

        return f"Department Management Error: {error}"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# EDIT DEPARTMENT
@app.route("/admin/departments/edit/<int:department_id>", methods=["GET", "POST"])
def edit_department(department_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            department_name = request.form.get(
                "department_name", ""
            ).strip()

            location = request.form.get(
                "location", ""
            ).strip() or None

            if not department_name:
                flash("Department name is required.", "error")
                return redirect(
                    url_for("edit_department", department_id=department_id)
                )

            # Check duplicate department names
            cursor.execute("""
                SELECT department_id
                FROM department
                WHERE LOWER(department_name) = LOWER(%s)
                AND department_id != %s
            """, (department_name, department_id))

            if cursor.fetchone():
                flash("This department name already exists.", "error")
                return redirect(
                    url_for("edit_department", department_id=department_id)
                )

            cursor.execute("""
                UPDATE department
                SET department_name=%s, location=%s
                WHERE department_id=%s
            """, (department_name, location, department_id))

            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT department_id FROM department WHERE department_id=%s",
                    (department_id,)
                )
                if not cursor.fetchone():
                    flash("Department not found.", "error")
                    return redirect(url_for("department_management"))

            connection.commit()
            flash("Department updated successfully!", "success")

            return redirect(url_for("department_management"))

        cursor.execute(
            "SELECT * FROM department WHERE department_id=%s",
            (department_id,)
        )

        department = cursor.fetchone()

        if not department:
            return "Department not found", 404

        return render_template(
            "edit_department.html",
            department=department
        )

    except Exception as error:
        if connection:
            connection.rollback()
        return f"Edit Department Error: {error}"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# DELETE DEPARTMENT
@app.route("/admin/departments/delete/<int:department_id>", methods=["POST"])
def delete_department(department_id):

    if "admin_id" not in session:
        return redirect("/admin-login")

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT department_id, department_name FROM department WHERE department_id=%s",
            (department_id,)
        )
        department = cursor.fetchone()

        if not department:
            flash("Department not found.", "error")
            return redirect(url_for("department_management"))

        # Check linked doctors and staff
        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM doctor
            WHERE department_id=%s
        """, (department_id,))
        doctor_count = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM staff
            WHERE department_id=%s
        """, (department_id,))
        staff_count = cursor.fetchone()["total"]

        if doctor_count > 0 or staff_count > 0:
            flash(
                f"Cannot delete {department['department_name']}. "
                f"It is assigned to {doctor_count} doctor(s) "
                f"and {staff_count} staff member(s).",
                "error"
            )
            return redirect(url_for("department_management"))

        cursor.execute(
            "DELETE FROM department WHERE department_id=%s",
            (department_id,)
        )

        connection.commit()
        flash("Department deleted successfully!", "success")

        return redirect(url_for("department_management"))

    except Exception as error:
        if connection:
            connection.rollback()

        print("Delete Department Error:", error)
        flash("Unable to delete department. Please check its linked records.", "error")
        return redirect(url_for("department_management"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ---------------- APPOINTMENT MANAGEMENT ----------------

@app.route("/admin/appointments", methods=["GET", "POST"])
def appointment_management():

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # ADD NEW APPOINTMENT
        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            doctor_id = request.form.get("doctor_id")
            appointment_date = request.form.get("appointment_date")
            appointment_time = request.form.get("appointment_time")
            reason = request.form.get("reason", "").strip() or None

            if not all([
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time
            ]):
                flash("Please complete all required appointment details.", "error")
                return redirect(url_for("appointment_management"))

            # New appointments always start as Scheduled
            cursor.execute("""
                INSERT INTO appointment
                (patient_id, doctor_id, appointment_date,
                 appointment_time, reason, status)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time,
                reason,
                "Scheduled"
            ))

            connection.commit()
            flash("Appointment scheduled successfully!", "success")

            return redirect(url_for("appointment_management"))

        # GET PATIENTS
        cursor.execute("""
            SELECT patient_id, first_name, last_name
            FROM patient
            ORDER BY patient_id
        """)
        patients = cursor.fetchall()

        # GET DOCTORS
        cursor.execute("""
            SELECT doctor_id, first_name, last_name, specialization
            FROM doctor
            ORDER BY doctor_id
        """)
        doctors = cursor.fetchall()

        # SEARCH APPOINTMENTS
        search = request.args.get("search", "").strip()

        query = """
            SELECT a.*,
                   p.first_name AS patient_first_name,
                   p.last_name AS patient_last_name,
                   d.first_name AS doctor_first_name,
                   d.last_name AS doctor_last_name
            FROM appointment a
            JOIN patient p ON a.patient_id = p.patient_id
            JOIN doctor d ON a.doctor_id = d.doctor_id
        """

        if search:
            value = f"%{search}%"

            query += """
                WHERE CAST(a.appointment_id AS CHAR) LIKE %s
                   OR p.first_name LIKE %s
                   OR p.last_name LIKE %s
                   OR d.first_name LIKE %s
                   OR d.last_name LIKE %s
                   OR a.status LIKE %s
            """

            cursor.execute(query + """
                ORDER BY a.appointment_date ASC,
                         a.appointment_time ASC
            """, (value, value, value, value, value, value))

        else:
            cursor.execute(query + """
                ORDER BY a.appointment_date ASC,
                         a.appointment_time ASC
            """)

        appointments = cursor.fetchall()

        return render_template(
            "appointments.html",
            patients=patients,
            doctors=doctors,
            appointments=appointments,
            search=search
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("Appointment Management Error:", error)
        return f"Appointment Management Error: {error}"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# EDIT APPOINTMENT
@app.route(
    "/admin/appointments/edit/<int:appointment_id>",
    methods=["GET", "POST"]
)
def edit_appointment(appointment_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            doctor_id = request.form.get("doctor_id")
            appointment_date = request.form.get("appointment_date")
            appointment_time = request.form.get("appointment_time")
            reason = request.form.get("reason", "").strip() or None
            status = request.form.get("status")

            if not all([
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time
            ]):
                flash("Please complete all required fields.", "error")
                return redirect(
                    url_for("edit_appointment",
                            appointment_id=appointment_id)
                )

            if status not in ["Scheduled", "Completed"]:
                flash("Invalid appointment status.", "error")
                return redirect(
                    url_for("edit_appointment",
                            appointment_id=appointment_id)
                )

            cursor.execute("""
                UPDATE appointment
                SET patient_id=%s,
                    doctor_id=%s,
                    appointment_date=%s,
                    appointment_time=%s,
                    reason=%s,
                    status=%s
                WHERE appointment_id=%s
                AND status='Scheduled'
            """, (
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time,
                reason,
                status,
                appointment_id
            ))

            connection.commit()

            if cursor.rowcount > 0:
                flash("Appointment updated successfully!", "success")
            else:
                flash(
                    "Appointment not found or it is no longer scheduled.",
                    "error"
                )

            return redirect(url_for("appointment_management"))

        # GET APPOINTMENT
        cursor.execute("""
            SELECT *
            FROM appointment
            WHERE appointment_id=%s
            AND status='Scheduled'
        """, (appointment_id,))

        appointment = cursor.fetchone()

        if not appointment:
            flash(
                "Only scheduled appointments can be edited.",
                "error"
            )
            return redirect(url_for("appointment_management"))

        # GET PATIENTS
        cursor.execute("""
            SELECT patient_id, first_name, last_name
            FROM patient
            ORDER BY patient_id
        """)
        patients = cursor.fetchall()

        # GET DOCTORS
        cursor.execute("""
            SELECT doctor_id, first_name, last_name, specialization
            FROM doctor
            ORDER BY doctor_id
        """)
        doctors = cursor.fetchall()

        return render_template(
            "edit_appointment.html",
            appointment=appointment,
            patients=patients,
            doctors=doctors
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("Edit Appointment Error:", error)
        return f"Edit Appointment Error: {error}"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# CANCEL APPOINTMENT
@app.route(
    "/admin/appointments/cancel/<int:appointment_id>",
    methods=["POST"]
)
def cancel_appointment(appointment_id):

    if "admin_id" not in session:
        return redirect(url_for("admin_login"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE appointment
            SET status='Cancelled'
            WHERE appointment_id=%s
            AND status='Scheduled'
        """, (appointment_id,))

        connection.commit()

        if cursor.rowcount > 0:
            flash("Appointment cancelled successfully!", "success")
        else:
            flash(
                "This appointment cannot be cancelled. "
                "It may already be completed or cancelled.",
                "error"
            )

        return redirect(url_for("appointment_management"))

    except Exception as error:
        if connection:
            connection.rollback()

        print("Cancel Appointment Error:", error)
        flash("Unable to cancel appointment.", "error")

        return redirect(url_for("appointment_management"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ---------------- LAB REPORT MANAGEMENT ----------------

@app.route("/admin/lab-reports", methods=["GET", "POST"])
def lab_report_management():

    # Allow Admin and Staff only
    if not session.get("admin_id") and not session.get("staff_id"):
        flash("Please log in as Admin or Staff.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            test_name = request.form.get("test_name", "").strip()
            test_date = request.form.get("test_date")
            result_summary = request.form.get(
                "result_summary", ""
            ).strip() or None

            uploaded_file = request.files.get("report_file")
            report_file = None

            if not all([patient_id, test_name, test_date]):
                flash("Please complete all required fields.", "error")
                return redirect(url_for("lab_report_management"))

            cursor.execute(
                "SELECT patient_id FROM patient WHERE patient_id=%s",
                (patient_id,)
            )

            if not cursor.fetchone():
                flash("Selected patient does not exist.", "error")
                return redirect(url_for("lab_report_management"))

            if uploaded_file and uploaded_file.filename:

                filename = secure_filename(uploaded_file.filename)

                if "." not in filename:
                    flash("Invalid file.", "error")
                    return redirect(url_for("lab_report_management"))

                extension = filename.rsplit(".", 1)[1].lower()

                if extension not in ALLOWED_REPORT_EXTENSIONS:
                    flash("Only PDF, PNG, JPG and JPEG files are allowed.", "error")
                    return redirect(url_for("lab_report_management"))

                import uuid

                unique_filename = str(uuid.uuid4()) + "." + extension

                uploaded_file.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        unique_filename
                    )
                )

                report_file = unique_filename

            cursor.execute("""
                INSERT INTO lab_reports
                (patient_id, test_name, test_date,
                 result_summary, report_file)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                patient_id,
                test_name,
                test_date,
                result_summary,
                report_file
            ))

            connection.commit()

            flash("Lab report added successfully!", "success")
            return redirect(url_for("lab_report_management"))

        # Get patients
        cursor.execute("""
            SELECT patient_id, first_name, last_name
            FROM patient
            ORDER BY first_name
        """)
        patients = cursor.fetchall()

        # Get existing reports
        cursor.execute("""
            SELECT
                l.report_id,
                l.patient_id,
                l.test_name,
                l.test_date,
                l.result_summary,
                l.report_file,
                p.first_name,
                p.last_name
            FROM lab_reports l
            JOIN patient p ON l.patient_id = p.patient_id
            ORDER BY l.test_date DESC, l.report_id DESC
        """)
        reports = cursor.fetchall()

        return render_template(
            "lab_reports.html",
            patients=patients,
            reports=reports
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("Lab Report Management Error:", error)
        return f"Lab Report Management Error: {error}"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ---------------- VIEW / DOWNLOAD LAB REPORT ----------------

@app.route("/lab-report/file/<filename>")
def download_lab_report(filename):

    # Check whether a user is logged in
    if not any(session.get(role) for role in
               ["admin_id", "staff_id", "patient_id"]):
        flash("Please log in to view this report.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Find the report and its patient
        cursor.execute("""
            SELECT patient_id
            FROM lab_reports
            WHERE report_file = %s
        """, (filename,))

        report = cursor.fetchone()

        if not report:
            abort(404)

        # Patients can view only their own reports
        if session.get("patient_id"):
            if str(session["patient_id"]) != str(report["patient_id"]):
                abort(403)

        # Admin and Staff can view all reports
        return send_from_directory(
            app.config["UPLOAD_FOLDER"],
            filename,
            as_attachment=False
        )

    except Exception as error:
        if connection:
            connection.rollback()

        if getattr(error, "code", None) in (403, 404):
            raise

        print("View Lab Report Error:", error)
        abort(500)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# ---------------- PATIENT REGISTRATION ----------------

@app.route("/patient-register", methods=["GET", "POST"])
def patient_register():

    if request.method == "POST":

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([first_name, last_name, phone, email, password]):
            flash("Please complete all required fields.", "error")
            return redirect(url_for("patient_register"))

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return redirect(url_for("patient_register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
            return redirect(url_for("patient_register"))

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT patient_id FROM patient WHERE email=%s",
                (email,)
            )

            if cursor.fetchone():
                flash("This email is already registered.", "error")
                return redirect(url_for("patient_register"))

            password_hash = generate_password_hash(password)

            cursor.execute("""
                INSERT INTO patient
                (first_name, last_name, phone, email, password_hash)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                first_name,
                last_name,
                phone,
                email,
                password_hash
            ))

            connection.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("patient_login"))

        except Exception as error:
            if connection:
                connection.rollback()

            print("Patient Registration Error:", error)
            flash("Unable to register. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("patient_register.html")


# ---------------- PATIENT LOGIN ----------------

@app.route("/patient-login", methods=["GET", "POST"])
def patient_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT patient_id, first_name, last_name, email,
                       password_hash
                FROM patient
                WHERE email=%s
            """, (email,))

            patient = cursor.fetchone()

            if (
                patient
                and patient["password_hash"]
                and check_password_hash(
                    patient["password_hash"], password
                )
            ):
                session.clear()

                session["patient_id"] = patient["patient_id"]
                session["patient_name"] = (
                    patient["first_name"] + " " + patient["last_name"]
                )

                return redirect(url_for("patient_dashboard"))

            flash("Invalid email or password.", "error")

        except Exception as error:
            print("Patient Login Error:", error)
            flash("Unable to login. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("patient_login.html")



# ---------------- PATIENT DASHBOARD ----------------


@app.route("/patient/dashboard")
@role_required("patient")
def patient_dashboard():

    connection = None
    cursor = None

    patient = None
    appointments = []
    lab_reports = []
    scan_reports = []
    bills = []
    prescriptions = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        patient_id = session["patient_id"]

        # 1. GET PATIENT PROFILE
        cursor.execute("""
            SELECT patient_id, first_name, last_name,
                   phone, email
            FROM patient
            WHERE patient_id = %s
        """, (patient_id,))

        patient = cursor.fetchone()

        if not patient:
            session.clear()
            flash("Patient account not found. Please log in again.", "error")
            return redirect(url_for("patient_login"))

        # 2. GET PATIENT APPOINTMENTS
        cursor.execute("""
            SELECT
                a.appointment_id,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status,
                d.first_name AS doctor_first_name,
                d.last_name AS doctor_last_name,
                d.specialization
            FROM appointment a
            JOIN doctor d ON a.doctor_id = d.doctor_id
            WHERE a.patient_id = %s
            ORDER BY a.appointment_date DESC,
                     a.appointment_time DESC
        """, (patient_id,))

        appointments = cursor.fetchall()

        # 3. GET LAB RESULTS
        cursor.execute("""
            SELECT
                report_id,
                test_name,
                test_date,
                result_summary,
                report_file,
                uploaded_at
            FROM lab_reports
            WHERE patient_id = %s
            ORDER BY test_date DESC, report_id DESC
        """, (patient_id,))

        lab_reports = cursor.fetchall()

        # 4. GET SCANNING RESULTS
        cursor.execute("""
            SELECT
                scan_id,
                scan_type,
                scan_date,
                result_summary,
                report_file,
                uploaded_at
            FROM scan_reports
            WHERE patient_id = %s
            ORDER BY scan_date DESC, scan_id DESC
        """, (patient_id,))

        scan_reports = cursor.fetchall()

        # 5. GET PATIENT BILLS
        cursor.execute("""
            SELECT
                bill_id,
                bill_date,
                description,
                total_amount,
                payment_status,
                payment_date
            FROM bills
            WHERE patient_id = %s
            ORDER BY bill_date DESC, bill_id DESC
        """, (patient_id,))

        bills = cursor.fetchall()

        # 6. GET PATIENT PRESCRIPTIONS
        cursor.execute("""
            SELECT
                p.prescription_id,
                p.medicine_name,
                p.dosage,
                p.frequency,
                p.duration,
                p.instructions,
                p.prescription_date,
                d.first_name AS doctor_first_name,
                d.last_name AS doctor_last_name,
                d.specialization
            FROM prescriptions p
            JOIN doctor d ON p.doctor_id = d.doctor_id
            WHERE p.patient_id = %s
            ORDER BY p.prescription_date DESC,
                     p.prescription_id DESC
        """, (patient_id,))

        prescriptions = cursor.fetchall()

    except Exception as error:
        print("Patient Dashboard Error:", error)
        flash("Unable to load all patient dashboard information.", "error")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "patient_dashboard.html",
        patient=patient,
        appointments=appointments,
        lab_reports=lab_reports,
        scan_reports=scan_reports,
        bills=bills,
        prescriptions=prescriptions
    )


# PATIENT LOGOUT
@app.route("/patient-logout")
@role_required("patient")
def patient_logout():

    session.pop("patient_id", None)
    session.pop("patient_name", None)

    flash("You have logged out successfully.", "success")

    return redirect(url_for("patient_login"))




# ---------------- DOCTOR LOGIN ----------------

@app.route("/doctor-login", methods=["GET", "POST"])
def doctor_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT doctor_id, first_name, last_name,
                       email, password_hash
                FROM doctor
                WHERE email = %s
            """, (email,))

            doctor = cursor.fetchone()

            if (
                doctor
                and doctor["password_hash"]
                and check_password_hash(
                    doctor["password_hash"], password
                )
            ):
                session["doctor_id"] = doctor["doctor_id"]
                session["doctor_name"] = (
                    doctor["first_name"] + " " + doctor["last_name"]
                )

                return redirect(url_for("doctor_dashboard"))

            flash("Invalid email or password. Please try again.", "error")

        except Exception as error:
            print("Doctor Login Error:", error)
            flash("Unable to login. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("doctor_login.html")


# DOCTOR DASHBOARD

@app.route("/doctor/dashboard")
@role_required("doctor")
def doctor_dashboard():
    connection = None
    cursor = None
    appointments = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                a.appointment_id,
                p.first_name AS patient_first_name,
                p.last_name AS patient_last_name,
                p.phone AS patient_phone,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status
            FROM appointment a
            JOIN patient p
                ON a.patient_id = p.patient_id
            WHERE a.doctor_id = %s
            ORDER BY a.appointment_date ASC,
                     a.appointment_time ASC
        """, (session["doctor_id"],))

        appointments = cursor.fetchall()

    except Exception as error:
        print("Doctor Dashboard Error:", error)
        flash("Unable to load appointments.", "error")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "doctor_dashboard.html",
        doctor_name=session.get("doctor_name"),
        appointments=appointments
    )


# DOCTOR LOGOUT
@app.route("/doctor-logout")
def doctor_logout():

    session.pop("doctor_id", None)
    session.pop("doctor_name", None)

    return redirect(url_for("doctor_login"))


# ---------------- STAFF LOGIN ----------------

@app.route("/staff-login", methods=["GET", "POST"])
def staff_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = None
        cursor = None

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT staff_id, first_name, last_name,
                       email, password_hash
                FROM staff
                WHERE email = %s
            """, (email,))

            staff = cursor.fetchone()

            if (
                staff
                and staff["password_hash"]
                and check_password_hash(
                    staff["password_hash"], password
                )
            ):
                session["staff_id"] = staff["staff_id"]
                session["staff_name"] = (
                    staff["first_name"] + " " + staff["last_name"]
                )

                return redirect(url_for("staff_dashboard"))

            flash("Invalid email or password. Please try again.", "error")

        except Exception as error:
            print("Staff Login Error:", error)
            flash("Unable to login. Please try again.", "error")

        finally:
            if cursor:
                cursor.close()

            if connection and connection.is_connected():
                connection.close()

    return render_template("staff_login.html")


# STAFF DASHBOARD

@app.route("/staff/dashboard")
@role_required("staff")
def staff_dashboard():

    if "staff_id" not in session:
        return redirect(url_for("staff_login"))

    connection = None
    cursor = None

    staff = None
    total_patients = 0
    total_appointments = 0
    appointments = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Fetch staff profile
        cursor.execute("""
            SELECT
                s.staff_id,
                s.first_name,
                s.last_name,
                s.email,
                s.phone,
                s.role,
                s.joining_date,
                d.department_name
            FROM staff s
            LEFT JOIN department d
                ON s.department_id = d.department_id
            WHERE s.staff_id = %s
        """, (session["staff_id"],))

        staff = cursor.fetchone()

        if not staff:
            session.pop("staff_id", None)
            session.pop("staff_name", None)
            flash("Staff account not found. Please log in again.", "error")
            return redirect(url_for("staff_login"))

        # Total patients
        cursor.execute("SELECT COUNT(*) AS total FROM patient")
        total_patients = cursor.fetchone()["total"]

        # Total appointments
        cursor.execute("SELECT COUNT(*) AS total FROM appointment")
        total_appointments = cursor.fetchone()["total"]

                # Display all hospital appointments
        cursor.execute("""
            SELECT
                a.appointment_id,
                p.first_name AS patient_first_name,
                p.last_name AS patient_last_name,
                d.first_name AS doctor_first_name,
                d.last_name AS doctor_last_name,
                a.appointment_date,
                a.appointment_time,
                a.reason,
                a.status
            FROM appointment a
            JOIN patient p
                ON a.patient_id = p.patient_id
            JOIN doctor d
                ON a.doctor_id = d.doctor_id
            ORDER BY a.appointment_date ASC,
                     a.appointment_time ASC
        """)
        appointments = cursor.fetchall()

    except Exception as error:
        print("Staff Dashboard Error:", error)
        flash("Unable to load dashboard information.", "error")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "staff_dashboard.html",
        staff=staff,
        staff_name=session.get("staff_name"),
        total_patients=total_patients,
        total_appointments=total_appointments,
        appointments=appointments
    )

# STAFF LOGOUT
@app.route("/staff-logout")
def staff_logout():

    session.pop("staff_id", None)
    session.pop("staff_name", None)

    return redirect(url_for("staff_login"))


# ---------------- BILLING MANAGEMENT ----------------

@app.route("/billing", methods=["GET", "POST"])
def billing_management():

    # Allow only logged-in Admin or Staff
    if not session.get("admin_id") and not session.get("staff_id"):
        flash("Please log in as Admin or Staff.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # CREATE NEW BILL
        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            bill_date = request.form.get("bill_date")
            description = request.form.get("description", "").strip() or None
            total_amount = request.form.get("total_amount")
            payment_status = request.form.get("payment_status", "Pending")
            payment_date = request.form.get("payment_date") or None

            if not all([patient_id, bill_date, total_amount]):
                flash("Please complete all required bill details.", "error")
                return redirect(url_for("billing_management"))

            if payment_status not in ["Pending", "Paid", "Partially Paid"]:
                flash("Invalid payment status.", "error")
                return redirect(url_for("billing_management"))

            cursor.execute(
                "SELECT patient_id FROM patient WHERE patient_id=%s",
                (patient_id,)
            )

            if not cursor.fetchone():
                flash("Selected patient does not exist.", "error")
                return redirect(url_for("billing_management"))

            cursor.execute("""
                INSERT INTO bills
                (patient_id, bill_date, description, total_amount,
                 payment_status, payment_date)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                patient_id,
                bill_date,
                description,
                total_amount,
                payment_status,
                payment_date
            ))

            connection.commit()
            flash("Bill created successfully!", "success")
            return redirect(url_for("billing_management"))

        # GET PATIENTS
        cursor.execute("""
            SELECT patient_id, first_name, last_name
            FROM patient
            ORDER BY first_name
        """)
        patients = cursor.fetchall()

        # GET ALL BILLS
        cursor.execute("""
            SELECT
                b.bill_id,
                b.patient_id,
                b.bill_date,
                b.description,
                b.total_amount,
                b.payment_status,
                b.payment_date,
                p.first_name,
                p.last_name
            FROM bills b
            JOIN patient p ON b.patient_id = p.patient_id
            ORDER BY b.bill_date DESC, b.bill_id DESC
        """)
        bills = cursor.fetchall()

        return render_template(
            "billing.html",
            patients=patients,
            bills=bills
        )

    except Exception as error:
        if connection:
            connection.rollback()

        print("Billing Management Error:", error)
        return f"Billing Management Error: {error}"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


# UPDATE BILL PAYMENT STATUS

@app.route("/billing/update/<int:bill_id>", methods=["POST"])
def update_bill_status(bill_id):

    if not session.get("admin_id") and not session.get("staff_id"):
        flash("Please log in as Admin or Staff.", "error")
        return redirect(url_for("home"))

    payment_status = request.form.get("payment_status")

    if payment_status not in ["Pending", "Paid", "Partially Paid"]:
        flash("Invalid payment status.", "error")
        return redirect(url_for("billing_management"))

    payment_date = request.form.get("payment_date") or None

    if payment_status == "Paid" and not payment_date:
        payment_date = date.today()

    if payment_status == "Pending":
        payment_date = None

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE bills
            SET payment_status=%s, payment_date=%s
            WHERE bill_id=%s
        """, (payment_status, payment_date, bill_id))

        connection.commit()

        if cursor.rowcount > 0:
            flash("Bill payment status updated successfully!", "success")
        else:
            flash("Bill not found or no changes were made.", "error")

        return redirect(url_for("billing_management"))

    except Exception as error:
        if connection:
            connection.rollback()

        print("Update Bill Error:", error)
        flash("Unable to update bill payment status.", "error")
        return redirect(url_for("billing_management"))

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

# ---------------- PRESCRIPTION MANAGEMENT ----------------

@app.route("/prescriptions", methods=["GET", "POST"])
def prescription_management():

    # Allow Admin, Staff and Doctor
    if not any(session.get(key) for key in
               ["admin_id", "staff_id", "doctor_id"]):
        flash("Please log in to access prescriptions.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            medicine_name = request.form.get("medicine_name", "").strip()
            dosage = request.form.get("dosage", "").strip() or None
            frequency = request.form.get("frequency", "").strip() or None
            duration = request.form.get("duration", "").strip() or None
            instructions = request.form.get("instructions", "").strip() or None
            prescription_date = request.form.get("prescription_date")

            # A doctor can create prescriptions only under their own ID
            if session.get("doctor_id"):
                doctor_id = session["doctor_id"]
            else:
                doctor_id = request.form.get("doctor_id")

            if not all([patient_id, doctor_id, medicine_name, prescription_date]):
                flash("Please complete all required prescription details.", "error")
                return redirect(url_for("prescription_management"))

            cursor.execute(
                "SELECT patient_id FROM patient WHERE patient_id=%s",
                (patient_id,)
            )
            if not cursor.fetchone():
                flash("Selected patient does not exist.", "error")
                return redirect(url_for("prescription_management"))

            cursor.execute(
                "SELECT doctor_id FROM doctor WHERE doctor_id=%s",
                (doctor_id,)
            )
            if not cursor.fetchone():
                flash("Selected doctor does not exist.", "error")
                return redirect(url_for("prescription_management"))

            cursor.execute("""
                INSERT INTO prescriptions
                (patient_id, doctor_id, medicine_name, dosage,
                 frequency, duration, instructions, prescription_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                patient_id, doctor_id, medicine_name, dosage,
                frequency, duration, instructions, prescription_date
            ))

            connection.commit()
            flash("Prescription added successfully!", "success")
            return redirect(url_for("prescription_management"))

        # Patient list
        cursor.execute("""
            SELECT patient_id, first_name, last_name
            FROM patient
            ORDER BY first_name, last_name
        """)
        patients = cursor.fetchall()

        # Doctors list
        cursor.execute("""
            SELECT doctor_id, first_name, last_name, specialization
            FROM doctor
            ORDER BY first_name, last_name
        """)
        doctors = cursor.fetchall()

        # A doctor sees only prescriptions they created.
        query = """
            SELECT p.prescription_id, p.patient_id, p.medicine_name,
                   p.dosage, p.frequency, p.duration, p.instructions,
                   p.prescription_date,
                   pt.first_name AS patient_first_name,
                   pt.last_name AS patient_last_name,
                   d.first_name AS doctor_first_name,
                   d.last_name AS doctor_last_name
            FROM prescriptions p
            JOIN patient pt ON p.patient_id = pt.patient_id
            JOIN doctor d ON p.doctor_id = d.doctor_id
        """

        if session.get("doctor_id"):
            query += " WHERE p.doctor_id = %s"
            cursor.execute(
                query + " ORDER BY p.prescription_date DESC, p.prescription_id DESC",
                (session["doctor_id"],)
            )
        else:
            cursor.execute(
                query + " ORDER BY p.prescription_date DESC, p.prescription_id DESC"
            )

        prescriptions = cursor.fetchall()

        return render_template(
            "prescriptions.html",
            patients=patients,
            doctors=doctors,
            prescriptions=prescriptions
        )

    except Exception as error:
        if connection:
            connection.rollback()
        print("Prescription Management Error:", error)
        return f"Prescription Management Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

            # ---------------- SCANNING REPORT MANAGEMENT ----------------

@app.route("/scanning-reports", methods=["GET", "POST"])
def scanning_report_management():

    if not session.get("admin_id") and not session.get("staff_id"):
        flash("Please log in as Admin or Staff.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            patient_id = request.form.get("patient_id")
            scan_type = request.form.get("scan_type", "").strip()
            scan_date = request.form.get("scan_date")
            result_summary = request.form.get(
                "result_summary", ""
            ).strip() or None

            uploaded_file = request.files.get("report_file")
            report_file = None

            if not all([patient_id, scan_type, scan_date]):
                flash("Please complete all required scan details.", "error")
                return redirect(url_for("scanning_report_management"))

            cursor.execute(
                "SELECT patient_id FROM patient WHERE patient_id=%s",
                (patient_id,)
            )
            if not cursor.fetchone():
                flash("Selected patient does not exist.", "error")
                return redirect(url_for("scanning_report_management"))

            if uploaded_file and uploaded_file.filename:

                filename = secure_filename(uploaded_file.filename)

                if "." not in filename:
                    flash("Invalid file.", "error")
                    return redirect(url_for("scanning_report_management"))

                extension = filename.rsplit(".", 1)[1].lower()

                if extension not in ALLOWED_REPORT_EXTENSIONS:
                    flash("Only PDF, PNG, JPG and JPEG files are allowed.", "error")
                    return redirect(url_for("scanning_report_management"))

                import uuid
                unique_filename = str(uuid.uuid4()) + "." + extension

                uploaded_file.save(
                    os.path.join(
                        app.config["UPLOAD_FOLDER"],
                        unique_filename
                    )
                )

                report_file = unique_filename

            cursor.execute("""
                INSERT INTO scan_reports
                (patient_id, scan_type, scan_date, result_summary, report_file)
                VALUES (%s, %s, %s, %s, %s)
            """, (
                patient_id, scan_type, scan_date,
                result_summary, report_file
            ))

            connection.commit()
            flash("Scanning report added successfully!", "success")
            return redirect(url_for("scanning_report_management"))

        cursor.execute("""
            SELECT patient_id, first_name, last_name
            FROM patient
            ORDER BY first_name, last_name
        """)
        patients = cursor.fetchall()

        cursor.execute("""
            SELECT s.scan_id, s.patient_id, s.scan_type, s.scan_date,
                   s.result_summary, s.report_file, s.uploaded_at,
                   p.first_name, p.last_name
            FROM scan_reports s
            JOIN patient p ON s.patient_id = p.patient_id
            ORDER BY s.scan_date DESC, s.scan_id DESC
        """)
        reports = cursor.fetchall()

        return render_template(
            "scanning_reports.html",
            patients=patients,
            reports=reports
        )

    except Exception as error:
        if connection:
            connection.rollback()
        print("Scanning Report Management Error:", error)
        return f"Scanning Report Management Error: {error}"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


# ---------------- VIEW / DOWNLOAD SCANNING REPORT ----------------

@app.route("/scan-report/file/<filename>")
def download_scan_report(filename):

    if not any(session.get(key) for key in
               ["admin_id", "staff_id", "patient_id"]):
        flash("Please log in to view this report.", "error")
        return redirect(url_for("home"))

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT patient_id
            FROM scan_reports
            WHERE report_file=%s
        """, (filename,))

        report = cursor.fetchone()

        if not report:
            abort(404)

        if session.get("patient_id"):
            if str(session["patient_id"]) != str(report["patient_id"]):
                abort(403)

        return send_from_directory(
            app.config["UPLOAD_FOLDER"],
            filename,
            as_attachment=False
        )

    except Exception as error:
        if connection:
            connection.rollback()

        if getattr(error, "code", None) in (403, 404):
            raise

        print("View Scanning Report Error:", error)
        abort(500)

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

# ADMIN LOGOUT
@app.route("/admin-logout")
@role_required("admin")
def admin_logout():

    session.pop("admin_id", None)
    session.pop("admin_username", None)

    flash("Admin logged out successfully.", "success")

    return redirect(url_for("home"))

# TEST DATABASE CONNECTION
@app.route("/test-db")
def test_database():

    try:
        connection = get_db_connection()
        connection.close()

        return "MySQL Connected Successfully!"

    except Exception as error:
        return f"Database Connection Failed: {error}"


if __name__ == "__main__":
    app.run(debug=True)
