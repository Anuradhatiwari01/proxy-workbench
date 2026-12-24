"""Many local exchanges with the time of each phase. Every pair runs in its own network of the kernel."""
import faulthandler, json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(os.environ['REPO']); sys.path.insert(0, str(ROOT))
from proxy_workbench.vpn.devices import bundle_linux as linux, bundle_loopback as loop
from contextlib import contextmanager

if sys.argv[1] == 'one':
    kind, protocol, server, client = sys.argv[2:]
    linux._isolate(loopback=True)
    loop._TIMEOUT = 40
    marks, start = [], time.monotonic()
    def mark(name): marks.append([name, round(time.monotonic() - start, 2)])
    run, exchange = loop._run, loop._exchange
    @contextmanager
    def timed(*a, **k):
        with run(*a, **k) as child:
            mark('up ' + a[1]); yield child
    tunnel = loop.mac._tunnel
    @contextmanager
    def tun(*a, **k):
        mark('connected')
        with tunnel(*a, **k) as t: mark('tunnel'); yield t
    loop._run, loop.mac._tunnel = timed, tun
    error = None
    try: loop._pair(kind, protocol, Path(server), Path(client)); mark('done')
    except BaseException as e: error = f'{type(e).__name__} {getattr(e, "code", "")} {e}'; mark('failed')
    print(json.dumps(dict(marks=marks, error=error))); raise SystemExit
import shutil, tempfile
mihomo, sing, count, load = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
burn = [subprocess.Popen([sys.executable, '-c', 'while True: pass']) for _ in range(load)]
slow, all_ = [], []
end = time.monotonic() + 500
for n in range(count):
    if time.monotonic() > end: break
    kind, protocol = [('sing-box', 'socks5'), ('clash', 'https'), ('sing-box', 'http'), ('clash', 'http')][n % 4]
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        shutil.copy(mihomo, a + '/client'); shutil.copy(sing if kind == 'sing-box' else mihomo, b + '/client')
        for d in (a, b): os.chmod(d + '/client', 0o500)
        t = time.monotonic()
        r = subprocess.run([sys.executable, __file__, 'one', kind, protocol, a, b], cwd=b, capture_output=True, text=True, start_new_session=True)
        row = json.loads(r.stdout) if r.stdout else dict(marks=[], error=r.stderr[-300:])
        total = round(time.monotonic() - t, 2); all_.append(total)
        again = sum(m[0] == 'connected' for m in row['marks']) - 1
        again_total = globals().get('again_total', 0) + (again > 0)
        if total > 3 or row['error'] or again > 0: print(n, kind, protocol, total, row, flush=True)
for b in burn: b.kill()
all_.sort(); print('asked again', again_total, 'load', load, 'runs', len(all_), 'median', all_[len(all_) // 2], '95%', all_[int(len(all_) * .95)], 'max', all_[-1])
