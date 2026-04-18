import os
import sys

from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    print("No GOOGLE_API_KEY found")
    sys.exit(1)
    
print(f"Testing with API Key starting with: {api_key[:5]}...")

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
    llm = ChatGoogleGenerativeAI(model="gemini-pro", temperature=0)
    response = llm.invoke("Hello, who are you?")
    print("Response from gemini-pro (langchain):", response.content)
except Exception as e:
    print(f"Error invoking gemini-pro via langchain: {e}")

try:
    # also try gemini-1.5-pro-latest
    llm2 = ChatGoogleGenerativeAI(model="gemini-1.5-pro-latest", temperature=0)
    response = llm2.invoke("Hello, who are you?")
    print("Response from gemini-1.5-pro-latest (langchain):", response.content)
except Exception as e:
    print(f"Error invoking gemini-1.5-pro-latest via langchain: {e}")

try:
    # also try gemini-1.5-flash
    llm3 = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0)
    response = llm3.invoke("Hello, who are you?")
    print("Response from gemini-1.5-flash (langchain):", response.content)
except Exception as e:
    print(f"Error invoking gemini-1.5-flash via langchain: {e}")
