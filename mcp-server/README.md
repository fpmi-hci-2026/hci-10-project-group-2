# KVITOK MCP Server (MVP)

MCP-сервер даёт AI-ассистенту доступ к покупке автобусных билетов KVITOK: поиск рейсов, места, заказ, оплата, возврат, проверка QR.
Данные — mock-БД SQLite (создаётся и заполняется автоматически). Все действия агента пишутся в таблицу `audit_log`.

## Установка и запуск
```bash
cd mcp-server
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest                      # тесты бизнес-логики
mcp dev server.py           # MCP Inspector
```
Подключение к Claude Desktop / Cursor (`mcp.json`):
```json
{"mcpServers": {"kvitok": {"command": "python", "args": ["/abs/path/mcp-server/server.py"]}}}
```

## Tools
| Tool | Аналог API | Валидация |
|---|---|---|
| search_trips | GET /trips | from, to, date обязательны |
| get_seat_map | GET /trips/{id}/seats | рейс существует |
| create_order | POST /orders | место свободно (409), рейс не ушёл |
| pay_order | POST /orders/{id}/payment | заказ в статусе created |
| get_refund_quote | GET /tickets/{id}/refund | билет valid, рейс не ушёл |
| request_refund | POST /tickets/{id}/refund | `confirmed=true`; нельзя вернуть использованный билет |
| validate_ticket | POST /tickets/validate | только роль controller |

## Resources
`stations://list`, `trips://{trip_id}`, `orders://user/{user_id}/recent`, `tickets://user/{user_id}`, `refund-policy://rules`

## Prompts
`refund_calculation(ticket_id)`, `book_trip(from_city, to_city, date)`

## Примеры запросов пользователя
- «Найди рейсы Минск — Брест на завтра дешевле 30 BYN» → search_trips
- «Покажи свободные места на рейсе 1 и забронируй 3-е» → get_seat_map, create_order
- «Верни билет 1» → prompt refund_calculation: policy → quote → подтверждение → request_refund
- «Какие у меня последние заказы?» → resource orders://user/1/recent

## Допущения
Правила возврата (100% / 50% / 0%) и пользователи — учебный мок. Оплата имитируется. Для PostgreSQL замените `service.conn()` на psycopg.
