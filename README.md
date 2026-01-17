# fclink

## Описание

CLI утилита для работы с библиотеками Final Cut Pro. Позволяет:
- Отображать список проектов в библиотеке
- Просматривать статистику проектов
- Находить файлы, расположенные вне указанных директорий
- Перемещать найденные файлы в указанные директории
- **Интерактивный выбор проекта** с помощью клавиш (стрелки ↑↓ или j/k)

## Установка

```console
pip install fclink
```

Или для разработки:

```console
pip install -e .
```

## Использование

### 1. Отображение проектов

Показать список всех проектов в библиотеке:

```console
fclink projects --lib /path/to/library.fcpbundle
```

или короткая форма:

```console
fclink projects -l /path/to/library.fcpbundle
```

### 2. Статистика проекта

Показать статистику проекта:

```console
fclink stats --lib /path/to/library.fcpbundle --project "Имя проекта"
```

Или использовать интерактивный выбор проекта (если не указан `--project`):

```console
fclink stats -l /path/to/library.fcpbundle
```

С детальной информацией (включая список всех файлов):

```console
fclink stats -l /path/to/library.fcpbundle -p "Имя проекта" --detailed
```

### 3. Поиск файлов вне указанных директорий

Найти файлы проекта, которые находятся вне разрешенных директорий:

```console
fclink find -l /path/to/library.fcpbundle -p "Имя проекта" \
  --allowed /path/to/allowed/dir1 --allowed /path/to/allowed/dir2
```

Или с интерактивным выбором проекта:

```console
fclink find -l /path/to/library.fcpbundle \
  -a /path/to/allowed/dir1 -a /path/to/allowed/dir2
```

### 4. Перемещение файлов

Переместить найденные файлы в указанную директорию:

```console
fclink move -l /path/to/library.fcpbundle -p "Имя проекта" \
  --target /path/to/target/directory \
  --allowed /path/to/allowed/dir1 --allowed /path/to/allowed/dir2
```

С интерактивным выбором проекта:

```console
fclink move -l /path/to/library.fcpbundle \
  --target /path/to/target/directory \
  -a /path/to/allowed/dir1 -a /path/to/allowed/dir2
```

Сначала проверить что будет сделано (dry-run):

```console
fclink move -l /path/to/library.fcpbundle -p "Имя проекта" \
  --target /path/to/target/directory \
  --allowed /path/to/allowed/dir1 --dry-run
```

Пропустить подтверждение:

```console
fclink move -l /path/to/library.fcpbundle -p "Имя проекта" \
  --target /path/to/target/directory \
  --allowed /path/to/allowed/dir1 --yes
```

## Примеры

```console
# Показать все проекты
fclink projects -l ~/Movies/my_library.fcpbundle

# Получить статистику проекта
fclink stats -l ~/Movies/my_library.fcpbundle -p "Мой проект"

# Найти файлы вне разрешенных директорий
fclink find -l ~/Movies/my_library.fcpbundle -p "Мой проект" \
  -a ~/Movies/Media -a ~/Videos/Archive

# Переместить файлы (с предварительным просмотром)
fclink move -l ~/Movies/my_library.fcpbundle -p "Мой проект" \
  -t ~/Movies/Media/Organized \
  -a ~/Movies/Media -a ~/Videos/Archive --dry-run
```

## Известные проблемы

Пока не обнаружено.

## DEVELOPMENT

1. virtualenv env
2. source ./env/bin/activate
3. pip install -r requarements.txt
4. (OPTIONAL)

   - pip install pycodestyle
   - pip install pydocstyle
   - pip install pytest
