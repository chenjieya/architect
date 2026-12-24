from fastapi import FastAPI
from .experiment_webhook import router as experiment_router
from .alert_webhook import router as alert_router

app = FastAPI()
app.include_router(experiment_router)
app.include_router(alert_router)
