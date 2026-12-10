# Сервісно-орієнтована архітектура: REST, JSON-RPC 2.0 та gRPC (Лабораторна робота №5)
Виконано: Зайцев Антон ІО-46 

Проєкт демонструє декомпозицію монолітного вебзастосунку обліку витрат на два незалежні мікросервіси на базі **Flask**, **PostgreSQL**, **gRPC** та **JSON-RPC 2.0** із контейнерною оркестрацією через **Docker Compose**.

## Архітектура системи

```text
                [ Client (Bruno) ]
                 /              \
   REST (:8001) /                \ REST / JSON-RPC (:8002)
               ▼                  ▼
      [ user-service ] ◄─── [ expense-service ]
             │       gRPC (:50051)     │
             ▼                         ▼
        ( user-db )             ( expense-db )
```

### Компоненти
* **`user-service` (`:8001`, gRPC `:50051`)** — відповідає за реєстрацію, аутентифікацію (JWT), керування ролями користувачів та перевірку токенів через gRPC-сервер (`AuthService.ValidateToken`) із рольовим інтерсептором `RBACServerInterceptor`.
* **`expense-service` (`:8002`)** — керує категоріями, рахунками та записами витрат через REST API та ендпоінт **JSON-RPC 2.0** (`POST /rpc` з підтримкою одиночних і пакетних запитів). Авторизація виконується через gRPC-клієнт з інтерсептором метаданих `AuthClientInterceptor`.
* **`user-db` та `expense-db`** — ізольовані інстанси **PostgreSQL 17** з окремими Docker volumes та міграціями **Alembic** (`Flask-Migrate`).


---

## Запуск у Docker Compose

1. Створіть файл змінних середовища на основі шаблону:
   ```bash
   cp .env.example .env
   ```
   *(Рекомендується задати `JWT_SECRET_KEY` довжиною від 32 символів.)*

2. Зберіть образи та запустіть усі 4 контейнери:
   ```bash
   docker compose up -d --build
   ```

3. Перевірте статус контейнерів та застосування міграцій:
   ```bash
   docker compose ps
   docker compose logs user-service expense-service
   ```

---

## Опис API

### 1. User Service (`http://localhost:8001`)
| Метод | Ендпоінт | Опис |
| :--- | :--- | :--- |
| `POST` | `/register` | Реєстрація користувача (`username`, `password`, `role`) |
| `POST` | `/login` | Отримання JWT `access_token` |
| `PATCH` | `/user/<user_id>/role` | Оновлення ролі користувача |

### 2. Expense Service (`http://localhost:8002`)
Усі запити потребують заголовка `Authorization: Bearer <access_token>`.

| Метод | Ендпоінт | Опис |
| :--- | :--- | :--- |
| `POST` / `GET` | `/category` | Створення та перегляд категорій витрат |
| `POST` / `GET` | `/account` | Створення та перегляд рахунків |
| `POST` / `GET` | `/record` | Створення та перегляд записів витрат (REST) |
| `POST` | `/rpc` | Ендпоінт **JSON-RPC 2.0** (метод `create_record`, одиночні та пакетні запити) |

**Приклад пакетного (Batch) запиту JSON-RPC 2.0 (`POST /rpc`):**
```json
[
  {
    "jsonrpc": "2.0",
    "method": "create_record",
    "params": { "user_id": 1, "category_id": 1, "amount": 120.5 },
    "id": 1
  },
  {
    "jsonrpc": "2.0",
    "method": "create_record",
    "params": { "user_id": 1, "category_id": 1, "amount": 45.0 },
    "id": 2
  }
]
```

### 3. gRPC Service (`localhost:50051`)
* **Контракт:** `proto/auth.proto` (`auth.AuthService/ValidateToken`)
* **Метадані:** `authorization: Bearer <access_token>` (перевіряється в `RBACServerInterceptor`; за відсутності токена або недостатньої ролі повертається статус `PERMISSION_DENIED`).

---

## Локальна розробка, лінтери та тестування

### Генерація gRPC stubs із `.proto`
```bash
python -m grpc_tools.protoc -I./proto \
  --python_out=./user_service/app/generated \
  --grpc_python_out=./user_service/app/generated \
  ./proto/auth.proto

python -m grpc_tools.protoc -I./proto \
  --python_out=./expense_service/app/generated \
  --grpc_python_out=./expense_service/app/generated \
  ./proto/auth.proto
```

### Перевірка якості коду та юніт-тести
Оскільки обидва мікросервіси використовують кореневий пакет `app`, тести запускаються окремо з відповідним `PYTHONPATH`:

```bash
ruff check .
flake8 .

JWT_SECRET_KEY="test-secret-key-at-least-32-bytes-long" DATABASE_URL="sqlite:///:memory:" PYTHONPATH=user_service pytest user_service/tests
JWT_SECRET_KEY="test-secret-key-at-least-32-bytes-long" DATABASE_URL="sqlite:///:memory:" PYTHONPATH=expense_service pytest expense_service/tests
```

### Тестування через Bruno
1. Відкрийте директорію `bruno/` у клієнті **Bruno** (формат OpenCollection YAML).
2. Оберіть середовище **`local`** у правому верхньому куті.
3. Виконайте запити у послідовності: `Register` → `Login` → `Create Category` → `Create Record (REST)` → `JSON-RPC Create Record Single` / `Batch` → gRPC `ValidateToken`.
