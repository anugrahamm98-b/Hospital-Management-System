import random
import os
import sys
from datetime import date, datetime, timedelta

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import get_db_connection
REQUIRED_PER_DAY = 50
NUMBER_OF_DAYS = 30

REASONS = [
    "General consultation",
    "Regular health checkup",
    "Follow-up consultation",
    "Fever and cold",
    "Headache",
    "Blood pressure checkup",
    "Routine examination",
    "Stomach pain",
    "Back pain",
    "Skin consultation",
    "Child health checkup",
    "Heart health consultation"
]

def add_demo_appointments():
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("SELECT patient_id FROM patient")
        patients = [row[0] for row in cursor.fetchall()]

        cursor.execute("SELECT doctor_id FROM doctor")
        doctors = [row[0] for row in cursor.fetchall()]

        if not patients or not doctors:
            print("Please add patients and doctors before creating appointments.")
            return

        total_added = 0

        for day_number in range(NUMBER_OF_DAYS):
            appointment_date = date.today() + timedelta(days=day_number)

            cursor.execute(
                """
                SELECT COUNT(*)
                FROM appointment
                WHERE appointment_date = %s
                """,
                (appointment_date,)
            )

            existing_count = cursor.fetchone()[0]
            appointments_to_add = max(
                0, REQUIRED_PER_DAY - existing_count
            )

            for i in range(appointments_to_add):
                patient_id = random.choice(patients)
                doctor_id = doctors[i % len(doctors)]

                # 50 appointment time slots, 10 minutes apart
                appointment_datetime = (
                    datetime.combine(appointment_date, datetime.strptime(
                        "09:00", "%H:%M"
                    ).time())
                    + timedelta(minutes=i * 10)
                )

                appointment_time = appointment_datetime.time()

                cursor.execute(
                    """
                    INSERT INTO appointment
                    (
                        patient_id,
                        doctor_id,
                        appointment_date,
                        appointment_time,
                        reason,
                        status
                    )
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        patient_id,
                        doctor_id,
                        appointment_date,
                        appointment_time,
                        random.choice(REASONS),
                        "Scheduled"
                    )
                )

                total_added += 1

            print(
                f"{appointment_date}: "
                f"{existing_count + appointments_to_add} appointments"
            )

        connection.commit()
        print("\nDemo appointment creation completed!")
        print(f"New appointments added: {total_added}")

    except Exception as error:
        connection.rollback()
        print("Error:", error)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    add_demo_appointments()
