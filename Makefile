.PHONY: clean clean-all clean-cache clean-build clean-test clean-pyc help

help:
	@echo "Доступные команды:"
	@echo "  make clean       - Удалить все сгенерированные файлы, кеши и артефакты"
	@echo "  make clean-cache - Удалить только кеши Python (__pycache__, .pyc)"
	@echo "  make clean-build - Удалить только артефакты сборки (dist, build, *.egg-info)"
	@echo "  make clean-test  - Удалить только файлы тестирования (.pytest_cache, .coverage, htmlcov)"
	@echo "  make clean-all   - Полная очистка (включая clean)"

clean: clean-cache clean-build clean-test
	@echo "✓ Очистка завершена"

clean-cache:
	@echo "Удаление кешей Python..."
	@find . -type d -name "__pycache__" -not -path "./env/*" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "*.pyo" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "*.pyd" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type d -name "*.egg-info" -not -path "./env/*" -exec rm -rf {} + 2>/dev/null || true
	@echo "✓ Кеши удалены"

clean-build:
	@echo "Удаление артефактов сборки..."
	@rm -rf build/
	@rm -rf dist/
	@rm -rf *.egg-info/
	@rm -rf fclink.egg-info/
	@rm -rf *.egg
	@rm -rf .eggs/
	@rm -rf eggs/
	@rm -rf sdist/
	@rm -rf develop-eggs/
	@rm -rf parts/
	@rm -rf var/
	@rm -rf wheels/
	@rm -rf pip-wheel-metadata/
	@rm -rf share/python-wheels/
	@rm -rf .installed.cfg
	@rm -rf MANIFEST
	@echo "✓ Артефакты сборки удалены"

clean-test:
	@echo "Удаление файлов тестирования..."
	@rm -rf .pytest_cache/
	@rm -rf .coverage
	@rm -rf .coverage.*
	@rm -rf htmlcov/
	@rm -rf .tox/
	@rm -rf .mypy_cache/
	@rm -rf .dmypy.json
	@rm -rf dmypy.json
	@rm -rf .cache/
	@rm -rf nosetests.xml
	@rm -rf coverage.xml
	@rm -rf *.cover
	@rm -rf .hypothesis/
	@echo "✓ Файлы тестирования удалены"

clean-all: clean
	@echo "Удаление дополнительных файлов..."
	@find . -type f -name ".DS_Store" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "*.swp" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "*.swo" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "*~" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "*.log" -not -path "./env/*" -delete 2>/dev/null || true
	@find . -type f -name "pip-log.txt" -not -path "./env/*" -delete 2>/dev/null || true
	@rm -rf .idea/
	@rm -rf .vscode/
	@rm -rf .settings/
	@rm -rf .project
	@rm -rf .pydevproject
	@echo "✓ Дополнительные файлы удалены"

