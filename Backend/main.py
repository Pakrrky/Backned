from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import datetime

from database import init_db, get_db, Attendee

app = FastAPI(title="Event Check-In API")

# เปิด CORS เพื่อให้ไฟล์ HTML ที่เปิดโลคอลสามารถยิงเรียก API ได้
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup_event():
    init_db()

# --- Pydantic Schemas ---
class AttendeeCreate(BaseModel):
    fname: str
    lname: str
    email: EmailStr
    phone: str
    addr: Optional[str] = None

class AttendeeResponse(BaseModel):
    id: str
    fname: str
    lname: str
    email: str
    phone: str
    addr: Optional[str]
    checkedIn: bool
    checkinTime: Optional[str]

    class Config:
        orm_mode = True

# --- API Endpoints ---

@app.post("/api/attendees", response_model=AttendeeResponse)
def create_attendee(data: AttendeeCreate, db: Session = Depends(get_db)):
    # 1. สร้าง ID อัตโนมัติ (นับจากแถวทั้งหมดที่มี + 1)
    count = db.query(Attendee).count()
    next_id = f"EVT-{str(count + 1).zfill(5)}"
    
    db_attendee = Attendee(
        id=next_id,
        fname=data.fname,
        lname=data.lname,
        email=data.email,
        phone=data.phone,
        addr=data.addr,
        checked_in=False,
        checkin_time=None
    )
    db.add(db_attendee)
    db.commit()
    db.refresh(db_attendee)
    
    # แมปกลับไปหากลุ่มฟิลด์ชื่อฝั่ง Frontend (camelCase)
    return {
        "id": db_attendee.id,
        "fname": db_attendee.fname,
        "lname": db_attendee.lname,
        "email": db_attendee.email,
        "phone": db_attendee.phone,
        "addr": db_attendee.addr,
        "checkedIn": db_attendee.checked_in,
        "checkinTime": db_attendee.checkin_time
    }

@app.post("/api/checkin/{attendee_id}")
def checkin_attendee(attendee_id: str, db: Session = Depends(get_db)):
    attendee = db.query(Attendee).filter(Attendee.id == attendee_id.strip().upper()).first()
    if not attendee:
        raise HTTPException(status_code=404, detail="ไม่พบข้อมูลในระบบ")
        
    if attendee.checked_in:
        return {
            "status": "already",
            "message": "เคย Check-in ไปแล้ว",
            "attendee": {
                "id": attendee.id,
                "fname": attendee.fname,
                "lname": attendee.lname,
                "email": attendee.email,
                "phone": attendee.phone,
                "addr": attendee.addr,
                "checkedIn": attendee.checked_in,
                "checkinTime": attendee.checkin_time
            }
        }
    
    # บันทึกเวลาแบบ Local Format ให้สอดคล้องกับพฤติกรรมเดิมบนหน้าเว็บบราวเซอร์
    now = datetime.datetime.now()
    th_year = now.year + 543
    months_th = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน", "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
    time_str = f"{now.day} {months_th[now.month-1]} {th_year} เวลา {now.strftime('%H:%M:%S')}"
    
    attendee.checked_in = True
    attendee.checkin_time = time_str
    db.commit()
    
    return {
        "status": "success",
        "message": "Check-in สำเร็จ!",
        "attendee": {
            "id": attendee.id,
            "fname": attendee.fname,
            "lname": attendee.lname,
            "email": attendee.email,
            "phone": attendee.phone,
            "addr": attendee.addr,
            "checkedIn": attendee.checked_in,
            "checkinTime": attendee.checkin_time
        }
    }

@app.get("/api/attendees", response_model=List[AttendeeResponse])
def get_all_attendees(db: Session = Depends(get_db)):
    attendees = db.query(Attendee).all()
    return [
        {
            "id": a.id,
            "fname": a.fname,
            "lname": a.lname,
            "email": a.email,
            "phone": a.phone,
            "addr": a.addr,
            "checkedIn": a.checked_in,
            "checkinTime": a.checkin_time
        } for a in attendees
    ]

@app.delete("/api/clear-all")
def clear_all_data(db: Session = Depends(get_db)):
    try:
        db.query(Attendee).delete()
        db.commit()
        return {"message": "ล้างข้อมูลทั้งหมดสำเร็จ"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
# 🌟 ปลั๊กอินเสริมสำหรับเปิดไฟล์ HTML หน้าเว็บ 
app.mount("/", StaticFiles(directory="../Frontend", html=True), name="frontend")