from fastapi import FastAPI, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from schema import PostBase,ResponsePost


app = FastAPI()

templates = Jinja2Templates(directory='templates')

app.mount("/static", StaticFiles(directory="static"), name="static")

posts: list[ResponsePost] = [
    {
        "id": 1,
        "author": "Corey Schafer",
        "title": "FastAPI is Awesome",
        "content": "This framework is really easy to use and super fast.",
        "date_posted": "April 20, 2025",
    },
    {
        "id": 2,
        "author": "Jane Doe",
        "title": "Python is Great for Web Development",
        "content": "Python is a great language for web development, and FastAPI makes it even better.",
        "date_posted": "April 21, 2025",
    },
]

@app.get('/',  include_in_schema=False, name='home')
@app.get('/post', include_in_schema=False, name='posts')
def home(request:Request):
    return templates.TemplateResponse(request=request, name='home.html', context={'posts': posts, 'title': 'Home'})

@app.get('/post/{post_id}', include_in_schema=False)
def get_post_by_id(request:Request,post_id: int):
    for post in posts:
        if post_id == post.get('id'):
            return templates.TemplateResponse(request=request, name='post.html', context={'post': post,})
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Post not found')
    

@app.get('/api/posts', response_model=list[ResponsePost])
def get_posts():
    return posts

@app.get('/api/post/{post_id}', response_model=ResponsePost)
def get_single_post(post_id: int):
    for post in posts:
        if post_id == post.get('id'):
            return post
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Post not found')

@app.post('/api/post', response_model=ResponsePost)
def crate_post(post:PostBase):
    max_post = len(posts) + 1
    new_post = ResponsePost(author=post.author, content=post.content, date_posted=post.date_posted, id=max_post, title=post.title)
    posts.append(new_post)
    return new_post

@app.delete('/api/post/{post_id}')
def delete_post(post_id: int):
    for i, post in enumerate(posts):
        if post['id'] == post_id:
            deleted = posts.pop(i)
            return deleted      
    raise HTTPException(status.HTTP_404_NOT_FOUND, detail='Post Not Found')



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