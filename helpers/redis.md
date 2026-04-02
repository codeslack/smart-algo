To test the Redis connection from your FastAPI app, you'll need the redis (or aioredis) package installed. Here’s a clean way to implement a health check and a simple test utility.
1. Install Dependency
Ensure this is in your requirements.txt or pyproject.toml:
bash
redis>=5.0.0
Use code with caution.

2. Add Redis Utility to app/core/redis.py
This uses the asynchronous client to match your asyncio setup:
python
import redis.asyncio as redis
from app.core.config import settings  # Assuming your Settings are here

async def test_redis_connection():
    try:
        # Pydantic RedisDsn needs to be cast to string
        client = redis.from_url(str(settings.redis_url))
        
        # Test 1: Ping
        await client.ping()
        
        # Test 2: Set/Get
        await client.set("test_key", "connection_ok", ex=10)
        val = await client.get("test_key")
        
        await client.close()
        return {"status": "success", "value": val}
    except Exception as e:
        return {"status": "error", "message": str(e)}
Use code with caution.

3. Add a Test Route to app/main.py
You can plug this into a temporary endpoint to verify everything is wired correctly:
python
from app.core.redis import test_redis_connection

@app.get("/test-redis")
async def redis_check():
    result = await test_redis_connection()
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result["message"])
    return result
Use code with caution.

4. Restart and Verify
Run your stack again to pull the Redis image and start the service:
bash
docker-compose up -d
Use code with caution.

Once it's up, visit http://localhost:8000/test-redis. You should see:
json
{
  "status": "success",
  "value": "connection_ok"
}