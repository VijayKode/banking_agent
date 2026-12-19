import uuid

from fastapi import FastAPI
from langgraph.types import Command

from api.model.ApprovalRequest import ApprovalRequest
from api.model.Message import Message
from config.AgentConfig import AgentConfig
from pathlib import Path
from fastapi.responses import FileResponse

app = FastAPI()
agentConfig = AgentConfig()

@app.post("/message")
async def post_message(message: Message):

    await agentConfig.initialize()
    agent = agentConfig.get_agent()

    if message.thread_id is None:
        message.thread_id = str(uuid.uuid4())

    config = {
        "configurable": {
            "thread_id": str(message.thread_id)
        }
    }

    response = await agent.ainvoke(
        {
            "messages": [
                {"role": "user", "content": message.message}
            ]
        },
        config=config
    )

    interrupts = response.get("__interrupt__", [])

    interrupt = None

    if interrupts:
        latest = interrupts[-1]

        interrupt_value = latest.value

        review_configs = interrupt_value.get("review_configs", [])

        interrupt = {
            "id": latest.id,
            "available_actions": (
                review_configs[0].get("allowed_decisions", [])
                if review_configs else []
            ),
            "action_requests": interrupt_value.get("action_requests", [])
        }


    return {
        "thread_id": message.thread_id,
        "assistant": response["messages"][-1],
        "interrupt": interrupt
    }

@app.post("/approve")
async def approve(request: ApprovalRequest):

    await agentConfig.initialize()
    agent = agentConfig.get_agent()

    response = await agent.ainvoke(
        Command(
            resume={
                "decisions": [
                    {"type": "approve"}
                ]
            }
        ),
        config={
            "configurable": {
                "thread_id": request.thread_id
            }
        }
    )

    return {
        "thread_id": request.thread_id,
        "assistant": response["messages"][-1]
    }


@app.post("/reject")
async def reject(request: ApprovalRequest):

    await agentConfig.initialize()
    agent = agentConfig.get_agent()

    response = await agent.ainvoke(
        Command(
            resume={
                "decisions": [
                    {"type": "reject"}
                ]
            }
        ),
        config={
            "configurable": {
                "thread_id": request.thread_id
            }
        }
    )

    return {
        "thread_id": request.thread_id,
        "assistant": response["messages"][-1]
    }

@app.get("/")
async def home():
    BASE_DIR = Path(__file__).resolve().parents[2]
    return FileResponse(BASE_DIR / "ui" / "Bank_UI.html")

#python -m uvicorn api.endpoints.Banking_Interface:app --port 8002
