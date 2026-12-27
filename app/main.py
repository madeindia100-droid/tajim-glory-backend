import os
import sqlite3
import secrets
import hashlib
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="TAJIM GLORY API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://madeindia100-droid.github.io"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
DB = os.getenv("DB_PATH", "tajim_glory.db")
ADMIN_KEY = os.getenv("ADMIN_KEY", "")

def connect():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

with connect() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
      id INTEGER PRIMARY KEY,
      username TEXT UNIQUE,
      salt TEXT,
      password TEXT,
      credits INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS guilds(
      id INTEGER PRIMARY KEY,
      owner INTEGER,
      region TEXT,
      clan_id TEXT,
      status TEXT DEFAULT 'pending'
    );
    CREATE TABLE IF NOT EXISTS squads(
      id INTEGER PRIMARY KEY,
      guild_id INTEGER,
      slots INTEGER
    );
    CREATE TABLE IF NOT EXISTS activity(
      id INTEGER PRIMARY KEY,
      guild_id INTEGER,
      event TEXT,
      created_at TEXT
    );
    """)

sessions = {}

def make_hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(),
        bytes.fromhex(salt), 240000
    ).hex()

def user_id(auth):
    if not auth or auth not in sessions:
        raise HTTPException(401, "Login required")
    return sessions[auth]

class Register(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=10, max_length=128)

class Guild(BaseModel):
    region: str
    clan_id: str
    name: str = ""

class Squad(BaseModel):
    slots: int = Field(ge=1, le=4)

@app.get("/")
def home():
    return {"message": "Welcome to TAJIM GLORY"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/auth/register")
def register(data: Register):
    salt = secrets.token_hex(16)
    hashed = make_hash(data.password, salt)
    try:
        with connect() as c:
            cur = c.execute(
                "INSERT INTO users(username,salt,password) VALUES(?,?,?)",
                (data.username, salt, hashed)
            )
            uid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Username already exists")

    token = secrets.token_urlsafe(32)
    sessions[token] = uid
    return {"token": token, "user_id": uid}

@app.post("/auth/login")
def login(data: Register):
    with connect() as c:
        row = c.execute(
            "SELECT * FROM users WHERE username=?",
            (data.username,)
        ).fetchone()
    if not row or make_hash(data.password, row["salt"]) != row["password"]:
        raise HTTPException(401, "Invalid login")

    token = secrets.token_urlsafe(32)
    sessions[token] = row["id"]
    return {"token": token}

@app.get("/me")
def me(authorization: str = Header(None)):
    uid = user_id(authorization.replace("Bearer ", "") if authorization else None)
    with connect() as c:
        row = c.execute(
            "SELECT id,username,credits FROM users WHERE id=?", (uid,)
        ).fetchone()
    return dict(row)

@app.post("/guilds")
def create_guild(data: Guild, authorization: str = Header(None)):
    uid = user_id(authorization.replace("Bearer ", "") if authorization else None)
    if not data.clan_id.isdigit():
        raise HTTPException(400, "Clan ID must be numeric")
    with connect() as c:
        cur = c.execute(
            "INSERT INTO guilds(owner,region,clan_id) VALUES(?,?,?)",
            (uid, data.region, data.clan_id)
        )
        gid = cur.lastrowid
        c.execute(
            "INSERT INTO activity(guild_id,event,created_at) VALUES(?,?,?)",
            (gid, "Guild request created", datetime.now(timezone.utc).isoformat())
        )
    return {"guild_id": gid, "status": "pending"}

@app.get("/guilds")
def guilds(authorization: str = Header(None)):
    uid = user_id(authorization.replace("Bearer ", "") if authorization else None)
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM guilds WHERE owner=?", (uid,)
        ).fetchall()
    return [dict(r) for r in rows]

@app.post("/guilds/{gid}/squads")
def squad(gid: int, data: Squad, authorization: str = Header(None)):
    uid = user_id(authorization.replace("Bearer ", "") if authorization else None)
    with connect() as c:
        row = c.execute(
            "SELECT id FROM guilds WHERE id=? AND owner=?", (gid, uid)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Guild not found")
        c.execute(
            "INSERT INTO squads(guild_id,slots) VALUES(?,?)",
            (gid, data.slots)
        )
    return {"guild_id": gid, "slots": data.slots, "status": "configured"}

@app.get("/guilds/{gid}/activity")
def activity(gid: int, authorization: str = Header(None)):
    uid = user_id(authorization.replace("Bearer ", "") if authorization else None)
    with connect() as c:
        row = c.execute(
            "SELECT id FROM guilds WHERE id=? AND owner=?", (gid, uid)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Guild not found")
        logs = c.execute(
            "SELECT * FROM activity WHERE guild_id=?", (gid,)
        ).fetchall()
    return [dict(r) for r in logs]

@app.get("/admin/users")
def admin_users(x_admin_key: str = Header(None)):
    if not ADMIN_KEY or not secrets.compare_digest(x_admin_key or "", ADMIN_KEY):
        raise HTTPException(403, "Admin access denied")
    with connect() as c:
        rows = c.execute(
            "SELECT id,username,credits FROM users"
        ).fetchall()
    return [dict(r) for r in rows]
