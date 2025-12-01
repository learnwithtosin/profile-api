from fastapi import FastAPI, status, HTTPException
from fastapi.staticfiles import StaticFiles
from .database import engine
from .models.base import Base
from .models.user_model import User
from sqlalchemy.exc import OperationalError
from .routes import user, auth
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Profile API",
    version="0.0.1",
    description="upload user profile..."
)


def db_and_table_init():
    retries = 30
    for i in range(retries):
        try:
            logger.info("Initializing database...")
            Base.metadata.create_all(bind=engine)
            logger.info("Database initialization successful.")
            break
        except Exception as e:
            logger.warning(f"MySQL NOT READY, RETRYING ({i+1}/{retries})...")
            logger.error(f"Error: {e}")
            time.sleep(3)


# @app.on_event("startup")
# def on_startup():
#     db_and_table_init()



app.include_router(user.router)
app.include_router(auth.router)

app.mount("/static", StaticFiles(directory="/static"), name="static")

@app.on_event("startup")
def on_startup():
    db_and_table_init()
    


@app.get("/")
def home():
    return {
        "status": "success",
        "message": "Hello world"
    }