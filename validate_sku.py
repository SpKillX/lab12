import re

def validate_sku(sku):
    # Регулярное выражение:
    # ^[A-Z]{3} - 3 заглавные буквы в начале
    # -         - дефис
    # \d{4}     - ровно 4 цифры
    # -         - дефис
    # [A-Z]{2}$ - 2 заглавные буквы в конце
    regex = r'^[A-Z]{3}-\d{4}-[A-Z]{2}$'
    return re.match(regex, sku) is not None

# Примеры для тестирования
valid_examples = [
    "WHL-1234-AB",
    "ABC-0000-XY",
    "XYZ-9999-ZZ",
    "KLO-5678-MN",
    "APP-1111-RE"
]

invalid_examples = [
    "WH-1234-AB",   # 2 буквы вместо 3
    "WHL-123-AB",   # 3 цифры вместо 4
    "WHL-1234-A",   # 1 буква в конце вместо 2
    "whl-1234-AB",  # строчные буквы
    "WHL1234AB"     # отсутствие дефисов
]

def run_tests():
    print("--- Валидные примеры ---")
    for sku in valid_examples:
        result = "PASSED" if validate_sku(sku) else "FAILED"
        print(f"{sku}: {result}")

    print("\n--- Невалидные примеры ---")
    for sku in invalid_examples:
        # Для невалидных ожидаем False, поэтому инвертируем проверку для статуса
        result = "PASSED" if not validate_sku(sku) else "FAILED"
        print(f"{sku}: {result} (ожидался отказ)")

if __name__ == "__main__":
    run_tests()
