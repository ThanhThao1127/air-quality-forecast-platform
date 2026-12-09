
from app.database import test_database_connection

try:
    result = test_database_connection()

    if result == 1:
        print("KET NOI NEON THANH CONG!")
    else:
        print("KET NOI THAT BAI!")

except Exception as e:
    print("LOI KET NOI DATABASE:")
    print(e)
