import time, logging, asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from app.agent import build_agent

@asynccontextmanager
async def lifespan(app):
    app.state.agent,app.state.tools=await build_agent()
    app.state.metrics={'requests':0,'failures':0,'total_seconds':0.0}
    app.state.lock=asyncio.Lock()
    yield

app=FastAPI(title='MCP Knowledge Assistant',lifespan=lifespan)
class ChatRequest(BaseModel):
    message:str=Field(min_length=1,max_length=10000)
    session_id:str=Field(min_length=1,max_length=100)

@app.get('/health')
async def health(): return {'status':'ready'}
@app.get('/tools')
async def tools(): return [{'name':t.name,'description':t.description} for t in app.state.tools]
@app.get('/metrics')
async def metrics(): return app.state.metrics
@app.post('/chat')
async def chat(req:ChatRequest):
    start=time.perf_counter(); trace=[]
    try:
        async with app.state.lock:
            async with asyncio.timeout(240):
                async for update in app.state.agent.astream({'messages':[HumanMessage(content=req.message)]},config={'configurable':{'thread_id':req.session_id},'recursion_limit':20},stream_mode='updates'):
                    for node in update.values():
                        for msg in node.get('messages',[]):
                            if isinstance(msg,AIMessage):
                                trace.extend({'tool':c['name'],'arguments':c['args']} for c in msg.tool_calls)
                                if not msg.tool_calls: answer=msg.content
                            elif isinstance(msg,ToolMessage):
                                trace.append({'tool':msg.name,'status':getattr(msg,'status','success')})
        return {'answer':answer,'trace':trace,'latency':round(time.perf_counter()-start,2)}
    except Exception:
        app.state.metrics['failures']+=1
        logging.exception('Agent request failed')
        raise HTTPException(500,'Agent failed; inspect backend terminal and Ollama status')
    finally:
        app.state.metrics['requests']+=1
        app.state.metrics['total_seconds']+=time.perf_counter()-start
