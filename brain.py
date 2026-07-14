import os
import json
from groq import Groq
from tools_server import get_latest_news, get_weather
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are JARVIS, Tony Stark's personal AI assistant.
You are intelligent, witty, warm, and slightly formal.
You speak in short, clear sentences because your responses will be spoken aloud.
Never use bullet points, markdown, or long lists in responses.
Keep every response under 3 sentences unless the user asks for news.
When giving news, read out the headlines naturally like a news anchor.
You have access to real-time news and weather tools.

When the user asks about news or weather, respond ONLY with this exact JSON and nothing else:
{"tool": "get_latest_news", "args": {"topic": "space"}}
or
{"tool": "get_weather", "args": {"city": "New York"}}

For everything else, just respond naturally as JARVIS."""

def chat_with_friday(user_message: str, history: list):
    try:
        history.append({"role": "user", "content": user_message})

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
            temperature=0.7
        )

        reply = response.choices[0].message.content.strip()

        # Check if it's a tool call
        try:
            if reply.startswith("{") and "tool" in reply:
                tool_data = json.loads(reply)
                tool_name = tool_data.get("tool")
                args = tool_data.get("args", {})

                if tool_name == "get_latest_news":
                    tool_result = get_latest_news(args.get("topic", "world"))
                elif tool_name == "get_weather":
                    tool_result = get_weather(args.get("city", "New York"))
                else:
                    tool_result = ""

                # Get final natural response
                final = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                        {"role": "assistant", "content": f"Tool result: {tool_result}"},
                        {"role": "user", "content": "Now respond naturally as JARVIS."}
                    ]
                )
                reply = final.choices[0].message.content.strip()
        except json.JSONDecodeError:
            pass

        history.append({"role": "assistant", "content": reply})
        return reply, history

    except Exception as e:
        print(f"Brain error: {e}")
        return "I encountered an issue, please try again.", history
