import asyncio
import os
from dotenv import load_dotenv
from deepgram import DeepgramClient, LiveOptions, LiveTranscriptionEvents

load_dotenv()

API_KEY = os.getenv("DEEPGRAM_API_KEY")
if not API_KEY:
    print("❌ ERROR: DEEPGRAM_API_KEY is missing.")
    exit()

async def test_deepgram():
    print(f"1. Key found: {API_KEY[:4]}...{API_KEY[-4:]}")
    print("2. Initializing Client...")
    
    try:
        # Initialize Deepgram
        deepgram = DeepgramClient(API_KEY)
        dg_connection = deepgram.listen.asyncwebsocket.v("1")

        # dummy handler
        def on_message(self, result, **kwargs):
            print(f"   -> Received data from Deepgram")

        dg_connection.on(LiveTranscriptionEvents.Transcript, on_message)

        options = LiveOptions(
            model="nova-2",
            language="en-US",
            smart_format=True,
            encoding="linear16",
            channels=1,
            sample_rate=16000,
        )

        print("3. Connecting to Deepgram Cloud...")
        if await dg_connection.start(options) is False:
            print("❌ Connection returned False (Check your API Key or Internet)")
            return

        print("✅ SUCCESS! Connected to Deepgram.")
        
        print("4. Sending dummy audio (silence)...")
        # Send 3 seconds of silence (raw bytes)
        silence = b'\x00' * 32000
        await dg_connection.send(silence)
        
        await asyncio.sleep(2)
        print("5. Closing connection...")
        await dg_connection.finish()
        print("✅ Test Finished. Deepgram is working.")

    except Exception as e:
        print(f"\n❌ CRASHED: {e}")
        print("   If the error says 'ImportError', your library version is wrong.")
        print("   If the error says '401 Unauthorized', your API Key is wrong.")

if __name__ == "__main__":
    asyncio.run(test_deepgram())