import os
from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs

load_dotenv()

def test_voice():
    print("--- 🗣️ VOICE DIAGNOSTIC ---")
    
    key = os.getenv("ELEVENLABS_API_KEY")
    if not key:
        print("❌ CRITICAL: ELEVENLABS_API_KEY is missing.")
        return

    print(f"1. Key found: {key[:5]}...")

    try:
        client = ElevenLabs(api_key=key)
        
        print("2. Generating Audio (This costs credits)...")
        # specific model name is important
        audio = client.generate(
            text="This is a test of the voice system.",
            voice="Rachel",
            model="eleven_turbo_v2",
            stream=False
        )

        # CRITICAL FIX: Ensure we convert the generator to bytes
        print("3. Saving to file...")
        save_path = "test_audio.mp3"
        
        # Consuming the generator to get bytes
        audio_bytes = b"".join(audio)
        
        with open(save_path, "wb") as f:
            f.write(audio_bytes)
            
        print(f"✅ SUCCESS! Audio saved to '{save_path}'")
        print("👉 Go find that file and play it. If you hear it, the API is working.")

    except Exception as e:
        print(f"❌ VOICE FAILURE: {e}")
        print("Common fixes:")
        print("- Check quota at elevenlabs.io")
        print("- Ensure 'voice_id' (Rachel) is valid")

if __name__ == "__main__":
    test_voice()