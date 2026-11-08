from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = 'UYO Store'
    SECRET_KEY: str = 'change-me-in-production'
    DATABASE_URL: str = 'postgresql+asyncpg://postgres:postgres@localhost/uyo_db'

    class Config:
        env_file = '.env'

settings = Settings()   # <-- именно эта переменная импортируется