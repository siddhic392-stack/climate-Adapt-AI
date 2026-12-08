import sys,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
if not (root/'data/processed/daily.csv').exists():
    subprocess.run([sys.executable,str(root/'scripts/fetch_data.py')],check=True,cwd=root)
if not (root/'frontend/dist/index.html').exists():
    raise SystemExit('React build missing. In frontend/, run npm ci followed by npm run build.')
if not (root/'models/forecast/districts.json').exists():
    subprocess.run([sys.executable,str(root/'scripts/train_forecasts.py')],check=True,cwd=root)
print('Open http://127.0.0.1:5000 (or your configured PORT). Press Ctrl+C to stop.',flush=True)
try:
    subprocess.run([sys.executable,str(root/'app.py')],check=True,cwd=root)
except KeyboardInterrupt:
    pass
