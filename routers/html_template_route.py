from typing import Annotated
from fastapi import APIRouter, Request, Depends, status, HTTPException
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from db import get_db
import models

router = APIRouter()

templates = Jinja2Templates(directory='templates')

@router.get('/login')
def login_page(request:Request):
    return templates.TemplateResponse(request=request, name='login.html', context={'title': 'Log-In'})

@router.get('/signup')
def register_page(request:Request):
    return templates.TemplateResponse(request=request, name='register.html', context={'title': 'Register Page'})

@router.get('/',  include_in_schema=False, name='home')
@router.get('/post', include_in_schema=False, name='posts')
async def home(request:Request,db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Post).options(selectinload(models.Post.author)).order_by(models.Post.date_posted.desc()))
    posts = result.scalars().all()
    return templates.TemplateResponse(request=request, name='home.html', context={'posts': posts, 'title': 'Home'})

@router.get('/post/{post_id}', include_in_schema=False)
async def get_post_by_id(request:Request,post_id: int,db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Post).where(models.Post.id == post_id).options(selectinload(models.Post.author)))
    post = result.scalars().first()
    if post:
        title = post.title[:50]
        return templates.TemplateResponse(request=request, name='post.html', context={'post': post, 'title': title})
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Post not found')

@router.get("/users/{user_id}/posts", include_in_schema=False, name="user_posts")
async def user_posts_page(
    request: Request,
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(models.User).where(models.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    result = await db.execute(select(models.Post).where(models.Post.user_id == user_id).options(selectinload(models.Post.author)).order_by(models.Post.date_posted.desc()))
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="user_posts.html",
        context={"posts": posts, "user": user, "title": f"{user.username}'s Posts"},
    )