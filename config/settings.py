from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Настройки приложения"""

    # Данные для входа в LMS
    gc_login: str
    gc_pswd: str

    # Настройки браузера
    headless_mode: bool = False
    browser_wait_timeout: int = 10

    # Пути к файлам
    data_dir: Path = Path("data")
    phone_file: str = "numbers.txt"
    userids_file: str = "userids.txt"
    done_file: str = "done.txt"
    notfound_file: str = "notfound.txt"
    multiple_file: str = "multiple.txt"

    # Настройки групп
    default_group_prefix: str = "Шаг за шагом 2"
    default_folder_id: int = 33

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()


def ensure_dirs():
    """Создание необходимых директорий"""
    settings.data_dir.mkdir(exist_ok=True)
    (settings.data_dir / "txt").mkdir(exist_ok=True)
