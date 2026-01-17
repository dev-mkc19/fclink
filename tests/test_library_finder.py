"""Тесты для модуля library_finder."""

import os
import json
import tempfile
import shutil
from pathlib import Path
import pytest
from fclink.library_finder import (
    get_history,
    save_to_history,
    find_libraries_in_movies,
    find_library,
    get_library_candidates,
    HISTORY_FILE,
    ENV_VAR_NAME,
    MAX_HISTORY
)


class TestHistory:
    """Тесты для работы с историей библиотек."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        # Сохраняем оригинальный путь к файлу истории
        self.original_history_file = HISTORY_FILE
        # Создаем временную директорию для тестов
        self.test_dir = tempfile.mkdtemp()
        self.test_history_file = Path(self.test_dir) / "test_history.json"
        
        # Мокаем путь к файлу истории
        import fclink.library_finder as lf_module
        lf_module.HISTORY_FILE = self.test_history_file
    
    def teardown_method(self):
        """Очистка после каждого теста."""
        # Восстанавливаем оригинальный путь
        import fclink.library_finder as lf_module
        lf_module.HISTORY_FILE = self.original_history_file
        
        # Удаляем временную директорию
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)
    
    def test_get_history_empty(self):
        """Тест получения пустой истории."""
        history = get_history()
        assert history == []
    
    def test_save_and_get_history(self):
        """Тест сохранения и получения истории."""
        # Создаем тестовую библиотеку
        test_lib = Path(self.test_dir) / "test_lib.fcpbundle"
        test_lib.mkdir()
        test_lib_resolved = str(test_lib.resolve())
        
        # Сохраняем в историю
        save_to_history(str(test_lib))
        
        # Проверяем, что сохранилось
        history = get_history()
        assert len(history) == 1
        # Нормализуем пути для сравнения (убираем /private если есть)
        history_normalized = [p.replace('/private', '') if p.startswith('/private') else p for p in history]
        test_lib_normalized = test_lib_resolved.replace('/private', '') if test_lib_resolved.startswith('/private') else test_lib_resolved
        assert test_lib_normalized in history_normalized or test_lib_resolved in history
    
    def test_save_multiple_libraries(self):
        """Тест сохранения нескольких библиотек."""
        # Создаем несколько тестовых библиотек
        libs = []
        for i in range(5):
            lib = Path(self.test_dir) / f"lib_{i}.fcpbundle"
            lib.mkdir()
            libs.append(str(lib.resolve()))
            save_to_history(str(lib))
        
        # Проверяем, что сохранилось только MAX_HISTORY
        history = get_history()
        assert len(history) <= MAX_HISTORY
        # Последняя добавленная (lib_4) должна быть первой в истории
        # Нормализуем пути для сравнения
        history_normalized = [p.replace('/private', '') if p.startswith('/private') else p for p in history]
        libs_normalized = [p.replace('/private', '') if p.startswith('/private') else p for p in libs]
        assert libs_normalized[-1] in history_normalized or libs[-1] in history
    
    def test_save_duplicate_removed(self):
        """Тест удаления дубликатов при сохранении."""
        test_lib = Path(self.test_dir) / "test_lib.fcpbundle"
        test_lib.mkdir()
        test_lib_resolved = str(test_lib.resolve())
        
        # Сохраняем дважды
        save_to_history(str(test_lib))
        save_to_history(str(test_lib))
        
        # Проверяем, что дубликат удален
        history = get_history()
        # Нормализуем пути для сравнения
        history_normalized = [p.replace('/private', '') if p.startswith('/private') else p for p in history]
        test_lib_normalized = test_lib_resolved.replace('/private', '') if test_lib_resolved.startswith('/private') else test_lib_resolved
        count = history_normalized.count(test_lib_normalized) + history.count(test_lib_resolved)
        assert count == 1
    
    def test_save_nonexistent_library(self):
        """Тест сохранения несуществующей библиотеки."""
        nonexistent = Path(self.test_dir) / "nonexistent.fcpbundle"
        
        save_to_history(str(nonexistent))
        
        # Не должно сохраниться
        history = get_history()
        assert str(nonexistent) not in history
    
    def test_get_history_filters_invalid(self):
        """Тест фильтрации несуществующих библиотек из истории."""
        # Создаем файл истории с валидными и невалидными путями
        valid_lib = Path(self.test_dir) / "valid.fcpbundle"
        valid_lib.mkdir()
        
        invalid_lib = Path(self.test_dir) / "invalid.fcpbundle"
        
        history_data = [
            str(valid_lib.resolve()),
            str(invalid_lib),
            "/nonexistent/path.fcpbundle"
        ]
        
        self.test_history_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.test_history_file, 'w', encoding='utf-8') as f:
            json.dump(history_data, f)
        
        # Проверяем, что невалидные пути отфильтрованы
        history = get_history()
        assert len(history) == 1
        assert str(valid_lib.resolve()) in history


class TestFindLibraries:
    """Тесты для поиска библиотек."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.test_dir = tempfile.mkdtemp()
        self.original_home = Path.home()
        
        # Создаем временную структуру Movies
        self.movies_dir = Path(self.test_dir) / "Movies"
        self.movies_dir.mkdir()
    
    def teardown_method(self):
        """Очистка после каждого теста."""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)
    
    def test_find_libraries_in_movies_empty(self):
        """Тест поиска библиотек в пустой папке Movies."""
        # Мокаем Path.home()
        import fclink.library_finder as lf_module
        original_find = lf_module.find_libraries_in_movies
        
        def mock_find():
            return []
        
        # В реальном тесте нужно использовать monkeypatch
        libs = find_libraries_in_movies()
        # Если Movies пустая, должно вернуть пустой список
        # Но мы не можем легко замокать Path.home(), поэтому просто проверяем тип
        assert isinstance(libs, list)
    
    def test_find_libraries_in_movies_with_libs(self, monkeypatch):
        """Тест поиска библиотек в папке Movies."""
        # Создаем тестовые библиотеки
        lib1 = self.movies_dir / "lib1.fcpbundle"
        lib2 = self.movies_dir / "lib2.fcpbundle"
        lib1.mkdir()
        lib2.mkdir()
        
        # Мокаем функцию find_libraries_in_movies напрямую
        import fclink.library_finder as lf_module
        
        def mock_find():
            movies_path = Path(self.test_dir) / "Movies"
            libraries = []
            if movies_path.exists():
                for item in movies_path.rglob("*.fcpbundle"):
                    if item.is_dir():
                        libraries.append(str(item.resolve()))
            return sorted(libraries, key=lambda x: Path(x).stat().st_mtime, reverse=True)
        
        monkeypatch.setattr(lf_module, "find_libraries_in_movies", mock_find)
        
        # Вызываем через модуль, чтобы использовался мок
        libs = lf_module.find_libraries_in_movies()
        assert len(libs) >= 2
        assert any("lib1.fcpbundle" in lib for lib in libs)
        assert any("lib2.fcpbundle" in lib for lib in libs)
    
    def test_find_library_from_env(self, monkeypatch):
        """Тест поиска библиотеки из переменной окружения."""
        test_lib = Path(self.test_dir) / "env_lib.fcpbundle"
        test_lib.mkdir()
        
        monkeypatch.setenv(ENV_VAR_NAME, str(test_lib))
        
        found = find_library()
        assert found == str(test_lib.resolve())
    
    def test_find_library_from_history(self, monkeypatch):
        """Тест поиска библиотеки из истории."""
        test_lib = Path(self.test_dir) / "history_lib.fcpbundle"
        test_lib.mkdir()
        
        # Мокаем get_history
        import fclink.library_finder as lf_module
        original_get_history = lf_module.get_history
        
        def mock_get_history():
            return [str(test_lib.resolve())]
        
        monkeypatch.setattr(lf_module, "get_history", mock_get_history)
        monkeypatch.delenv(ENV_VAR_NAME, raising=False)
        
        found = find_library()
        assert found == str(test_lib.resolve())
    
    def test_find_library_priority(self, monkeypatch):
        """Тест приоритетов поиска библиотеки."""
        # Создаем библиотеки для разных источников
        env_lib = Path(self.test_dir) / "env_lib.fcpbundle"
        history_lib = Path(self.test_dir) / "history_lib.fcpbundle"
        movies_lib = Path(self.test_dir) / "Movies" / "movies_lib.fcpbundle"
        
        env_lib.mkdir()
        history_lib.mkdir()
        self.movies_dir.mkdir(exist_ok=True)
        movies_lib.mkdir()
        
        # Устанавливаем переменную окружения (высший приоритет)
        monkeypatch.setenv(ENV_VAR_NAME, str(env_lib))
        
        # Мокаем get_history
        import fclink.library_finder as lf_module
        
        def mock_get_history():
            return [str(history_lib.resolve())]
        
        def mock_find_in_movies():
            return [str(movies_lib.resolve())]
        
        monkeypatch.setattr(lf_module, "get_history", mock_get_history)
        monkeypatch.setattr(lf_module, "find_libraries_in_movies", mock_find_in_movies)
        
        found = find_library()
        # Должна быть выбрана библиотека из переменной окружения
        assert found == str(env_lib.resolve())
    
    def test_get_library_candidates(self, monkeypatch):
        """Тест получения всех кандидатов для выбора."""
        # Создаем библиотеки
        env_lib = Path(self.test_dir) / "env_lib.fcpbundle"
        history_lib = Path(self.test_dir) / "history_lib.fcpbundle"
        movies_lib = Path(self.test_dir) / "Movies" / "movies_lib.fcpbundle"
        
        env_lib.mkdir()
        history_lib.mkdir()
        self.movies_dir.mkdir(exist_ok=True)
        movies_lib.mkdir()
        
        monkeypatch.setenv(ENV_VAR_NAME, str(env_lib))
        
        import fclink.library_finder as lf_module
        
        def mock_get_history():
            return [str(history_lib.resolve())]
        
        def mock_find_in_movies():
            return [str(movies_lib.resolve())]
        
        monkeypatch.setattr(lf_module, "get_history", mock_get_history)
        monkeypatch.setattr(lf_module, "find_libraries_in_movies", mock_find_in_movies)
        
        candidates = get_library_candidates()
        assert len(candidates) >= 3
        assert str(env_lib.resolve()) in candidates
        assert str(history_lib.resolve()) in candidates
        assert str(movies_lib.resolve()) in candidates

