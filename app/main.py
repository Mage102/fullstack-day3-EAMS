from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError

from app.database.base import Base
from app.database.session import engine

# Import all models so SQLAlchemy registers them before create_all
from app.models import user, department, asset, asset_assignment, asset_request, audit_maintenance  # noqa

from app.middleware.logging import logging_middleware
from app.middleware.exception_handler import (
    global_exception_handler,
    validation_exception_handler,
    integrity_error_handler,
)
from app.routers import (
    auth_router,
    superadmin_router,
    itadmin_router,
    manager_router,
    employee_router,
)

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Enterprise Asset Management System",
    description="Centralized backend API for managing physical and digital assets",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware
app.middleware("http")(logging_middleware)

# Exception handlers
app.add_exception_handler(Exception, global_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(IntegrityError, integrity_error_handler)

# Routers
app.include_router(auth_router.router)
app.include_router(superadmin_router.router)
app.include_router(itadmin_router.router)
app.include_router(manager_router.router)
app.include_router(employee_router.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "message": "EAMS API is running"}
