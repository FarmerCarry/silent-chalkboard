#!/usr/bin/env python3
"""Silent chalkboard studio: one clip file in, one finished video out. No voice, only chalk.

  python studio.py setup              once per machine: chalk engine and rooms (about a minute, free)
  python studio.py check clip.py      timing, spelling, layout, and a storyboard picture. Look at it before anything else
                                      with --at 5,12.5 larger pictures of those moments instead
  python studio.py draft clip.py      the whole clip with sound, half size, 30 pictures a second (one to two minutes)
  python studio.py film  clip.py      1920 x 1080, 60 pictures a second (four to five minutes on four processor cores; in the hall about twelve for each minute of film)

Options: --room day|night|hall   --out FOLDER (else: Chalk clips)   --fps30 (half the time)
A film is made in pieces of five seconds that are kept. The same command goes on after a stop, and after a change only the pieces from that place on are filmed again."""
import sys, os; sys.dont_write_bytecode = True; os.environ['PYTHONDONTWRITEBYTECODE'] = '1'          # the skill's folder stays as it is
if os.name == 'nt': sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import windows          # UTF-8 everywhere; os.execv, os.symlink and os.replace do there what they do here; the compiler
import json, subprocess as sp, hashlib, time, argparse, shutil, importlib.util, re, traceback
H = os.path.dirname(os.path.abspath(__file__)); HOME = os.environ.get('SILENT_CHALK_HOME', os.path.expanduser('~/.cache/silent-chalkboard')); ROOMS = os.path.join(H, '..', 'assets', 'rooms'); PIECE = 300; t0 = time.time(); os.environ['PATH'] += os.pathsep+os.path.join(HOME, 'bin')           # setup puts ffmpeg there if the machine has none
def run(cmd, show=False, **k):
    r = sp.run([str(c) for c in cmd], stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors='replace', **k)
    if r.returncode: print(r.stdout[-3000:]); sys.exit(f'stopped: {os.path.basename(str(cmd[0]))} {os.path.basename(str(cmd[1]))} failed')
    if show and r.stdout.strip(): print(r.stdout.strip(), flush=True)
    return r.stdout.strip()
def engine():
    if os.name == 'nt': return windows.engine(f'{H}/engine/chalk.cpp', HOME)
    src = f'{H}/engine/chalk.cpp'; exe = os.path.join(HOME, 'chalk-'+hashlib.sha1(open(src, 'rb').read()).hexdigest()[:10])
    if not os.path.exists(exe): os.makedirs(HOME, exist_ok=True); new = f'{exe}.{os.getpid()}'; run(['g++', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-w', src, '-o', new]); os.replace(new, exe)
    return exe
def room(name):
    """the unfolded room, with the board's surface and its settings beside it. Other clips may be reading them at this moment, so a file is only ever replaced whole"""
    d = os.path.join(HOME, 'rooms', name)
    def put(p, here, make): here or (make(f'{p}.{os.getpid()}'), os.replace(f'{p}.{os.getpid()}', p))
    for f in ('surface', 'micro', 'noise', 'leaves'): p = os.path.join(d, f+'.bin'); put(p, os.path.lexists(p) and (os.name != 'nt' or os.stat(p).st_mtime == os.stat(os.path.join(HOME, 'board', f+'.bin')).st_mtime), lambda q: os.symlink(os.path.join(HOME, 'board', f+'.bin'), q))
    a, b = os.path.join(ROOMS, name, 'room.txt'), os.path.join(d, 'room.txt'); put(b, os.path.exists(b) and open(a, 'rb').read() == open(b, 'rb').read(), lambda q: shutil.copy(a, q)); return d
def clean(t): return re.sub(r' +', ' ', re.sub(r'[^\w\- ]', '', t.replace('%', ' percent').replace('&', ' and '))).strip() or 'clip'       # a name every computer accepts
clip = None
def write_down(o):
    """run the clip: every stroke, move and view, on one timeline"""
    sys.path[:0] = [os.path.join(H, 'chalk'), os.path.dirname(os.path.abspath(o.clip))]; global clip; import clip
    def told(e):
        w = [q for q in traceback.extract_tb(e.__traceback__) if os.path.abspath(q.filename) == os.path.abspath(o.clip)]
        if isinstance(e, SyntaxError): sys.exit(f'stopped in {os.path.basename(o.clip)}, line {e.lineno}:  {(e.text or "").strip()}\n  {e.msg}')
        if not w: raise e
        sys.exit(f'\nstopped in {os.path.basename(o.clip)}, line {w[-1].lineno}:  {w[-1].line}\n  {type(e).__name__}: {str(e).strip(chr(34))}')
    m = importlib.util.module_from_spec(importlib.util.spec_from_file_location('the_clip', o.clip))
    try: m.__spec__.loader.exec_module(m)
    except Exception as e: told(e)
    M = getattr(m, 'META', {}); o.room = o.room or M.get('room', 'day'); o.title = M.get('title', os.path.splitext(os.path.basename(o.clip))[0])
    if not hasattr(m, 'clip'): sys.exit(f'{os.path.basename(o.clip)} has no function  clip(L). examples/gravity.py shows the form')
    o.folder = os.path.join(os.path.abspath(o.out), clean(o.title)); os.makedirs(os.path.join(o.folder, 'work'), exist_ok=True); o.base = os.path.join(o.folder, 'work', o.room); o.name = os.path.join(o.folder, clean(o.title)+('' if o.room == M.get('room', 'day') else f' ({o.room})')); L = clip.Clip(o.room)
    try: m.clip(L)
    except Exception as e: told(e)
    if not L.rows: sys.exit('stopped: nothing is drawn in this clip')
    if not L.ended: L.finish()
    L.build(o.base, meta=dict(title=o.title)); J = json.load(open(o.base+'.json'))
    if L.problems: print('\n'.join(L.problems.values())); o.cmd != 'check' and sys.exit('stopped: correct these first')
    J['problems'] = list(L.problems.values()); return J
def report(J):
    """what happens when; the texts are printed exactly as they will stand on the board"""
    print(f"length {J['duration']:.1f} s   room {J['room']}"); R = [(a, f'writes {w!r}, done at {b:.1f}') for w, a, b in J['text']]+[(a, f"draws in {c}, {n} stroke{'s' if n > 1 else ''}, done at {b:.1f}   [{w}]") for c, n, a, b, w in J['drawn']]+[(a, f"{'> '+n} {'falls' if k == 'fall' else 'moves'}, until {b:.1f}   [{w}]") for a, b, n, k, w in J['moves']]+[(e['t'], f"the duster wipes the board, done at {e['t']+e['dur']:.1f}") for e in J['events'] if e['kind'] == 'wipe']+[(a, f'> the boards slide, until {b:.1f}   [{w}]') for a, b, w in J['boards']]
    for t, q in sorted(R): print(f'  {t:6.1f} s  {q}')
    C = J.get('chapters') or []; len(C) > 2 and print('chapters, if it goes to YouTube:  '+'  '.join(f"{int(t)//60}:{int(t)%60:02d} {name or f'board {k}'}" for t, k, name in C))
    busy = sorted([(e['t'], e['t']+e['dur']) for e in J['events'] if e['kind'] in ('stroke', 'wipe', 'slide', 'fall', 'blow')]+[(a, b) for a, b, _ in J['boards']]); end = 0; hall = bool(J['boards']) or J['room'] == 'hall'
    for a, b in busy:
        if a-end > 2.5: clip.warn(f'nothing happens between {end:.1f} and {a:.1f} s')
        end = max(end, b)
    if J['duration'] > 30 and not hall: print(f"NOTE: {J['duration']:.0f} seconds is long for a silent clip; 20 to 28 hold people best. Draw less, or draw faster (quick=1.5)")
def stills(o, frames, folder, scale):
    shutil.rmtree(folder, ignore_errors=True); os.makedirs(folder); run([engine(), room(o.room), o.base+'.bin', 'x', '--scale', scale, '--stills', ','.join(map(str, frames)), folder]); return [os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.endswith('.ppm')]
def moments(text, D):
    """'5,12.5' = these seconds; '20-24' = nine pictures from 20 to 24"""
    ts = set()
    for q in text.replace(' ', '').split(','):
        m = re.fullmatch(r'([\d.]+)(?:-([\d.]+))?', q)
        try: a, b = float(m[1]), float(m[2] or m[1])
        except (TypeError, ValueError): sys.exit(f'--at does not understand {q!r}. Give seconds (--at 5,12.5) or a stretch of time (--at 20-24)')
        ts |= {a+(b-a)*k/8 for k in range(9)} if b > a else {a}
    return sorted({round(min(t, D-.05), 2) for t in ts})
def storyboard(o, J):
    """the clip on one sheet: its first moment, every view just before the camera moves on, the middle of every move, every change of boards, the end"""
    from PIL import Image, ImageDraw
    D = J['duration']; n = int(D*60); ts = moments(o.at, D) if o.at else None
    if ts is None:
        ts = {.6, 2.4, D-1.2}|{b-.1 for a, b, *_ in J['shots'] if .6 < b < D-2}|{(a+b)/2 for a, b, *_ in J['moves']}|{b+.05 for _, a, b in J['text']}; ts = sorted(t for t in ts if t < D-1); keep = []
        for t in ts: (not keep or t-keep[-1] > .75) and keep.append(t)
        slides = [(a+b)/2 for a, b, _ in J['boards']]; most = 40-len(slides) if J.get('columns') else 12; keep = [t for t in keep if all(abs(t-q) > .75 for q in slides)]
        while len(keep) > most: d = [keep[i+1]-keep[i-1] for i in range(1, len(keep)-1)]; keep.pop(1+d.index(min(d)))
        ts = sorted(keep+slides)
    big = o.at and len(ts) < 5; P = stills(o, [max(0, min(n-2, int(t*60))) for t in ts], o.base+'-stills', .5 if big else .34); I = [(Image.open(p), t) for p, t in zip(P, ts)]; w, h = I[0][0].size; k = -(-len(I)//24); most = -(-len(I)//k); out = []
    for q in range(k):                                                     # a long film fills a second sheet
        part = I[q*most:(q+1)*most]; c = min(2 if big else 3 if len(part) < 13 else 4, len(part)); S = Image.new('RGB', (c*w, -(-len(part)//c)*h)); d = ImageDraw.Draw(S)
        for i, (im, t) in enumerate(part): S.paste(im, (i%c*w, i//c*h)); x, y = i%c*w+8, i//c*h+6; d.rectangle((x-4, y-3, x+38, y+14), fill=(0, 0, 0)); d.text((x, y), f'{t:.1f} s', fill=(255, 230, 120))
        out.append(o.base+('-moments' if o.at else '-storyboard')+(f'-{q+1}' if q else '')+'.jpg'); S.save(out[-1], quality=88)
    shutil.rmtree(o.base+'-stills'); print('moments:' if o.at else 'storyboard:', '  and  '.join(out))
def pieces(path, starts, n, look):
    """a name for every piece, made of all that can be seen up to its end: the hand, the camera, what moves and what draws itself"""
    import numpy as np
    b = open(path, 'rb').read(); nf, m = np.frombuffer(b, np.int32, 2); fps, rate = np.frombuffer(b, np.float32, 2, 8); p = 16; pen = b[p:p+m*48]; p += m*48; cam = b[p:p+nf*32]; p += nf*32; g = int(np.frombuffer(b, np.int32, 1, p)[0]); p += 4; T = [b[p+i*nf*32:p+(i+1)*nf*32] for i in range(g)]; p += g*nf*32; q = int(np.frombuffer(b, np.int32, 1, p)[0]); K = np.frombuffer(b, np.float32, q*13, p+4).reshape(q, 13); p += 4+q*52; P = int(np.frombuffer(b, np.int32, 1, p)[0]) if p < len(b) else 0; p += 4; S = [b[p:p+P*16], b[p+P*16+(P+1)*nf*4:]]; S += [b[p+P*16+i*nf*4:p+P*16+(i+1)*nf*4] for i in range(P+1)] if P else []; out = []
    for a in starts:
        e = min(int(nf), a+PIECE+2, n+2); h = look.copy(); h.update(pen[:(int(e/fps*rate)+2)*48]); h.update(cam[:e*32]); still = np.array([1, 0, 0, 1, 0, 0, 1, 0], np.float32).tobytes()*e
        for i, t in enumerate(T): t[:e*32] != still and h.update(bytes([i])+t[:e*32])                 # a thing that has not moved yet changes nothing
        h.update(K[K[:, 0] <= e/fps].tobytes()); P and (h.update(S[0]+S[1]), [h.update(q[:e*4]) for q in S[2:]]); h.update(str(min(PIECE, n-a)).encode()); out.append(h.hexdigest()[:16])
    return out
def film(o, J):
    from concurrent.futures import ThreadPoolExecutor
    d = o.cmd == 'draft'; scale, every = (.5, 2) if d else (1, 2 if o.fps30 else 1); R = room(o.room); wav = o.base+'.wav'
    n = int(round(J['duration']*60)); starts = list(range(0, n, PIECE)); look = hashlib.sha1(open(f'{R}/room.txt', 'rb').read()+open(f'{H}/engine/chalk.cpp', 'rb').read()+open(f'{H}/room/board.py', 'rb').read()+f'{scale} {every} {PIECE}'.encode()); keys = pieces(o.base+'.bin', starts, n, look)
    D = f'{o.base}-{o.cmd}-pieces'; keep = f'{D}/kept'; os.makedirs(keep, exist_ok=True); [os.remove(f'{D}/{f}') for f in os.listdir(D) if f.endswith('.mp4')]
    for a, k in zip(starts, keys): os.path.exists(f'{keep}/{k}.mp4') and os.link(f'{keep}/{k}.mp4', f'{D}/{a:06d}.mp4')
    def save(): [os.link(f'{D}/{a:06d}.mp4', f'{keep}/{k}.mp4') for a, k in zip(starts, keys) if os.path.exists(f'{D}/{a:06d}.mp4') and not os.path.exists(f'{keep}/{k}.mp4')]
    old = sum(os.path.exists(f'{D}/{a:06d}.mp4') for a in starts); old and print(f'{old} of {len(starts)} pieces are already filmed')
    with ThreadPoolExecutor(1) as X:
        snd = X.submit(sp.run, [sys.executable, f'{H}/engine/sound.py', o.base+'.bin', o.base+'.json', wav], stdout=sp.PIPE, stderr=sp.STDOUT, text=True)
        p = sp.Popen([engine(), R, o.base+'.bin', D, '--parts', str(PIECE), '--scale', str(scale), '--every', str(every), '--to', str(n), '--crf', '20' if d else '18'], stdout=sp.DEVNULL, stderr=open(f'{D}/log.txt', 'w')); k = -1
        while True:
            q = sum(os.path.exists(f'{D}/{i:06d}.mp4') for i in starts)
            if q != k: save(); k = q; print(f'picture: {k} of {len(starts)} pieces, {time.time()-t0:.0f} s', flush=True)
            if p.poll() is not None: break
            time.sleep(1)
        s = snd.result(); save()
    if s.returncode: print(s.stdout[-2000:]); sys.exit('stopped: the sound failed')
    if p.returncode or any(not os.path.exists(f'{D}/{i:06d}.mp4') for i in starts): print(open(f'{D}/log.txt').read()[-1500:]); sys.exit('stopped: the picture is not complete; run the same command again to go on')
    open(f'{D}/list.txt', 'w').write(''.join(f"file '{D}/{i:06d}.mp4'\n".replace(f"'{D}/", "'") for i in starts)); out = f'{o.name}{" (draft)" if d else ""}.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{D}/list.txt', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'apad=whole_dur={n/60}', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-metadata', f'title={o.title}', out])
    run(['ffmpeg', '-v', 'error', '-y', '-ss', max(0, n/60-1.2), '-i', out, '-frames:v', '1', '-update', '1', '-q:v', '2', f'{o.base}-last.jpg']); print(f'sound: {s.stdout.strip()}\nfinished: {out}  ({n/60:.0f} s of film in {time.time()-t0:.0f} s)\nlast picture, to read once more: {o.base}-last.jpg')
def main():
    A = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); A.add_argument('cmd', choices='setup check draft film'.split()); A.add_argument('clip', nargs='?'); A.add_argument('--room', choices=sorted(os.listdir(ROOMS))); A.add_argument('--out', default='Chalk clips'); A.add_argument('--at'); A.add_argument('--fps30', action='store_true'); o = A.parse_args(); sys.path.insert(0, H); import setup
    if o.cmd == 'setup': return setup.main()
    py = setup.python()
    if not py or not os.path.exists(os.path.join(HOME, 'board')) or not os.path.exists(os.path.join(HOME, 'rooms', o.room or 'day', 'gobo.f32')): sys.exit(f'The studio is not set up on this machine yet. Run:  python{"" if os.name == "nt" else "3"} "{os.path.abspath(__file__)}" setup')
    if os.path.realpath(sys.prefix) != os.path.realpath(os.path.dirname(os.path.dirname(py))) and not os.environ.get('SILENT_CHALK_IN'): os.environ['SILENT_CHALK_IN'] = '1'; os.execv(py, [py, os.path.abspath(__file__)]+sys.argv[1:])     # carry on with the Python that setup chose
    if not o.clip: sys.exit(f'Which clip? Give the path of a clip file, for example {os.path.join(os.path.dirname(H), "examples", "gravity.py")}')
    if not os.path.isfile(o.clip): sys.exit(f'There is no file {o.clip!r} here ({os.getcwd()})')
    if not os.path.isabs(o.out) and os.path.normcase(os.path.realpath(o.out)).startswith(os.path.normcase(os.path.dirname(H)+os.sep)): o.out = os.path.join(os.path.expanduser('~'), o.out)      # never inside the skill
    if o.cmd == 'check': sys.path.insert(0, os.path.join(H, 'chalk')); import moves; moves.Remarks()
    J = write_down(o); report(J)
    if o.cmd != 'check': return film(o, J)
    if not clip.WARN+list(J['problems']): print('no problems found; now look at the storyboard')
    storyboard(o, J)
if __name__ == '__main__': main()
