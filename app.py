"""
Streamlit Community Cloud Entry Point — EEHC Egypt Energy Intelligence & Forecasting.
Delegates cleanly to `streamlit_app.py` so both `app.py` and `streamlit_app.py` work seamlessly.
"""

import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parent / "streamlit_app.py"), run_name="__main__")
