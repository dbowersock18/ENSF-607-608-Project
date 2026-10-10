import json
import mysql.connector
from mysql.connector import Error

# Load MySQL settings from JSON file
with open("mysqlsettings.json", "r") as f:
    config = json.load(f)["MySqlSettings"]

try:
    connection = mysql.connector.connect(
        host=config["host"],
        port=config["port"],
        database=config["database"],
        user=config["username"],
        password=config["password"],
        ssl_disabled=(config["sslMode"].lower() == "none")
    )

    if connection.is_connected():
        print("Connected to MySQL successfully!")

except Error as e:
    print(f"Error connecting to MySQL: {e}")

cursor = connection.cursor(dictionary=True)
cursor.execute("SELECT * FROM testtable")

rows = cursor.fetchall()

for row in rows:
    print(row)

connection.close()
print("MySQL connection closed.")
