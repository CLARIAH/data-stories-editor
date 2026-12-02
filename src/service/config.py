import os
from dotenv import load_dotenv

# Loads variables from a .env file if one exists (does nothing in production if absent)
load_dotenv()

max_content_length: int = 16 * 1024 * 1024

# In Docker version
# DATA_LOCATION = "/app/service/data"

# In dev, on your local file system
DATA_LOCATION = os.environ.get(
    "DATA_LOCATION", "/Users/robz/Documents/DI_code/data_stories/localhost.data"
)

ds_app_url = os.environ.get("APP_DOMAIN", "http://localhost:3000")

# Environment & server settings
DEV_MODE = os.environ.get("DEV_MODE", "true").lower() == "true"
# DEV_MODE = "false"

# PORT = int(os.environ.get("PORT", 8000 if DEV_MODE else 80))
PORT = int(os.getenv("PORT", "80"))

# PORT = int(os.environ.get("PORT", 8000 if DEV_MODE else 80))


