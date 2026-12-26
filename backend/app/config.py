from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Read from the DATABASE_URL environment variable (or a .env file) when set.
    # The default connects to a local Postgres database named "paceup".
    database_url: str = "postgresql+psycopg://localhost/paceup"
    cors_origins: list[str] = ["http://localhost:3000"]

    # Secret key for removing posts. While it's empty, nobody can remove anything.
    admin_key: str = ""
    # Set to true on a host like Render, where requests arrive through a proxy.
    behind_proxy: bool = False

    # Workout videos, saved in a folder on this computer. Off unless you turn it on.
    video_uploads: bool = False
    video_folder: str = "videos"

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
