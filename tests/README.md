# Тесты для fclink

## Запуск тестов

### Все тесты
```bash
pytest tests/
```

### С подробным выводом
```bash
pytest tests/ -v
```

### С покрытием кода
```bash
pytest tests/ --cov=fclink --cov-report=term-missing
```

### Конкретный тест
```bash
pytest tests/test_project.py::TestListProjects::test_list_projects_single -v
```

## Структура тестов

### `test_library_finder.py`
Тесты для модуля `library_finder`:
- **TestHistory**: Тесты работы с историей библиотек
  - Сохранение и получение истории
  - Ограничение размера истории
  - Удаление дубликатов
  - Фильтрация невалидных путей

- **TestFindLibraries**: Тесты поиска библиотек
  - Поиск в папке Movies
  - Поиск из переменной окружения
  - Поиск из истории
  - Приоритеты поиска
  - Получение всех кандидатов

### `test_project.py`
Тесты для модуля `project`:
- **TestListProjects**: Тесты списка проектов
  - Пустая библиотека
  - Один проект
  - Несколько проектов
  - Исключение служебных директорий
  - Обработка ошибок

- **TestExtractMediaPaths**: Тесты извлечения путей к медиафайлам
  - Пустая папка Original Media
  - Один файл
  - Несколько файлов
  - Подпапки
  - Симлинки
  - Отсутствие папки Original Media

- **TestProjectStatistics**: Тесты статистики проекта
  - Пустой проект
  - Проект с файлами
  - Отсутствие папки Original Media
  - Несуществующий проект

- **TestFindFilesOutsideDirectories**: Тесты поиска файлов вне директорий
  - Все файлы внутри
  - Некоторые файлы вне
  - Несколько разрешенных директорий
  - Отсутствие папки Original Media

## Установка зависимостей для тестирования

```bash
pip install -e ".[test]"
```

Или напрямую:
```bash
pip install pytest pytest-cov
```

