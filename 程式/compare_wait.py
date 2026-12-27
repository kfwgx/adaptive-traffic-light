"""簡化模型：比較固定秒數與依車流分配的平均等待時間。不是實際路口的結果。

假設：
- 四個方向各一條車道，車輛隨機到達（每秒至多一輛，機率固定）。
- 綠燈時每 2 秒放行一輛；黃燈和紅燈不放行；不考慮起步延遲、轉彎和行人。
- 車輛數等於停等車輛數，每秒更新一次，沒有辨識誤差。
- 每種車流模擬 1 小時，用 20 組亂數重複；兩種做法用同一批到達車輛。
- 固定秒數是南北、東西各 15 秒，黃燈與全紅時間相同。
"""
import random
import sys

from signal_logic import Green
from simulate import FakeSystem

SECONDS = 3600
SEEDS = range(20)
SEC_PER_CAR = 2
# 名稱,（北, 南, 東, 西）每秒到達機率
SCENARIOS = [
    ('四方向一樣多', (0.10, 0.10, 0.10, 0.10)),
    ('四方向都很少', (0.03, 0.03, 0.03, 0.03)),
    ('南北較多', (0.15, 0.15, 0.05, 0.05)),
    ('南北很多', (0.20, 0.20, 0.05, 0.05)),
    ('只有南北有車', (0.15, 0.15, 0.00, 0.00)),
]


def average_wait(rates, seed, adaptive):
    """回傳每輛車的平均等待秒數，包含結束時還在排隊的車。"""
    rng = random.Random(seed)
    system = FakeSystem([0, 0, 0, 0] if adaptive else None)  # 讀不到資料就是固定各 15 秒
    queue, served = [0] * 4, [0] * 4
    total = {'wait': 0, 'cars': 0}

    def traffic():
        while True:
            light = [c // 100 for c in system.log[-1][1]] if system.log else [1] * 4
            for i in range(4):
                if rng.random() < rates[i]:
                    queue[i] += 1
                    total['cars'] += 1
                served[i] = served[i] + 1 if light[i] == Green else 0
                if served[i] == SEC_PER_CAR:
                    served[i] = 0
                    queue[i] = max(0, queue[i] - 1)
            total['wait'] += sum(queue)
            if adaptive:
                system.counts = list(queue)
            yield 1

    system.run(SECONDS, others=[traffic()])
    return total['wait'] / total['cars']


def compare():
    result = []
    for name, rates in SCENARIOS:
        means = []
        for adaptive in (False, True):
            waits = [average_wait(rates, seed, adaptive) for seed in SEEDS]
            means.append(sum(waits) / len(waits))
        result.append((name, means[0], means[1]))
    return result


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print('簡化模型的模擬，平均等待秒數（固定 / 依車流）')
    for name, fixed, adaptive in compare():
        print('{}：{:.1f} / {:.1f}'.format(name, fixed, adaptive))
