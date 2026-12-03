import os, sys, json, time, threading, subprocess, shutil, secrets, re, platform, importlib.util
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'images'; OUT.mkdir(exist_ok=True)
LOCK = threading.Lock(); JOB = None
PORT = int(os.environ.get('PORT', '8791'))
WINDOWS = os.name == 'nt'
PREPARAR = 'preparar.bat' if WINDOWS else 'preparar.sh'
# Mac Apple Silicon: MFLUX/MLX (Q4, rapido). Windows y Linux: PyTorch + diffusers (CUDA o CPU).
APPLE_SILICON = sys.platform == 'darwin' and platform.machine() == 'arm64'
MOTOR = os.environ.get('DREAMLITE_MOTOR') or ('mlx' if APPLE_SILICON else 'torch')
if MOTOR == 'mlx':
    MODEL = ROOT / 'models' / 'dreamlite-mobile-q4'
    CLI = os.environ.get('DREAMLITE_CLI') or shutil.which('mflux-generate-dreamlite') or str(Path.home()/'.local/bin/mflux-generate-dreamlite')
else:
    MODEL = ROOT / 'models' / 'dreamlite-mobile-diffusers'
    CLI = os.environ.get('DREAMLITE_CLI') or str(ROOT / 'motor_torch.py')
_LISTO = False

def listo():
    global _LISTO
    if not _LISTO:
        if MOTOR == 'mlx': _LISTO = MODEL.is_dir() and Path(CLI).is_file()
        else: _LISTO = (MODEL/'model_index.json').is_file() and all(importlib.util.find_spec(m) for m in ('torch', 'diffusers', 'transformers'))
    return _LISTO

def comando(prompt, seed, size, path):
    if MOTOR == 'mlx':
        return [CLI, '--model', str(MODEL), '--base-model', 'dreamlite-mobile', '--prompt', prompt, '--seed', str(seed), '--width', str(size), '--height', str(size), '--steps', '4', '--compute-precision', 'float16', '--output', str(path)]
    return [sys.executable, CLI, '--model', str(MODEL), '--prompt', prompt, '--seed', str(seed), '--width', str(size), '--height', str(size), '--steps', '4', '--output', str(path)]

def run(job, prompt, seed, size):
    path = OUT / (job['id'] + '.png')
    args = comando(prompt, seed, size, path)
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1', PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
    try:
        with subprocess.Popen(args, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1) as p:
            for line in p.stdout:
                line = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', line).strip()
                if line:
                    with LOCK: job['log'] = (job['log'] + [line])[-12:]
            code = p.wait()
        with LOCK:
            if code or not path.is_file():
                job.update(state='error', error=f'El motor termino con codigo {code}. Revisa el registro y ejecuta {PREPARAR} si faltan pesos.')
            else: job.update(state='done', image='/images/'+path.name)
    except Exception as e:
        with LOCK: job.update(state='error', error=str(e))
    finally:
        with LOCK: job['elapsed'] = round(time.monotonic()-job['start'], 1)

class Handler(BaseHTTPRequestHandler):
    def send_data(self, data, typ, status=200):
        self.send_response(status); self.send_header('Content-Type', typ); self.send_header('Content-Length', str(len(data))); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(data)
    def reply(self, obj, status=200): self.send_data(json.dumps(obj, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status)
    def do_GET(self):
        route = urlsplit(self.path).path
        if route == '/': return self.send_data((ROOT/'index.html').read_bytes(), 'text/html; charset=utf-8')
        if route == '/api/status':
            with LOCK:
                j = dict(JOB) if JOB else None
                if j and j['state']=='running': j['elapsed']=round(time.monotonic()-j['start'],1)
            return self.reply({'ready':listo(), 'motor':MOTOR, 'preparar':PREPARAR, 'job':j})
        if re.fullmatch(r'/images/[a-f0-9]{24}\.png',route):
            f=OUT/route.split('/')[-1]
            if f.is_file(): return self.send_data(f.read_bytes(),'image/png')
        return self.reply({'error':'No encontrado'},404)
    def do_POST(self):
        global JOB
        if self.path != '/api/generate': return self.reply({'error':'No encontrado'},404)
        if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}') or self.headers.get('Content-Type','').split(';')[0]!='application/json': return self.reply({'error':'Origen no permitido'},403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=12000: raise ValueError('Solicitud invalida')
            d=json.loads(self.rfile.read(n)); prompt=d['prompt'].strip(); seed=int(d['seed']); size=int(d['size'])
            if not 0<len(prompt)<=2000 or not 0<=seed<=2147483647 or size not in (512,768,1024): raise ValueError('Parametros invalidos')
        except Exception as e: return self.reply({'error':str(e)},400)
        if not listo(): return self.reply({'error':f'Ejecuta {PREPARAR} primero.'},503)
        with LOCK:
            if JOB and JOB['state']=='running': return self.reply({'error':'Ya hay una generacion en curso.'},409)
            JOB={'id':secrets.token_hex(12),'state':'running','start':time.monotonic(),'elapsed':0,'log':[],'seed':seed,'size':size}; job=JOB
        threading.Thread(target=run,args=(job,prompt,seed,size),daemon=True).start()
        return self.reply({'id':job['id']},202)

if __name__=='__main__':
    print(f'DreamLite local ({MOTOR}): http://127.0.0.1:{PORT}',flush=True)
    if not listo(): print(f'Faltan el motor o los pesos: ejecuta {PREPARAR}.',flush=True)
    ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
