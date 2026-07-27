import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
load_dotenv()
client = genai.Client()
def call_llm(
    system_prompt: str,
    user_prompt: str,
    *,
    model: str = "gemini-2.5-flash",  # Gemini's fast, multimodal model
    temperature: float = 0.0,
    max_tokens: int = 50,
) -> str:
    try:
        response = client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
                system_instruction=system_prompt
            )
        )
        return response.text
    except Exception as e:
        print(f"LLM call error: {e}")
        return ""