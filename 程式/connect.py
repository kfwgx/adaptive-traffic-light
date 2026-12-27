import pymysql

from local_config import DB_PASSWORD


def clock():
    """讀取 ctrl 最新一筆設定。資料庫出錯或沒有資料時回傳 None。"""
    try:
        connect_db = pymysql.connect(host='localhost', port=3306, user='root',
                                     passwd=DB_PASSWORD, charset='utf8', db='RYG_control')
        try:
            with connect_db.cursor() as cursor:
                cursor.execute("SELECT * FROM ctrl ORDER BY time DESC LIMIT 1")
                return cursor.fetchone()
        finally:
            connect_db.close()
    except pymysql.MySQLError as error:
        print("read error:", error)
        return None
