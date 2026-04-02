# Converting SmartAlgo README.md template message into a styled Word document
from docx import Document
from docx.shared import Pt
from docx.oxml.ns import qn
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
import os

# Create a new Word document
doc = Document()

# Define styles
def add_heading(text, level):
    doc.add_heading(text, level=level)

def add_paragraph(text, bold=False, italic=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    font = run.font
    font.name = 'Consolas'
    font.size = Pt(10)

def add_code_block(code):
    p = doc.add_paragraph()
    run = p.add_run(code)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    p.paragraph_format.left_indent = Pt(18)

# Title
doc.add_heading('SmartAlgo README Template', 0)

# Description
doc.add_paragraph("SmartAlgo is a modular backend system for broker integration, websocket streaming, monitoring, and automated trading workflows. It supports multiple brokers (Angel, Shoonya, Mock) via a unified adapter interface and provides real‑time metrics with Prometheus + Grafana.")

# Project Structure
add_heading("📂 Project Structure", level=1)
add_code_block("""SmartAlgo/
 ├── app/
 │    ├── broker/          # Broker integrations (Angel, Shoonya, Mock)
 │    ├── core/            # Core configs and utilities
 │    ├── monitoring/      # Prometheus metrics
 │    ├── utils/           # Logging, version helpers
 │    ├── websocket_proxy/ # Proxy server, adapters, connection pool
 │    ├── main.py          # FastAPI entrypoint
 │    └── fake_users.py    # Test/demo users
 ├── alembic/              # Database migrations
 ├── log/                  # Runtime logs
 ├── requirements.txt      # Python dependencies
 ├── docker-compose.yml    # Service orchestration
 ├── README.md             # Project documentation""")

# Features
add_heading("🚀 Features", level=1)
features = [
    "**Broker Adapters**: Angel, Shoonya, Mock with streaming support.",
    "**WebSocket Proxy**: Unified interface for broker connections.",
    "**Monitoring**: Prometheus metrics + Grafana dashboards.",
    "**Logging**: Centralized structured logs.",
    "**Database**: Alembic migrations for schema evolution.",
    "**Testing**: Locust load testing + pytest unit tests."
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Setup
add_heading("⚙️ Setup", level=1)
add_heading("1. Clone Repo", level=2)
add_code_block("git clone https://github.com/your-org/SmartAlgo.git\ncd SmartAlgo")

add_heading("2. Environment Variables", level=2)
add_code_block("cp .sample.env .env")

add_heading("3. Install Dependencies", level=2)
add_code_block("pip install -r requirements.txt")

add_heading("4. Run in Dev Mode (live reload)", level=2)
add_code_block("docker-compose -f docker-compose.yml -f docker-compose.override.yml up")

add_heading("5. Run in Prod Mode (stable build)", level=2)
add_code_block("docker-compose up --build -d")

# Monitoring
add_heading("🔍 Monitoring", level=1)
monitoring = [
    "Prometheus → http://localhost:9090",
    "Grafana → http://localhost:3000",
    "SmartAlgo API → http://localhost:8000"
]
for item in monitoring:
    doc.add_paragraph(item, style='List Bullet')

# Development Notes
add_heading("🛠 Development Notes", level=1)
dev_notes = [
    "Use `app/websocket_proxy/broker_factory.py` to add new brokers.",
    "Implement broker adapters under `app/broker/{broker}/streaming/`.",
    "Add metrics in `app/monitoring/metrics.py`.",
    "Logs are written to `log/smartalgo_YYYY-MM-DD.log`."
]
for note in dev_notes:
    doc.add_paragraph(note, style='List Bullet')

# Daily Workflow
add_heading("📅 Daily Workflow", level=1)
workflow = [
    "**Morning coding** → run dev profile, edit freely, see live reload.",
    "**During coding** → test endpoints, monitor metrics/dashboards.",
    "**End of day** → commit changes, rebuild with prod profile to verify reproducibility."
]
for step in workflow:
    doc.add_paragraph(step, style='List Bullet')

# License
add_heading("📜 License", level=1)
doc.add_paragraph("MIT License (or your choice).")

# Save the document
output_path = "/mnt/data/SmartAlgo_README_Template.docx"
doc.save(output_path)

print(f"Exported SmartAlgo README template to Word document: {output_path}")
