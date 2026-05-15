import os
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

def setup_test_db():
    # URL основной базы для подключения к серверу
    # Мы используем базу 'postgres' для создания новой базы
    base_url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/postgres")
    
    # URL тестовой базы
    test_db_url = os.getenv("DATABASE_URL_TEST", "postgresql://postgres:postgres@localhost:5432/warehouse_test")
    test_db_name = test_db_url.split('/')[-1]
    
    # Подключаемся к postgres, чтобы создать базу
    # Заменяем имя базы в URL на 'postgres' для системного подключения
    system_url = "/".join(test_db_url.split('/')[:-1]) + "/postgres"
    
    engine = create_engine(system_url, isolation_level="AUTOCOMMIT")
    
    print(f"Попытка создания базы данных '{test_db_name}'...")
    try:
        with engine.connect() as conn:
            # Проверяем, существует ли база
            result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{test_db_name}'"))
            if not result.fetchone():
                conn.execute(text(f"CREATE DATABASE {test_db_name}"))
                print(f"База данных '{test_db_name}' успешно создана.")
            else:
                print(f"База данных '{test_db_name}' уже существует.")
    except OperationalError as e:
        print(f"\nОШИБКА: Не удалось подключиться к PostgreSQL.")
        print(f"Убедитесь, что PostgreSQL запущен и доступен по адресу: {system_url}")
        print(f"Детали ошибки: {e}")
        return False
    except Exception as e:
        print(f"Произошла ошибка при создании базы данных: {e}")
        return False
    return True

if __name__ == "__main__":
    setup_test_db()
