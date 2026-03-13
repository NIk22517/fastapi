from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from db import Base,engine
from routers.html_template_route import router as html_template_route
from routers.posts import router as posts
from routers.users import router as users
from exceptions.handlers import general_http_exception_handler,validation_exception_handler

@asynccontextmanager
async def lifespan(_app:FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()

app = FastAPI(lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory='templates')

# template routes
app.include_router(router=html_template_route, include_in_schema=False)
# api routes
app.include_router(router=users, prefix='/api/users', tags=['users'])
app.include_router(router=posts, prefix='/api/posts', tags=['posts'])

## StarletteHTTPException Handler
app.add_exception_handler(StarletteHTTPException, general_http_exception_handler)
### RequestValidationError Handler
app.add_exception_handler(RequestValidationError, validation_exception_handler)