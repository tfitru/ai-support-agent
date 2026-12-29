from pydantictool import agent, model
from fastapi import FastAPI
from pydantic_ai.ui.vercel_ai import VercelAIAdapter
from starlette.requests import Request
from pydantic_ai.conversation_store import InMemoryConversationStore
import logfire



memo = InMemoryConversationStore()

logfire.configure(send_to_logfire=False)

# logfire.instrument_pydantic_ai()



app = FastAPI()
# logfire.instrument_fastapi(app)


@app.post("/chat")
async def app_request(request: Request):
    return await VercelAIAdapter.dispatch_request(request, agent=agent, conversation_store=memo, conversation_scope="demo-user", manage_message_history='server', sdk_version=6)





