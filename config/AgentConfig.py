import asyncio

from agent import Banking_Agent_copy


class AgentConfig:

    __agent_config = None

    def __new__(cls):
        if cls.__agent_config is None:
            cls.__agent_config = super().__new__(cls)
        return cls.__agent_config

    def __init__(self):
        if not hasattr(self, "_lock"):
            self._lock = asyncio.Lock()
            self.agent = None

    async def initialize(self):
        async with self._lock:
            if self.agent is None:
                self.agent = await Banking_Agent_copy.bank_agent()

    def get_agent(self):
        return self.agent