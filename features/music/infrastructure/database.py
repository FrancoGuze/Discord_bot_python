import sqlite3


def get_connection(path: str):
    return sqlite3.connect(path)


def close_connection(conn: sqlite3.Connection):
    return conn.close()



