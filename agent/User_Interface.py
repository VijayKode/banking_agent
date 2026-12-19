

import Banking_Agent
import asyncio
async def start_agent():
    await Banking_Agent.banking_agent()

if __name__ == "__main__":
    asyncio.run(start_agent())
