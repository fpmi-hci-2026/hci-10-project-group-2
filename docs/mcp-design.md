# Проектирование MCP-сервера KVITOK
Сущности: User, Trip, Seat, Order, Ticket, Refund, Station, AuditLog.

## JSON-схемы Tools (кратко)
```json
{"name":"create_order","inputSchema":{"type":"object","required":["user_id","trip_id","seat_id"],
 "properties":{"user_id":{"type":"integer"},"trip_id":{"type":"integer"},"seat_id":{"type":"integer"}}}}
{"name":"request_refund","inputSchema":{"type":"object","required":["ticket_id","user_id","confirmed"],
 "properties":{"ticket_id":{"type":"integer"},"user_id":{"type":"integer"},"confirmed":{"type":"boolean"}}}}
{"name":"search_trips","inputSchema":{"type":"object","required":["from_city","to_city","date"],
 "properties":{"from_city":{"type":"string"},"to_city":{"type":"string"},"date":{"type":"string","format":"date"},
 "max_price":{"type":"number"},"carrier":{"type":"string"}}}}
```
Остальные схемы генерируются SDK из аннотаций типов в `server.py`.

## Особенности
- Валидация: нельзя вернуть использованный/вернувшийся билет и билет ушедшего рейса; занятое место -> 409; проверка QR только у controller.
- Логирование: каждое действие агента пишется в `audit_log` (актор, действие, аргументы, результат).
- Подтверждение: возврат только с `confirmed=true`.
- Платёжные данные карт агенту недоступны.
