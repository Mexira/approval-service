# Approval Service

## Описание

Approval Service — backend-сервис для процесса согласования контента перед публикацией.

Сервис предоставляет REST API для создания заявок на согласование, получения списка заявок, просмотра отдельной заявки, а также принятия решения (Approve / Reject / Cancel).

Внешние сущности (публикации, сценарии, пользователи и т.д.) не реализуются и передаются только в виде идентификаторов.

---

# Используемый стек

- Python 3.11
- FastAPI
- SQLAlchemy
- Alembic
- SQLite (для локального запуска)
- PostgreSQL (через Docker)
- Pytest
- Docker
- Docker Compose

---

# Возможности сервиса

- Создание заявки на согласование
- Получение списка заявок
- Получение одной заявки
- Approve заявки
- Reject заявки
- Cancel заявки
- Idempotency при создании
- Audit Log
- Outbox Events
- Разделение данных по Workspace

---

# API

```
GET /health
GET /ready

POST /api/v1/workspaces/{workspace_id}/approval-requests
GET  /api/v1/workspaces/{workspace_id}/approval-requests
GET  /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}

POST /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/approve
POST /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/reject
POST /api/v1/workspaces/{workspace_id}/approval-requests/{request_id}/cancel
```

---

# Авторизация

Для локального запуска используется auth-заглушка.

Каждый запрос должен содержать следующие заголовки:

```
X-Workspace-Id
X-User-Id
X-Actions
```

Пример:

```
X-Workspace-Id: ws_1
X-User-Id: usr_owner
X-Actions: approval:read,approval:create,approval:decide,approval:cancel
```

### Поддерживаемые permissions

| Permission | Назначение |
|------------|------------|
| approval:read | чтение заявок |
| approval:create | создание заявок |
| approval:decide | approve/reject |
| approval:cancel | cancel заявки |

Workspace в URL должен совпадать со значением заголовка `X-Workspace-Id`.

---

# Idempotency

Для создания заявки используется заголовок

```
Idempotency-Key
```

Например

```
Idempotency-Key: create-request-001
```

Повторный запрос с тем же ключом не создаёт новую заявку.

---

# Запуск проекта

## 1. Создать виртуальное окружение

Windows

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## 2. Установить зависимости

```bash
python -m pip install -e .
```

Если отсутствует pytest

```bash
python -m pip install pytest
```

---

## 3. Выполнить миграции

```bash
python -m alembic upgrade head
```

---

## 4. Запустить сервер

```bash
python -m uvicorn app.main:app --reload
```

После запуска сервис будет доступен по адресу

```
http://127.0.0.1:8000
```

Swagger UI

```
http://127.0.0.1:8000/docs
```

OpenAPI

```
http://127.0.0.1:8000/openapi.json
```

---

# Docker

Запуск

```bash
docker compose up --build
```

Остановка

```bash
docker compose down
```

---

# Проверка

Health

```bash
curl http://127.0.0.1:8000/health
```

Ответ

```json
{
  "status": "ok"
}
```

Ready

```bash
curl http://127.0.0.1:8000/ready
```

Ответ

```json
{
  "status": "ready"
}
```

Для Windows рекомендуется использовать

```powershell
curl.exe http://127.0.0.1:8000/health
```

---

# Создание заявки

Запрос

```json
{
    "sourceType": "publication",
    "sourceId": "pub_123",
    "title": "Instagram reel draft",
    "description": "Needs final approval",
    "reviewerUserIds": [
        "usr_1",
        "usr_2"
    ]
}
```

Пример через curl

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/v1/workspaces/ws_1/approval-requests ^
-H "Content-Type: application/json" ^
-H "X-Workspace-Id: ws_1" ^
-H "X-User-Id: usr_owner" ^
-H "X-Actions: approval:create" ^
-H "Idempotency-Key: create-request-001" ^
-d "{\"sourceType\":\"publication\",\"sourceId\":\"pub_123\",\"title\":\"Instagram reel draft\",\"description\":\"Needs final approval\",\"reviewerUserIds\":[\"usr_1\",\"usr_2\"]}"
```

---

# Получить список заявок

```
GET /api/v1/workspaces/ws_1/approval-requests
```

---

# Получить одну заявку

```
GET /api/v1/workspaces/ws_1/approval-requests/{request_id}
```

---

# Approve

Body

```json
{
    "comment": "Approved"
}
```

---

# Reject

Body

```json
{
    "reason": "Brand tone is wrong"
}
```

---

# Cancel

Body

```json
{
    "reason": "Draft was removed"
}
```

---

# Тесты

Запуск тестов

```bash
python -m pytest
```

Ожидаемый результат

```
6 passed
```

---

# Миграции

Создать миграцию

```bash
python -m alembic revision --autogenerate -m "migration"
```

Применить миграции

```bash
python -m alembic upgrade head
```

Откатить миграцию

```bash
python -m alembic downgrade -1
```

---

# Переменные окружения

Пример

```
DATABASE_URL=sqlite:///./approval.db
```

или

```
DATABASE_URL=postgresql+psycopg://approval:approval@db:5432/approval
```

---

# Архитектурные особенности

- данные разделены по workspace;
- повторные create-запросы не создают дубликатов;
- финальное решение нельзя изменить;
- каждое изменение сохраняется в Audit Log;
- для интеграции с другими сервисами используется Outbox Events;
- внешние сущности представлены только идентификаторами.

---

# Безопасность

Сервис не хранит и не возвращает:

- email;
- токены;
- секреты;
- signed URL;
- provider URL;
- storage keys;
- provider payload.

---

# Статусы заявки

| Статус | Описание |
|---------|----------|
| pending | ожидает решения |
| approved | согласована |
| rejected | отклонена |
| cancelled | отменена |

Финальными являются статусы:

- approved
- rejected
- cancelled