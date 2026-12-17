
from backend.database import get_db_connection

first_names = [
    "Aarav", "Aditya", "Akash", "Arjun", "Arun",
    "Asha", "Ananya", "Anjali", "Aishwarya", "Bhavana",
    "Charan", "Deepa", "Divya", "Diya", "Gautam",
    "Harish", "Ishita", "Kavya", "Kiran", "Lakshmi",
    "Manoj", "Meera", "Nandini", "Nikhil", "Pooja",
    "Pranav", "Priya", "Rahul", "Riya", "Rohan"
]

last_names = [
    "Sharma", "Nair", "Reddy", "Menon", "Patel",
    "Rao", "Kumar", "Iyer", "Pillai", "Das",
    "Verma", "Gupta", "Shetty", "Joshi", "Mishra",
    "Singh", "Kapoor", "Thomas", "George", "Dasgupta",
    "Kulkarni", "Bhat", "Chowdhury", "Saxena", "Jain",
    "Malhotra", "Naidu", "Varma", "Fernandes", "D'Souza"
]

connection = None
cursor = None

try:
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT patient_id
        FROM patient
        WHERE email LIKE 'patient%@careplus-demo.com'
        ORDER BY patient_id
    """)

    patients = cursor.fetchall()

    if len(patients) > len(first_names) * len(last_names):
        raise ValueError("Not enough unique name combinations.")

    for i, patient in enumerate(patients):
        first_name = first_names[i % len(first_names)]
        last_name = last_names[i // len(first_names)]

        cursor.execute("""
            UPDATE patient
            SET first_name = %s, last_name = %s
            WHERE patient_id = %s
        """, (first_name, last_name, patient["patient_id"]))

    connection.commit()

    print("Patient names updated successfully!")
    print("Total demo patients updated:", len(patients))

except Exception as error:
    if connection:
        connection.rollback()
    print("Error:", error)

finally:
    if cursor:
        cursor.close()
    if connection and connection.is_connected():
        connection.close()
