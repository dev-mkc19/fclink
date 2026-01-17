"""Тесты для модуля project."""

import os
import tempfile
import shutil
from pathlib import Path
import pytest
from fclink.project import (
    list_projects,
    extract_media_paths,
    get_project_statistics,
    find_files_outside_directories,
    EXCLUDE_DIRS
)


class TestListProjects:
    """Тесты для функции list_projects."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.test_dir = tempfile.mkdtemp()
        self.lib_path = Path(self.test_dir) / "test_lib.fcpbundle"
        self.lib_path.mkdir()
    
    def teardown_method(self):
        """Очистка после каждого теста."""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)
    
    def test_list_projects_empty(self):
        """Тест списка проектов в пустой библиотеке."""
        projects = list_projects(str(self.lib_path))
        assert projects == []
    
    def test_list_projects_single(self):
        """Тест списка проектов с одним проектом."""
        project_dir = self.lib_path / "Project1"
        project_dir.mkdir()
        
        projects = list_projects(str(self.lib_path))
        assert len(projects) == 1
        assert "Project1" in projects
    
    def test_list_projects_multiple(self):
        """Тест списка проектов с несколькими проектами."""
        for i in range(3):
            project_dir = self.lib_path / f"Project{i+1}"
            project_dir.mkdir()
        
        projects = list_projects(str(self.lib_path))
        assert len(projects) == 3
        assert projects == sorted(projects)  # Должны быть отсортированы
    
    def test_list_projects_excludes_dirs(self):
        """Тест исключения служебных директорий."""
        # Создаем обычный проект
        project_dir = self.lib_path / "Project1"
        project_dir.mkdir()
        
        # Создаем исключаемые директории
        for exclude_dir in EXCLUDE_DIRS:
            exclude_path = self.lib_path / exclude_dir
            exclude_path.mkdir()
        
        projects = list_projects(str(self.lib_path))
        assert len(projects) == 1
        assert "Project1" in projects
        # Проверяем, что исключаемые директории не попали в список
        for exclude_dir in EXCLUDE_DIRS:
            assert exclude_dir not in projects
    
    def test_list_projects_nonexistent_lib(self):
        """Тест списка проектов для несуществующей библиотеки."""
        nonexistent = Path(self.test_dir) / "nonexistent.fcpbundle"
        
        with pytest.raises(ValueError, match="Библиотека не найдена"):
            list_projects(str(nonexistent))


class TestExtractMediaPaths:
    """Тесты для функции extract_media_paths."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.test_dir = tempfile.mkdtemp()
        self.project_path = Path(self.test_dir) / "test_project"
        self.project_path.mkdir()
        self.original_media = self.project_path / "Original Media"
        self.original_media.mkdir()
    
    def teardown_method(self):
        """Очистка после каждого теста."""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)
    
    def test_extract_media_paths_empty(self):
        """Тест извлечения путей из пустой папки Original Media."""
        paths = extract_media_paths(self.project_path)
        assert paths == set()
    
    def test_extract_media_paths_single_file(self):
        """Тест извлечения пути одного файла."""
        test_file = self.original_media / "test.mp4"
        test_file.write_text("test content")
        
        paths = extract_media_paths(self.project_path)
        assert len(paths) == 1
        assert str(test_file) in paths
    
    def test_extract_media_paths_multiple_files(self):
        """Тест извлечения путей нескольких файлов."""
        files = ["file1.mp4", "file2.mov", "file3.m4v"]
        for filename in files:
            test_file = self.original_media / filename
            test_file.write_text("test content")
        
        paths = extract_media_paths(self.project_path)
        assert len(paths) == 3
        for filename in files:
            assert any(filename in path for path in paths)
    
    def test_extract_media_paths_with_subdirs(self):
        """Тест извлечения путей из подпапок."""
        subdir = self.original_media / "subdir"
        subdir.mkdir()
        test_file = subdir / "test.mp4"
        test_file.write_text("test content")
        
        paths = extract_media_paths(self.project_path)
        assert len(paths) == 1
        assert str(test_file) in paths
    
    def test_extract_media_paths_symlink(self):
        """Тест извлечения путей с симлинками."""
        # Создаем реальный файл
        real_file = Path(self.test_dir) / "real_file.mp4"
        real_file.write_text("real content")
        
        # Создаем симлинк
        symlink = self.original_media / "symlink.mp4"
        symlink.symlink_to(real_file)
        
        paths = extract_media_paths(self.project_path)
        # Должен быть разрешенный путь к реальному файлу
        assert len(paths) == 1
        assert str(real_file.resolve()) in paths
    
    def test_extract_media_paths_no_original_media(self):
        """Тест извлечения путей при отсутствии папки Original Media."""
        # Удаляем папку Original Media
        shutil.rmtree(self.original_media)
        
        paths = extract_media_paths(self.project_path)
        assert paths == set()


class TestProjectStatistics:
    """Тесты для функции get_project_statistics."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.test_dir = tempfile.mkdtemp()
        self.lib_path = Path(self.test_dir) / "test_lib.fcpbundle"
        self.lib_path.mkdir()
        self.project_name = "TestProject"
        self.project_path = self.lib_path / self.project_name
        self.project_path.mkdir()
        self.original_media = self.project_path / "Original Media"
        self.original_media.mkdir()
    
    def teardown_method(self):
        """Очистка после каждого теста."""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)
    
    def test_get_project_statistics_empty(self):
        """Тест статистики пустого проекта."""
        stats = get_project_statistics(str(self.lib_path), self.project_name)
        
        assert stats['project_name'] == self.project_name
        assert stats['total_media_files'] == 0
        assert stats['total_size'] == 0
        assert stats['media_files'] == []
    
    def test_get_project_statistics_with_files(self):
        """Тест статистики проекта с файлами."""
        # Создаем тестовые файлы
        file1 = self.original_media / "file1.mp4"
        file2 = self.original_media / "file2.mov"
        file1.write_text("x" * 1000)  # 1000 байт
        file2.write_text("y" * 2000)  # 2000 байт
        
        stats = get_project_statistics(str(self.lib_path), self.project_name)
        
        assert stats['total_media_files'] == 2
        assert stats['total_size'] == 3000
        assert '.mp4' in stats['file_types']
        assert '.mov' in stats['file_types']
        assert stats['file_types']['.mp4'] == 1
        assert stats['file_types']['.mov'] == 1
    
    def test_get_project_statistics_no_original_media(self):
        """Тест статистики проекта без папки Original Media."""
        shutil.rmtree(self.original_media)
        
        stats = get_project_statistics(str(self.lib_path), self.project_name)
        
        assert stats['status'] == 'error'
        assert 'Original Media' in stats['message']
    
    def test_get_project_statistics_nonexistent_project(self):
        """Тест статистики несуществующего проекта."""
        with pytest.raises(ValueError, match="Проект не найден"):
            get_project_statistics(str(self.lib_path), "NonexistentProject")


class TestFindFilesOutsideDirectories:
    """Тесты для функции find_files_outside_directories."""
    
    def setup_method(self):
        """Настройка перед каждым тестом."""
        self.test_dir = tempfile.mkdtemp()
        self.lib_path = Path(self.test_dir) / "test_lib.fcpbundle"
        self.lib_path.mkdir()
        self.project_name = "TestProject"
        self.project_path = self.lib_path / self.project_name
        self.project_path.mkdir()
        self.original_media = self.project_path / "Original Media"
        self.original_media.mkdir()
        
        # Создаем структуру для тестов
        self.allowed_dir = Path(self.test_dir) / "allowed"
        self.allowed_dir.mkdir()
        self.outside_dir = Path(self.test_dir) / "outside"
        self.outside_dir.mkdir()
    
    def teardown_method(self):
        """Очистка после каждого теста."""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)
    
    def test_find_files_outside_all_inside(self):
        """Тест поиска файлов, когда все внутри разрешенных директорий."""
        # Создаем файл в разрешенной директории
        allowed_file = self.allowed_dir / "file.mp4"
        allowed_file.write_text("content")
        
        # Создаем симлинк в Original Media, указывающий на разрешенный файл
        symlink = self.original_media / "symlink.mp4"
        symlink.symlink_to(allowed_file)
        
        files_outside = find_files_outside_directories(
            str(self.lib_path),
            self.project_name,
            [str(self.allowed_dir)]
        )
        
        assert len(files_outside) == 0
    
    def test_find_files_outside_some_outside(self):
        """Тест поиска файлов, когда некоторые вне разрешенных директорий."""
        # Создаем файл вне разрешенной директории
        outside_file = self.outside_dir / "file.mp4"
        outside_file.write_text("content")
        
        # Создаем симлинк в Original Media, указывающий на файл вне разрешенной директории
        symlink = self.original_media / "symlink.mp4"
        symlink.symlink_to(outside_file)
        
        files_outside = find_files_outside_directories(
            str(self.lib_path),
            self.project_name,
            [str(self.allowed_dir)]
        )
        
        assert len(files_outside) == 1
        assert files_outside[0]['path'] == str(outside_file.resolve())
        assert files_outside[0]['exists'] is True
    
    def test_find_files_outside_no_original_media(self):
        """Тест поиска файлов при отсутствии папки Original Media."""
        shutil.rmtree(self.original_media)
        
        files_outside = find_files_outside_directories(
            str(self.lib_path),
            self.project_name,
            [str(self.allowed_dir)]
        )
        
        assert files_outside == []
    
    def test_find_files_outside_multiple_allowed_dirs(self):
        """Тест поиска файлов с несколькими разрешенными директориями."""
        # Создаем вторую разрешенную директорию
        allowed_dir2 = Path(self.test_dir) / "allowed2"
        allowed_dir2.mkdir()
        
        # Файл в первой разрешенной директории
        file1 = self.allowed_dir / "file1.mp4"
        file1.write_text("content")
        symlink1 = self.original_media / "symlink1.mp4"
        symlink1.symlink_to(file1)
        
        # Файл во второй разрешенной директории
        file2 = allowed_dir2 / "file2.mp4"
        file2.write_text("content")
        symlink2 = self.original_media / "symlink2.mp4"
        symlink2.symlink_to(file2)
        
        # Файл вне разрешенных директорий
        outside_file = self.outside_dir / "file3.mp4"
        outside_file.write_text("content")
        symlink3 = self.original_media / "symlink3.mp4"
        symlink3.symlink_to(outside_file)
        
        files_outside = find_files_outside_directories(
            str(self.lib_path),
            self.project_name,
            [str(self.allowed_dir), str(allowed_dir2)]
        )
        
        assert len(files_outside) == 1
        assert files_outside[0]['path'] == str(outside_file.resolve())

