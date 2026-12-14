"""Fetch the CC0 instrument recordings used by the score. Only needed for rebuilding."""
import concurrent.futures as cf
import json
import subprocess
import sys
import urllib.parse
from pathlib import Path

BASE = 'https://raw.githubusercontent.com/sgossner/VSCO-2-CE/440300901dfe9275fd84e0b7763af1f8443ae62e/'
CACHE = Path(sys.argv[1])
CACHE.mkdir(exist_ok=True, parents=True)
samples = json.loads(Path(__file__).with_name("samples.json").read_text())

def fetch(entry):
    name, path = entry
    dest = CACHE / (name+'.wav')
    if not dest.exists():
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','45',BASE+urllib.parse.quote(path),'-o',str(dest)+'.part'],check=True)
        Path(str(dest)+'.part').replace(dest)

with cf.ThreadPoolExecutor(6) as pool:
    list(pool.map(fetch, samples.items()))
print('Ready:', len(samples), 'recordings')
