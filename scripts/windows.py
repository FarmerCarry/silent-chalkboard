"""What is different on Windows. studio.py loads this there, and only there, before anything else, so that the rest of the studio can stay as it is on Linux:
text is UTF-8 everywhere, whatever ends the studio also ends what it has started, a link may be a copy, and chalk.cpp gets the compiler that Windows lacks."""
import ctypes, hashlib, os, re, shutil, subprocess as sp, sys, time, urllib.request, zipfile
KIT = 'https://github.com/skeeto/w64devkit/releases/download/v1.23.0/w64devkit-1.23.0.zip'; SHA = '5c7dce6762be3e0dba648a9317790444c0e2f1ef3e677315c115727d7a549539'         # GCC 14.1 in a folder: nothing to install, no administrator
PARTS = re.compile(r'w64devkit/(bin/(g\+\+|as|ld)\.exe|lib/.+|libexec/(?!.*/cc1\.exe).+|x86_64-w64-mingw32/(include/.+|lib/(?!lib).+|lib/lib(mingw32|mingwthrd|mingwex|moldname|msvcrt|kernel32|user32|shell32|advapi32|pthread|winpthread|m)\.a))')      # what the engine needs of it: 143 of 322 MB

def go_on(args):
    """carry on as another program and hand its result back; the real os.execv would give the prompt back at once"""
    sys.stdout.flush(); sys.exit(sp.run([str(a) for a in args]).returncode)
def bind():
    """a job object: when this program ends, in whatever way, Windows ends everything it has started. An engine left behind would go on filming and hold the files"""
    k, P = ctypes.WinDLL('kernel32'), ctypes.c_void_p; k.CreateJobObjectW.restype = k.GetCurrentProcess.restype = P; job, rule = P(k.CreateJobObjectW(None, None)), (ctypes.c_char*144)(); rule[16:20] = (0x2000).to_bytes(4, 'little'); k.SetInformationJobObject(job, 9, rule, 144) and k.AssignProcessToJobObject(job, P(k.GetCurrentProcess()))
def link(a, b, *_, hard=os.link):
    """a second name for a file. Real links need rights that not everybody has, and some disks know none: then it is a copy"""
    try: hard(a, b)
    except FileExistsError: raise
    except OSError: shutil.copy2(a, b)
def replace(a, b, *_, move=os.replace):
    """a virus scanner opens new files for a moment; wait for it, up to six seconds"""
    for i in range(60):
        try: return move(a, b)
        except PermissionError:
            if i == 59: raise
            time.sleep(.1)
bind(); os.environ.setdefault('OMP_WAIT_POLICY', 'passive')          # a thread of the engine with nothing to do sleeps, so that ffmpeg gets the processor
if not sys.flags.utf8_mode: os.environ['PYTHONUTF8'] = '1'; go_on([sys.executable, *sys.argv])          # the first start: once more, now with UTF-8 for every file and every pipe
os.link = os.symlink = link; os.replace = replace; os.execv = lambda py, args: (os.environ.update(CHALK_HERE='1'), go_on(args))          # the studio changes to its own Python only once

def compiler(home):
    """the portable compiler, fetched once into the data folder, and only if it is byte for byte the one this was tested with"""
    kit = os.path.join(home, 'compiler')
    if os.path.exists(kit): return kit
    print('fetching a C++ compiler (77 MB, once)', flush=True); new = f'{kit}-{os.getpid()}'; shutil.rmtree(new, ignore_errors=True); os.makedirs(new); z = os.path.join(new, 'kit.zip')
    try:
        if shutil.which('curl'): sp.run(['curl', '-fsSL', '--retry', '4', '--retry-delay', '2', '-o', z, KIT], check=True, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors='replace')
        else: urllib.request.urlretrieve(KIT, z)
    except (OSError, sp.CalledProcessError) as e: shutil.rmtree(new, ignore_errors=True); sys.exit(f'Could not download {KIT}\n{str(getattr(e, "output", "") or e)[-400:]}\nThe files come from github.com and release-assets.githubusercontent.com. Without them, put a ready chalk.exe into {home}')
    with open(z, 'rb') as f: good = hashlib.sha256(f.read()).hexdigest() == SHA
    if not good: shutil.rmtree(new, ignore_errors=True); sys.exit(f'{KIT} is not the file this skill was tested with, so it was thrown away')
    with zipfile.ZipFile(z) as Z: [Z.extract(n, new) for n in Z.namelist() if PARTS.fullmatch(n)]
    try: os.replace(os.path.join(new, 'w64devkit'), kit)
    except OSError:
        if not os.path.exists(kit): raise                                                                # else another studio was faster
    shutil.rmtree(new, ignore_errors=True); return kit
def engine(src, home):
    """chalk.cpp, compiled once for this processor. A ready chalk.exe lying in the data folder is taken for it instead"""
    with open(src, 'rb') as f: exe = os.path.join(home, f'chalk-{hashlib.sha1(f.read()).hexdigest()[:10]}.exe')
    if os.path.exists(exe): return exe
    os.makedirs(home, exist_ok=True); ready, new = os.path.join(home, 'chalk.exe'), f'{exe[:-4]}-{os.getpid()}.exe'
    if os.path.exists(ready): os.replace(ready, exe); return exe
    kit = compiler(home); r = sp.run([os.path.join(kit, 'bin', 'g++.exe'), f'-B{kit}/bin/', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-static', '-s', '-w', '-Wa,-muse-unaligned-vector-move', src, '-o', new], stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors='replace')          # the last option: GCC on Windows takes the stack for better aligned than it is, and AVX code crashes there
    if r.returncode: sys.exit(f'stopped: chalk.cpp does not compile\n{r.stdout[-3000:]}')
    try: said = sp.run([new], capture_output=True, text=True, errors='replace').stderr
    except OSError as e: said = str(e)
    if 'usage' not in said: sys.exit(f'stopped: Windows does not run the freshly compiled engine, {new}\n{said[-600:]}\nIf a virus scanner took it away, allow this folder there: {home}')
    os.replace(new, exe); return exe
