import asyncio
import os
import logging
from dotenv import load_dotenv
from deepgram import DeepgramClient, LiveOptions, LiveTranscriptionEvents

# 1. SETUP LOGGING (The most important part)
# This will print EVERYTHING Deepgram tries to do
logging.basicConfig(level=logging.DEBUG)

load_dotenv()

API_KEY = os.getenv("DEEPGRAM_API_KEY")

async def debug_deepgram():
    print("--- STARTING DEBUG TEST ---")
    
    if not API_KEY:
        print("❌ ERROR: Key is missing.")
        return

    # Check for accidental quotes or spaces
    if '"' in API_KEY or "'" in API_KEY:
        print("⚠️ WARNING: Your API Key in .env has quotes! Remove them.")
    if API_KEY.endswith(" "):
        print("⚠️ WARNING: Your API Key in .env has a hidden space at the end! Delete it.")

    try:
        # Initialize Client
        deepgram = DeepgramClient(API_KEY)
        dg_connection = deepgram.listen.asyncwebsocket.v("1")

        # Define a simple event handler
        def on_message(self, result, **kwargs):
            print("   -> 🎤 Received response!")

        def on_error(self, error, **kwargs):
            print(f"   -> ❌ DEEPGRAM ERROR RECEIVED: {error}")

        dg_connection.on(LiveTranscriptionEvents.Transcript, on_message)
        dg_connection.on(LiveTranscriptionEvents.Error, on_error)

        options = LiveOptions(
            model="nova-2",
            language="en-US",
            smart_format=True,
            encoding="linear16",
            channels=1,
            sample_rate=16000,
        )

        print(f"--- Attempting Connection with Key starting: {API_KEY[:4]}... ---")
        
        # We start and wait
        connected = await dg_connection.start(options)
        
        if connected is False:
            print("❌ Connection Failed immediately.")
            print("🔎 LOOK AT THE LOGS ABOVE for '401', '403', or 'ConnectionRefused'")
            return

        print("✅ SUCCESS! Connected.")
        await asyncio.sleep(1)
        await dg_connection.finish()

    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(debug_deepgram())