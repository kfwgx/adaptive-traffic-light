"""不需要樹莓派、無線模組和資料庫的模擬。

執行：python 程式/simulate.py 8 6 3 3      （北 南 東 西的車輛數，固定不變）
控制流程和實機用的是同一份 signal_logic.py，只有資料來源、輸出和時鐘換成假的。
"""
import argparse
import heapq
import sys

from signal_logic import control_steps, send_steps

COLOR = {1: '紅', 2: '黃', 3: '綠'}


class FakeSystem:
    """放在記憶體裡的車輛數、ctrl 資料表和無線紀錄。"""

    def __init__(self, counts=(0, 0, 0, 0)):
        self.now = 0
        self.counts = counts           # 四個車輛數；None 代表讀不到資料
        self.rows = []                 # 寫入 ctrl 的紀錄
        self.log = []                  # （秒, [北, 南, 東, 西 的指令]）

    def read_counts(self):
        return None if self.counts is None else ([self.now] * 4, list(self.counts))

    def write_ctrl(self, light, sec):
        self.rows.append((self.now, light[0], sec, light[1], sec,
                          light[2], sec, light[3], sec))

    def read_ctrl(self):
        return self.rows[-1] if self.rows else None

    def send(self, commands):
        self.log.append((self.now, list(commands)))

    def run(self, seconds, others=(), sender_delay=0):
        """用虛擬時鐘交錯執行計算端與發送端，順序固定，結果可以重現。"""
        tasks = list(others) + [control_steps(self.read_counts, self.write_ctrl),
                                send_steps(self.read_ctrl, self.send)]
        queue = [(0, i) for i in range(len(tasks))]
        queue[-1] = (sender_delay, len(tasks) - 1)
        heapq.heapify(queue)
        while queue[0][0] < seconds:
            self.now, i = heapq.heappop(queue)
            heapq.heappush(queue, (self.now + next(tasks[i]), i))
        return self.log


def segments(log):
    """把每秒紀錄合併成（開始秒, 持續秒數, 四個方向的燈色）。"""
    result = []
    for second, commands in log:
        light = tuple(c // 100 for c in commands)
        if result and result[-1][2] == light:
            result[-1][1] += 1
        else:
            result.append([second, 1, light])
    return result


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='紅綠燈控制模擬')
    parser.add_argument('cars', nargs='*', type=int, default=[8, 6, 3, 3],
                        help='北 南 東 西的車輛數')
    parser.add_argument('--seconds', type=int, default=122, help='模擬秒數')
    args = parser.parse_args()
    if len(args.cars) != 4 or min(args.cars) < 0:
        parser.error('請依序輸入北、南、東、西四個不小於 0 的車輛數')
    print('模擬結果，車輛數固定為 北{} 南{} 東{} 西{}'.format(*args.cars))
    print('開始秒  持續  北 南 東 西')
    for start, length, light in segments(FakeSystem(args.cars).run(args.seconds)):
        print('{:>6}  {:>4}  {}'.format(start, length, ' '.join(COLOR[c] for c in light)))
