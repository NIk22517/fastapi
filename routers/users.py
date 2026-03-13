from typing import Annotated, List
from fastapi import APIRouter, status, Depends, HTTPException
from schema import UserResponse, UserCreate, PostResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from db import get_db
import models

router = APIRouter()

@router.post('', response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=['users'])
async def create_user(user: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.username == user.username))
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, detail='User name already exist')
    result = await db.execute(select(models.User).where(models.User.email == user.email))
    existing_email = result.scalars().first()
    if existing_email:
        raise HTTPException(status.HTTP_409_CONFLICT, detail='Email already exist')
    new_user = models.User(
        username=user.username,
        email=user.email,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@router.get('/{user_id}', response_model=UserResponse, tags=['users'])
async def get_user(user_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if user == None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')
    return user

@router.get('/{user_id}/posts', response_model=List[PostResponse], tags=['users'])
async def get_user_posts(user_id: int, db:Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if user == None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')
    result = await db.execute(select(models.Post).where(models.Post.user_id == user.id).options(selectinload(models.Post.author)))
    posts = result.scalars().all()
    return posts