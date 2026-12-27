
import os
import mysql.connector
from mysql.connector import Error


def get_connection():
    try:
        connection = mysql.connector.connect(
            host=os.getenv("DB_HOST", "host.docker.internal"),
            port=3306,
            user=os.getenv("DB_USER", "careconnect_app"),
            password=os.getenv("DB_PASSWORD", "careconnect_pass"),
            database="careconnect_db",
            connection_timeout=10
        )

        if connection.is_connected():
            print("SUCCESS: CareConnect MySQL database connected!")
            return connection

    except Error as e:
        print("DATABASE CONNECTION ERROR:", e)

    return None
