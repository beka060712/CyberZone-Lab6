"""Local-only Waitress server used for reproducible lab measurements."""
import argparse
import sys
from pathlib import Path
from waitress import serve

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from cyberzone import create_app

parser = argparse.ArgumentParser()
parser.add_argument('--port',type=int,default=5088)
parser.add_argument('--database',default=str(ROOT/'instance/lab8.sqlite3'))
args = parser.parse_args()
app = create_app({'DATABASE_PATH':args.database,'LOG_DIR':ROOT/'instance/lab8-logs'})
serve(app,host='127.0.0.1',port=args.port,threads=32)
