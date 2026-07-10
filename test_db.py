import pymysql

try:
    connection = pymysql.connect(
        host="localhost",
        user="root",
        password="ssss1234",   # Your MySQL password
        database="ecommerce_db"
    )

    print("✅ MySQL connection successful!")

    connection.close()

except Exception as e:
    print("❌ Error:", e)