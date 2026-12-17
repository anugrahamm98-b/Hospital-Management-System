from database import get_db_connection

# 46 fictional demo doctors.
# Format: first name, last name, specialization, phone, department

demo_doctors = [
    ("Aarav", "Sharma", "Cardiologist", "9000000001", "Cardiology"),
    ("Priya", "Nair", "Cardiologist", "9000000002", "Cardiology"),
    ("Rahul", "Menon", "Cardiac Surgeon", "9000000003", "Cardiology"),
    ("Sneha", "Reddy", "Cardiologist", "9000000004", "Cardiology"),
    ("Arjun", "Kumar", "Cardiac Specialist", "9000000005", "Cardiology"),
    ("Divya", "Rao", "Cardiologist", "9000000006", "Cardiology"),
    ("Kiran", "Patel", "Cardiac Surgeon", "9000000007", "Cardiology"),
    ("Meera", "Das", "Cardiologist", "9000000008", "Cardiology"),
    ("Vikram", "Iyer", "Cardiac Specialist", "9000000009", "Cardiology"),
    ("Ananya", "Thomas", "Cardiologist", "9000000010", "Cardiology"),

    ("Rohan", "Verma", "Neurologist", "9000000011", "Neurology"),
    ("Kavya", "Pillai", "Neurosurgeon", "9000000012", "Neurology"),
    ("Aditya", "Rao", "Neurologist", "9000000013", "Neurology"),
    ("Pooja", "Shah", "Neuro Physician", "9000000014", "Neurology"),
    ("Nikhil", "Menon", "Neurologist", "9000000015", "Neurology"),
    ("Ishita", "Gupta", "Neurosurgeon", "9000000016", "Neurology"),
    ("Sanjay", "Kumar", "Neurologist", "9000000017", "Neurology"),
    ("Neha", "Joseph", "Neuro Physician", "9000000018", "Neurology"),
    ("Varun", "Nair", "Neurologist", "9000000019", "Neurology"),

    ("Aisha", "Khan", "Pediatrician", "9000000020", "Pediatrics"),
    ("Manoj", "Reddy", "Child Specialist", "9000000021", "Pediatrics"),
    ("Keerthi", "Rao", "Pediatrician", "9000000022", "Pediatrics"),
    ("Siddharth", "Das", "Neonatologist", "9000000023", "Pediatrics"),
    ("Lakshmi", "Menon", "Pediatrician", "9000000024", "Pediatrics"),
    ("Harish", "Patel", "Child Specialist", "9000000025", "Pediatrics"),
    ("Nandini", "Sharma", "Pediatrician", "9000000026", "Pediatrics"),
    ("Akash", "Thomas", "Neonatologist", "9000000027", "Pediatrics"),
    ("Swathi", "Iyer", "Pediatrician", "9000000028", "Pediatrics"),

    ("Abhishek", "Nair", "General Physician", "9000000029", "General Medicine"),
    ("Ritika", "Shah", "Internal Medicine", "9000000030", "General Medicine"),
    ("Deepak", "Rao", "General Physician", "9000000031", "General Medicine"),
    ("Sonia", "Menon", "Internal Medicine", "9000000032", "General Medicine"),
    ("Pranav", "Kumar", "General Physician", "9000000033", "General Medicine"),
    ("Anjali", "Patel", "General Physician", "9000000034", "General Medicine"),
    ("Mohit", "Verma", "Internal Medicine", "9000000035", "General Medicine"),
    ("Rekha", "Thomas", "General Physician", "9000000036", "General Medicine"),
    ("Gautam", "Iyer", "General Physician", "9000000037", "General Medicine"),

    ("Tanvi", "Sharma", "Dermatologist", "9000000038", "Dermatology"),
    ("Suresh", "Nair", "Skin Specialist", "9000000039", "Dermatology"),
    ("Maya", "Reddy", "Dermatologist", "9000000040", "Dermatology"),
    ("Ramesh", "Pillai", "Cosmetic Dermatologist", "9000000041", "Dermatology"),
    ("Ira", "Das", "Dermatologist", "9000000042", "Dermatology"),
    ("Ajay", "Khan", "Skin Specialist", "9000000043", "Dermatology"),
    ("Diya", "Joseph", "Dermatologist", "9000000044", "Dermatology"),
    ("Naveen", "Gupta", "Cosmetic Dermatologist", "9000000045", "Dermatology"),
]

connection = None
cursor = None

try:
    connection = get_db_connection()
    cursor = connection.cursor()

    # Get the actual department IDs from the database.
    cursor.execute(
        "SELECT department_id, department_name FROM department"
    )

    department_map = {
        name: department_id
        for department_id, name in cursor.fetchall()
    }

    inserted = 0
    skipped = 0

    for index, doctor in enumerate(demo_doctors, start=1):
        first_name, last_name, specialization, phone, department = doctor

        if department not in department_map:
            raise Exception(
                f"Department not found: {department}"
            )

        email = f"doctor-demo-{index:03d}@careplus-demo.com"

        # Avoid inserting duplicate demo records.
        cursor.execute(
            "SELECT doctor_id FROM doctor WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            skipped += 1
            continue

        cursor.execute(
            """
            INSERT INTO doctor
            (first_name, last_name, specialization,
             phone, email, department_id)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (
                first_name,
                last_name,
                specialization,
                phone,
                email,
                department_map[department]
            )
        )

        inserted += 1

    connection.commit()

    cursor.execute("SELECT COUNT(*) FROM doctor")
    total = cursor.fetchone()[0]

    print("--------------------------------")
    print("DEMO DOCTOR INSERTION COMPLETED")
    print("--------------------------------")
    print("New doctors added:", inserted)
    print("Already existing demo records:", skipped)
    print("Total doctors in database:", total)
    print("--------------------------------")

except Exception as error:
    if connection:
        connection.rollback()

    print("Error:", error)

finally:
    if cursor:
        cursor.close()

    if connection:
        connection.close()
