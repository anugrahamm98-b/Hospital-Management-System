# =====================================================
# HOSPITAL MANAGEMENT SYSTEM
# DATABASE CONNECTION
# =====================================================

import mysql.connector


def get_db_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="password",
        database="hospital_management"
    )

    return connection