"""
One-Command Launcher for EEHC Egypt Energy Intelligence Platform.
Starts BOTH:
  1. FastAPI Backend  -> http://127.0.0.1:8000 (Swagger docs at /docs)
  2. Streamlit Web UI -> http://localhost:8501
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import requests

APP_DIR = Path(__file__).resolve().parent


def main():
    print("=" * 68)
    print("  EEHC — Egypt Energy Intelligence & Forecasting (FastAPI + Streamlit)")
    print("=" * 68)

    # Ensure XGBoost model artifact exists before starting servers
    model_file = APP_DIR / "models" / "eehc_xgb_panel_forecaster.joblib"
    if not model_file.exists():
        print("[1/3] Training & caching XGBoost Global Panel model (one-time)...")
        subprocess.run([sys.executable, str(APP_DIR / "backend" / "ml_pipeline.py")], check=True)

    print("[2/3] Launching FastAPI backend on http://127.0.0.1:8000 ...")
    api_proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=str(APP_DIR),
    )

    # Wait briefly for FastAPI to report healthy
    for _ in range(20):
        try:
            r = requests.get("http://127.0.0.1:8000/api/health", timeout=1.5)
            if r.status_code == 200:
                print("      FastAPI is READY! Swagger docs -> http://127.0.0.1:8000/docs")
                break
        except Exception:
            time.sleep(0.5)

    print("[3/3] Launching Streamlit frontend on http://localhost:8501 ...")
    st_proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "streamlit_app.py",
            "--server.port",
            "8501",
            "--server.headless",
            "true",
        ],
        cwd=str(APP_DIR),
    )

    try:
        st_proc.wait()
    except KeyboardInterrupt:
        print("\nShutting down EEHC servers...")
    finally:
        api_proc.terminate()
        st_proc.terminate()


if __name__ == "__main__":
    main()
