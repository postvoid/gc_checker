import re
import sys
from pathlib import Path


def clean_phone(phone: str) -> str:
    """Очистка номера телефона от лишних символов"""
    # Оставляем только цифры
    cleaned = re.sub(r"\D", "", phone)

    # Нормализация российских номеров
    if len(cleaned) == 11 and cleaned.startswith("8"):
        cleaned = "7" + cleaned[1:]
    elif len(cleaned) == 10:
        cleaned = "7" + cleaned

    return cleaned


def clean_phones_file(input_file: str, output_file: str = None):
    """Очистка всех номеров в файле"""
    input_path = Path(input_file)

    if not input_path.exists():
        print(f"❌ Файл {input_file} не найден")
        return

    if output_file is None:
        output_file = input_file

    output_path = Path(output_file)

    phones = input_path.read_text(encoding="utf-8").splitlines()
    cleaned_phones = []

    for phone in phones:
        phone = phone.strip()
        if phone:
            cleaned = clean_phone(phone)
            cleaned_phones.append(cleaned)
            if phone != cleaned:
                print(f"  {phone} → {cleaned}")

    output_path.write_text(
        "\n".join(cleaned_phones) + ("\n" if cleaned_phones else ""), encoding="utf-8"
    )
    print(f"\n✅ Обработано {len(cleaned_phones)} номеров")
    print(f"   Сохранено в {output_path}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Очистка телефонных номеров")
    parser.add_argument("input", help="Входной файл с номерами")
    parser.add_argument(
        "-o", "--output", help="Выходной файл (по умолчанию - перезапись входного)"
    )

    args = parser.parse_args()
    clean_phones_file(args.input, args.output)


if __name__ == "__main__":
    main()
