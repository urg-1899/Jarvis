import os
import requests
from dotenv import load_dotenv

load_dotenv()
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")

def get_latest_news(topic: str = "world") -> str:
    """Fetch latest news headlines on any topic"""
    url = f"https://gnews.io/api/v4/search?q={topic}&lang=en&max=5&token={GNEWS_API_KEY}"
    try:
        r = requests.get(url, timeout=10)
        data = r.json()
        articles = data.get("articles", [])
        if not articles:
            return f"No news found for '{topic}'."
        result = f"Here are the latest news about {topic}:\n"
        for i, a in enumerate(articles, 1):
            result += f"{i}. {a['title']} — {a['source']['name']}\n"
        return result
    except Exception as e:
        return f"Could not fetch news: {str(e)}"

def get_weather(city: str) -> str:
    """Get current weather for any city"""
    try:
        url = f"https://wttr.in/{city}?format=3"
        r = requests.get(url, timeout=10)
        return r.text
    except Exception as e:
        return f"Could not fetch weather: {str(e)}"