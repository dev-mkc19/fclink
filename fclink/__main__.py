"""CLI интерфейс для работы с библиотеками Final Cut Pro."""

import pathlib
from typing import Optional
import click
from teletype.components import SelectOne
from fclink.project import (
    list_projects,
    get_project_statistics,
    find_files_outside_directories,
    move_files_to_directory
)
from fclink.library_finder import (
    find_library,
    get_library_candidates,
    save_to_history
)


@click.group()
def cli():
    """Утилита командной строки для работы с библиотеками Final Cut Pro."""
    pass


def _select_library_interactive() -> str:
    """
    Интерактивный выбор библиотеки из кандидатов.
    Приоритет: переменная окружения, последние 3 из истории, найденные в Movies.
    
    Returns:
        Путь к выбранной библиотеке
    """
    from fclink.library_finder import get_history, find_libraries_in_movies
    import os
    
    candidates = []
    labels = []
    
    # 1. Переменная окружения (если есть)
    env_lib = os.getenv("FCP_LIBRARY")
    if env_lib:
        lib_path = pathlib.Path(env_lib).expanduser().resolve()
        if lib_path.exists() and lib_path.is_dir():
            candidates.append(str(lib_path))
            labels.append(f"[Переменная окружения] {lib_path}")
    
    # 2. Последние 3 из истории
    history = get_history()
    for lib_path in history[:3]:
        if lib_path not in candidates:
            path = pathlib.Path(lib_path)
            if path.exists() and path.is_dir():
                candidates.append(lib_path)
                labels.append(f"[История] {lib_path}")
    
    # 3. Найденные в Movies (только первые несколько)
    movies_libs = find_libraries_in_movies()
    for lib_path in movies_libs[:5]:  # Показываем максимум 5 из Movies
        if lib_path not in candidates:
            candidates.append(lib_path)
            labels.append(f"[Movies] {lib_path}")
    
    if not candidates:
        raise click.ClickException(
            "Библиотеки не найдены. Укажите путь к библиотеке через:\n"
            f"  - переменную окружения FCP_LIBRARY\n"
            f"  - опцию --lib\n"
            f"  - или поместите библиотеку в папку ~/Movies"
        )
    
    if len(candidates) == 1:
        click.echo(f"Найдена библиотека: {candidates[0]}")
        return candidates[0]
    
    # Показываем приглашение с метками
    click.echo("\nВыберите библиотеку:")
    click.echo("Используйте стрелки ↑↓ или клавиши j/k для навигации, Enter для выбора\n")
    
    # Создаем интерактивное меню выбора с метками
    selector = SelectOne(choices=labels)
    selected_label = selector.prompt()
    
    # Находим соответствующий путь
    selected_index = labels.index(selected_label)
    return candidates[selected_index]


def _get_library_path(lib: Optional[str]) -> str:
    """
    Получить путь к библиотеке с учетом приоритетов.
    
    Args:
        lib: Путь к библиотеке (если указан явно)
        
    Returns:
        Путь к библиотеке
    """
    # Если указан явно, используем его
    if lib:
        lib_path = pathlib.Path(lib).expanduser().resolve()
        if not lib_path.exists():
            raise click.ClickException(f"Библиотека не найдена: {lib}")
        if not lib_path.is_dir():
            raise click.ClickException(f"Путь не является директорией: {lib}")
        save_to_history(str(lib_path))
        return str(lib_path)
    
    # Пытаемся найти автоматически
    found_lib = find_library()
    if found_lib:
        save_to_history(found_lib)
        return found_lib
    
    # Если не найдено, предлагаем интерактивный выбор
    return _select_library_interactive()


def _select_project_interactive(lib_path: str, prompt_text: str = "Выберите проект:") -> str:
    """
    Интерактивный выбор проекта из списка.
    
    Args:
        lib_path: Путь к библиотеке FCP X
        prompt_text: Текст приглашения для выбора
        
    Returns:
        Имя выбранного проекта
    """
    try:
        projects = list_projects(lib_path)
        if not projects:
            raise click.ClickException("Проекты не найдены в библиотеке.")
        
        if len(projects) == 1:
            click.echo(f"Найден один проект: {projects[0]}")
            return projects[0]
        
        # Показываем приглашение
        click.echo(f"\n{prompt_text}")
        click.echo("Используйте стрелки ↑↓ или клавиши j/k для навигации, Enter для выбора\n")
        
        # Создаем интерактивное меню выбора
        selector = SelectOne(choices=projects)
        selected = selector.prompt()
        
        return selected
    
    except ValueError as e:
        raise click.ClickException(f"Ошибка: {e}")
    except KeyboardInterrupt:
        raise click.Abort()
    except Exception as e:
        raise click.ClickException(f"Ошибка при выборе проекта: {e}")


@cli.command()
@click.option('--lib', '-l',
              required=False,
              default=None,
              help='Путь к библиотеке FCP X (.fcpbundle). Если не указан, будет использован поиск по приоритетам.')
def projects(lib):
    """Отобразить список проектов в библиотеке."""
    try:
        lib_path = _get_library_path(lib)
        project_list = list_projects(lib_path)
        if project_list:
            click.echo(f"Найдено проектов: {len(project_list)}\n")
            for i, project in enumerate(project_list, 1):
                click.echo(f"{i}. {project}")
        else:
            click.echo("Проекты не найдены.")
    except ValueError as e:
        click.echo(f"Ошибка: {e}", err=True)
    except Exception as e:
        click.echo(f"Неожиданная ошибка: {e}", err=True)


@cli.command()
@click.option('--lib', '-l',
              required=False,
              default=None,
              help='Путь к библиотеке FCP X (.fcpbundle). Если не указан, будет использован поиск по приоритетам.')
@click.option('--project', '-p',
              required=False,
              default=None,
              help='Имя проекта (если не указано, будет предложен интерактивный выбор)')
@click.option('--detailed', '-d',
              is_flag=True,
              help='Показать детальную информацию (включая список всех файлов)')
def stats(lib, project, detailed):
    """Отобразить статистику проекта."""
    try:
        lib_path = _get_library_path(lib)
        
        # Если проект не указан, предлагаем интерактивный выбор
        if project is None:
            project = _select_project_interactive(lib_path)
            click.echo()
        
        statistics = get_project_statistics(lib_path, project)
        
        if statistics.get('status') == 'error':
            click.echo(f"Ошибка: {statistics.get('message')}", err=True)
            return
        
        click.echo(f"\nСтатистика проекта: {statistics['project_name']}")
        click.echo("=" * 50)
        click.echo(f"Путь к проекту: {statistics['project_path']}")
        click.echo(f"Папка Original Media: {statistics.get('original_media_path', 'не найдена')}")
        click.echo(f"Всего медиафайлов: {statistics['total_media_files']}")
        
        # Показываем количество симлинков
        if statistics.get('symlinks'):
            click.echo(f"Симлинков: {len(statistics['symlinks'])}")
        
        # Размер в читаемом формате
        size_bytes = statistics['total_size']
        if size_bytes < 1024:
            size_str = f"{size_bytes} Б"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes / 1024:.2f} КБ"
        elif size_bytes < 1024 * 1024 * 1024:
            size_str = f"{size_bytes / (1024 * 1024):.2f} МБ"
        else:
            size_str = f"{size_bytes / (1024 * 1024 * 1024):.2f} ГБ"
        
        click.echo(f"Общий размер: {size_str}")
        
        # Типы файлов
        if statistics['file_types']:
            click.echo("\nТипы файлов:")
            for ext, count in sorted(statistics['file_types'].items(), 
                                    key=lambda x: x[1], reverse=True):
                ext_display = ext if ext else "(без расширения)"
                click.echo(f"  {ext_display}: {count}")
        
        # Отсутствующие файлы
        if statistics['missing_files']:
            click.echo(f"\n⚠️  Отсутствующих файлов: {len(statistics['missing_files'])}")
            if detailed:
                for missing_file in statistics['missing_files']:
                    click.echo(f"  - {missing_file}")
        
        # Детальный список файлов
        if detailed and statistics['media_files']:
            click.echo(f"\nСписок всех медиафайлов ({len(statistics['media_files'])}):")
            for media_file in sorted(statistics['media_files']):
                click.echo(f"  - {media_file}")
        
        click.echo()
        
    except ValueError as e:
        click.echo(f"Ошибка: {e}", err=True)
    except Exception as e:
        click.echo(f"Неожиданная ошибка: {e}", err=True)


@cli.command()
@click.option('--lib', '-l',
              required=False,
              default=None,
              help='Путь к библиотеке FCP X (.fcpbundle). Если не указан, будет использован поиск по приоритетам.')
@click.option('--project', '-p',
              required=False,
              default=None,
              help='Имя проекта (если не указано, будет предложен интерактивный выбор)')
@click.option('--allowed', '-a',
              required=True,
              multiple=True,
              help='Разрешенные директории (можно указать несколько раз)')
def find(lib, project, allowed):
    """Найти файлы проекта, расположенные вне указанных директорий."""
    try:
        lib_path = _get_library_path(lib)
        
        # Если проект не указан, предлагаем интерактивный выбор
        if project is None:
            project = _select_project_interactive(lib_path)
            click.echo()
        
        files_outside = find_files_outside_directories(lib_path, project, list(allowed))
        
        if not files_outside:
            click.echo(f"Все файлы проекта '{project}' находятся в разрешенных директориях.")
            return
        
        click.echo(f"\nНайдено файлов вне разрешенных директорий: {len(files_outside)}")
        click.echo("=" * 50)
        
        total_size = 0
        for file_info in files_outside:
            if file_info['exists']:
                total_size += file_info['size']
                size_str = _format_size(file_info['size'])
                click.echo(f"  {file_info['path']} ({size_str})")
            else:
                click.echo(f"  {file_info['path']} (файл не существует)")
        
        if total_size > 0:
            click.echo(f"\nОбщий размер: {_format_size(total_size)}")
        click.echo()
        
    except ValueError as e:
        click.echo(f"Ошибка: {e}", err=True)
    except Exception as e:
        click.echo(f"Неожиданная ошибка: {e}", err=True)


@cli.command()
@click.option('--lib', '-l',
              required=False,
              default=None,
              help='Путь к библиотеке FCP X (.fcpbundle). Если не указан, будет использован поиск по приоритетам.')
@click.option('--project', '-p',
              required=False,
              default=None,
              help='Имя проекта (если не указано, будет предложен интерактивный выбор)')
@click.option('--target', '-t',
              required=True,
              help='Целевая директория для перемещения файлов')
@click.option('--allowed', '-a',
              required=True,
              multiple=True,
              help='Разрешенные директории (можно указать несколько раз)')
@click.option('--dry-run',
              is_flag=True,
              help='Показать что будет сделано без реального перемещения')
@click.option('--yes', '-y',
              is_flag=True,
              help='Пропустить подтверждение перемещения')
def move(lib, project, target, allowed, dry_run, yes):
    """Переместить файлы проекта в указанную директорию."""
    try:
        lib_path = _get_library_path(lib)
        
        # Если проект не указан, предлагаем интерактивный выбор
        if project is None:
            project = _select_project_interactive(lib_path)
            click.echo()
        
        if dry_run:
            click.echo("[DRY RUN MODE] Файлы не будут перемещены\n")
        elif not yes:
            if not click.confirm('Вы уверены, что хотите переместить файлы?'):
                click.echo("Операция отменена.")
                return
        
        moved, errors = move_files_to_directory(
            lib_path, project, target, list(allowed), dry_run=dry_run
        )
        
        click.echo(f"\nРезультат:")
        click.echo(f"  Перемещено файлов: {moved}")
        if errors > 0:
            click.echo(f"  Ошибок: {errors}", err=True)
        
        if dry_run:
            click.echo("\nДля реального перемещения запустите команду без флага --dry-run")
        
    except ValueError as e:
        click.echo(f"Ошибка: {e}", err=True)
    except Exception as e:
        click.echo(f"Неожиданная ошибка: {e}", err=True)


def _format_size(size_bytes):
    """Форматировать размер в читаемый формат."""
    if size_bytes < 1024:
        return f"{size_bytes} Б"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.2f} КБ"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} МБ"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} ГБ"


if __name__ == '__main__':
    cli()