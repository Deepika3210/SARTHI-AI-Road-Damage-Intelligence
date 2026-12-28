# SARTHI AI: Road Damage Intelligence & Community Reporting Platform

SARTHI AI is a complete, locally runnable full-stack civic technology platform for AI-powered road damage detection, citizen reporting, municipal maintenance workflow management, geospatial visualization, data engineering analytics, RAG chatbot assistance, and automated PDF dossier generation.

---

## Technology Stack

- **Frontend:** React 18, Vite, React Router, Axios, Recharts, Leaflet + OpenStreetMap, Lucide Icons
- **Backend:** Python 3.11, FastAPI, SQLAlchemy, Pydantic, JWT Authentication (`python-jose` + `bcrypt`)
- **AI / Computer Vision:** Ultralytics YOLOv8, PyTorch, OpenCV, Scikit-learn
- **Data Engineering:** Pandas, NumPy, Apache PySpark, SQL
- **Databases:** PostgreSQL (primary relational schema) with automatic local SQLite fallback when PostgreSQL is offline; MongoDB for AI detection metadata and chatbot sessions
- **Generative AI / RAG:** Local Markdown Knowledge Base (`knowledge_base/`), TF-IDF chunk retrieval, deterministic fallback responses, optional OpenAI-compatible LLM API
- **PDF Reporting:** ReportLab
- **Testing & Containers:** Pytest, Docker, Docker Compose

---

## Project Structure

```text
SARTHI-AI/
├── frontend/               # React + Vite application (15 pages)
├── backend/                # FastAPI REST API, services, models, Pytest suite
├── datasets/               # RDD2022 raw, train/validation/test YOLO splits, data.yaml
├── models/                 # YOLO training & evaluation scripts + weights/
├── data_pipeline/          # Pandas/NumPy ETL, Scikit-learn clustering, PySpark batch job
├── database/               # PostgreSQL init_db.sql + Python DB seeder
├── knowledge_base/         # Local RAG markdown documents
├── reports/                # Generated ReportLab PDFs and pipeline outputs
├── scripts/                # RDD2022 download, VOC-to-YOLO converter, CLI wrappers
├── docker/                 # Backend & Frontend Dockerfiles + Nginx config
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── .gitignore
├── start.bat               # Windows one-click launcher
└── stop.bat                # Windows service stopper
```

---

## Quick Start on Windows (Local Execution)

### Option 1: One-Click Windows Startup
1. Copy `.env.example` to `.env` (optional; `start.bat` creates `.env` automatically if absent).
2. Double-click `start.bat` or run from Command Prompt / PowerShell:
   ```bat
   start.bat
   ```
3. Open:
   - **Frontend:** http://localhost:5173
   - **Backend API:** http://localhost:8000
   - **Swagger Docs:** http://localhost:8000/docs
4. To stop servers, run:
   ```bat
   stop.bat
   ```

### Demo Accounts (Seeded Automatically)
- **Citizen Account:** `citizen@sarthi.ai` / `Citizen@123`
- **Municipal Authority Account:** `municipal@sarthi.ai` / `Municipal@123`

---

## Option 2: Docker Compose (PostgreSQL + MongoDB + Backend + Frontend)

```bash
docker compose up --build
```
- PostgreSQL runs on `localhost:5432` (`sarthi` / `sarthi_password` / `sarthi_db`)
- MongoDB runs on `localhost:27017`
- Backend runs on `http://localhost:8000`
- Frontend runs on `http://localhost:5173`

---

## RDD2022 Dataset Download, Conversion & YOLO Training

1. **Download Official RDD2022 India Subset:**
   ```bash
   python scripts/download_rdd2022.py --subset India
   ```
   *(Downloads `RDD2022_India.zip` from the official CRDDC2022 repository, checks file size & ZIP integrity, and extracts into `datasets/raw/`.)*

2. **Convert Pascal VOC XML to YOLO Format:**
   ```bash
   python scripts/convert_voc_to_yolo.py
   ```
   Populates `datasets/train/`, `datasets/validation/`, `datasets/test/`, updates `datasets/data.yaml`, and writes `datasets/dataset_statistics.json` & `datasets/DATASET_REPORT.md`.

3. **Train & Evaluate Custom YOLOv8 Model:**
   ```bash
   python models/train_yolo.py --epochs 20 --imgsz 640 --batch 16
   python models/evaluate_yolo.py --split val
   ```
   Trained weights are saved to `models/weights/best.pt`.

---

## Running Tests

```bash
pytest backend/tests -v
```

