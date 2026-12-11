import sqlite3
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'data/knowledge.db'
with sqlite3.connect(p) as c:
    c.execute('CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY,name TEXT,technology TEXT,status TEXT)')
    c.executemany('INSERT OR IGNORE INTO projects VALUES(?,?,?,?)',[(1,'RAG Assistant','Python','Completed'),(2,'Multi-Agent System','LangGraph','Completed'),(3,'MCP Agent','FastMCP','In Progress')])
print('Database ready:',p)
