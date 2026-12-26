import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from models import Student
from repository import Repository
from services import FULL_MESSAGE, RegistrationError, RegistrationService, WorkshopService

TODAY = date(2026, 12, 26)
LATER = date(2027, 1, 20)


@pytest.fixture
def system():
    repo = Repository(":memory:")
    return WorkshopService(repo), RegistrationService(repo, today=lambda: TODAY)


def student(n):
    return Student(str(n), f"student {n}", "CS", "0912", "a@b.ir")


def make(ws, capacity=20):
    return ws.create("Python", "teacher", LATER, capacity)


def fill(rs, wid, count):
    for n in range(1, count + 1):
        rs.register(wid, student(n))


def free(ws):
    return ws.list_with_free_seats()[0][1]


def test_t01_create(system):
    ws, _ = system
    make(ws)
    assert free(ws) == 20


@pytest.mark.parametrize("title,capacity", [("Python", 0), ("", 5)])
def test_t02_t03_invalid_workshop(system, title, capacity):
    ws, _ = system
    with pytest.raises(RegistrationError):
        ws.create(title, "teacher", LATER, capacity)


def test_t04_register(system):
    ws, rs = system
    wid = make(ws)
    rs.register(wid, student(1))
    assert len(ws.participants(wid)) == 1


def test_t05_duplicate(system):
    ws, rs = system
    wid = make(ws)
    rs.register(wid, student(1))
    with pytest.raises(RegistrationError):
        rs.register(wid, student(1))
    assert len(ws.participants(wid)) == 1


def test_t06_last_seat(system):
    ws, rs = system
    fill(rs, make(ws), 20)
    assert free(ws) == 0


def test_t07_full(system):
    ws, rs = system
    wid = make(ws)
    fill(rs, wid, 20)
    with pytest.raises(RegistrationError, match=FULL_MESSAGE):
        rs.register(wid, student(21))
    assert len(ws.participants(wid)) == 20


def test_t08_cancel_frees_seat(system):
    ws, rs = system
    wid = make(ws)
    fill(rs, wid, 20)
    rs.cancel(wid, "1")
    rs.register(wid, student(21))
    assert free(ws) == 0


def test_t09_double_cancel(system):
    ws, rs = system
    wid = make(ws)
    rs.register(wid, student(1))
    rs.cancel(wid, "1")
    with pytest.raises(RegistrationError):
        rs.cancel(wid, "1")
    assert free(ws) == 20


def test_t10_register_again(system):
    ws, rs = system
    wid = make(ws)
    rs.register(wid, student(1))
    rs.cancel(wid, "1")
    rs.register(wid, student(1))
    assert len(ws.participants(wid)) == 1


def test_t11_past_workshop(system):
    ws, rs = system
    wid = ws.create("old", "teacher", date(2026, 1, 1), 5)
    with pytest.raises(RegistrationError):
        rs.register(wid, student(1))


def test_t12_empty_email(system):
    ws, rs = system
    with pytest.raises(RegistrationError):
        rs.register(make(ws), Student("1", "name", "CS", "0912", ""))


def test_t13_reports(system):
    ws, rs = system
    wid = make(ws)
    rs.register(wid, student(1))
    rs.cancel(wid, "1")
    assert ws.participants(wid) == []
    assert len(ws.cancelled_list(wid)) == 1


def test_t14_data_persists(tmp_path):
    path = str(tmp_path / "w.db")
    first = Repository(path)
    make(WorkshopService(first))
    first.db.close()
    assert len(Repository(path).workshops()) == 1
