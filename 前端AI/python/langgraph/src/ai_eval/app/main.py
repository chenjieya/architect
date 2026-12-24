from fastapi import FastAPI
from .experiment_webhook import router

app = FastAPI()
app.include_router(router)
