from fastapi import FastAPI
from app.config.settings import settings

app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
)

@app.get("/")
async def root():
    return {"message": "Hello from py-conf-rag!"}

from app.api.routes import auth, chat, users, admin, confluence, preferences, health
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(confluence.router, prefix="/api/confluence", tags=["confluence"])
app.include_router(preferences.router, prefix="/api/preferences", tags=["preferences"])
app.include_router(health.router, prefix="/api/health", tags=["health"])
