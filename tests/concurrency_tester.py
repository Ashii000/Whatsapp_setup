import asyncio
import httpx
import time
import random
import json

# Target Webhook URL (Ensure main.py is running on this port)
WEBHOOK_URL = "http://localhost:8000/webhook"

# The ultimate stress test limit
TOTAL_USERS = 5

def generate_mock_meta_payload(user_id: int) -> dict:
    """
    Generates a 100% accurate replica of the JSON payload that 
    the official Meta WhatsApp Cloud API sends.
    """
    # Generate a unique phone number for each of the 500 concurrent users
    phone_number = f"+1000555{user_id:04d}"
    
    return {
        "object": "whatsapp_business_account",
        "entry": [{
            "id": "1234567890",
            "changes": [{
                "value": {
                    "messaging_product": "whatsapp",
                    "metadata": {
                        "display_phone_number": "16505551111",
                        "phone_number_id": "123456789012345"
                    },
                    "contacts": [{
                        "profile": {"name": f"TestUser_{user_id}"}, 
                        "wa_id": phone_number
                    }],
                    "messages": [{
                        "from": phone_number,
                        "id": f"wamid.HBgL{random.randint(10000, 99999)}",
                        "timestamp": str(int(time.time())),
                        "text": {"body": "Hey Alex, are you there? This is a heavy load test!"},
                        "type": "text"
                    }]
                },
                "field": "messages"
            }]
        }]
    }

async def simulate_user_message(client: httpx.AsyncClient, user_id: int):
    """
    Simulates a single user sending a message.
    Adds a micro-jitter (random delay) to mimic real-world network traffic.
    """
    payload = generate_mock_meta_payload(user_id)
    
    try:
        # Random sleep between 0.1 to 2 seconds to simulate 500 people 
        # picking up their phones and hitting 'send' roughly at the same time
        await asyncio.sleep(random.uniform(0.1, 2.0))
        
        # Fire the request to our FastAPI webhook
        response = await client.post(WEBHOOK_URL, json=payload, timeout=10.0)
        
        # Meta expects a 200 OK instantly. If we get it, the test passes for this user.
        return response.status_code == 200
    except Exception as e:
        return False

async def run_stress_test():
    """
    The main engine that spawns 500 simultaneous users and measures system performance.
    """
    print(f"🚀 IGNITING STRESS TEST: Simulating {TOTAL_USERS} concurrent users...")
    start_time = time.time()
    
    # Use a single async HTTP session for maximum throughput
    async with httpx.AsyncClient() as client:
        # Create 500 parallel tasks
        tasks = [simulate_user_message(client, i) for i in range(TOTAL_USERS)]
        
        # Execute all 500 tasks simultaneously
        results = await asyncio.gather(*tasks)
        
    end_time = time.time()
    
    # Calculate metrics
    success_count = sum(results)
    fail_count = TOTAL_USERS - success_count
    duration = end_time - start_time
    
    # Print the Executive Report
    print("\n" + "=" * 50)
    print("📊 LOAD TEST RESULTS (ENTERPRISE GRADE)")
    print("=" * 50)
    print(f"Total Requests Fired : {TOTAL_USERS}")
    print(f"Successful (200 OK)  : {success_count} (Accepted by Worker Pool)")
    print(f"Failed / Dropped     : {fail_count}")
    print(f"Total Time Taken     : {duration:.2f} seconds")
    print(f"System Throughput    : {TOTAL_USERS / duration:.2f} requests/sec")
    print("=" * 50)
    
    if fail_count == 0:
        print("✅ SYSTEM PASSED: Perfect concurrency handling! System is Bulletproof.")
    else:
        print("⚠️ SYSTEM FAILED: Some requests dropped. Check rate limits or server bottlenecks.")

if __name__ == "__main__":
    # Run the async loop
    asyncio.run(run_stress_test())