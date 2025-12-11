import asyncio
import websockets
import os
import json

# Replace with your real API key from Speechmatics
API_KEY = os.getenv("SPEECHMATICS_API_KEY")  # or put it directly: "YOUR_API_KEY"

# Example endpoint (replace with the latest from docs)
WS_URL = f"wss://api.speechmatics.com/v2/stream?auth_token={API_KEY}"

async def test_ws():
    try:
        async with websockets.connect(WS_URL) as ws:
            print("✅ Connected to Speechmatics WebSocket!")
            
            # Example: send a test message if needed
            await ws.send(json.dumps({"type": "hello"}))
            
            # Receive a single message
            response = await ws.recv()
            print("Received from server:", response)
            
    except Exception as e:
        print("❌ Connection failed:", e)

# Run the async function
asyncio.run(test_ws())
