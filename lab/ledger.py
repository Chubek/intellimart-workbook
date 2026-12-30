"""Single-writer exercise for B01, SKU 10482, lot A17."""
import csv
import sqlite3
import sys
from pathlib import Path

DAY = Path(__file__).with_name("day.csv")
ROUTES = {("supplier", "shelf")} | {
    ("shelf", dest) for dest in ("customer", "transit", "waste", "quarantine")
}


def open_day():
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE journal(
        id TEXT PRIMARY KEY NOT NULL, src TEXT, dst TEXT,
        qty INTEGER CHECK(qty>0), result INTEGER NOT NULL)""")
    return db


def balance(db, account):
    return db.execute("""SELECT COALESCE(SUM(CASE WHEN dst=? THEN qty
        WHEN src=? THEN -qty ELSE 0 END),0) FROM journal""",
                      (account, account)).fetchone()[0]


def post(db, key, src, dst, qty):
    if not key.strip() or type(qty) is not int or qty <= 0 or (src, dst) not in ROUTES:
        raise ValueError("invalid movement")
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT src,dst,qty,result FROM journal WHERE id=?",
                         (key,)).fetchone()
        if old:
            if old[:3] != (src, dst, qty):
                raise ValueError("command ID conflict")
            return old[3], "retry"
        after = balance(db, "shelf") + (qty if dst == "shelf" else -qty)
        if after < 0:
            raise ValueError("insufficient shelf stock")
        db.execute("INSERT INTO journal VALUES(?,?,?,?,?)", (key, src, dst, qty, after))
        return after, "accepted"


def replay(db, path=DAY):
    with open(path, newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            result, status = post(db, row["id"], row["source"], row["destination"],
                                  int(row["pieces"]))
            yield row["id"], status, result


if __name__ == "__main__":
    conn = open_day()
    for command, outcome, original in replay(conn, sys.argv[1] if len(sys.argv)>1 else DAY):
        print(command, outcome, "shelf at original commit", original)
    for name in ("shelf", "quarantine", "transit", "customer", "waste"):
        print(name, balance(conn, name))
    print("physical", balance(conn, "shelf") + balance(conn, "quarantine"))
    conn.close()
