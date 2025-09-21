import json, asyncio, time, inspect
from ollama_client import call_llm
from tools import TOOL_REGISTRY

def ts(): return f"[{int(time.time())}]"

# --------------------------
# Planner Prompt
# --------------------------
PLANNER_SYS = """You are a planner.
Your job is to decide which tools to call and in what order.

Always respond in JSON with:
{
  "reasoning_depth": "deep" | "shallow",
  "steps": [
    {
      "id": "s1",
      "tool": "get_technical_analysis",
      "args": {"company_name": "TCS"},
      "save_as": "ta"
    },
    {
      "id": "s2",
      "tool": "get_company_details",
      "args": {"company_name": "TCS"},
      "save_as": "details"
    }
  ],
  "final_instruction": "Summarize ta and details for the user"
}
"""
# --------------------------
# Router function
# --------------------------
def render_context(context):
    return "\n".join([f"{msg['role'].capitalize()}: {msg['content']}" for msg in context])

async def route_prompt(user_prompt: str,context:str):
    print(f"{ts()} [router] 🔹 Received: {user_prompt}")

    # Step 1: Ask LLM to choose tool + args
    planner_user = f"User request: {user_prompt}\n\n Conversation so far:{render_context(context)} \n\n Available tools: {list(TOOL_REGISTRY.keys())} \n\n Context of Chat : {context}"
    raw = await call_llm(PLANNER_SYS, planner_user, model="llama3.2:3b")
    print(f"{ts()} [router] 🔹 LLM planner raw: {raw}")

    try:
        plan = json.loads(raw)
    except Exception as e:
        print(f"{ts()} [router] ❌ JSON parse failed: {e}")
        return await call_llm(f"You are a helpful assistant.", user_prompt, model="llama3.2:3b")

    tool_name = plan.get("tool")
    args = plan.get("args", {})

    # Step 2: If no tool chosen → answer directly
    if tool_name == "direct_answer" or tool_name not in TOOL_REGISTRY:
        print(f"{ts()} [router] 🔹 No tool chosen → direct answer")
        return await call_llm("You are a helpful assistant.", user_prompt, model="llama3.2:3b")

    # Step 3: Run the chosen tool
    print(f"{ts()} [router] 🔹 Running tool {tool_name} with args {args}")
    tool = TOOL_REGISTRY[tool_name]
    try:
        if inspect.iscoroutinefunction(tool.fn):
            result = await tool.fn(**args)
        else:
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, lambda: tool.fn(**args))
    except Exception as e:
        print(f"{ts()} [router] ❌ Tool {tool_name} failed: {e}")
        result = {"error": str(e)}

    print(f"{ts()} [router] ✅ Tool result: {str(result)[:200]}")

    # Step 4: Summarize tool result with LLM
    sys = "You are a precise assistant. Summarize tool results clearly for the user."
    user = f"User asked: {user_prompt}\n\nTool used: {tool_name}\n\nResult: {result}"
    return await call_llm(sys, user, model="llama3.2:3b")
