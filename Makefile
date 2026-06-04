.PHONY: help find add create full stats clean setup

help:
	@echo "Доступные команды:"
	@echo "  make setup    - Установка зависимостей"
	@echo "  make find     - Поиск пользователей по номерам"
	@echo "  make add      - Добавление пользователей в группу"
	@echo "  make create   - Создание групп"
	@echo "  make full     - Полный цикл (поиск + добавление)"
	@echo "  make stats    - Показать статистику"
	@echo "  make clean    - Очистка всех данных"
	@echo "  make clean-phones - Очистка номеров телефонов"

setup:
	pip install -r requirements.txt

find:
	python main.py find

add:
	python main.py add --group 1

create:
	python main.py create --months 12

full:
	python main.py full

stats:
	python main.py stats

clean:
	python main.py cleanup

clean-phones:
	python utils/phone_cleaner.py data/txt/numbers.txt
