"""主控的計算端：從資料庫讀四方向車輛數，算出綠燈秒數後寫回資料庫。"""
import time

import pymysql

from local_config import DB_PASSWORD
from signal_logic import N, S, E, W, control_steps, run_realtime


def connect_to(db):
    return pymysql.connect(host='localhost', port=3306, user='root',
                           passwd=DB_PASSWORD, charset='utf8', db=db)


def get_data():
    """回傳（四個時間, 四個車輛數）。資料庫出錯或還沒有資料時回傳 None。"""
    times, cars = [], []
    try:
        connect_db = connect_to('RYG_opencv')
        try:
            with connect_db.cursor() as cursor:
                for table in ('opencv_N', 'opencv_S', 'opencv_E', 'opencv_W'):
                    cursor.execute("SELECT * FROM " + table + " ORDER BY time DESC LIMIT 1")
                    row = cursor.fetchone()
                    if row is None:
                        print("no data:", table)
                        return None
                    times.append(row[0])
                    cars.append(row[3])
        finally:
            connect_db.close()
    except pymysql.MySQLError as error:
        print("read error:", error)
        return None
    return times, cars


def white_data(light, sec):
    """把下一段的燈色與綠燈秒數寫入 ctrl，四個方向寫同一個秒數。"""
    print("light =", light, " sec =", sec)
    connect_db = connect_to('RYG_control')
    try:
        with connect_db.cursor() as cursor:
            sql = """
                INSERT INTO ctrl (time,light_N,sec_N,light_S,sec_S,light_E,sec_E,light_W,sec_W)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """
            time_now = int(time.time())
            cursor.execute(sql, (time_now, light[N], sec, light[S], sec,
                                 light[E], sec, light[W], sec))
            connect_db.commit()
    finally:
        connect_db.close()


if __name__ == '__main__':
    try:
        run_realtime(control_steps(get_data, white_data))
    except KeyboardInterrupt:
        print("stop")
