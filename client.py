import asyncio
import websockets
import pyaudio
import json

# Audio Configuration
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 8000

async def listen_and_speak():
    uri = "ws://127.0.0.1:8000/ws/chat"
    
    async with websockets.connect(uri) as websocket:
        print("Connected to server! Speak into your mic...")
        
        # Setup Microphone
        p = pyaudio.PyAudio()
        stream = p.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        frames_per_buffer=CHUNK)

        async def send_audio():
            while True:
                data = stream.read(CHUNK, exception_on_overflow=False)
                await websocket.send(data)
                await asyncio.sleep(0.01)

        async def receive_audio():
            # Setup Output Stream (Speakers)
            output_stream = p.open(format=FORMAT,
                                   channels=CHANNELS,
                                   rate=RATE,
                                   output=True)
            
            while True:
                try:
                    message = await websocket.recv()
                    
                    if isinstance(message, bytes):
                        # It's audio data, play it
                        output_stream.write(message)
                    elif isinstance(message, str):
                        # It's a text status update
                        data = json.loads(message)
                        if data.get("type") == "status":
                            print(f"Status: {data['message']}")
                            
                except websockets.exceptions.ConnectionClosed:
                    print("Connection closed")
                    break

        # Run both tasks (sending mic data and receiving speaker data) at the same time
        await asyncio.gather(send_audio(), receive_audio())

if __name__ == "__main__":
    try:
        asyncio.run(listen_and_speak())
    except KeyboardInterrupt:
        print("Stopped.")