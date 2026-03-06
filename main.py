from typing import Annotated
from fastapi import FastAPI, Request, HTTPException, status, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from sqlalchemy import select
from sqlalchemy.orm import Session

from schema import PostResponse, UserResponse, UserCreate, PostCreate, PostUpdate
import modals
from db import Base,engine,get_db

Base.metadata.create_all(bind=engine)


app = FastAPI()

templates = Jinja2Templates(directory='templates')

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get('/',  include_in_schema=False, name='home')
@app.get('/post', include_in_schema=False, name='posts')
def home(request:Request,db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.Post))
    posts = result.scalars().all()
    return templates.TemplateResponse(request=request, name='home.html', context={'posts': posts, 'title': 'Home'})

@app.get('/post/{post_id}', include_in_schema=False)
def get_post_by_id(request:Request,post_id: int,db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.Post).where(modals.Post.id == post_id))
    post = result.scalars().first()
    if post:
        title = post.title[:50]
        return templates.TemplateResponse(request=request, name='post.html', context={'post': post, 'title': title})
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Post not found')

@app.get("/users/{user_id}/posts", include_in_schema=False, name="user_posts")
def user_posts_page(
    request: Request,
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
):
    result = db.execute(select(modals.User).where(modals.User.id == user_id))
    user = result.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    result = db.execute(select(modals.Post).where(modals.Post.user_id == user_id))
    posts = result.scalars().all()
    return templates.TemplateResponse(
        request=request,
        name="user_posts.html",
        context={"posts": posts, "user": user, "title": f"{user.username}'s Posts"},
    )
    


@app.post('/api/users', response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=['users'])
def create_user(user: UserCreate, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.User).where(modals.User.username == user.username))
    existing_user = result.scalars().first()
    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, detail='User name already exist')
    result = db.execute(select(modals.User).where(modals.User.email == user.email))
    existing_email = result.scalars().first()
    if existing_email:
        raise HTTPException(status.HTTP_409_CONFLICT, detail='Email already exist')
    new_user = modals.User(
        username=user.username,
        email=user.email,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.get('/api/users/{user_id}', response_model=UserResponse, tags=['users'])
def get_user(user_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.User).where(modals.User.id == user_id))
    user = result.scalars().first()
    if user == None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')
    return user

@app.get('/api/user/{user_id}/posts', response_model=PostResponse, tags=['users'])
def get_user_posts(user_id: int, db:Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.User).where(modals.User.id == user_id))
    user = result.scalars().first()
    if user == None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='User not found')
    result = db.execute(select(modals.Post).where(modals.Post.user_id == user.id))
    posts = result.scalars().all()
    return posts


@app.get('/api/posts', response_model=list[PostResponse])
def get_posts(db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.Post))
    posts = result.scalars().all()
    return posts

@app.get('/api/post/{post_id}', response_model=PostResponse)
def get_single_post(post_id: int,db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.Post).where(modals.Post.id == post_id))
    post = result.scalars().first()
    if post:
        return post
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

@app.post('/api/post', response_model=PostResponse)
def create_post(post:PostCreate, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.User).where(modals.User.id == post.user_id))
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
    db.commit()
    db.refresh(new_post)
    return new_post


@app.delete('/api/post/{post_id}', status_code=status.HTTP_201_CREATED)
def delete_post(post_id: int, db: Annotated[Session, Depends(get_db)]):
    result = db.execute(select(modals.Post).where(modals.Post.id == post_id)).scalar_one_or_none()
    if not result:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='No Such post found')
    db.delete(result)
    db.commit()

@app.put('/api/post/{post_id}', response_model=PostResponse)
def update_post(post_id: int, data: PostUpdate, db: Annotated[Session, Depends(get_db)]):
    post = db.execute(select(modals.Post).where(modals.Post.id == post_id)).scalar_one_or_none()
    if not post :
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='No Such post found')
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(post, key, value)
    db.commit()
    db.refresh(post)
    return post


## StarletteHTTPException Handler
@app.exception_handler(StarletteHTTPException)
def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request and try again."
    )

    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=exception.status_code,
            content={"detail": message},
        )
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
def validation_exception_handler(request: Request, exception: RequestValidationError):
    if request.url.path.startswith("/api"):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": exception.errors()},
        )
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