from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Request, HTTPException, status, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from schema import PostResponse, UserResponse, UserCreate, PostCreate, PostUpdate
import modals
from db import Base,engine,get_db

@asynccontextmanager
async def lifespan(_app:FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()



app = FastAPI(lifespan=lifespan)

templates = Jinja2Templates(directory='templates')

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get('/',  include_in_schema=False, name='home')
@app.get('/post', include_in_schema=False, name='posts')
async def home(request:Request,db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.Post).options(selectinload(modals.Post.author)))
    posts = result.scalars().all()
    return templates.TemplateResponse(request=request, name='home.html', context={'posts': posts, 'title': 'Home'})

@app.get('/post/{post_id}', include_in_schema=False)
async def get_post_by_id(request:Request,post_id: int,db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.Post).where(modals.Post.id == post_id).options(selectinload(modals.Post.author)))
    post = result.scalars().first()
    if post:
        title = post.title[:50]
        return templates.TemplateResponse(request=request, name='post.html', context={'post': post, 'title': title})
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Post not found')

@app.get("/users/{user_id}/posts", include_in_schema=False, name="user_posts")
async def user_posts_page(
    request: Request,
    user_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(modals.User).where(modals.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    result = await db.execute(select(modals.Post).where(modals.Post.user_id == user_id).options(selectinload(modals.Post.author)))
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="user_posts.html",
        context={"posts": posts, "user": user, "title": f"{user.username}'s Posts"},
    )
    


@app.post('/api/users', response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=['users'])
async def create_user(user: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.User).where(modals.User.username == user.username))
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, detail='User name already exist')
    result = await db.execute(select(modals.User).where(modals.User.email == user.email))
    existing_email = result.scalars().first()
    if existing_email:
        raise HTTPException(status.HTTP_409_CONFLICT, detail='Email already exist')
    new_user = modals.User(
        username=user.username,
        email=user.email,
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user

@app.get('/api/users/{user_id}', response_model=UserResponse, tags=['users'])
async def get_user(user_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.User).where(modals.User.id == user_id))
    user = result.scalars().first()
    if user == None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')
    return user

@app.get('/api/user/{user_id}/posts', response_model=PostResponse, tags=['users'])
async def get_user_posts(user_id: int, db:Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.User).where(modals.User.id == user_id))
    user = result.scalars().first()
    if user == None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')
    result = await db.execute(select(modals.Post).where(modals.Post.user_id == user.id).options(selectinload(modals.Post.author)))
    posts = result.scalars().all()
    return posts


@app.get('/api/posts', response_model=list[PostResponse])
async def get_posts(db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.Post).options(selectinload(modals.Post.author)))
    posts = result.scalars().all()
    return posts

@app.get('/api/post/{post_id}', response_model=PostResponse)
async def get_single_post(post_id: int,db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.Post).where(modals.Post.id == post_id).options(selectinload(modals.Post.author)))
    post = result.scalars().first()
    if post:
        return post
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

@app.post('/api/post', response_model=PostResponse)
async def create_post(post:PostCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.User).where(modals.User.id == post.user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    new_post = modals.Post(
        title=post.title,
        content=post.content,
        user_id=post.user_id,
    )
    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=['author'])
    return new_post


@app.delete('/api/post/{post_id}', status_code=status.HTTP_201_CREATED)
async def delete_post(post_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(modals.Post).where(modals.Post.id == post_id)).scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='No Such post found')
    await db.delete(result)
    await db.commit()

@app.put('/api/post/{post_id}', response_model=PostResponse)
async def update_post(post_id: int, data: PostUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    post = await db.execute(select(modals.Post).where(modals.Post.id == post_id)).scalar_one_or_none()
    if not post :
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='No Such post found')
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(post, key, value)
    await db.commit()
    await db.refresh(post, attribute_names=['author'])
    return post


## StarletteHTTPException Handler
@app.exception_handler(StarletteHTTPException)
async def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )
    if request.url.path.startswith("/api"):
        return await http_exception_handler(request=request, exc=exception)
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": exception.status_code,
            "title": exception.status_code,
            "message": message,
        },
        status_code=exception.status_code,
    )


### RequestValidationError Handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(request=request, exc=exception)
    return templates.TemplateResponse(
        request,
        "error.html",
        {
            "status_code": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "title": status.HTTP_422_UNPROCESSABLE_CONTENT,
            "message": "Invalid request. Please check your input and try again.",
        },
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )