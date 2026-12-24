# Guided W16 Part B runner: owns COM7, logs every byte, sends h / H / c / g itself and waits
# for the board's own lines (crash counter cleared, SAFE, BOOT) instead of fixed delays.
# The person only pulls and pushes SDA in B3.
import serial, threading, time, datetime, os

PORT = 'COM7'
LOGDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
os.makedirs(LOGDIR, exist_ok=True)
logpath = os.path.join(LOGDIR, 'guided-partB-' + datetime.datetime.now().strftime('%y%m%d-%H%M%S') + '.log')

p = serial.Serial()
p.port = PORT; p.baudrate = 115200; p.timeout = 0.05; p.dtr = False; p.rts = False
p.open()
logf = open(logpath, 'wb')
lines = []          # every decoded non-D line, with arrival time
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
                        state['last'] = 'seq=%s age_ms=%s i2c_err=%s  %s,%s %s' % (f[3], f[4], f[8], f[10], f[11], f[12])
                elif s:
                    lines.append((time.time(), s))
                    print('    >> ' + s[:110])
threading.Thread(target=reader, daemon=True).start()

def wait_for(text, timeout, since):
    t0 = time.time()
    while time.time() - t0 < timeout:
        for t, s in lines:
            if t >= since and text in s:
                return s
        time.sleep(0.1)
    return None

def countdown(sec, text):
    for left in range(sec, 0, -1):
        print('\r  %-36s %3d s   | %s' % (text, left, state['last'][:70]), end='', flush=True)
        time.sleep(1)
    print()

def key(ch, what):
    t = time.time(); p.write(ch.encode()); p.flush()
    print('\n  [program sent "%s"]  %s' % (ch, what)); return t

def big(msg):
    print('\n' + '=' * 70 + '\n  ' + msg + '\n' + '=' * 70)

print('log file:', logpath)
print('\n這次幾乎全自動：程式會自己送 h、H、c、g。只有 B3 要你拔 / 插 SDA，到時會有大字提示。')
input('\n準備好就按 Enter 開始... ')
countdown(3, '先記錄幾秒正常輸出')

big('B1 · 一次當機：送 h，等 watchdog 重開，再等 crash counter 歸零（約 15 秒）')
t = key('h', 'hang once')
print('  BOOT line:', wait_for('BOOT,', 20, t))
print('  counter  :', wait_for('crash counter -> 0', 20, t))
countdown(2, '等待')

big('B2 · 重開迴圈：送 H，看 BOOT 一直重來直到 SAFE（約 20-30 秒）')
t = key('H', 'hang at every boot')
safe = wait_for('SAFE,', 60, t)
print('  first SAFE:', safe)
countdown(4, 'SAFE 模式中')
t = key('c', 'clear and restart')
print('  BOOT line:', wait_for('BOOT,', 10, t))
countdown(5, '等 D 行回來')

big('B3 · watchdog 看不到的故障：送 g（GUARDED）')
key('g', 'GUARDED')
countdown(5, '不要碰')
big('B3  >>> 現在拔掉 SDA <<<')
countdown(10, 'SDA 拔掉中')
big('B3  >>> 把 SDA 插回去 <<<')
countdown(6, '插回去後等待')

stop = True; time.sleep(0.3); p.close(); logf.close()
big('完成！可以關掉這個視窗，回去跟 Claude 說「好了」')
print('log file:', logpath)
input('\n按 Enter 關閉... ')
