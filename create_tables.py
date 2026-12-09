
from app.database import Base, engine
from app import db_models

try:
    Base.metadata.create_all(bind=engine)

    print("TAO BANG DATABASE THANH CONG!")

    for table_name in Base.metadata.tables:
        print(f"- {table_name}")

except Exception as e:
    print("LOI KHI TAO BANG:")
    print(e)
