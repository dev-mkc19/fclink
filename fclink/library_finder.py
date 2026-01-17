"""Модуль для поиска и управления историей библиотек FCP."""

import os
import json
import pathlib
from typing import List, Optional
from pathlib import Path


HISTORY_FILE = Path.home() / ".fclink_history.json"
ENV_VAR_NAME = "FCP_LIBRARY"
MAX_HISTORY = 3


def get_history() -> List[str]:
    """
    Получить историю использованных библиотек.
    
    Returns:
        Список путей к библиотекам (последние использованные первыми)
    """
    if not HISTORY_FILE.exists():
        return []
    
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            history = json.load(f)
            # Фильтруем только существующие библиотеки
            valid_history = [
                lib for lib in history 
                if isinstance(lib, str) and Path(lib).exists()
            ]
            return valid_history[:MAX_HISTORY]
    except (json.JSONDecodeError, IOError):
        return []


def save_to_history(lib_path: str) -> None:
    """
    Сохранить библиотеку в историю.
    
    Args:
        lib_path: Путь к библиотеке
    """
    if not lib_path or not Path(lib_path).exists():
        return
    
    history = get_history()
    
    # Удаляем дубликаты
    if lib_path in history:
        history.remove(lib_path)
    
    # Добавляем в начало
    history.insert(0, lib_path)
    
    # Ограничиваем размер истории
    history = history[:MAX_HISTORY]
    
    try:
        # Создаем директорию если нужно
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
    except (IOError, OSError):
        # Игнорируем ошибки записи
        pass


def find_libraries_in_movies() -> List[str]:
    """
    Найти все библиотеки FCP в папке Movies.
    
    Returns:
        Список путей к найденным библиотекам
    """
    movies_path = Path.home() / "Movies"
    libraries = []
    
    if not movies_path.exists():
        return libraries
    
    try:
        # Ищем все .fcpbundle файлы и директории
        for item in movies_path.rglob("*.fcpbundle"):
            if item.is_dir():
                libraries.append(str(item.resolve()))
    except (OSError, PermissionError):
        # Игнорируем ошибки доступа
        pass
    
    return sorted(libraries, key=lambda x: Path(x).stat().st_mtime, reverse=True)


def find_library() -> Optional[str]:
    """
    Найти библиотеку по приоритетам:
    1. Переменная окружения FCP_LIBRARY
    2. Последние 3 из истории
    3. Поиск в папке Movies
    
    Returns:
        Путь к найденной библиотеке или None
    """
    # 1. Проверяем переменную окружения
    env_lib = os.getenv(ENV_VAR_NAME)
    if env_lib:
        lib_path = Path(env_lib).expanduser().resolve()
        if lib_path.exists() and lib_path.is_dir():
            return str(lib_path)
    
    # 2. Проверяем историю (последние 3)
    history = get_history()
    if history:
        # Возвращаем первую доступную из истории
        for lib_path in history:
            path = Path(lib_path)
            if path.exists() and path.is_dir():
                return str(path)
    
    # 3. Ищем в папке Movies
    movies_libs = find_libraries_in_movies()
    if movies_libs:
        # Возвращаем самую свежую библиотеку
        return movies_libs[0]
    
    return None


def get_library_candidates() -> List[str]:
    """
    Получить все кандидаты для выбора библиотеки.
    
    Returns:
        Список путей к библиотекам (переменная окружения, история, Movies)
    """
    candidates = []
    
    # 1. Переменная окружения
    env_lib = os.getenv(ENV_VAR_NAME)
    if env_lib:
        lib_path = Path(env_lib).expanduser().resolve()
        if lib_path.exists() and lib_path.is_dir():
            candidates.append(str(lib_path))
    
    # 2. История
    history = get_history()
    for lib_path in history:
        if lib_path not in candidates:
            path = Path(lib_path)
            if path.exists() and path.is_dir():
                candidates.append(str(lib_path))
    
    # 3. Movies
    movies_libs = find_libraries_in_movies()
    for lib_path in movies_libs:
        if lib_path not in candidates:
            candidates.append(lib_path)
    
    return candidates

