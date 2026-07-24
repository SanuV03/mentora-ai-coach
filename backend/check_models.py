import os
import google.generativeai as genai
from dotenv import load_dotenv


load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: No API key found in .env file!")
else:
    genai.configure(api_key=api_key)
    print("Successfully connected! Fetching available models...\n")
    
    # Loop through and print every model this key is allowed to use
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                print(f"- {m.name}")
    except Exception as e:
        print(f"Failed to fetch models: {e}")