import time
from ollama_client import call_llm

def ts():
    return f"[{int(time.time())}]"

class Agent:
    def __init__(self, name, system, tools=None):
        self.name = name
        self.system = system
        self.tools = tools or []

    async def run(self, user_prompt, context):
        msg = f"{user_prompt}\n\nContext:\n{context}"
        print(f"{ts()} [agent:{self.name}] 🔹 Running with prompt: {user_prompt}")
        print(f"{ts()} [agent:{self.name}] 🔹 Context: {context}")

        try:
            result = await call_llm(self.system, msg)
            print(f"{ts()} [agent:{self.name}] ✅ Result: {result[:300]}...")  # truncate
            return result
        except Exception as e:
            print(f"{ts()} [agent:{self.name}] ❌ Error: {e}")
            return {"error": str(e)}

# Define agents
FinanceAgent = Agent("FinanceAgent", "You are a finance expert.", ["fetch_price"])
NewsAgent = Agent("NewsAgent", "You analyze finance news.", ["fetch_news"])
FormatterAgent = Agent("FormatterAgent", "Rewrite answer in consistent markdown tone.")

class Supervisor:
    def __init__(self, agents):
        self.agents = agents

    async def run(self, user_prompt, context):
        print(f"{ts()} [supervisor] 🔹 Starting pipeline with agents {[a.name for a in self.agents]}")

        ans1 = await self.agents[0].run(user_prompt, context)
        ans2 = await self.agents[1].run(user_prompt, ans1)
        final = await self.agents[2].run(user_prompt, ans2)

        print(f"{ts()} [supervisor] ✅ Final result: {final[:300]}...")  # truncate
        return final

supervisor = Supervisor([FinanceAgent, NewsAgent, FormatterAgent])
