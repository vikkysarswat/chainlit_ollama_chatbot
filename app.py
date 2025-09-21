import chainlit as cl
from router import route_prompt
from agents import supervisor
from personalization import get_profile

@cl.password_auth_callback
def auth(username: str, password: str):
    return cl.User(identifier=username, metadata={"username": username})

@cl.on_message
async def main(msg: cl.Message):
    user = cl.user_session.get("user")
    user_id = user.identifier if user else "anon"
    print(f"[app] 🔹 New message from {user_id}: {msg.content}")
    print("printing context:", cl.chat_context.to_openai())
    profile = get_profile(user_id)

    if "compare" in msg.content.lower():
        result = await supervisor.run(msg.content, {})
    else:
        result = await route_prompt(msg.content,cl.chat_context.to_openai())

    await cl.Message(content=result).send()
