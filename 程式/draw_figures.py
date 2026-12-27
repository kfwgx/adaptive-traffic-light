"""重畫 README 的圖。需要 matplotlib 和微軟正黑體；執行：python 程式/draw_figures.py"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle

from signal_logic import MIN_GREEN_SEC, weight
from simulate import FakeSystem, segments

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '圖片', 'readme')
BLUE, ORANGE, INK, GRAY, PAPER = '#2878d6', '#eb6834', '#1f1f1d', '#6b6a66', '#fcfcfa'
LAMP = {1: '#d03b3b', 2: '#fab219', 3: '#0ca30c'}
plt.rcParams['font.family'] = 'Microsoft JhengHei'


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=100, facecolor=PAPER)
    plt.close(fig)


def hero(cars=(8, 6, 3, 3)):
    ns, ew = weight(cars)
    fig = plt.figure(figsize=(15.6, 7.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 1560), ylim=(760, 0))
    ax.axis('off')
    road = '#d9d8d2'
    ax.add_patch(Rectangle((436, 100), 163, 560, color=road))
    ax.add_patch(Rectangle((244, 299), 546, 162, color=road))
    for x, y in (((517, 517), (100, 290)), ((517, 517), (470, 660)),
                 ((244, 430), (380, 380)), ((605, 790), (380, 380))):
        ax.plot(x, y, color='white', lw=3, dashes=(5, 4))
    for x, y, on in ((401, 250, 3), (633, 250, 1), (401, 510, 1), (633, 510, 3)):
        ax.add_patch(FancyBboxPatch((x - 16, y - 29), 32, 58, color='#33332f',
                                    boxstyle='round,pad=3'))
        for i, color in enumerate((1, 2, 3)):
            ax.add_patch(Circle((x, y - 19 + 19 * i), 8,
                                color=LAMP[color] if color == on else '#66655f'))
    for name, n, x, y, color in (('北', cars[0], 517, 150, BLUE), ('南', cars[1], 517, 610, BLUE),
                                 ('東', cars[2], 722, 380, ORANGE), ('西', cars[3], 312, 380, ORANGE)):
        ax.text(x, y, '{}　{} 輛'.format(name, n), ha='center', va='center', fontsize=18, color=INK,
                bbox=dict(boxstyle='round,pad=0.5', fc='white', ec=color, lw=2.5))
    ax.text(870, 125, '車多的方向，分到較長的綠燈', fontsize=28, weight='bold', color=INK)
    ax.text(870, 172, '每輪綠燈共 30 秒，依兩組的車輛數比例分配', fontsize=17, color=GRAY)
    for y, name, n, sec, color in ((250, '南北向', cars[0] + cars[1], ns, BLUE),
                                   (380, '東西向', cars[2] + cars[3], ew, ORANGE)):
        ax.text(870, y, '{}　共 {} 輛'.format(name, n), fontsize=18, color=INK)
        ax.add_patch(Rectangle((870, y + 20), sec * 15.8, 50, color=color))
        ax.text(882 + sec * 15.8, y + 46, '{} 秒'.format(sec), fontsize=24, weight='bold',
                va='center', color=INK)
    ax.text(870, 545, '30 × {} ÷ {} = {} 秒　　30 - {} = {} 秒'.format(
        cars[0] + cars[1], sum(cars), ns, ns, ew), fontsize=18, color=INK)
    ax.text(870, 625, '程式繪製的示意圖，不是實體照片。車輛數為假設值，\n秒數由 signal_logic.py 的 weight() 計算。',
            fontsize=14, color=GRAY, va='center', linespacing=1.6)
    save(fig, 'hero-intersection.png')


def green_time():
    cases = [('四方向一樣多', (5, 5, 5, 5)), ('南北較多', (8, 6, 3, 3)), ('南北明顯較多', (10, 8, 1, 1)),
             ('東西較多', (2, 2, 9, 7)), ('南北沒有車', (0, 0, 4, 4)), ('四方向都沒有車', (0, 0, 0, 0))]
    fig, ax = plt.subplots(figsize=(14.3, 7.4))
    fig.subplots_adjust(left=0.15, right=0.97, top=0.8, bottom=0.17)
    for y, (_, cars) in enumerate(cases):
        ns, ew = weight(cars)
        for left, sec, color in ((0, ns, BLUE), (ns, ew, ORANGE)):
            ax.barh(y, sec, left=left, height=0.5, color=color, edgecolor=PAPER, lw=3)
            ax.text(left + sec / 2, y, sec, ha='center', va='center', fontsize=17, weight='bold',
                    color=INK, bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none'))
    ax.set_yticks(range(len(cases)), ['{}\n北{} 南{} 東{} 西{}'.format(n, *c) for n, c in cases],
                  fontsize=14)
    ax.invert_yaxis()
    ax.set_xlim(0, 30)
    ax.set_facecolor(PAPER)
    ax.set_xlabel('綠燈秒數（合計 30 秒，每組至少 {} 秒）'.format(MIN_GREEN_SEC), fontsize=14, color=GRAY)
    ax.tick_params(length=0, axis='both')
    ax.tick_params(axis='x', labelsize=13)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.text(0.02, 0.93, '不同車流下的綠燈分配', fontsize=24, weight='bold', color=INK)
    fig.legend([Rectangle((0, 0), 1, 1, color=c) for c in (BLUE, ORANGE)], ['南北向綠燈', '東西向綠燈'],
               loc='upper left', bbox_to_anchor=(0.14, 0.9), ncol=2, frameon=False, fontsize=14)
    fig.text(0.02, 0.03, '車輛數為假設值，秒數由 signal_logic.py 的 weight() 計算，不是實測。',
             fontsize=13, color=GRAY)
    save(fig, 'green-time-examples.png')


def timeline(cars=(8, 6, 3, 3), seconds=116):
    fig, ax = plt.subplots(figsize=(15.6, 6))
    fig.subplots_adjust(left=0.05, right=0.98, top=0.78, bottom=0.2)
    parts = segments(FakeSystem(cars).run(seconds))
    for start, length, light in parts:
        for y in range(4):
            ax.barh(y, length, left=start, height=0.62, color=LAMP[light[y]])
            if light[y] == 3:
                ax.text(start + length / 2, y, '綠 {}'.format(length), ha='center', va='center',
                        fontsize=14, weight='bold', color=INK,
                        bbox=dict(boxstyle='round,pad=0.2', fc='white', ec='none'))
    for start, _, light in parts:
        if 3 in light:
            ax.axvline(start, color=PAPER, lw=1.5)
    ax.set_yticks(range(4), ['北', '南', '東', '西'], fontsize=17)
    ax.invert_yaxis()
    ax.set_xlim(0, seconds)
    ax.set_xticks([s[0] for s in parts if 3 in s[2]] + [seconds])
    ax.set_xlabel('秒', fontsize=14, color=GRAY)
    ax.tick_params(length=0, axis='both')
    ax.tick_params(axis='x', labelsize=13)
    ax.set_facecolor(PAPER)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.text(0.02, 0.91, '模擬：剛啟動時各 15 秒，收集到車輛數後改成南北 21 秒、東西 9 秒',
             fontsize=22, weight='bold', color=INK)
    fig.legend([Rectangle((0, 0), 1, 1, color=LAMP[c]) for c in (3, 2, 1)],
               ['綠燈', '黃燈（3 秒）', '紅燈（換方向前全紅 2 秒）'], loc='upper left',
               bbox_to_anchor=(0.04, 0.89), ncol=3, frameon=False, fontsize=14)
    fig.text(0.02, 0.03, '電腦模擬的指令紀錄，不是實機量測。車輛數固定為 北{} 南{} 東{} 西{}。'.format(*cars),
             fontsize=13, color=GRAY)
    save(fig, 'simulated-timeline.png')


if __name__ == '__main__':
    hero()
    green_time()
    timeline()
