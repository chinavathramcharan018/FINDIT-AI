from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from pathlib import Path
from typing import Optional
import sqlite3, uuid, shutil, re
from datetime import datetime, timezone

BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
UPLOADS.mkdir(exist_ok=True)
DB = BASE / "findit.db"
app = FastAPI(title="FINDIT AI API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.mount("/uploads", StaticFiles(directory=UPLOADS), name="uploads")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS reports (
          id TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL,
          category TEXT NOT NULL, description TEXT NOT NULL, location TEXT NOT NULL,
          event_date TEXT NOT NULL, contact TEXT NOT NULL, image TEXT,
          secret TEXT NOT NULL, status TEXT DEFAULT 'open', created_at TEXT NOT NULL
        )""")
init()

STOP = {"the","a","an","and","or","of","with","my","is","it","in","on","at","to","for","was","were"}
def tokens(s):
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP and len(w)>1}

def similarity(a, b):
    A, B = tokens(a), tokens(b)
    if not A or not B: return 0.0
    return len(A & B) / len(A | B)

def score_pair(lost, found):
    text = similarity(lost["title"] + " " + lost["category"] + " " + lost["description"],
                      found["title"] + " " + found["category"] + " " + found["description"])
    category = 1.0 if lost["category"].lower() == found["category"].lower() else 0.0
    location = similarity(lost["location"], found["location"])
    # A same/nearby location receives partial credit even if names differ.
    if lost["location"].strip().lower() == found["location"].strip().lower(): location = 1.0
    try:
        d1, d2 = datetime.fromisoformat(lost["event_date"]), datetime.fromisoformat(found["event_date"])
        days = abs((d1-d2).days)
        time_score = max(0.0, 1.0 - days/15)
    except Exception: time_score = 0.5
    total = 0.55*text + 0.20*category + 0.15*location + 0.10*time_score
    return round(total*100), {
      "description": round(text*100), "category": round(category*100),
      "location": round(location*100), "date": round(time_score*100)
    }

def report_dict(r):
    return dict(r)

@app.get("/")
def home():
    return {"name":"FINDIT AI API","status":"running","docs":"/docs"}

@app.get("/api/reports")
def reports(kind: Optional[str] = None):
    with db() as con:
        if kind in ("lost","found"):
            rows = con.execute("SELECT * FROM reports WHERE kind=? ORDER BY created_at DESC",(kind,)).fetchall()
        else:
            rows = con.execute("SELECT * FROM reports ORDER BY created_at DESC").fetchall()
    return [report_dict(r) for r in rows]

@app.post("/api/reports")
async def create_report(kind: str = Form(...), title: str = Form(...),
    category: str = Form(...), description: str = Form(...), location: str = Form(...),
    event_date: str = Form(...), contact: str = Form(...), secret: str = Form(""),
    image: Optional[UploadFile] = File(None)):
    if kind not in ("lost","found"): raise HTTPException(400,"kind must be lost or found")
    if not all(x.strip() for x in [title,category,description,location,event_date,contact]):
        raise HTTPException(400,"Please complete all required fields")
    image_name = None
    if image and image.filename:
        ext = Path(image.filename).suffix.lower()
        if ext not in {".png",".jpg",".jpeg",".webp"}: raise HTTPException(400,"Use PNG, JPG or WEBP images")
        image_name = f"{uuid.uuid4().hex}{ext}"
        with (UPLOADS/image_name).open("wb") as out: shutil.copyfileobj(image.file,out)
    item_id = uuid.uuid4().hex[:10]
    now = datetime.now(timezone.utc).isoformat()
    with db() as con:
        con.execute("""INSERT INTO reports VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
          (item_id,kind,title.strip(),category,description.strip(),location.strip(),
           event_date,contact.strip(),image_name,secret.strip(),"open",now))
    return {"id":item_id,"message":"Report created","image":image_name}

@app.get("/api/matches")
def matches():
    with db() as con:
        lost = [dict(r) for r in con.execute("SELECT * FROM reports WHERE kind='lost' AND status='open'")]
        found = [dict(r) for r in con.execute("SELECT * FROM reports WHERE kind='found' AND status='open'")]
    results=[]
    for l in lost:
        for f in found:
            score, reasons = score_pair(l,f)
            if score >= 18:
                results.append({"id":l["id"]+"-"+f["id"],"score":score,"lost":l,"found":f,"reasons":reasons})
    return sorted(results,key=lambda x:x["score"],reverse=True)

class VerifyRequest(BaseModel):
    lost_id: str
    found_id: str
    answer: str

@app.post("/api/verify")
def verify(payload: VerifyRequest):
    with db() as con:
        lost = con.execute("SELECT * FROM reports WHERE id=? AND kind='lost'",(payload.lost_id,)).fetchone()
        found = con.execute("SELECT * FROM reports WHERE id=? AND kind='found'",(payload.found_id,)).fetchone()
    if not lost or not found: raise HTTPException(404,"Report not found")
    expected = tokens(lost["secret"])
    supplied = tokens(payload.answer)
    if not expected:
        return {"verified":False,"message":"The lost-item report has no private verification detail. Contact the reporter through the platform instead."}
    overlap = len(expected & supplied) / max(1,len(expected))
    if overlap >= 0.5:
        return {"verified":True,"message":"Answer is consistent with the private detail. Arrange a safe handover and confirm identity in person."}
    return {"verified":False,"message":"That answer did not sufficiently match. Try another detail known only to the owner."}
