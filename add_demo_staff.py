
from database import get_db_connection
from datetime import date, timedelta

# 100 fictional staff members for demonstration
first_names = [
    "Aarav", "Aditi", "Ananya", "Arjun", "Bhavana",
    "Deepak", "Divya", "Harish", "Kavya", "Kiran",
    "Meera", "Naveen", "Pooja", "Rahul", "Riya",
    "Rohit", "Sneha", "Suresh", "Varun", "Priya"
]

last_names = [
    "Sharma", "Reddy", "Nair", "Patel", "Kumar",
    "Rao", "Shetty", "Das", "Menon", "Gupta"
]

roles = [
    "Receptionist",
    "Nurse",
    "Lab Technician",
    "Pharmacist",
    "Accountant",
    "Ward Assistant",
    "Medical Records Officer",
    "Security Officer",
    "Housekeeping Staff",
    "Office Administrator"
]

def add_demo_staff():

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Get existing hospital departments
        cursor.execute("""
            SELECT department_id, department_name
            FROM department
            ORDER BY department_id
        """)

        departments = cursor.fetchall()

        if not departments:
            print("No departments found. Add departments first.")
            return

        inserted = 0
        skipped = 0

        for i in range(100):

            first_name = first_names[i % len(first_names)]

            last_name = last_names[
                (i // len(first_names)) % len(last_names)
            ]

            role = roles[i % len(roles)]

            department = departments[i % len(departments)]

            email = f"staff-demo-{i + 1:03d}@careplus-demo.com"

            phone = str(9000001001 + i)

            salary = 18000 + (i % 10) * 2000

            joining_date = (
                date(2024, 1, 1) + timedelta(days=i * 8)
            )

            # Avoid inserting duplicate demo records
            cursor.execute(
                "SELECT staff_id FROM staff WHERE email = %s",
                (email,)
            )

            existing = cursor.fetchone()

            if existing:
                skipped += 1
                continue

            cursor.execute("""
                INSERT INTO staff
                (
                    first_name,
                    last_name,
                    role,
                    phone,
                    email,
                    salary,
                    joining_date,
                    department_id
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                first_name,
                last_name,
                role,
                phone,
                email,
                salary,
                joining_date,
                department["department_id"]
            ))

            inserted += 1

        connection.commit()

        cursor.execute("SELECT COUNT(*) AS total FROM staff")
        total = cursor.fetchone()["total"]

        print("--------------------------------")
        print("DEMO STAFF INSERTION COMPLETED")
        print("--------------------------------")
        print("New staff members added:", inserted)
        print("Existing demo records skipped:", skipped)
        print("Total staff members in database:", total)
        print("--------------------------------")

    except Exception as error:

        if connection:
            connection.rollback()

        print("Error adding demo staff:", error)

    finally:

        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    add_demo_staff()
