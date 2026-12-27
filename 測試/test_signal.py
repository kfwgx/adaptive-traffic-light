"""執行：python -m unittest discover -s 測試 -v    （只需要 Python 3）"""
import contextlib
import importlib.util
import io
import os
import random
import sqlite3
import sys
import types
import unittest
from unittest import mock

CODE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '程式')
sys.path.insert(0, CODE)

import signal_logic as logic
from simulate import FakeSystem, segments

NS, EW = (3, 3, 1, 1), (1, 1, 3, 3)
NS_YELLOW, EW_YELLOW = (2, 2, 1, 1), (1, 1, 2, 2)
ALL_RED = (1, 1, 1, 1)


def greens(log):
    """去掉頭尾，回傳每段完整綠燈的（燈色, 秒數）。"""
    return [(s[2], s[1]) for s in segments(log)[1:-1] if 3 in s[2]]


class WeightTest(unittest.TestCase):
    def test_proportional(self):
        self.assertEqual(logic.weight([8, 6, 3, 3]), (21, 9))
        self.assertEqual(logic.weight([5, 5, 5, 5]), (15, 15))
        self.assertEqual(logic.weight([2, 2, 9, 7]), (6, 24))

    def test_no_cars(self):
        self.assertEqual(logic.weight([0, 0, 0, 0]), (15, 15))

    def test_one_side_only_keeps_minimum(self):
        self.assertEqual(logic.weight([4, 4, 0, 0]), (25, 5))
        self.assertEqual(logic.weight([0, 0, 4, 4]), (5, 25))

    def test_total_and_minimum_always_hold(self):
        for ns in range(30):
            for ew in range(30):
                a, b = logic.weight([ns, 0, ew, 0])
                self.assertEqual(a + b, logic.TOTAL_GREEN_SEC)
                self.assertGreaterEqual(min(a, b), logic.MIN_GREEN_SEC)


class SafetyTest(unittest.TestCase):
    def check(self, log):
        """逐一檢查每次發送後的燈色，以及每一段的順序和長度。"""
        shown = [1] * 4
        for _, commands in log:
            for i, command in enumerate(commands):      # 四座號誌是依序送的
                shown[i] = command // 100
                self.assertFalse(max(shown[:2]) > 1 and max(shown[2:]) > 1, shown)
        parts = segments(log)
        self.assertEqual(parts[0][2], ALL_RED)
        for before, after in zip(parts, parts[1:]):
            allowed = {NS: [NS_YELLOW], EW: [EW_YELLOW], NS_YELLOW: [ALL_RED],
                       EW_YELLOW: [ALL_RED], ALL_RED: [NS, EW]}
            self.assertIn(after[2], allowed[before[2]])
            if 2 in before[2]:
                self.assertEqual(before[1], logic.YELLOW_SEC)
            elif before[2] == ALL_RED:
                self.assertGreaterEqual(before[1], logic.ALL_RED_SEC)
            else:
                self.assertGreaterEqual(before[1], logic.MIN_GREEN_SEC)

    def test_fixed_counts(self):
        for cars in ([8, 6, 3, 3], [0, 0, 0, 0], [9, 9, 0, 0], [0, 0, 9, 9]):
            self.check(FakeSystem(cars).run(600))

    def test_random_counts_and_start_delay(self):
        rng = random.Random(1)
        for delay in range(0, 60):
            system = FakeSystem()

            def change():
                while True:
                    system.counts = rng.choice([None, [rng.randint(0, 20) for _ in range(4)],
                                                [-1, 0, 0, 0], ['x', 1, 1, 1]])
                    yield rng.randint(1, 20)
            log = system.run(1200, others=[change()], sender_delay=delay)
            self.check(log)
            # 兩個方向都要輪得到
            self.assertEqual({g[0] for g in greens(log)}, {NS, EW})

    def test_countdown_matches_remaining_time(self):
        rows = list(logic.phase_commands((0, 3, 21, 3, 21, 1, 21, 1, 21)))
        self.assertEqual(len(rows), 21 + 3 + 2)
        self.assertEqual(rows[0], [320, 320, 125, 125])
        self.assertEqual([r[0] for r in rows[-6:]], [300, 204, 203, 202, 101, 100])
        self.assertEqual(rows[-1], [100, 100, 100, 100])


class ControlTest(unittest.TestCase):
    def test_seconds_go_to_the_right_direction(self):
        """南北車多，南北就要拿到較長的綠燈（原程式把兩組對調了）。"""
        result = greens(FakeSystem([8, 6, 3, 3]).run(400))
        self.assertEqual(result[4:8], [(NS, 21), (EW, 9), (NS, 21), (EW, 9)])

    def test_no_cars(self):
        self.assertEqual(set(greens(FakeSystem([0] * 4).run(400))), {(NS, 15), (EW, 15)})

    def test_one_side_only(self):
        self.assertEqual(greens(FakeSystem([0, 0, 4, 4]).run(400))[4:6], [(NS, 5), (EW, 25)])

    def test_missing_or_bad_data_uses_equal_split(self):
        bad = (None, [-1, 5, 5, 5], [None, 1, 1, 1], ['9', 1, 1, 1], [float('nan'), 1, 1, 1])
        for counts in bad:
            with self.subTest(counts=counts):
                self.assertEqual(set(greens(FakeSystem(counts).run(300))), {(NS, 15), (EW, 15)})

    def test_stale_data_uses_equal_split(self):
        system = FakeSystem()
        system.read_counts = lambda: ([1, 1, 1, 1], [20, 20, 1, 1])   # 時間一直沒有更新
        self.assertEqual(set(greens(system.run(400))), {(NS, 15), (EW, 15)})


class SenderTest(unittest.TestCase):
    def sent(self, row, seconds):
        log = []
        steps = logic.send_steps(lambda: row, log.append)
        for _ in range(seconds):
            next(steps)
        return log

    def test_bad_row_stays_all_red(self):
        for row in (None, (), (1, 3, 15, 3, 15, 3, 15, 3, 15), (1, 0, 15, 0, 15, 2, 15, 2, 15),
                    (1, 3, 0, 3, 0, 1, 0, 1, 0), (1, 3, 99, 3, 99, 1, 99, 1, 99),
                    (1, 3, 15, 3, 9, 1, 15, 1, 15), (1, 3, None, 3, None, 1, None, 1, None)):
            with self.subTest(row=row):
                self.assertEqual(self.sent(row, 10), [[100] * 4] * 10)

    def test_same_row_is_not_repeated(self):
        """計算端停掉時，跑完這一段就維持全紅，不會一直放行同一個方向。"""
        log = self.sent((1, 3, 5, 3, 5, 1, 5, 1, 5), 40)
        self.assertEqual(sum(c[0] // 100 == 3 for c in log), 5)
        self.assertEqual(log[12:], [[100] * 4] * 28)

    def test_run_realtime_subtracts_work_time(self):
        now, sleeps = [0.0], []

        def sleep(sec):
            sleeps.append(round(sec, 3))
            now[0] += sec

        def steps():
            for _ in range(3):
                now[0] += 0.25
                yield 1
        with mock.patch.object(logic.time, 'monotonic', lambda: now[0]), \
                mock.patch.object(logic.time, 'sleep', sleep):
            logic.run_realtime(steps())
        self.assertEqual(sleeps, [0.75, 0.75, 0.75])


class FakeRadio:
    def __init__(self, *pins):
        self.pins, self.sent = pins, []

    def begin(self):
        return True

    def setRetries(self, *args):
        pass

    def openWritingPipe(self, pipe):
        self.pipe = pipe

    def write(self, data):
        self.sent.append((self.pipe, data))
        return True


class FileTest(unittest.TestCase):
    """用 SQLite 代替 MySQL、用假的 RF24，實際載入三支實機程式。"""

    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        for d in 'NSEW':
            self.db.execute('CREATE TABLE opencv_%s (time INTEGER, a, b, cars)' % d)
        self.db.execute('CREATE TABLE ctrl (time INTEGER, light_N, sec_N, light_S, sec_S,'
                        ' light_E, sec_E, light_W, sec_W)')
        test = self

        class Cursor:
            def __enter__(self):
                self.cur = test.db.cursor()
                return self

            def __exit__(self, *args):
                pass

            def execute(self, sql, args=()):
                self.cur.execute(sql.replace('%s', '?'), args)

            def fetchone(self):
                return self.cur.fetchone()

        class Connection:
            cursor = staticmethod(Cursor)

            def commit(self):
                test.db.commit()

            def close(self):
                test.closed += 1

        self.closed = 0
        pymysql = types.ModuleType('pymysql')
        pymysql.MySQLError = type('MySQLError', (Exception,), {})
        pymysql.connect = lambda **kwargs: Connection()
        config = types.ModuleType('local_config')
        config.DB_PASSWORD = ''
        rf24 = types.ModuleType('RF24')
        rf24.RF24 = FakeRadio
        self.pymysql = pymysql
        patch = mock.patch.dict(sys.modules, {'pymysql': pymysql, 'local_config': config,
                                              'RF24': rf24})
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(self.db.close)
        output = contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)
        self.connect = self.load('connect')
        sys.modules['connect'] = self.connect
        self.algorithm = self.load('algorithm_PI')
        self.sender = self.load('000')

    def load(self, name):
        spec = importlib.util.spec_from_file_location('real_' + name,
                                                      os.path.join(CODE, name + '.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_get_data_reads_newest_row_of_each_direction(self):
        for i, d in enumerate('NSEW'):
            self.db.execute('INSERT INTO opencv_%s VALUES (10, 0, 0, 99)' % d)
            self.db.execute('INSERT INTO opencv_%s VALUES (11, 0, 0, ?)' % d, (i,))
        self.assertEqual(self.algorithm.get_data(), ([11] * 4, [0, 1, 2, 3]))
        self.assertEqual(self.closed, 1)

    def test_empty_table_and_database_error(self):
        self.assertIsNone(self.algorithm.get_data())
        self.assertIsNone(self.connect.clock())

        def fail(**kwargs):
            raise self.pymysql.MySQLError('down')
        self.pymysql.connect = fail
        self.assertIsNone(self.algorithm.get_data())
        self.assertIsNone(self.connect.clock())

    def test_newest_setting_is_read(self):
        """time 寫入真實時間，讀取端才拿得到最新一筆（原程式固定寫 0）。"""
        with mock.patch.object(self.algorithm.time, 'time', lambda: 1000.5):
            self.algorithm.white_data([3, 3, 1, 1], 21)
        with mock.patch.object(self.algorithm.time, 'time', lambda: 1026.5):
            self.algorithm.white_data([1, 1, 3, 3], 9)
        self.assertEqual(self.connect.clock(), (1026, 1, 9, 1, 9, 3, 9, 3, 9))

    def test_database_to_radio(self):
        self.algorithm.white_data([3, 3, 1, 1], 21)
        radio = self.sender.open_radio()
        steps = logic.send_steps(self.connect.clock, self.sender.make_sender(radio))
        for _ in range(3):
            next(steps)
        self.assertEqual(radio.pins, (22, 8))
        self.assertEqual(radio.sent[8:], [(0xF0F0F0F0E1, b'320'), (0xF0F0F0F0E3, b'320'),
                                          (0xF0F0F0F0E2, b'125'), (0xF0F0F0F0E4, b'125')])


if __name__ == '__main__':
    unittest.main()
