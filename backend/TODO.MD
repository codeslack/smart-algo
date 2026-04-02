# REMODE TEST FILE
find . -name "__pycache__" -type d -exec rm -rf {} +


********************************************
# Quick way to get the method list yourself
********************************************
* Windows (PowerShell/Command Prompt):
λ findstr /C:"def " app\broker\shoonya\streaming\shoonya_adapter.py

* Linux/macOS (Terminal):
λ grep "def " app/broker/shoonya/streaming/shoonya_adapter.py
------------------------------------------------------------

*** Alembic ***

1. Install Alembic
bash
# pip install alembic

2. Initialize Alembic
From your project root:

bash
# alembic init alembic 
or 
# alembic init -t async alembic

Autogenerate Migrations
# alembic revision --autogenerate -m "create core tables"

Apply Migrations
# alembic upgrade head


If you change models later, run:

# alembic revision --autogenerate -m "update models"
# alembic upgrade head



