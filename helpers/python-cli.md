# This is Python command line interface

D:\16102026\SmartAlgo\
├── backend/        # FastAPI backend + Alembic + DB
│   ├── app/
│   ├── Dockerfile
│   ├── .env
│   └── ...
├── frontend/         # Vite React + Ts frontend
│   ├── src/
│   ├── Dockerfile
│   ├── .env
│   └── ...
└── docker-compose.yml

*** For new python venv or project setup ***
^ All command run from Cmdr or Gitbash

If Existing .venv ( D:\16102026\SmartAlgo )
```bash
rm -rf backend\.venv

^ Active virtual Env .venv :
python -m venv backend\.venv

^ Fresh Install:
backend\.venv\Scripts\python -m pip install --upgrade pip

^ Install Requirements.txt
backend\.venv\Scripts\pip install -r backend\requirements.txt

^ Install Requirements.txt with no-cache
backend\.venv\Scripts\pip install --no-cache-dir -r backend\requirements.txt

```
```diff
- This is a red colored line (deletion).
+ This is a green colored line (addition).
! This is an orange colored line (change/warning).
# This is a gray colored line (comment).
@@ This is a purple colored line (header/meta)@@
