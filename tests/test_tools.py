import pytest
from mcp_server.server import list_notes,read_note,search_notes,execute_query,get_table_schema

def test_notes():
    assert 'fastapi.md' in list_notes()
    assert search_notes('FastAPI')
    with pytest.raises(ValueError): read_note('../secret.txt')

def test_database():
    assert get_table_schema('projects')
    assert execute_query('SELECT count(*) AS n FROM projects')[0]['n']>=3
    with pytest.raises(ValueError): execute_query('DELETE FROM projects')
