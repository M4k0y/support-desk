import os

import uvicorn

from .app import create_app

# Localhost only. The Docker image sets 0.0.0.0 inside the container, published on localhost.
uvicorn.run(create_app(), host=os.environ.get("SD_HOST", "127.0.0.1"), port=8010, log_level="warning")
