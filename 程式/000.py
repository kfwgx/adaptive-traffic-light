"""主控的發送端：倒數並用 nRF24L01 把指令傳給四座號誌。"""
from RF24 import RF24

import connect
from signal_logic import run_realtime, send_steps

# 北、南、東、西四座號誌的無線位址
PIPES = [0xF0F0F0F0E1, 0xF0F0F0F0E3, 0xF0F0F0F0E2, 0xF0F0F0F0E4]


def open_radio():
    radio = RF24(22, 8)  # CE, CSN
    radio.begin()
    radio.setRetries(15, 15)
    return radio


def make_sender(radio):
    def send(commands):
        for pipe, command in zip(PIPES, commands):
            message = str(command)
            radio.openWritingPipe(pipe)
            if radio.write(message.encode('utf-8')):
                print("Sent:", message)
            else:
                print("Not received:", message)
    return send


if __name__ == '__main__':
    try:
        run_realtime(send_steps(connect.clock, make_sender(open_radio())))
    except KeyboardInterrupt:
        print("stop")
