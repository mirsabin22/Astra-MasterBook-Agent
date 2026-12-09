import sqlite3
import sys
from pathlib import Path

db, sid = sys.argv[1], sys.argv[2]
c = sqlite3.connect(Path(db).as_uri() + "?mode=ro", uri=True)
print([r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")])
print(c.execute("SELECT id, source, user_id FROM sessions WHERE id = ?", (sid,)).fetchall())