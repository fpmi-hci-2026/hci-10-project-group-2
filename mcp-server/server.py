"""MCP-сервер KVITOK (MVP): продажа автобусных билетов. SDK: официальный MCP Python SDK (FastMCP)."""
import json
from mcp.server.fastmcp import FastMCP
import service as s

mcp = FastMCP("kvitok")
s.init_db()

def run(actor, action, args, fn):
    try:
        res = fn(); s.audit(actor, action, args, res); return res
    except s.ServiceError as e:
        s.audit(actor, action, args, "ERROR " + str(e)); return {"error": str(e)}

# ---------- Tools ----------
@mcp.tool()
def search_trips(from_city: str, to_city: str, date: str, max_price: float | None = None, carrier: str | None = None) -> list[dict]:
    """Поиск рейсов (GET /trips). date в формате YYYY-MM-DD."""
    a = dict(from_city=from_city, to_city=to_city, date=date, max_price=max_price, carrier=carrier)
    return run("agent", "search_trips", a, lambda: s.search_trips(**a))

@mcp.tool()
def get_seat_map(trip_id: int) -> list[dict]:
    """Схема мест рейса (GET /trips/{id}/seats)."""
    return run("agent", "get_seat_map", {"trip_id": trip_id}, lambda: s.get_seats(trip_id))

@mcp.tool()
def create_order(user_id: int, trip_id: int, seat_id: int) -> dict:
    """Создать заказ с выбранным местом (POST /orders). Занятое место -> ошибка 409."""
    a = dict(user_id=user_id, trip_id=trip_id, seat_id=seat_id)
    return run(f"user:{user_id}", "create_order", a, lambda: s.create_order(**a))

@mcp.tool()
def pay_order(order_id: int, user_id: int) -> dict:
    """Оплатить заказ (POST /orders/{id}/payment). Мок: оплата всегда успешна, выдаётся билет с QR."""
    return run(f"user:{user_id}", "pay_order", {"order_id": order_id}, lambda: s.pay_order(order_id))

@mcp.tool()
def get_refund_quote(ticket_id: int) -> dict:
    """Рассчитать сумму возврата (GET /tickets/{id}/refund)."""
    return run("agent", "get_refund_quote", {"ticket_id": ticket_id}, lambda: s.refund_quote(ticket_id))

@mcp.tool()
def request_refund(ticket_id: int, user_id: int, confirmed: bool) -> dict:
    """Оформить возврат (POST /tickets/{id}/refund). Требует confirmed=true после показа суммы пользователю."""
    if not confirmed:
        return {"error": "400: сначала покажите пользователю сумму (get_refund_quote) и получите подтверждение"}
    return run(f"user:{user_id}", "request_refund", {"ticket_id": ticket_id}, lambda: s.request_refund(ticket_id))

@mcp.tool()
def validate_ticket(qr: str, controller_id: int) -> dict:
    """Проверка QR-билета (POST /tickets/validate). Только роль controller."""
    return run(f"controller:{controller_id}", "validate_ticket", {"qr": qr}, lambda: s.validate_ticket(qr, controller_id))

# ---------- Resources ----------
@mcp.resource("stations://list")
def stations() -> str:
    c = s.conn(); r = [dict(x) for x in c.execute("SELECT * FROM stations")]; c.close()
    return json.dumps(r, ensure_ascii=False)

@mcp.resource("trips://{trip_id}")
def trip(trip_id: int) -> str:
    c = s.conn(); r = c.execute("SELECT * FROM trips WHERE id=?", (trip_id,)).fetchone(); c.close()
    return json.dumps(dict(r) if r else {"error": "404"}, ensure_ascii=False)

@mcp.resource("orders://user/{user_id}/recent")
def recent(user_id: int) -> str:
    s.audit(f"user:{user_id}", "read_orders", {}, "ok")
    return json.dumps(s.recent_orders(user_id), ensure_ascii=False)

@mcp.resource("tickets://user/{user_id}")
def tickets(user_id: int) -> str:
    s.audit(f"user:{user_id}", "read_tickets", {}, "ok")
    return json.dumps(s.user_tickets(user_id), ensure_ascii=False)

@mcp.resource("refund-policy://rules")
def refund_policy() -> str:
    return ("Правила возврата (учебный мок): за 24 ч и более до отправления - 100%; "
            "от 3 до 24 ч - 50%; менее 3 ч - 0%; после отправления или после посадки возврат невозможен.")

# ---------- Prompts ----------
@mcp.prompt()
def refund_calculation(ticket_id: int) -> str:
    return (f"Сначала прочитай ресурс refund-policy://rules. Затем вызови get_refund_quote(ticket_id={ticket_id}). "
            "Объясни пользователю сумму и процент простыми словами и спроси подтверждение. "
            "Только после явного 'да' вызови request_refund с confirmed=true.")

@mcp.prompt()
def book_trip(from_city: str, to_city: str, date: str) -> str:
    return (f"Найди рейсы {from_city} -> {to_city} на {date} (search_trips), покажи 3 лучших по цене и времени, "
            "после выбора покажи свободные места (get_seat_map), создай заказ и оплати только после подтверждения.")

if __name__ == "__main__":
    mcp.run()
