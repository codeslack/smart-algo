###
Test endpoints:

Create user

bash
λ curl -X POST http://localhost:8000/api/users -H "Content-Type: application/json" -d "{\"username\":\"md\",\"email\":\"md@example.com\",\"password\":\"secret\"}"

List users

bash
λ curl http://localhost:8000/api/users


###


### Login User
```bash```
curl -X POST "http://localhost:8000/api/login?username=md&password=secret"





🔹 Example usage
Normal user registration

bash
curl -X POST http://localhost:8000/api/users \
  -H "Content-Type: application/json" \
  -d '{"username":"md","email":"md@example.com","password":"secret"}'
→ role defaults to "user"

Admin registration

bash
curl -X POST http://localhost:8000/api/users \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","email":"admin@example.com","password":"supersecret","role":"admin"}'
🔹 Protected route example
# file: app/api/routes/admin.py

from fastapi import APIRouter, Depends
from app.core.security import require_admin
from app.models.user import User

router = APIRouter()

@router.get("/admin/dashboard")
async def admin_dashboard(current_user: User = Depends(require_admin)):
    return {"message": f"Welcome admin {current_user.username}"}





🔹 Step 1: Generate self‑signed certs
Run this in SmartAlgo/ (or any safe folder):

bash
mkdir certs
cd certs

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout nginx-selfsigned.key \
  -out nginx-selfsigned.crt


reformat { openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout nginx-selfsigned.key -out nginx-selfsigned.crt }


```bash
# Generate a new private key and certificate valid for 365 days
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout certs/privkey.pem \
  -out certs/fullchain.pem \
  -subj "/C=IN/ST=West Bengal/L=Khargram/O=SmartAlgo/OU=Dev/CN=localhost"



docker-compose exec proxy nginx -t
  -nginx: the configuration file /etc/nginx/nginx.conf syntax is ok  
  -nginx: configuration file /etc/nginx/nginx.conf test is successful




          # location / {
        #     proxy_pass http://frontend;
        #     proxy_set_header Host $host;
        #     proxy_set_header X-Real-IP $remote_addr;
        # }









1. Diagnose the Space
First, run this command to see exactly what is taking up the space: 
LinkedIn
LinkedIn
bash
docker system df
Use code with caution.

This will show you a breakdown of space used by Images, Containers, Local Volumes, and Build Cache. 
2. Deep Clean Commands
If docker system df shows high usage in Build Cache or Volumes, use these specific commands to reclaim it:
Remove Build Cache: Often the biggest "hidden" space hog.
bash
docker builder prune -a
Use code with caution.

Remove Unused Volumes: Data stored in volumes is not deleted when you remove a container.
bash
docker volume prune
Use code with caution.

The "Clean Everything" Command: This removes all stopped containers, unused networks, dangling images, and build cache.
bash
docker system prune -a --volumes
Use code with caution.

 
Reddit
Reddit
 +5
3. Windows/WSL2 Specific Issue
If you are on Windows using Docker Desktop with WSL2, the virtual disk file (ext4.vhdx) does not shrink automatically even after you delete everything inside it. 
To fix this on Windows:
Purge Data: In Docker Desktop, go to Settings (gear icon) > Troubleshoot (bug icon) > Clean / Purge data. Select "WSL 2" to reset the storage.
Manual Shrink: If purging doesn't work, you may need to use the diskpart tool or Optimize-VHD in PowerShell to manually compact the .vhdx file. 
Would you like the specific PowerShell commands to manually shrink that Windows storage file?


