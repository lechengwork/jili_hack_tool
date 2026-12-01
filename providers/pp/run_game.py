#!/usr/bin/env python3
"""PP catalogue only. No game launch, login, capture or betting endpoints."""
import argparse
import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, urlencode

ROOT = Path(__file__).resolve().parent
FILES = {'/': ('index.html', 'text/html; charset=utf-8'),
         '/index.html': ('index.html', 'text/html; charset=utf-8'),
         '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
         '/style.css': ('style.css', 'text/css; charset=utf-8'),
         '/api/games': ('games.json', 'application/json; charset=utf-8'),
         '/api/meta': ('catalog_meta.json', 'application/json; charset=utf-8')}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path == '/api/progress':
            progress = {}
            for path in (ROOT / 'games').glob('*/capture_validation.json'):
                report = json.loads(path.read_text())
                replay_path = path.parent / 'replay_validation.json'
                validation = json.loads(replay_path.read_text()) if replay_path.exists() else {}
                progress[path.parent.name] = {'rounds':report['rounds'], 'errors':len(report['errors']),
                    'replay_verified':validation.get('browser_verified',False),
                    'replay_url':'http://127.0.0.1:9094/game' if path.parent.name == 'ar1limboplus' else None}
            data = json.dumps(progress).encode()
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            self.wfile.write(data)
            return
        item = FILES.get(urlsplit(self.path).path)
        if item is None:
            self.send_error(404)
            return
        data = (ROOT / item[0]).read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', item[1])
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(data)


def main():
    parser = argparse.ArgumentParser(description='PP 遊戲清單（不啟動遊戲或抓包）')
    parser.add_argument('query', nargs='?', default='', help='中英文名稱、PP code 或平台 ID')
    parser.add_argument('--list', action='store_true', help='在終端列出清單')
    parser.add_argument('--port', type=int, default=9091)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    if args.list:
        games = json.loads((ROOT / 'games.json').read_text(encoding='utf-8'))
        q = args.query.casefold()
        matches = [g for g in games if q in ' '.join(str(g[k]) for k in ['name', 'name_en', 'code', 'platform_id']).casefold()]
        for g in matches:
            print(f'{g["platform_id"]}  {g["code"]:25}  {g["name"]} / {g["name_en"]}' + (' [停用]' if not g['enabled'] else ''))
        print(f'共 {len(matches)} / {len(games)} 筆；此命令只列清單，不啟動遊戲')
        return
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    url = f'http://127.0.0.1:{server.server_port}/'
    if args.query:
        url += '?' + urlencode({'q': args.query})
    print(f'PP 遊戲清單 → {url}', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
