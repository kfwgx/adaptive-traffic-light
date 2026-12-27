"""配時與燈號順序。這個檔案不碰資料庫、無線模組和 GPIO，可以在一般電腦上執行。

控制流程寫成產生器：每次 yield 一個數字，代表「等這麼多秒再繼續」。
實機用 run_realtime() 真的等待；模擬時只推進虛擬時鐘。
"""
import math
import time

N, S, E, W = 0, 1, 2, 3

# 燈色編號：主控寫入資料庫、無線指令的百位數都用同一組
Red = 1
Yellow = 2
Green = 3

# 原本程式就有的設定
TOTAL_GREEN_SEC = 30   # 南北、東西兩組綠燈合計秒數
YELLOW_SEC = 3
ALL_RED_SEC = 2

# 整理時新增的設定，不是當年實測出來的數值
MIN_GREEN_SEC = 5      # 每一組至少分到的綠燈秒數

CHANGE_SEC = YELLOW_SEC + ALL_RED_SEC
ALL_RED = [Red * 100] * 4


def equal_split():
    ns = TOTAL_GREEN_SEC // 2
    return ns, TOTAL_GREEN_SEC - ns


def weight(cars):
    """依車輛數比例分配，回傳（南北綠燈秒數, 東西綠燈秒數）。"""
    total = sum(cars)
    if total == 0:                     # 四個方向都沒有車：平均分配
        return equal_split()
    ns = int(TOTAL_GREEN_SEC * (cars[N] + cars[S]) / total)
    ns = max(MIN_GREEN_SEC, min(TOTAL_GREEN_SEC - MIN_GREEN_SEC, ns))
    return ns, TOTAL_GREEN_SEC - ns


def calculate(average, cars, count):
    """綠燈期間的平均車輛數。count 是第幾筆資料，從 1 開始。"""
    return (average * (count - 1) + cars) / count


def valid_counts(cars):
    return (len(cars) == 4 and
            all(isinstance(c, (int, float)) and not isinstance(c, bool)
                and math.isfinite(c) and c >= 0 for c in cars))


# ---------- 計算端（algorithm_PI.py 使用） ----------

def control_steps(read_counts, write_ctrl):
    """讀車輛數、決定下一段綠燈，寫給發送端。

    read_counts() 回傳（四個時間, 四個車輛數），讀不到時回傳 None。
    write_ctrl(light, sec) 寫入四個方向的燈色與這一段的綠燈秒數。
    """
    ns_green = True
    sec, ew_sec = equal_split()
    ns_sec = sec
    first_half = None                  # 東西綠燈那半輪的車輛數
    last_times = [None] * 4
    write_ctrl([Green, Green, Red, Red], sec)

    while True:
        cars, count = None, 0
        for _ in range(sec):
            sample = read_counts()
            # 四個方向都更新過，而且數值合理，才採用這筆資料
            if (sample is not None and valid_counts(sample[1])
                    and all(a != b for a, b in zip(sample[0], last_times))):
                last_times = list(sample[0])
                count += 1
                if cars is None:
                    cars = [0, 0, 0, 0]
                for i in range(4):
                    is_green = (i in (N, S)) == ns_green
                    # 綠燈方向取平均；紅燈方向取最新值
                    cars[i] = (calculate(cars[i], sample[1][i], count)
                               if is_green else sample[1][i])
            yield 1

        if ns_green:                   # 南北綠燈結束：重新分配，接著換東西
            if cars is None or first_half is None:
                ns_sec, ew_sec = equal_split()
            else:
                ns_sec, ew_sec = weight([a + b for a, b in zip(cars, first_half)])
            sec, light = ew_sec, [Red, Red, Green, Green]
        else:                          # 東西綠燈結束：接著換南北
            first_half = cars
            sec, light = ns_sec, [Green, Green, Red, Red]
        ns_green = not ns_green
        write_ctrl(light, sec)
        yield CHANGE_SEC               # 等發送端跑完黃燈與全紅


# ---------- 發送端（000.py 使用） ----------

def valid_row(row):
    """檢查 ctrl 的一筆資料：只能有一組綠燈，秒數要在允許範圍內。"""
    if row is None or len(row) < 9 or not all(isinstance(v, int) for v in row[1:9]):
        return False
    light, sec = tuple(row[1:9:2]), row[2:9:2]
    return (light in ((Green, Green, Red, Red), (Red, Red, Green, Green))
            and len(set(sec)) == 1
            and MIN_GREEN_SEC <= sec[0] <= TOTAL_GREEN_SEC - MIN_GREEN_SEC)


def phase_commands(row):
    """把一筆設定展開成每秒一組的四個三位數指令（北、南、東、西）。"""
    ns_green = row[1] == Green
    sec = row[2]
    active = ([Green * 100 + t for t in range(sec - 1, -1, -1)]
              + [Yellow * 100 + ALL_RED_SEC + t for t in range(YELLOW_SEC - 1, -1, -1)]
              + [Red * 100 + t for t in range(ALL_RED_SEC - 1, -1, -1)])
    waiting = [Red * 100 + t for t in range(sec + CHANGE_SEC - 1, -1, -1)]
    for a, w in zip(active, waiting):
        yield [a, a, w, w] if ns_green else [w, w, a, a]


def send_steps(read_ctrl, send):
    """每秒送出四個方向的指令。沒有新的有效設定時，維持全紅。"""
    for _ in range(ALL_RED_SEC):       # 開機先全紅
        send(ALL_RED)
        yield 1
    last_time = None
    while True:
        row = read_ctrl()
        if not valid_row(row) or row[0] == last_time:
            send(ALL_RED)
            yield 1
            continue
        last_time = row[0]
        for commands in phase_commands(row):
            send(commands)
            yield 1


def run_realtime(steps):
    """實機執行：扣掉讀資料庫和發送花掉的時間，避免誤差一直累積。"""
    deadline = time.monotonic()
    for sec in steps:
        deadline = max(deadline + sec, time.monotonic())
        time.sleep(max(0, deadline - time.monotonic()))
