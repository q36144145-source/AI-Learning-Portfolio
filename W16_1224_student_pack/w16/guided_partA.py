# Guided W16 Part A runner: owns COM7, logs every byte the board sends, sends the keys
# (f / g) itself at the right times, and tells the person when to pull / push SDA.
# Written because the PlatformIO monitor on this laptop delivered key presses in bursts.
import serial, threading, time, datetime, os, sys

PORT = 'COM7'
LOGDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
os.makedirs(LOGDIR, exist_ok=True)
logpath = os.path.join(LOGDIR, 'guided-partA-' + datetime.datetime.now().strftime('%y%m%d-%H%M%S') + '.log')

p = serial.Serial()
p.port = PORT; p.baudrate = 115200; p.timeout = 0.05; p.dtr = False; p.rts = False
p.open()
logf = open(logpath, 'wb')
state = {'last': ''}
stop = False

def reader():
    buf = b''
    while not stop:
        data = p.read(4096)
        if data:
            logf.write(data); logf.flush()
            buf += data
            while b'\n' in buf:
                line, buf = buf.split(b'\n', 1)
                s = line.decode('utf-8', 'replace').strip()
                if s.startswith('D,'):
                    f = s.split(',')
                    if len(f) >= 13:
                        state['last'] = 'seq=%s age_ms=%s i2c_err=%s stuck=%s  %s,%s %s' % (f[3], f[4], f[8], f[9], f[10], f[11], f[12])
                elif s:
                    print('    >> ' + s)
threading.Thread(target=reader, daemon=True).start()

def countdown(sec, text):
    for left in range(sec, 0, -1):
        print('\r  %-40s %3d s   | %s' % (text, left, state['last'][:70]), end='', flush=True)
        time.sleep(1)
    print()

def key(ch, what):
    p.write(ch.encode()); p.flush()
    print('\n  [program sent "%s"]  %s' % (ch, what))

def big(msg):
    print('\n' + '=' * 70 + '\n  ' + msg + '\n' + '=' * 70)

print('log file:', logpath)
print('\n這個視窗會告訴你什麼時候拔 / 插 SDA；f 和 g 由程式自己送，你不用按鍵盤。')
input('\n準備好了（手放在 SDA 線旁邊）就按 Enter 開始... ')

big('重開板子（程式用 USB 的 RTS 送 reset，等於按 RST）')
p.rts = True; time.sleep(0.1); p.rts = False
countdown(4, '等板子開機')

big('NAIVE · 1/5  什麼都不要碰')
countdown(20, '不要碰')
big('NAIVE · 2/5  >>> 現在拔掉 SDA <<<')
countdown(10, 'SDA 拔掉中')
big('NAIVE · 3/5  >>> 把 SDA 插回去 <<<')
countdown(5, '插回去後等待')
key('f', 'freeze on')
countdown(5, '數值凍結中（不用做事）')
key('f', 'freeze off')
countdown(5, '等待')

key('g', 'switch to GUARDED')
big('GUARDED · 1/5  什麼都不要碰')
countdown(20, '不要碰')
big('GUARDED · 2/5  >>> 現在拔掉 SDA <<<')
countdown(10, 'SDA 拔掉中')
big('GUARDED · 3/5  >>> 把 SDA 插回去 <<<')
countdown(5, '插回去後等待')
key('f', 'freeze on')
countdown(5, '數值凍結中（不用做事）')
key('f', 'freeze off')
countdown(5, '等待')

stop = True; time.sleep(0.3); p.close(); logf.close()
big('完成！可以關掉這個視窗，回去跟 Claude 說「好了」')
print('log file:', logpath)
input('\n按 Enter 關閉... ')
