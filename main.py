import os
import asyncio
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from dotenv import load_dotenv

# Import the actual engine
from core.worker_pool import start_engine, enqueue_message

load_dotenv(dotenv_path="config/.env")

# Startup and shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 System Starting: Initializing Worker Pool...")
    await start_engine(num_workers=150)
    print("⚙️ Powering up system Engine with 150 asynchronous workers...")
    yield
    # Shutdown
    print("🛑 System Shutting Down...")

app = FastAPI(
    title="WhatsApp AI Bot System",
    description="High-Concurrency Meta Cloud API Webhook Server",
    version="1.0.0",
    lifespan=lifespan
)

VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "jamal_secure_webhook_token_9988")

@app.get("/webhook")
async def verify_webhook(request: Request):
    """
    Meta Webhook Verification (GET request)
    This happens ONCE when you set up the webhook in Meta Dashboard
    """
    try:
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")

        print(f"🔍 Webhook verification attempt:")
        print(f"   mode={mode}")
        print(f"   token={'***' if token else 'None'}")
        print(f"   challenge={challenge}")

        if mode and token:
            if mode == "subscribe" and token == VERIFY_TOKEN:
                print("✅ Webhook Verified by Meta Successfully!")
                return int(challenge) if challenge else 200
            else:
                print(f"❌ Token mismatch!")
                print(f"   Expected: {VERIFY_TOKEN}")
                print(f"   Got: {token}")
                raise HTTPException(status_code=403, detail="Verification token mismatch")
        
        print("❌ Missing verification parameters")
        raise HTTPException(status_code=400, detail="Missing verification parameters")
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error in verify_webhook: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/webhook")
async def receive_whatsapp_message(request: Request):
    """
    Main Message Reception Endpoint
    CRITICAL: Return 200 OK immediately, process in background
    """
    try:
        body = await request.json()
        
        # ✅ IMPORTANT: Always return success immediately!
        # If we don't, Meta will retry and spam us with duplicate messages
        
        if body.get("object") != "whatsapp_business_account":
            print(f"⚠️ Received non-WhatsApp event: {body.get('object')}")
            return {"status": "success"}
        
        # Process the message in background (fire and forget)
        for entry in body.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                
                # Check if this is a message (not status update)
                if "messages" in value:
                    for message in value["messages"]:
                        try:
                            contact_info = value.get("contacts", [{}])[0]
                            phone_number = contact_info.get("wa_id", "unknown")
                            
                            print(f"📥 Message received from: +{phone_number}")
                            print(f"   Message type: {message.get('type', 'unknown')}")
                            print(f"   Full message: {message}")
                            
                            # Enqueue for background processing
                            await enqueue_message(phone_number, message)
                            
                        except Exception as e:
                            print(f"⚠️ Error enqueuing message: {e}")
        
        # Always return 200 OK to Meta immediately
        return {"status": "success"}
        
    except Exception as e:
        print(f"❌ Error in webhook POST: {e}")
        import traceback
        traceback.print_exc()
        # Still return 200 - Meta doesn't care about our errors
        return {"status": "success", "error": str(e)}

@app.get("/healthz")
async def health_check():
    """Health check endpoint for monitoring"""
    print("✅ Health check called")
    return {"status": "healthy"}

@app.get("/")
async def root():
    """Root endpoint"""
    return {"message": "WhatsApp AI Bot System is running", "status": "online"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, log_level="info")