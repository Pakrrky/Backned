import os
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# เปลี่ยน username, password, host, port และ db_name ให้ตรงกับเครื่องของคุณ
DATABASE_URL = "mysql+pymysql://root:pk17082004@localhost:3306/event_db"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Attendee(Base):
    __tablename__ = "attendees"

    id = Column(String(20), primary_key=True, index=True)  # เช่น EVT-00001
    fname = Column(String(100), nullable=False)
    lname = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False)
    phone = Column(String(50), nullable=False)
    addr = Column(String(255), nullable=True)
    checked_in = Column(Boolean, default=False)
    checkin_time = Column(String(100), nullable=True)

# สร้าง Table ใน Database อัตโนมัติถ้ายังไม่มี
def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()