# DESIGN.md

## Назначение сервиса

`approval-service` отвечает только за процесс согласования контента. Публикации, сценарии, материалы, пользователи и workspace считаются внешними сущностями и передаются в сервис идентификаторами.

## Границы сервиса

Сервис хранит:

- заявку на согласование;
- текущий статус заявки;
- финальное решение;
- audit trail успешных изменений;
- outbox events для будущей интеграции;
- idempotency records для защиты от дублей.

Сервис не хранит и не валидирует реальные публикации, пользователей, медиафайлы, credentials, provider payloads или signed URLs.

## Модель данных

### `approval_requests`

Основная таблица заявок.

Ключевые поля:

- `id` — внутренний UUID заявки;
- `workspace_id` — tenant/workspace boundary;
- `source_type` — `publication`, `scenario`, `edit`, `external`;
- `source_id` — внешний идентификатор источника;
- `title`, `description`;
- `reviewer_user_ids` — список внешних user ids;
- `status` — `pending`, `approved`, `rejected`, `cancelled`;
- `created_by`, `decided_by`;
- `decision_comment`, `decision_reason`;
- timestamps.

Финальные статусы: `approved`, `rejected`, `cancelled`.

### `audit_logs`

Фиксирует каждое успешное изменение заявки:

- кто изменил: `actor_user_id`;
- что изменил: `action`;
- какую заявку: `request_id`;
- снимки `before`/`after`.

### `outbox_events`

Таблица для transactional outbox pattern. Сейчас события только сохраняются в БД. В будущем отдельный воркер сможет публиковать их в Kafka, RabbitMQ, SNS/SQS или другой брокер.

Типы событий:

- `approval_request.created`;
- `approval_request.approved`;
- `approval_request.rejected`;
- `approval_request.cancelled`.

### `idempotency_keys`

Хранит результат идемпотентных запросов.

Уникальность: `workspace_id + key + method + path`.

## Workspace isolation

Все операции над заявками фильтруются по `workspace_id` из URL. Auth-заглушка дополнительно требует, чтобы `workspace_id` в URL совпадал с заголовком `X-Workspace-Id`.

Это предотвращает доступ к заявкам другого workspace даже при известном `request_id`.

## Auth-заглушка

Для локального запуска используется простой header-based auth:

- `X-Workspace-Id`;
- `X-User-Id`;
- `X-Actions`.

Проверяются действия:

- `approval:read`;
- `approval:create`;
- `approval:decide`;
- `approval:cancel`.

В production эту заглушку можно заменить на JWT/session middleware, сохранив внутренний `AuthContext`.

## Обработка повторов

Для `POST /approval-requests` поддерживается `Idempotency-Key`.

Алгоритм:

1. Сервис считает hash тела запроса.
2. Ищет запись по `workspace_id + key + method + path`.
3. Если запись найдена и hash совпадает — возвращает сохраненный ответ.
4. Если запись найдена, но hash отличается — возвращает `409 Conflict`.
5. Если записи нет — выполняет операцию, сохраняет ответ и idempotency record в одной транзакции.

В текущей реализации идемпотентность покрывает создание заявки — главный сценарий, где опасно создать дубль. Для approve/reject/cancel повтор защищен бизнес-правилом финального статуса.

## Финальные состояния

Заявка может перейти из `pending` в один из финальных статусов:

- `approved`;
- `rejected`;
- `cancelled`.

После этого любые попытки изменить статус возвращают `409 Conflict`.

## События и интеграции

Используется transactional outbox:

- доменное изменение и запись события происходят в одной транзакции;
- публичный payload события содержит только безопасные поля;
- поле `published_at` зарезервировано для будущего publisher worker.

## Защита от секретов в ответах, логах и событиях

Публичная API-модель не содержит полей для credentials, raw provider payloads, signed URLs или storage keys.

Audit и outbox payload проходят через sanitizer. Он редактирует чувствительные ключи и строки с email/signed URL hints.

## Известные компромиссы

- Idempotency реализована только для создания заявки. Для decision endpoints можно расширить тот же middleware-подход.
- Нет реальной auth-интеграции и проверки существования внешних users/workspaces/sources.
- Outbox events пока не публикуются во внешний брокер.
- Reviewer quorum не реализован: approve/reject считается финальным решением одним действием.
- Для простоты reviewer ids хранятся JSON-массивом, а не отдельной таблицей.
