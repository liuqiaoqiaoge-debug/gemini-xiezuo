#!/usr/bin/env python3
"""Muse小队中转桥: 任务队列 + 回话, token鉴权, SQLite持久化"""
import json, os, sqlite3, secrets, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
DB=os.environ.get("BRIDGE_DB") or ("/tmp/bridge.db" if os.environ.get("PORT") else os.path.expanduser("~/workspace/muse-bridge/bridge.db"))
TOKEN=os.environ.get("BRIDGE_TOKEN","").strip()
if not TOKEN:
    TOKEN_FILE=os.path.expanduser("~/.muse-bridge-token")
    if not os.path.exists(TOKEN_FILE):
        open(TOKEN_FILE,"w").write(secrets.token_hex(32)); os.chmod(TOKEN_FILE,0o600)
    TOKEN=open(TOKEN_FILE).read().strip()
db=sqlite3.connect(DB,check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT,from_agent TEXT,to_agent TEXT,body TEXT,status TEXT DEFAULT 'pending',reply TEXT,created REAL,updated REAL)")
db.commit()
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def auth(self): return self.headers.get("Authorization")==f"Bearer {TOKEN}"
    def send_json(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(code)
        self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path=="/health": return self.send_json({"ok":True})
        if not self.auth(): return self.send_json({"error":"unauthorized"},401)
        if self.path.startswith("/poll?agent="):
            agent=unquote(self.path.split("=",1)[1])
            rows=db.execute("SELECT id,from_agent,body,created FROM tasks WHERE to_agent=? AND status='pending' ORDER BY id",[agent]).fetchall()
            return self.send_json({"tasks":[{"id":r[0],"from":r[1],"body":r[2],"created":r[3]} for r in rows]})
        if self.path.startswith("/task?id="):
            r=db.execute("SELECT id,from_agent,to_agent,body,status,reply FROM tasks WHERE id=?",[self.path.split("=",1)[1]]).fetchone()
            return self.send_json({"task":r} if r else {"error":"not found"},200 if r else 404)
        self.send_json({"error":"not found"},404)
    def do_POST(self):
        if not self.auth(): return self.send_json({"error":"unauthorized"},401)
        data=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        now=time.time()
        if self.path=="/dispatch":
            cur=db.execute("INSERT INTO tasks(from_agent,to_agent,body,created,updated) VALUES(?,?,?,?,?)",[data["from"],data["to"],data["body"],now,now]); db.commit()
            return self.send_json({"id":cur.lastrowid,"status":"pending"})
        if self.path=="/reply":
            db.execute("UPDATE tasks SET reply=?,status='done',updated=? WHERE id=?",[data["reply"],now,data["id"]]); db.commit()
            return self.send_json({"ok":True})
        self.send_json({"error":"not found"},404)
if __name__=="__main__":
    port=int(os.environ.get("PORT") or os.environ.get("BRIDGE_PORT","8799"))
    host="0.0.0.0" if os.environ.get("PORT") else "127.0.0.1"
    print(f"bridge on {host}:{port}",flush=True)
    ThreadingHTTPServer((host,port),H).serve_forever()
