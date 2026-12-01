#!/usr/bin/env python3
"""Local-only replay dispatcher. No option starts an official demo capture."""
import argparse,runpy,sys
from pathlib import Path
p=argparse.ArgumentParser(add_help=False);p.add_argument('--game',choices=['megablock','chicken-road-new-year','chicken-road'],default='megablock');a,rest=p.parse_known_args();sys.argv=[sys.argv[0]]+rest
root=Path(__file__).resolve().parent/'games'/a.game;sys.path.insert(0,str(root));runpy.run_path(str(root/'mock_server.py'),run_name='__main__')
