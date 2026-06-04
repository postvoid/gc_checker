import sys
import argparse
from time import sleep
from pathlib import Path
from typing import List, Optional
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium import webdriver
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import os
from dotenv import load_dotenv
import logging

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

load_dotenv()


# Конфигурация
class Config:
    LOGIN_URL = "https://edu.mcmk.su/cms/system/login"
    BASE_URL = "https://edu.mcmk.su"

    # XPath и селекторы
    LOGIN_INPUT_XPATH = '//*[@id="xdget357296"]/div/div[1]/input'
    PASSWORD_INPUT_XPATH = '//*[@id="xdget66350"]/div/div[1]/input'
    LOGIN_BUTTON_ID = "xdget47946"

    # Директории
    DATA_DIR = Path("data")
    TXT_DIR = DATA_DIR / "txt"

    @classmethod
    def ensure_dirs(cls):
        cls.DATA_DIR.mkdir(exist_ok=True)
        cls.TXT_DIR.mkdir(exist_ok=True)

    @classmethod
    def get_file_path(cls, filename: str) -> Path:
        return cls.TXT_DIR / filename


class LMSAutomation:
    def __init__(self, headless: bool = False):
        """Инициализация драйвера"""
        self.driver = self._create_driver(headless)
        self.wait = WebDriverWait(self.driver, 10)
        Config.ensure_dirs()

    def _create_driver(self, headless: bool = False):
        """Создание Firefox драйвера с опциями"""
        options = FirefoxOptions()
        if headless:
            options.add_argument("--headless")
        options.add_argument("--width=1920")
        options.add_argument("--height=1080")
        # Опционально: отключаем уведомления
        options.set_preference("dom.webnotifications.enabled", False)
        return webdriver.Firefox(options=options)

    def login(self):
        """Авторизация в системе"""
        logger.info("Выполняется вход в систему...")
        self.driver.get(Config.LOGIN_URL)
        sleep(0.5)

        login_input = self.driver.find_element(By.XPATH, Config.LOGIN_INPUT_XPATH)
        login_input.send_keys(os.getenv("GC_LOGIN"))

        sleep(0.1)
        password_input = self.driver.find_element(By.XPATH, Config.PASSWORD_INPUT_XPATH)
        password_input.send_keys(os.getenv("GC_PSWD"))

        sleep(0.5)
        self.driver.find_element(By.ID, Config.LOGIN_BUTTON_ID).click()
        sleep(3)

        # Закрываем баннер, если есть
        try:
            banner = self.driver.find_element(By.CLASS_NAME, "js-banner-close")
            banner.click()
            sleep(1)
        except NoSuchElementException:
            pass

        logger.info("Вход выполнен успешно")

    def close(self):
        """Закрытие драйвера"""
        if self.driver:
            self.driver.quit()

    # ==================== ОСНОВНЫЕ ФУНКЦИИ ====================

    def find_users(self, input_file: str = "numbers.txt"):
        """
        Поиск пользователей по номерам телефонов

        Args:
            input_file: имя файла с номерами телефонов
        """
        input_path = Config.get_file_path(input_file)

        if not input_path.exists():
            logger.error(f"Файл {input_path} не найден")
            return

        phones = input_path.read_text().splitlines()

        if not phones:
            logger.warning("Файл с номерами пуст")
            return

        logger.info(f"Найдено {len(phones)} номеров для обработки")

        for phone in phones:
            phone = phone.strip()
            if not phone:
                continue

            url = f"{Config.BASE_URL}/pl/user/user/index?uc%5Bphone%5D={phone}"
            self.driver.get(url)

            try:
                # Ищем таблицу с результатами
                table = self.driver.find_element(
                    By.XPATH, '//*[@id="w7-container"]/table/tbody'
                )
                rows = table.find_elements(By.TAG_NAME, "tr")

                if len(rows) > 1:
                    # Обнаружены дубликаты
                    logger.warning(
                        f"Найдено несколько пользователей для номера {phone}"
                    )
                    self._save_multiple_users(phone, rows)
                else:
                    # Единственный пользователь
                    user_id = rows[0].get_attribute("data-user-id")
                    self._save_user_id(user_id)
                    logger.info(
                        f"Пользователь ID {user_id} сохранён для номера {phone}"
                    )

            except NoSuchElementException:
                # Пользователь не найден
                self._save_not_found(phone)
                logger.warning(f"Номер {phone} не найден в системе")

            sleep(0.3)

        logger.info("Поиск пользователей завершён")

    def _save_user_id(self, user_id: str):
        """Сохранение ID пользователя"""
        output_path = Config.get_file_path("userids.txt")
        with open(output_path, "a") as f:
            f.write(f"{user_id}\n")

    def _save_multiple_users(self, phone: str, rows):
        """Сохранение информации о дубликатах"""
        output_path = Config.get_file_path("multiple.txt")
        with open(output_path, "a") as f:
            f.write(f"Дубли по номеру {phone}\n")
            for idx, row in enumerate(rows, 1):
                user_id = row.get_attribute("data-user-id")
                url = f"{Config.BASE_URL}/user/control/user/update/id/{user_id}"
                f.write(f"  {idx}. {url}\n")
            f.write("\n")

    def _save_not_found(self, phone: str):
        """Сохранение ненайденных номеров"""
        output_path = Config.get_file_path("notfound.txt")
        with open(output_path, "a") as f:
            f.write(f"{phone}\n")

    def add_to_group(self, group_xpath: str, userids_file: str = "userids.txt"):
        """
        Добавление пользователей в группу

        Args:
            group_xpath: XPath путь к чекбоксу группы
            userids_file: файл с ID пользователей
        """
        input_path = Config.get_file_path(userids_file)

        if not input_path.exists():
            logger.error(f"Файл {input_path} не найден")
            return

        user_ids = [
            uid.strip() for uid in input_path.read_text().splitlines() if uid.strip()
        ]

        if not user_ids:
            logger.warning("Нет ID для обработки")
            return

        logger.info(f"Найдено {len(user_ids)} пользователей для добавления")

        for user_id in user_ids:
            try:
                url = f"{Config.BASE_URL}/user/control/user/update/id/{user_id}/part/groups"
                self.driver.get(url)
                sleep(0.5)

                # Скролл к чекбоксу
                self.driver.execute_script("window.scrollTo(0, 1080)")
                sleep(1)

                # Открываем секцию групп
                self.driver.find_element(
                    By.XPATH, '//*[@id="userForm"]/div[2]/ul/a[1]'
                ).click()
                sleep(1)

                # Проверяем состояние чекбокса
                checkbox = self.driver.find_element(By.XPATH, group_xpath)
                if "selected" in checkbox.get_attribute("class"):
                    logger.info(f"Пользователь {user_id} уже состоит в группе")
                    self._mark_done(user_id, skip=True)
                else:
                    checkbox.click()
                    sleep(1)
                    self.driver.find_element(
                        By.XPATH, '//*[@id="userForm"]/div[3]/input'
                    ).click()
                    logger.info(f"Пользователь {user_id} добавлен в группу")
                    self._mark_done(user_id, skip=False)
                    sleep(1)

            except Exception as e:
                logger.error(f"Ошибка при обработке {user_id}: {e}")
                continue

    def _mark_done(self, user_id: str, skip: bool = False):
        """Отметка пользователя как обработанного"""
        # Удаляем из userids.txt
        input_path = Config.get_file_path("userids.txt")
        if input_path.exists():
            lines = input_path.read_text().splitlines()
            filtered = [line for line in lines if line.strip() != user_id]
            input_path.write_text("\n".join(filtered) + ("\n" if filtered else ""))

        # Добавляем в done.txt
        output_path = Config.get_file_path("done.txt")
        with open(output_path, "a") as f:
            f.write(f"{user_id} - {'already_in_group' if skip else 'added'}\n")

    def create_groups(self, prefix: str, months: int, folder_xpath: str):
        """
        Создание групп

        Args:
            prefix: префикс названия группы
            months: количество групп (по месяцам)
            folder_xpath: XPath для выбора папки
        """
        logger.info(f"Создание {months} групп с префиксом '{prefix}'")

        for month in range(1, months + 1):
            self.driver.get(f"{Config.BASE_URL}/pl/user/group/index")
            sleep(0.5)

            # Кнопка создания группы
            self.driver.find_element(
                By.XPATH, "/html/body/div[2]/div/div[2]/div[1]/div/button[1]"
            ).click()
            sleep(1.5)

            # Название группы
            name_input = self.driver.find_element(By.XPATH, '//*[@id="UserGroup_name"]')
            name_input.send_keys(f"{prefix}, {month} месяц (ЗАПИСЬ)")
            sleep(0.5)

            # Выбор папки
            self.driver.find_element(By.XPATH, folder_xpath).click()
            sleep(0.5)

            # Сохранение
            self.driver.find_element(
                By.XPATH, '//*[@id="training-form"]/div[4]/button'
            ).click()
            sleep(2)

            logger.info(f"Создана группа: {prefix}, {month} месяц")

        logger.info("Создание групп завершено")

    def cleanup(self):
        """Очистка временных файлов"""
        answer = input("Очистить все файлы в data/txt/? (y/N): ")
        if answer.lower() == "y":
            for file in Config.TXT_DIR.glob("*.txt"):
                file.write_text("")
                logger.info(f"Очищен: {file.name}")

    def show_stats(self):
        """Показывает статистику по обработанным данным"""
        stats = {}
        for file in Config.TXT_DIR.glob("*.txt"):
            if file.name in [
                "numbers.txt",
                "userids.txt",
                "done.txt",
                "multiple.txt",
                "notfound.txt",
            ]:
                content = file.read_text().strip()
                count = len([l for l in content.splitlines() if l.strip()])
                stats[file.name] = count

        logger.info("=" * 40)
        logger.info("СТАТИСТИКА ОБРАБОТКИ:")
        for name, count in stats.items():
            logger.info(f"  {name}: {count} записей")
        logger.info("=" * 40)


def main():
    parser = argparse.ArgumentParser(
        description="LMS Group Manager - Автоматизация управления группами",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  %(prog)s find --headless          # Поиск пользователей в headless режиме
  %(prog)s add --group 1            # Добавление в группу #1
  %(prog)s create --months 12       # Создание 12 групп
  %(prog)s full                     # Полный цикл (поиск + добавление)
  %(prog)s stats                    # Показать статистику
  %(prog)s cleanup                  # Очистить файлы
        """,
    )

    parser.add_argument(
        "--headless", action="store_true", help="Запуск в headless режиме (без GUI)"
    )

    subparsers = parser.add_subparsers(dest="command", help="Доступные команды")

    # Команда find - поиск пользователей
    find_parser = subparsers.add_parser("find", help="Поиск пользователей по номерам")
    find_parser.add_argument(
        "-i", "--input", default="numbers.txt", help="Файл с номерами"
    )

    # Команда add - добавление в группу
    add_parser = subparsers.add_parser("add", help="Добавление пользователей в группу")
    add_parser.add_argument(
        "-g", "--group", type=int, default=1, help="Номер группы (1-12)"
    )
    add_parser.add_argument("-i", "--input", default="userids.txt", help="Файл с ID")

    # Команда create - создание групп
    create_parser = subparsers.add_parser("create", help="Создание групп")
    create_parser.add_argument(
        "-m", "--months", type=int, default=12, help="Количество месяцев/групп"
    )
    create_parser.add_argument(
        "-p", "--prefix", default="Шаг за шагом 2", help="Префикс названия"
    )
    create_parser.add_argument(
        "-f", "--folder", type=int, default=33, help="Номер папки в списке"
    )

    # Команда full - полный цикл
    subparsers.add_parser("full", help="Полный цикл: поиск + добавление")

    # Команда cleanup - очистка
    subparsers.add_parser("cleanup", help="Очистить все TXT файлы")

    # Команда stats - статистика
    subparsers.add_parser("stats", help="Показать статистику")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    automation = LMSAutomation(headless=args.headless)

    try:
        automation.login()

        if args.command == "find":
            automation.find_users(input_file=args.input)

        elif args.command == "add":
            group_xpath = f"/html/body/div[2]/div/div/div/form/div[2]/ul/li[{args.group}]/label/input"
            automation.add_to_group(group_xpath=group_xpath, userids_file=args.input)

        elif args.command == "create":
            folder_xpath = f'//*[@id="UserGroup_folder_id"]/option[{args.folder}]'
            automation.create_groups(
                prefix=args.prefix, months=args.months, folder_xpath=folder_xpath
            )

        elif args.command == "full":
            logger.info(
                "Запуск полного цикла: поиск пользователей → добавление в группу"
            )
            automation.find_users()
            automation.add_to_group(
                group_xpath="/html/body/div[2]/div/div/div/form/div[2]/ul/li[1]/label/input"
            )

        elif args.command == "cleanup":
            automation.cleanup()

        elif args.command == "stats":
            automation.show_stats()

    except Exception as e:
        logger.error(f"Произошла ошибка: {e}")
        raise

    finally:
        automation.close()


if __name__ == "__main__":
    main()
