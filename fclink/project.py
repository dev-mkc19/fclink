"""Модуль для работы с библиотеками и проектами Final Cut Pro."""

import pathlib
import os
import shutil
from typing import List, Dict, Set, Tuple, Optional
from collections import defaultdict


EXCLUDE_DIRS = [
    '__AsyncCopying',
    'Motion Templates.localized',
    '.lock-dir',
    '.fcpcache',
    '__SmartConformEvent',
    '__Temp'
]


def list_projects(lib_path: str) -> List[str]:
    """
    Получить список проектов в библиотеке FCP.
    
    Args:
        lib_path: Путь к библиотеке .fcpbundle
        
    Returns:
        Список имен проектов
    """
    projects = []
    lib = pathlib.Path(lib_path)
    
    if not lib.exists():
        raise ValueError(f"Библиотека не найдена: {lib_path}")
    
    for item in lib.iterdir():
        if item.is_dir() and item.name not in EXCLUDE_DIRS:
            projects.append(item.name)
    
    return sorted(projects)


def resolve_alias(path: pathlib.Path) -> Optional[pathlib.Path]:
    """
    Разрешить macOS alias (Finder alias) в реальный путь.
    
    Args:
        path: Путь к alias файлу
        
    Returns:
        Разрешенный путь или None
    """
    try:
        # Пробуем использовать readlink для симлинков
        if path.is_symlink():
            resolved = path.readlink()
            if resolved.is_absolute():
                return resolved
            else:
                return (path.parent / resolved).resolve()
        
        # Для macOS Finder aliases используем специальный метод
        # Проверяем, является ли файл alias (имеет специальный атрибут)
        if path.exists() and not path.is_symlink():
            # Пробуем прочитать как обычный файл и проверить на alias
            # macOS aliases начинаются с определенных байтов
            try:
                with open(path, 'rb') as f:
                    header = f.read(16)
                    # Проверка на macOS alias (magic bytes)
                    if header[:4] == b'book' or header[:4] == b'\x00\x00\x00\x00':
                        # Это может быть alias, но для полного разрешения нужен AppKit
                        # Пока просто возвращаем None, так как это сложно без дополнительных библиотек
                        pass
            except (IOError, OSError):
                pass
        
        return None
    except Exception:
        return None


def extract_media_paths(project_path: pathlib.Path) -> Set[str]:
    """
    Извлечь пути к медиафайлам из папки Original Media проекта FCP.
    
    Args:
        project_path: Путь к папке проекта
        
    Returns:
        Множество путей к медиафайлам (разрешенные пути для симлинков и алиасов)
    """
    media_paths = set()
    
    # Ищем папку Original Media в проекте
    original_media_path = project_path / "Original Media"
    
    if not original_media_path.exists() or not original_media_path.is_dir():
        return media_paths
    
    try:
        # Проходим по всем файлам в папке Original Media
        for item in original_media_path.iterdir():
            if item.is_file():
                # Проверяем, является ли это симлинком или алиасом
                if item.is_symlink():
                    # Разрешаем симлинк
                    try:
                        resolved = item.resolve()
                        if resolved.exists() and resolved.is_file():
                            media_paths.add(str(resolved))
                        else:
                            # Симлинк указывает на несуществующий файл
                            # Добавляем сам симлинк как файл
                            media_paths.add(str(item))
                    except (OSError, RuntimeError):
                        # Если не удалось разрешить, добавляем сам симлинк
                        media_paths.add(str(item))
                else:
                    # Обычный файл
                    media_paths.add(str(item))
            
            elif item.is_dir():
                # Рекурсивно обрабатываем подпапки
                for subitem in item.rglob("*"):
                    if subitem.is_file():
                        if subitem.is_symlink():
                            # Разрешаем симлинк
                            try:
                                resolved = subitem.resolve()
                                if resolved.exists() and resolved.is_file():
                                    media_paths.add(str(resolved))
                                else:
                                    media_paths.add(str(subitem))
                            except (OSError, RuntimeError):
                                media_paths.add(str(subitem))
                        else:
                            # Обычный файл
                            media_paths.add(str(subitem))
    
    except Exception as e:
        print(f"Ошибка при извлечении путей из Original Media: {e}")
    
    return media_paths


def get_project_statistics(lib_path: str, project_name: str) -> Dict:
    """
    Получить статистику проекта.
    
    Args:
        lib_path: Путь к библиотеке .fcpbundle
        project_name: Имя проекта
        
    Returns:
        Словарь со статистикой
    """
    lib = pathlib.Path(lib_path)
    project_path = lib / project_name
    
    if not project_path.exists():
        raise ValueError(f"Проект не найден: {project_name}")
    
    original_media_path = project_path / "Original Media"
    if not original_media_path.exists():
        return {
            'project_name': project_name,
            'status': 'error',
            'message': 'Папка Original Media не найдена'
        }
    
    media_paths = extract_media_paths(project_path)
    
    # Подсчет статистики
    stats = {
        'project_name': project_name,
        'project_path': str(project_path),
        'original_media_path': str(original_media_path),
        'total_media_files': len(media_paths),
        'media_files': list(media_paths),
        'total_size': 0,
        'file_types': defaultdict(int),
        'missing_files': [],
        'symlinks': []
    }
    
    # Анализ файлов
    # Собираем информацию о симлинках в Original Media
    original_media_path = project_path / "Original Media"
    symlink_to_resolved = {}  # Маппинг симлинк -> разрешенный путь
    
    try:
        for item in original_media_path.rglob("*"):
            if item.is_symlink() and item.is_file():
                try:
                    resolved = item.resolve()
                    if resolved.exists() and resolved.is_file():
                        symlink_to_resolved[str(item)] = str(resolved)
                except (OSError, RuntimeError):
                    pass
    except Exception:
        pass
    
    # Анализируем медиафайлы
    for media_path in media_paths:
        path_obj = pathlib.Path(media_path)
        
        # Проверяем, является ли это разрешенным путем от симлинка
        is_from_symlink = str(path_obj) in symlink_to_resolved.values()
        
        if path_obj.exists() and path_obj.is_file():
            try:
                size = path_obj.stat().st_size
                stats['total_size'] += size
                ext = path_obj.suffix.lower()
                stats['file_types'][ext] += 1
                if is_from_symlink:
                    # Находим исходный симлинк
                    for symlink_path, resolved_path in symlink_to_resolved.items():
                        if resolved_path == str(path_obj):
                            stats['symlinks'].append(symlink_path)
                            break
            except OSError:
                stats['missing_files'].append(media_path)
        else:
            stats['missing_files'].append(media_path)
    
    return stats


def find_files_outside_directories(
    lib_path: str,
    project_name: str,
    allowed_dirs: List[str]
) -> List[Dict[str, str]]:
    """
    Найти файлы проекта, расположенные вне указанных директорий.
    
    Args:
        lib_path: Путь к библиотеке .fcpbundle
        project_name: Имя проекта
        allowed_dirs: Список разрешенных директорий
        
    Returns:
        Список словарей с информацией о файлах вне разрешенных директорий
    """
    lib = pathlib.Path(lib_path)
    project_path = lib / project_name
    
    if not project_path.exists():
        raise ValueError(f"Проект не найден: {project_name}")
    
    original_media_path = project_path / "Original Media"
    if not original_media_path.exists():
        return []
    
    media_paths = extract_media_paths(project_path)
    
    # Нормализуем пути разрешенных директорий
    allowed_paths = [pathlib.Path(d).resolve() for d in allowed_dirs]
    
    files_outside = []
    
    for media_path in media_paths:
        if not os.path.exists(media_path):
            continue
        
        media_path_obj = pathlib.Path(media_path).resolve()
        
        # Проверяем, находится ли файл в одной из разрешенных директорий
        is_inside = False
        for allowed_path in allowed_paths:
            try:
                # Используем relative_to для проверки (работает в Python 3.6+)
                media_path_obj.relative_to(allowed_path)
                is_inside = True
                break
            except ValueError:
                # Файл не находится в этой директории
                pass
        
        if not is_inside:
            files_outside.append({
                'path': media_path,
                'size': os.path.getsize(media_path) if os.path.exists(media_path) else 0,
                'exists': os.path.exists(media_path)
            })
    
    return files_outside


def move_files_to_directory(
    lib_path: str,
    project_name: str,
    target_dir: str,
    allowed_dirs: List[str],
    dry_run: bool = False
) -> Tuple[int, int]:
    """
    Переместить файлы проекта в указанную директорию.
    
    Args:
        lib_path: Путь к библиотеке .fcpbundle
        project_name: Имя проекта
        target_dir: Целевая директория для перемещения
        allowed_dirs: Список разрешенных директорий (файлы вне них будут перемещены)
        dry_run: Если True, только показать что будет сделано, без реального перемещения
        
    Returns:
        Кортеж (количество перемещенных файлов, количество ошибок)
    """
    files_to_move = find_files_outside_directories(lib_path, project_name, allowed_dirs)
    
    if not files_to_move:
        return 0, 0
    
    target = pathlib.Path(target_dir)
    if not dry_run:
        target.mkdir(parents=True, exist_ok=True)
    
    moved = 0
    errors = 0
    
    for file_info in files_to_move:
        if not file_info['exists']:
            errors += 1
            continue
        
        source_path = pathlib.Path(file_info['path'])
        dest_path = target / source_path.name
        
        # Если файл с таким именем уже существует
        if dest_path.exists():
            # Добавляем суффикс
            counter = 1
            while dest_path.exists():
                stem = source_path.stem
                suffix = source_path.suffix
                dest_path = target / f"{stem}_{counter}{suffix}"
                counter += 1
        
        try:
            if not dry_run:
                shutil.move(str(source_path), str(dest_path))
                print(f"Перемещен: {source_path} -> {dest_path}")
            else:
                print(f"[DRY RUN] Будет перемещен: {source_path} -> {dest_path}")
            moved += 1
        except Exception as e:
            print(f"Ошибка при перемещении {source_path}: {e}")
            errors += 1
    
    return moved, errors