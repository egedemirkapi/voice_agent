import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage

load_dotenv()

GROQ_KEY = os.getenv("GROQ_API_KEY")

def test_brain():
    print("--- 🧠 BRAIN DIAGNOSTIC ---")
    
    # 1. Check Key Presence
    if not GROQ_KEY:
        print("❌ CRITICAL: GROQ_API_KEY is missing in .env")
        return
    
    print(f"1. Key found: {GROQ_KEY[:5]}... (Length: {len(GROQ_KEY)})")

    # 2. Check for common formatting errors
    if GROQ_KEY.startswith("gsk_") is False:
        print("⚠️ WARNING: Groq keys usually start with 'gsk_'. Check your key.")
    if " " in GROQ_KEY:
        print("❌ CRITICAL: Your key contains spaces! Remove them in .env")
        return

    # 3. Attempt Connection
    print("2. Connecting to Groq Cloud...")
    try:
        # We use a standard small model for testing
        chat = ChatGroq(
            temperature=0, 
            model_name="llama-3.1-8b-instant", 
            groq_api_key=GROQ_KEY
        )
        
        print("3. Sending test message ('What is 2+2?')...")
        response = chat.invoke([HumanMessage(content="What is 2+2?")])
        
        print(f"\n✅ SUCCESS! The Brain Responded:\n'{response.content}'")

    except Exception as e:
        print(f"\n❌ BRAIN DEAD: {e}")
        print("\nCommon fixes:")
        print("- If '401 Unauthorized': Your Key is wrong. Generate a new one at console.groq.com")
        print("- If '400 Bad Request': The model name might be wrong.")
        print("- If 'Connection Error': Check your internet.")

if __name__ == "__main__":
    test_brain()