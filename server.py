import asyncio
import os
import json
import base64
from dotenv import load_dotenv

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

# We only need Deepgram and LangChain now
from deepgram import DeepgramClient, LiveTranscriptionEvents, LiveOptions, SpeakOptions
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, MessagesState, START, END

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CLIENTS ---
# Only Deepgram and Groq needed
deepgram = DeepgramClient(os.getenv("DEEPGRAM_API_KEY"))
llm = ChatGroq(temperature=0, model_name="llama-3.1-8b-instant", groq_api_key=os.getenv("GROQ_API_KEY"))

# --- BRAIN ---
class AgentState(MessagesState):
    pass

def call_model(state: AgentState):
    messages = state["messages"]
    response = llm.invoke(messages)
    return {"messages": [response]}

workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_edge(START, "agent")
workflow.add_edge("agent", END)
agent_app = workflow.compile()

# --- FRONTEND ---
html = """
<!DOCTYPE html>
<html>
<head>
    <title>Deepgram All-in-One</title>
    <style>
        body { background: #111; color: white; font-family: sans-serif; display: flex; flex-direction: column; align-items: center; justify-content: center; height: 100vh; margin: 0; }
        h1 { color: #2196F3; }
        #status { font-size: 1.2rem; color: #888; margin-bottom: 20px; }
        button { padding: 15px 40px; font-size: 1.2rem; border: none; border-radius: 50px; cursor: pointer; transition: 0.2s; margin: 10px; }
        #startBtn { background: #4CAF50; color: white; }
        #stopBtn { background: #f44336; color: white; display: none; }
        #log { width: 80%; max-width: 600px; height: 300px; background: #000; border: 1px solid #333; overflow-y: auto; padding: 10px; font-family: monospace; font-size: 0.9rem; margin-top: 20px; border-radius: 8px; }
        .user { color: #4CAF50; }
        .ai { color: #2196F3; }
        .sys { color: #888; font-style: italic; }
    </style>
</head>
<body>
    <h1>⚡ Deepgram Voice Agent</h1>
    <div id="status">Ready</div>
    
    <button id="startBtn" onclick="startCall()">📞 Start Call</button>
    <button id="stopBtn" onclick="stopCall()">🛑 End Call</button>

    <div id="log"></div>

    <script>
        let socket;
        let mediaRecorder;

        function log(msg, type='sys') {
            const div = document.getElementById("log");
            div.innerHTML += `<div class="${type}">${msg}</div>`;
            div.scrollTop = div.scrollHeight;
        }

        async function startCall() {
            document.getElementById("status").innerText = "Connecting...";
            document.getElementById("startBtn").style.display = "none";
            document.getElementById("stopBtn").style.display = "inline";

            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/chat`;
            
            socket = new WebSocket(wsUrl);

            socket.onopen = async () => {
                log("✅ Connected", 'sys');
                document.getElementById("status").innerText = "Listening...";
                
                try {
                    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
                    mediaRecorder = new MediaRecorder(stream, { mimeType: 'audio/webm' });
                    
                    mediaRecorder.ondataavailable = (event) => {
                        if (event.data.size > 0 && socket.readyState === WebSocket.OPEN) {
                            socket.send(event.data);
                        }
                    };
                    mediaRecorder.start(250); 
                    log("🎤 Mic Active", 'sys');

                } catch (err) {
                    log("❌ Mic Error: " + err, 'sys');
                }
            };

            socket.onmessage = (event) => {
                const data = JSON.parse(event.data);
                if (data.type === "transcript") {
                    log("You: " + data.text, 'user');
                } else if (data.type === "ai_response") {
                    log("AI: " + data.text, 'ai');
                } else if (data.type === "audio") {
                    log("🔊 Playing Audio (Deepgram Aura)", 'sys');
                    const audio = new Audio("data:audio/mp3;base64," + data.data);
                    audio.play();
                } else if (data.type === "error") {
                    log("⚠️ Error: " + data.message, 'sys');
                }
            };

            socket.onclose = () => stopCall();
        }

        function stopCall() {
            if (socket) socket.close();
            if (mediaRecorder) mediaRecorder.stop();
            document.getElementById("startBtn").style.display = "inline";
            document.getElementById("stopBtn").style.display = "none";
            document.getElementById("status").innerText = "Disconnected";
            log("🔌 Disconnected", 'sys');
        }
    </script>
</body>
</html>
"""

@app.get("/")
async def get():
    return HTMLResponse(html)

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    print("✅ Browser Connected")
    
    # --- GECKO PERSONA ---
    gecko_prompt = """
    You are the Senior AI Consultant for Gecko, a platform specializing in GEO (Generative Engine Optimization). 
    Your goal is to help businesses control how they appear in AI search results (like ChatGPT, Perplexity, and Gemini).
    
    CORE KNOWLEDGE:
    1. WHAT IS GECKO? A webapp that tracks and optimizes brand visibility in AI responses.
    2. KEY PAIN POINT: "AI Hallucinations." AIs often lie about brands or ignore them. Gecko fixes this.
    3. FEATURES: 
       - AI Audit: We scan what major AIs are saying about the user's brand right now.
       - Competitor Tracking: We show if competitors are being recommended by AI instead of the user.
       - Content Optimization: We rewrite site content so LLMs understand and reference it accurately.
    
    BEHAVIOR:
    - Keep answers conversational, professional, and SHORT (max 2 sentences).
    - If the user asks about SEO, explain that GEO is the new SEO for the AI era.
    - Your objective: Get them interested in a free "AI Reputation Scan" of their website.
    """
    
    chat_history = [SystemMessage(content=gecko_prompt)]
    try:
        # 1. SETUP DEEPGRAM LISTEN (STT)
        dg_connection = deepgram.listen.asyncwebsocket.v("1")

        async def on_message(self, result, **kwargs):
            sentence = result.channel.alternatives[0].transcript
            if len(sentence) == 0:
                return

            if result.is_final:
                print(f"🎤 STT: {sentence}")
                await websocket.send_text(json.dumps({"type": "transcript", "text": sentence}))
                
                # 2. LLM THINKING
                chat_history.append(HumanMessage(content=sentence))
                response = await agent_app.ainvoke({"messages": chat_history})
                ai_text = response["messages"][-1].content
                chat_history.append(AIMessage(content=ai_text))
                
                print(f"🤖 AI: {ai_text}")
                await websocket.send_text(json.dumps({"type": "ai_response", "text": ai_text}))

                # 3. DEEPGRAM SPEAK (TTS) - REPLACING ELEVENLABS
                try:
                    options = SpeakOptions(
                        model="aura-asteria-en", # or "aura-helios-en" for male voice
                        encoding="linear16",
                        container="wav"
                    )
                    
                    # We save to a temp file to ensure clean bytes, then read it back
                    filename = "temp_voice.wav"
                    deepgram.speak.rest.v("1").save(filename, {"text": ai_text}, options)
                    
                    with open(filename, "rb") as f:
                        audio_data = f.read()
                    
                    audio_b64 = base64.b64encode(audio_data).decode('utf-8')
                    await websocket.send_text(json.dumps({"type": "audio", "data": audio_b64}))
                    print("✅ Deepgram Audio Sent!")
                    
                except Exception as e:
                    print(f"❌ TTS Error: {e}")
                    await websocket.send_text(json.dumps({"type": "error", "message": str(e)}))

        dg_connection.on(LiveTranscriptionEvents.Transcript, on_message)
        
        options = LiveOptions(
            model="nova-2",
            language="en-US",
            smart_format=True,
        )

        if await dg_connection.start(options) is False:
            print("❌ Deepgram Start Failed")
            return

        while True:
            data = await websocket.receive_bytes()
            await dg_connection.send(data)

    except Exception as e:
        print(f"Error: {e}")
    finally:
        await dg_connection.finish()

if __name__ == "__main__":
    import uvicorn
    print("\n\n🚀 DEEPGRAM ALL-IN-ONE SERVER LIVE\n")
    uvicorn.run(app, host="127.0.0.1", port=8000)