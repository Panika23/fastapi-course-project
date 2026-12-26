# Task Manager API

Учебный сервис для ведения проектов, задач, комментариев и вложений. Десять этапов разработки находятся в ветках lab-01…lab-10. Итоговая версия в main.

## Запуск и локальный деплой

Нужны Git и Docker с Compose v2. На Windows запустите Docker Desktop в режиме Linux-контейнеров. В корне клонированного репозитория выполните

    docker compose up --build -d --wait

Compose поднимет PostgreSQL 16, дождётся его готовности, применит Alembic и запустит Uvicorn. Проверьте состояние через docker compose ps и [health](http://127.0.0.1:8000/health). Откройте [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc) или [OpenAPI](http://127.0.0.1:8000/openapi.json).

Для обновления выполните git pull --ff-only и повторите команду запуска. Журнал доступен через docker compose logs api. Остановить сервис можно командой docker compose down. Тома pgdata и uploads сохраняют данные. Для демонстрации используется локальный компьютер, порт API опубликован только на loopback.

## Сценарий защиты в Swagger

Все пути ниже имеют префикс /api/v1. Для каждого запроса нажмите Try it out, затем Execute.

1. POST /auth/register и POST /auth/login с одинаковым телом {"email":"demo@example.org","password":"example-pass-42"}. Для повторного запуска используйте другой адрес.
2. Скопируйте access_token в Authorize без слова Bearer. GET /users/me вернёт профиль. Для обновления токенов отправьте {"refresh_token":"значение из ответа"} в POST /auth/refresh.
3. POST /projects с {"name":"Практикум"}. Подставьте полученный id вместо 1 в POST /projects/1/tasks и передайте {"title":"Проверить API","status":"in_progress","tags":["backend"]}.
4. GET /tasks?status=in_progress&tag=backend&sort_by=created_at&order=desc&page=1&size=10 вернёт items, total, page, size и pages. Для PUT передавайте полное тело, включая теги. Статусы — todo, in_progress, done.
5. С идентификатором задачи вызовите POST /tasks/1/comments с {"text":"Готово"} и POST /tasks/1/attachments с TXT в UTF-8, PNG или PDF до 5 МиБ. GET /attachments/1 скачивает файл по идентификатору вложения.
6. Выйдите через Authorize и запросите GET /projects для проверки 401. Второй пользователь при обращении к чужому проекту получит 403.

Регистрация даёт роль user с доступом к своим проектам. manager и admin могут работать со всеми проектами. Роли назначаются администратором базы. Хэши паролей создаёт Argon2. Срок refresh-токена составляет семь дней.

## Разработка без Docker

Нужен Python 3.12. Команды для PowerShell

    python -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt -r requirements-dev.txt
    Copy-Item .env.example .env
    alembic upgrade head
    uvicorn app.main:app --reload

Сначала остановите Compose или выберите другой порт для Uvicorn. Для отката одной ревизии на тестовой БД используйте alembic downgrade -1, для сверки моделей со схемой — alembic check. Откат может удалить данные. Для каждой ранней ветки используйте чистую БД. В первых двух ветках Alembic ещё не нужен.

## Настройки .env

| Переменная | Назначение |
|---|---|
| DATABASE_URL | Для локального запуска используется SQLite с aiosqlite. В Compose адрес PostgreSQL с psycopg устанавливается автоматически. |
| POSTGRES_PASSWORD | Пароль БД при первом запуске Compose. Для локальной демонстрации задан пример. Перед иным использованием задайте случайную строку из букв и цифр. |
| APP_SECRET_KEY | Секрет JWT не короче 32 символов. Если пропустить, ключ создаётся на старте и после перезапуска потребуется войти заново. |
| ACCESS_TOKEN_EXPIRE_MINUTES | Время жизни доступа, по умолчанию 30 минут. |
| UPLOAD_DIR | Локальный каталог вложений. В контейнере используется /srv/uploads. |
| API_PORT | Внешний порт Compose, по умолчанию 8000. |

## Проверки и структура

    ruff check .
    pytest -q

GitHub Actions на push и pull_request проверяет стиль, миграции, тесты, сборку и запуск контейнеров. Тесты подменяют сессию SQLAlchemy и используют отдельную SQLite в памяти и временный каталог.

В app/main.py подключены маршруты и обработчики ошибок. api.py принимает запросы, services.py проверяет доступ и связывает задачи с тегами, repositories.py выполняет выборки и запись. auth.py и files.py отвечают за учётные записи и вложения. models.py задаёт таблицы, schemas.py — контракты Pydantic. История БД находится в migrations/versions.

## Отчёты

В каталоге reports находятся десять самостоятельных HTML-отчётов. Скачайте проект и откройте reports/index.html в браузере. Страницы можно распечатать. Титульные листы оставлены для заполнения.
