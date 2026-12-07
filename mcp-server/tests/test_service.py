import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
os.environ["KVITOK_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
import pytest, service as s
s.init_db()

def test_full_flow_and_refund():
    o = s.create_order(1, 1, 1)
    t = s.pay_order(o["order_id"])
    q = s.refund_quote(t["ticket_id"])
    assert q["refund_percent"] == 100
    assert s.request_refund(t["ticket_id"])["status"] == "refunded"

def test_seat_conflict():
    s.create_order(1, 3, 21)
    with pytest.raises(s.ServiceError, match="409"):
        s.create_order(1, 3, 21)

def test_validate_role_and_reuse():
    o = s.create_order(1, 1, 5); t = s.pay_order(o["order_id"])
    with pytest.raises(s.ServiceError, match="403"):
        s.validate_ticket(t["qr"], 1)
    assert s.validate_ticket(t["qr"], 3)["status"] == "used"
    with pytest.raises(s.ServiceError, match="409"):
        s.validate_ticket(t["qr"], 3)

def test_no_refund_after_use():
    o = s.create_order(1, 1, 6); t = s.pay_order(o["order_id"]); s.validate_ticket(t["qr"], 3)
    with pytest.raises(s.ServiceError, match="409"):
        s.request_refund(t["ticket_id"])
