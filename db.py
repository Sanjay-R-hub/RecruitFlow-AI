import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent / "recruitflow.db"
STAGES = ("Applied", "Review", "Assessment", "Interview", "Offer", "Joined", "Withdrawn", "Closed")

def connect(path=None):
    conn = sqlite3.connect(str(path or DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS candidates (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL, email TEXT NOT NULL, role TEXT NOT NULL,
      stage TEXT NOT NULL DEFAULT 'Applied', applied_date TEXT NOT NULL,
      last_contact TEXT, next_followup TEXT, owner TEXT,
      created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
      UNIQUE(email, role)
    );
    CREATE TABLE IF NOT EXISTS operations_log (id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL REFERENCES candidates(id), action TEXT NOT NULL, changed_at TEXT NOT NULL, note TEXT DEFAULT '');
    CREATE TABLE IF NOT EXISTS activity (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      candidate_id INTEGER NOT NULL REFERENCES candidates(id),
      previous_stage TEXT NOT NULL, new_stage TEXT NOT NULL,
      changed_at TEXT NOT NULL, note TEXT NOT NULL DEFAULT ''
    );
    """)
    conn.commit()

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def insert_candidates(conn, records):
    inserted = 0
    with conn:
        for r in records:
            try:
                stamp = now()
                conn.execute("""INSERT INTO candidates
                    (name,email,role,stage,applied_date,last_contact,next_followup,owner,created_at,updated_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (r['name'],r['email'],r['role'],r['stage'],r['applied_date'],
                     r['last_contact'],r['next_followup'],r['owner'],stamp,stamp))
                inserted += 1
            except sqlite3.IntegrityError:
                pass
    return inserted

def list_candidates(conn):
    return [dict(r) for r in conn.execute("SELECT * FROM candidates ORDER BY id DESC")]

def change_stage(conn, candidate_id, new_stage, note=''):
    if new_stage not in STAGES:
        raise ValueError('Invalid stage')
    row = conn.execute('SELECT stage FROM candidates WHERE id=?',(candidate_id,)).fetchone()
    if row is None:
        raise ValueError('Candidate not found')
    if row['stage'] == new_stage:
        return False
    stamp = now()
    with conn:
        conn.execute('UPDATE candidates SET stage=?,updated_at=? WHERE id=?',(new_stage,stamp,candidate_id))
        conn.execute('INSERT INTO activity (candidate_id,previous_stage,new_stage,changed_at,note) VALUES (?,?,?,?,?)',
                     (candidate_id,row['stage'],new_stage,stamp,note))
    return True

def update_followup(conn,candidate_id,owner,next_followup,note=''):
    stamp=now()
    with conn:
        cur=conn.execute('UPDATE candidates SET owner=?,next_followup=?,updated_at=? WHERE id=?',(owner,next_followup,stamp,candidate_id))
        if not cur.rowcount: raise ValueError('Candidate not found')
        conn.execute('INSERT INTO operations_log(candidate_id,action,changed_at,note) VALUES (?,?,?,?)',(candidate_id,'Assignment/follow-up updated',stamp,note))

def mark_contact(conn,candidate_id,contact_date,note=''):
    stamp=now()
    with conn:
        cur=conn.execute('UPDATE candidates SET last_contact=?,updated_at=? WHERE id=?',(contact_date,stamp,candidate_id))
        if not cur.rowcount: raise ValueError('Candidate not found')
        conn.execute('INSERT INTO operations_log(candidate_id,action,changed_at,note) VALUES (?,?,?,?)',(candidate_id,'Contact recorded',stamp,note))


# PHASE3_MARKER

def init_phase3(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS record_corrections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_id INTEGER NOT NULL REFERENCES candidates(id),
        field TEXT NOT NULL, old_value TEXT, new_value TEXT,
        reason TEXT NOT NULL, changed_at TEXT NOT NULL
    )""")
    conn.commit()

def edit_candidate(conn, candidate_id, updates, reason):
    from logic import validate
    if not reason or not reason.strip():
        raise ValueError('Correction reason is required')
    old=conn.execute('SELECT * FROM candidates WHERE id=?',(candidate_id,)).fetchone()
    if old is None: raise ValueError('Candidate not found')
    old=dict(old)
    fields=('name','email','role','applied_date')
    candidate={k:old.get(k,'') for k in ('name','email','role','stage','applied_date','last_contact','next_followup','owner')}
    candidate.update({k:updates[k] for k in fields if k in updates})
    clean=validate(candidate)
    from datetime import date
    if date.fromisoformat(clean['applied_date'])>date.today():
        raise ValueError('Application date cannot be in the future')
    changed={k:clean[k] for k in fields if clean[k]!=old[k]}
    if not changed: return 0
    stamp=now()
    import sqlite3
    try:
        with conn:
            for field,value in changed.items():
                conn.execute(f'UPDATE candidates SET {field}=?,updated_at=? WHERE id=?',(value,stamp,candidate_id))
                conn.execute('INSERT INTO record_corrections(candidate_id,field,old_value,new_value,reason,changed_at) VALUES (?,?,?,?,?,?)',
                    (candidate_id,field,old[field],value,reason.strip(),stamp))
    except sqlite3.IntegrityError:
        raise ValueError('A candidate with that email and role already exists')
    return len(changed)
