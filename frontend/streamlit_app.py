import uuid
import httpx
import streamlit as st
st.set_page_config(page_title='MCP Knowledge Assistant',layout='wide')
st.title('MCP Knowledge Assistant')
API='http://127.0.0.1:8000'
if 'sid' not in st.session_state: st.session_state.sid=str(uuid.uuid4()); st.session_state.messages=[]
with st.sidebar:
    if st.button('New conversation'):
        st.session_state.sid=str(uuid.uuid4()); st.session_state.messages=[]; st.rerun()
    try:
        r=httpx.get(API+'/tools',timeout=3); r.raise_for_status()
        st.success('Backend connected')
        for t in r.json(): st.caption(t['name'])
        st.json(httpx.get(API+'/metrics',timeout=3).json())
    except httpx.HTTPError: st.error('Start backend first')
for m in st.session_state.messages:
    with st.chat_message(m['role']):
        st.write(m['content'])
        if 'trace' in m:
            with st.expander('Tool execution trace'): st.json(m['trace'])
            st.caption(f"Latency: {m['latency']} s")
if prompt:=st.chat_input('Ask about notes, GitHub or projects'):
    st.session_state.messages.append({'role':'user','content':prompt})
    with st.chat_message('user'): st.write(prompt)
    with st.chat_message('assistant'),st.spinner('Running agent...'):
        try:
            r=httpx.post(API+'/chat',json={'message':prompt,'session_id':st.session_state.sid},timeout=260); r.raise_for_status(); d=r.json()
            st.session_state.messages.append({'role':'assistant','content':d['answer'],'trace':d['trace'],'latency':d['latency']}); st.rerun()
        except httpx.HTTPError as e: st.error(str(e))
