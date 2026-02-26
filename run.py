#!/usr/bin/env python
"""
Local development entry point.
Usage: pipenv run python run.py
"""
import os
import sys

import uvicorn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    workers = int(os.getenv("UVICORN_WORKERS", "1"))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("APP_PORT", "8000")),
        reload=os.getenv("APP_ENV", "development") == "development",
        workers=workers if workers > 1 else None,
    )
