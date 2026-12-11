import os, sqlite3, base64
from pathlib import Path
from contextlib import closing
from urllib.parse import quote
import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env')
NOTES = ROOT / 'data/notes'
DB = ROOT / 'data/knowledge.db'
mcp = FastMCP('Knowledge Assistant', host='127.0.0.1', port=8001, stateless_http=True)

def note_path(name):
    p = (NOTES / name).resolve()
    if not p.is_relative_to(NOTES.resolve()) or p.suffix not in ('.md','.txt') or not p.is_file():
        raise ValueError('Invalid note')
    return p

@mcp.tool()
def list_notes() -> list[str]:
    """List local Markdown and text notes."""
    return sorted(p.name for p in NOTES.iterdir() if p.is_file() and not p.is_symlink() and p.suffix in ('.md','.txt'))

@mcp.tool()
def read_note(filename: str) -> dict:
    """Read a named local note."""
    with note_path(filename).open(encoding='utf-8', errors='replace') as f:
        return {'source':filename,'content':f.read(12000)}

@mcp.tool()
def search_notes(query: str) -> list[dict]:
    """Search notes for a case-insensitive keyword or phrase."""
    if not query.strip(): raise ValueError('Empty query')
    results=[]
    for name in list_notes():
        for n,line in enumerate(read_note(name)['content'].splitlines(),1):
            if query.casefold() in line.casefold():
                results.append({'source':name,'line':n,'content':line[:1000]})
    return results[:20]

async def github(owner, repo, suffix='', params=None):
    import re
    if not all(re.fullmatch(r'[A-Za-z0-9_.-]+', x) and x not in ('.','..') for x in (owner,repo)):
        raise ValueError('Invalid repository')
    headers={'Accept':'application/vnd.github+json'}
    if os.getenv('GITHUB_TOKEN'): headers['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    async with httpx.AsyncClient(timeout=20, headers=headers) as client:
        r=await client.get(f'https://api.github.com/repos/{owner}/{repo}{suffix}',params=params)
        r.raise_for_status()
        return r.json()

def repo_path(path):
    if any(x in ('.','..') for x in path.split('/')): raise ValueError('Invalid path')
    return quote(path.strip('/'),safe='/')

@mcp.tool()
async def get_repo_info(owner: str, repo: str) -> dict:
    """Get GitHub repository metadata."""
    d=await github(owner,repo)
    return {k:d.get(k) for k in ('full_name','description','language','html_url','stargazers_count')}

@mcp.tool()
async def list_repo_files(owner: str, repo: str, path: str='') -> list[dict]:
    """List files in a GitHub directory."""
    d=await github(owner,repo,'/contents/'+repo_path(path))
    if not isinstance(d,list): raise ValueError('Not a directory')
    return [{k:x.get(k) for k in ('name','path','type')} for x in d[:100]]

@mcp.tool()
async def read_repo_file(owner: str, repo: str, path: str) -> dict:
    """Read a text file in a GitHub repository."""
    d=await github(owner,repo,'/contents/'+repo_path(path))
    if not isinstance(d,dict) or d.get('encoding')!='base64' or d.get('size',0)>1000000: raise ValueError('Unsupported file')
    return {'source':d['html_url'],'content':base64.b64decode(d['content']).decode('utf-8',errors='replace')[:12000]}

@mcp.tool()
async def get_repo_issues(owner: str, repo: str) -> list[dict]:
    """Get recent open GitHub issues."""
    d=await github(owner,repo,'/issues',{'state':'open','per_page':20})
    return [{k:x[k] for k in ('number','title','html_url')} for x in d if 'pull_request' not in x]

def connection():
    c=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA query_only=ON')
    return c

@mcp.tool()
def list_tables() -> list[str]:
    """List database tables."""
    with closing(connection()) as c:
        return [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]

@mcp.tool()
def get_table_schema(table_name: str) -> list[dict]:
    """Inspect a database table schema before querying."""
    if table_name not in list_tables(): raise ValueError('Unknown table')
    with closing(connection()) as c:
        return [dict(r) for r in c.execute('SELECT * FROM pragma_table_info(?)',(table_name,))]

@mcp.tool()
def execute_query(query: str) -> list[dict]:
    """Run a read-only SELECT on the projects database, at most 100 rows."""
    if not query.strip().upper().startswith('SELECT '): raise ValueError('SELECT only')
    with closing(connection()) as c:
        allowed={sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION}
        def authorize(action,a,b,db,trigger):
            if action not in allowed or (action==sqlite3.SQLITE_READ and a!='projects') or (action==sqlite3.SQLITE_FUNCTION and (b or '').lower() not in {'count','sum','avg','min','max','lower','upper','length','like','coalesce','round','total'}): return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        c.set_authorizer(authorize)
        remaining=1000
        def progress():
            nonlocal remaining
            remaining-=1
            return int(remaining<=0)
        c.set_progress_handler(progress,1000)
        return [dict(r) for r in c.execute(query).fetchmany(100)]

if __name__=='__main__': mcp.run(transport='streamable-http')
