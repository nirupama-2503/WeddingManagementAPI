
import time
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from slowapi.errors import RateLimitExceeded
from slowapi.extension import _rate_limit_exceeded_handler

from exceptions import ResourceNotFoundException
from routers import (
    auth,
    guests,
    events,
    vendors,
    expenses,
    users,
    files
)
from logging_config import setup_logging
from rate_limiter import limiter


setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Wedding Management API is starting")
    yield
    logger.info("Wedding Management API is shutting down")


app = FastAPI(lifespan=lifespan)


# Rate limiting configuration
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# Resource not found handler
@app.exception_handler(ResourceNotFoundException)
async def resource_not_found_handler(
    request: Request,
    exc: ResourceNotFoundException
):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "status_code": 404,
            "message": str(exc) or "Resource not found"
        }
    )


# Request validation handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
):
    errors = []

    for error in exc.errors():
        errors.append({
            "field": ".".join(str(item) for item in error["loc"]),
            "message": error["msg"]
        })

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "status_code": 422,
            "message": "Validation error",
            "errors": errors
        }
    )


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(
    request: Request,
    exc: Exception
):
    logger.exception(
        "Unexpected error occurred: %s %s",
        request.method,
        request.url.path
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "status_code": 500,
            "message": "Internal server error"
        }
    )


# Request processing time middleware
@app.middleware("http")
async def measure_request_time(
    request: Request,
    call_next
):
    start_time = time.perf_counter()

    response = await call_next(request)

    process_time = time.perf_counter() - start_time

    response.headers["X-Process-Time"] = (
        f"{process_time:.6f} seconds"
    )

    logger.info(
        "%s %s - Status: %s - Processing time: %.6f seconds",
        request.method,
        request.url.path,
        response.status_code,
        process_time
    )

    return response


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    logger.info("Home endpoint accessed")
    return {
        "message": "Wedding Management API is running"
    }


# Register API routers
app.include_router(guests.router)
app.include_router(events.router)
app.include_router(vendors.router)
app.include_router(expenses.router)
app.include_router(users.router)
app.include_router(auth.router)
app.include_router(files.router)
