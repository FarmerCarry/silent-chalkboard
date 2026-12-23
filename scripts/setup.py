"""python studio.py setup: gets a machine ready. Python packages (only if they are missing), the chalk engine, the rooms.
Free, no account, no key. Safe to run again: whatever is finished is kept. Everything lands in ~/.cache/silent-chalkboard (or SILENT_CHALK_HOME)."""
import os, sys, shutil, subprocess as sp, platform, time, hashlib
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); HOME = os.environ.get('SILENT_CHALK_HOME', os.path.expanduser('~/.cache/silent-chalkboard')); ROOMS = os.path.join(H, '..', 'assets', 'rooms'); BIN, EXE = ('Scripts', '.exe') if os.name == 'nt' else ('bin', '')
TESTED = 'numpy==2.5.5 scipy==1.18.1 pillow==13.0.0'.split()     # the versions the examples were made with
t0 = time.time()
def say(*a): print(f'{time.time()-t0:5.0f} s ', *a, flush=True)
def run(cmd, **k):
    r = sp.run([str(c) for c in cmd], stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors='replace', **k)
    if r.returncode: raise RuntimeError(f'{" ".join(map(str, cmd))[:160]}\n{r.stdout[-1800:]}')
    return r.stdout
def stamp(p):
    """a short name for what a file, or a folder, holds"""
    h = hashlib.sha1(); [h.update(open(q, 'rb').read()) for q in ([p] if os.path.isfile(p) else [os.path.join(p, f) for f in sorted(os.listdir(p)) if f != 'room.txt'])]; return h.hexdigest()[:12]
def made(d, name, source, job):
    """make the folder d once, and again when a newer version of the skill brings another source"""
    n, note = stamp(source), os.path.join(d, 'made-from.txt')
    if os.path.exists(note) and open(note).read() == n: return say(f'{name}: already here')
    new = d+'.new'; shutil.rmtree(new, ignore_errors=True); run([python(), *job, new]); open(os.path.join(new, 'made-from.txt'), 'w').write(n); shutil.rmtree(d, ignore_errors=True); os.replace(new, d); say(f'{name}: ready')
def python():
    """the Python the studio works with: written down here by setup"""
    p = os.path.join(HOME, 'python.txt'); return open(p).read().strip() if os.path.exists(p) else None
def fits(py):
    test = 'import numpy, scipy, scipy.signal, PIL; v = lambda m: tuple(int(x) for x in m.__version__.split(".")[:2]); assert v(numpy) >= (1, 22) and v(scipy) >= (1, 8) and v(PIL) >= (9, 0)'
    return bool(py) and os.path.exists(py) and sp.run([py, '-c', test], capture_output=True).returncode == 0
def uv():
    """uv installs quickly and brings a fitting Python along. Where it is missing, it comes from PyPI into a folder of its own"""
    d = os.path.join(HOME, 'uv'); own = os.path.join(d, BIN, 'uv'+EXE)
    if shutil.which('uv'): return 'uv'
    if not os.path.exists(own):
        get = ['-m', 'pip', 'install', '--quiet', '--disable-pip-version-check']
        try: run([sys.executable, '-m', 'venv', d]); run([os.path.join(d, BIN, 'python'+EXE), *get, 'uv'])
        except RuntimeError as e:                                        # some systems leave venv out
            shutil.rmtree(d, ignore_errors=True)
            try: run([sys.executable, *get, '--target', d, 'uv'])
            except RuntimeError: raise RuntimeError(f'Could not install packages: this Python has neither numpy, scipy and pillow nor a working venv or pip.\n{str(e)[-500:]}')
    return own
def packages():
    if fits(python()) and shutil.which('ffmpeg'): return say('packages: already here')
    if fits(sys.executable) and shutil.which('ffmpeg'): py = sys.executable          # nothing to install
    else:
        v = os.path.join(HOME, 'venv'); py = os.path.join(v, BIN, 'python'+EXE); shutil.rmtree(v, ignore_errors=True); extra = [] if shutil.which('ffmpeg') else ['imageio-ffmpeg']; u = uv()
        try: run([u, 'venv', '--quiet', '--python', '3.12', v]); run([u, 'pip', 'install', '--quiet', '--python', py, *TESTED, *extra])
        except RuntimeError:                                             # no Python 3.12 to be had, or other versions fit better here
            shutil.rmtree(v, ignore_errors=True); run([u, 'venv', '--quiet', v]); run([u, 'pip', 'install', '--quiet', '--python', py, *[p.split('==')[0] for p in TESTED], *extra])
        if not fits(py): raise RuntimeError('The Python packages were installed but do not work.')
    if not shutil.which('ffmpeg'):                                       # the film is joined with ffmpeg; one comes with the packages
        os.makedirs(os.path.join(HOME, 'bin'), exist_ok=True); p = os.path.join(HOME, 'bin', 'ffmpeg'+EXE); os.path.lexists(p) and os.remove(p); os.symlink(run([py, '-c', 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())']).strip().splitlines()[-1], p)
    open(os.path.join(HOME, 'python.txt'), 'w').write(py); say('packages: ready')
def surface(): made(os.path.join(HOME, 'board'), 'board', f'{H}/room/board.py', [f'{H}/room/board.py'])
def room(name): src = os.path.join(ROOMS, name); made(os.path.join(HOME, 'rooms', name), f'room {name}', src, [f'{H}/room/unpack.py', src])
def engine(): sys.modules['__main__'].engine(); say('chalk engine: ready')
def main():
    if sys.platform not in ('linux', 'win32') or platform.machine() not in ('x86_64', 'AMD64'): sys.exit(f'The chalk engine needs Linux or Windows on an Intel or AMD processor; this is {sys.platform} on {platform.machine()}. Use a cloud session of Claude Code, or a Linux container.')
    if os.name != 'nt' and not shutil.which('g++'): sys.exit('A C++ compiler is missing. Install one first, for example:  apt-get install -y g++')
    os.makedirs(HOME, exist_ok=True); free = shutil.disk_usage(HOME).free/1e9
    if free < 1.5: sys.exit(f'Setup needs about 1.5 GB of free disk, only {free:.1f} GB is left.')
    say('setting up in', HOME); bad = []
    with ThreadPoolExecutor(3) as X:
        jobs = [X.submit(engine), X.submit(packages)]
        try: jobs[1].result(); jobs += [X.submit(surface)]+[X.submit(room, n) for n in sorted(os.listdir(ROOMS))]
        except Exception as e: bad.append(str(e))
        for j in jobs:
            try: j.result()
            except Exception as e: str(e) in bad or bad.append(str(e))
    if bad: sys.exit('\nstopped:\n'+'\n\n'.join(bad))
    say(f'ready. Try:  python{"" if os.name == "nt" else "3"} "{os.path.join(H, "studio.py")}" check "{os.path.join(os.path.dirname(H), "examples", "gravity.py")}"')
