from fastapi import FastAPI, HTTPException, status, Depends, File, UploadFile, Form
from pydantic import BaseModel
from datetime import datetime
from typing import List, Dict, Optional
from app.database import engine, get_db
from sqlalchemy.orm import Session, defer
from ..schemas.user import User, UserResponse, UserUpdate
from ..models import user_model 
from ..models.enums import GenderEnum
from ..middlewares.auth import AuthMiddleware
from fastapi import APIRouter
from uuid import uuid4
import bcrypt
import logging
import pymysql
import os
import aiofiles
from typing import Optional

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/users",
    tags=["users"]
)

UPLOAD_DIR = "/static/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.get("/me", status_code=status.HTTP_200_OK, response_model=UserResponse)
def get_current_user(current_user = Depends(AuthMiddleware), db: Session = Depends(get_db)):
    return current_user


@router.post("/users", response_model=UserResponse)
def create_user(user_request: User, db: Session = Depends(get_db)):
    user_exists = db.query(user_model.User).filter((user_model.User.email == user_request.email) | (user_model.User.phone == user_request.phone)).first()
    if user_exists:
        raise HTTPException(status_code=404, detail="User already exists!")
          
    salts = bcrypt.gensalt(rounds=12)
    hashed_password = bcrypt.hashpw(user_request.password.encode('utf-8'), salts)

    new_user = user_model.User(
        **user_request.dict(exclude={"password", "confirm_password", "profile_image", "gender"}),
        password=hashed_password.decode(),
        gender = user_request.gender.value
    )

    try:  
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user
    except pymysql.DataError as e:
        raiseError(e)
    except Exception as e:
        raiseError(e)

def raiseError(e):
    logger.error(f"failed to create record error: {e}")
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail = {
            "status": "error",
            "message": f"failed to create user: {e}",
            "timestamp": f"{datetime.utcnow()}"
        }
    )



@router.post("/me/upload-image", status_code=status.HTTP_200_OK)
async def create_user_profile(profile_image: UploadFile = File(...),
    current_user = Depends(AuthMiddleware),
    db: Session = Depends(get_db)
    ):


    allowed_extens = ["jpeg", "png", "jpg"]

    file_exten = profile_image.filename.split(".")[-1].lower()

    if not file_exten in allowed_extens:
        raiseError("Invalid file extension")
    try:
        print("====================================")
        file_name = f"{uuid4()}.{file_exten}"
        file_path = os.path.join(UPLOAD_DIR, file_name)

        async with aiofiles.open(file_path, "wb") as outputfile:
            content = await profile_image.read()
            await outputfile.write(content)

    except Exception as e:
        raiseError("This is an internal server error!")

    try:
        current_user.profile_image = file_name
        db.commit()
        db.refresh(current_user)

        return {
            "success": True,
            "data": current_user,
            "message": "Profile created successfully"
        }
    except pymysql.DataError as e:
        raiseError("Failed to create profile successfully")

    



def raiseError(e):
    logger.error(f"failed to create record error: {e}")
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail = {
            "status": "error",
            "message": f"failed to create profile: {e}",
            "timestamp": f"{datetime.utcnow()}"
        }
    )
    

@router.put("/users/{user_id}", response_model=UserResponse)
def update_user(user: UserUpdate, current_user = Depends(AuthMiddleware), db: Session = Depends(get_db)):
    user_update = db.query(user_model.User).filter(user_model.User.id == current_user.id).first()
    if not user_update:
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail = "User not found!"
        )
    for field, value in user.dict().items():
        if value != None:
            setattr(user_update, field, value)
        else: 
            pass
    db.commit()
    db.refresh(user_update)
    return user_update
