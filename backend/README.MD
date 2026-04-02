App:: d:\16102026\ShoonyaBreakoutApp\backend6.0
python -m venv .venv

pip install -r requirements.txt


uvicorn app.main:app --reload

OR 

python app/main.py


netstat -ano | findstr :8000
taskkill /F /PID 12500

 curl -X POST "http://127.0.0.1:8000/api/login?user_id=1"