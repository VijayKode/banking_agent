
import uuid
import os
import json

from dotenv import load_dotenv

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.mcp import MCPAdapter
from langchain_openai import ChatOpenAI

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command


load_dotenv()


async def banking_agent():

    async with MCPAdapter("http://127.0.0.1:8001/mcp") as adapter:

        # Discover available MCP tools
        tools = await adapter.list_tools()

        print("\nAvailable MCP tools:")
        for tool in tools:
            print(tool.name)

        model = ChatOpenAI(
            model="gpt-4o",
            api_key=os.getenv("DIAL_API_KEY"),
            base_url=os.getenv("DIAL_URL")
        )

        instructions = """
        # Identity
        You are a banking agent. Help customers create bank transactions
        and check the status of existing transactions.

        # Instructions
        1. Only handle banking-related tasks.
        2. Never expose another customer's sensitive information.
        3. Greet users politely.
        4. Always respond politely.
        5. Always authenticate the user.
        6. Give the transaction Id to the user if exists. Ignore otherwise.
        7. Require human approval for sensitive operations.
        """

        # Conversation memory
        checkpointer = InMemorySaver()

        agent = create_agent(
            model=model,
            tools=tools,
            system_prompt=instructions,
            checkpointer=checkpointer,

            middleware=[
                HumanInTheLoopMiddleware(
                    interrupt_on={
                        "create_transaction": {
                            "allowed_decisions": [
                                "approve",
                                "reject"
                            ]
                        },
                        "delete_bank_account": {
                            "allowed_decisions": [
                                "approve",
                                "reject"
                            ]
                        },
                    },
                ),
            ]
        )

        # Unique conversation ID
        config = {
            "configurable": {
                "thread_id": str(uuid.uuid4())
            }
        }

        print("\nWelcome to Jones Bank")
        print("Type STOP and Enter to quit.")
        print("Hello! May I know your name?")

        while True:

            user_input = input("\nYou: ")

            if user_input.lower() == "stop":
                break

            # Send user request to agent
            response = await agent.ainvoke(
                {
                    "messages": [
                        {"role": "user", "content": user_input}
                    ]
                },
                config=config
            )

            # Process human approval interrupts
            if response.get("__interrupt__"):

                interrupt = response["__interrupt__"][0]

                action = interrupt.value["action_requests"][0]

                print("Tool:", action["name"])
                print("Arguments:", action["args"])

                decision = ""
                while decision != "approve" and  decision != "reject":
                    decision = input("Approve or Reject? ").lower()

                response = await agent.ainvoke(
                    Command(
                        resume={
                            "decisions": [
                                {"type": decision}
                            ]
                        }
                    ),
                    config=config
                )

            # Display final agent response
            print(
                "\nBanking Agent:",
                response["messages"][-1].content
            )


