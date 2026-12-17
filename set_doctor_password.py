import sys
import os
from getpass import getpass

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

from backend.database import get_db_connection
from werkzeug.security import generate_password_hash

email = input("Enter the doctor's registered email: ").strip()
password = getpass("Create a password for this doctor: ")
confirm_password = getpass("Confirm password: ")

if not email or not password:
    print("Email and password are required.")
    raise SystemExit

if password != confirm_password:
    print("Passwords do not match.")
    raise SystemExit

connection = None
cursor = None

try:
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT doctor_id, first_name, last_name FROM doctor WHERE email = %s",
        (email,)
    )

    doctor = cursor.fetchone()

    if not doctor:
        print("No doctor found with that email.")
    else:
        password_hash = generate_password_hash(password)

        cursor.execute(
            "UPDATE doctor SET password_hash = %s WHERE doctor_id = %s",
            (password_hash, doctor["doctor_id"])
        )

        connection.commit()

        print(
            f"Password created for Dr. "
            f"{doctor['first_name']} {doctor['last_name']}."
        )

except Exception as error:
    if connection:
        connection.rollback()
    print("Error:", error)

finally:
    if cursor:
        cursor.close()

    if connection and connection.is_connected():
        connection.close()