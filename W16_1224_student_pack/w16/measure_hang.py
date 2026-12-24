# Measure, by the PC clock, the time from sending 'h' to the task-watchdog panic text and to the BOOT line.
import serial, time, datetime, os
logdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs')
path = os.path.join(logdir, 'measure-hang-' + datetime.datetime.now().strftime('%y%m%d-%H%M%S') + '.log')
p = serial.Serial(); p.port='COM7'; p.baudrate=115200; p.timeout=0.02; p.dtr=False; p.rts=False; p.open()
f = open(path, 'wb'); buf=b''; t_evt=t_wdt=t_boot=None
end = time.time()+3
while time.time() < end:
    d = p.read(4096); f.write(d)
t0 = time.time(); p.write(b'h')
while time.time() - t0 < 15:
    d = p.read(4096)
    if not d: continue
    now = time.time(); f.write(d); buf += d
    while b'\n' in buf:
        line, buf = buf.split(b'\n', 1); s = line.decode('utf-8','replace')
        if t_evt is None and 'hang once' in s: t_evt = now
        if t_wdt is None and 'Task watchdog got triggered' in s: t_wdt = now
        if t_boot is None and s.startswith('BOOT,'): t_boot = now; print(s.strip())
    if t_boot and now - t_boot > 1: break
f.close(); p.close()
print('log:', path)
print('EVT hang once -> watchdog panic text: %.2f s' % (t_wdt - t_evt))
print('EVT hang once -> BOOT line:           %.2f s' % (t_boot - t_evt))