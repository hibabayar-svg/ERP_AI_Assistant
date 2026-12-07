from fastapi import FastAPI
from app.controllers.chat_controller import router

app = FastAPI()

app.include_router(router)

@app.get("/")
def home():
    return {"message": "ERP AI Assistant is running"}