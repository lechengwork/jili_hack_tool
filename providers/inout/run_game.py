#!/usr/bin/env python3
"""Local INOUT catalogue; selecting a row never launches or captures a demo."""
import argparse,json,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
PAGE='''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><title>INOUT 本機清單</title><style>body{font:16px system-ui;background:#111827;color:#e5e7eb;max-width:1100px;margin:40px auto;padding:20px}input{padding:12px;width:95%;margin:20px 0}td,th{text-align:left;padding:12px;border-bottom:1px solid #374151}button{padding:7px;cursor:pointer}pre{white-space:pre-wrap}table{width:100%}</style><h1>INOUT 官網遊戲清單</h1><p>來源：官網公開目錄。選這款只顯示資料；不登入、不啟動、不抓包、不轉局。</p><input id="q" placeholder="搜尋名稱或原始代碼"><p id="count"></p><pre id="selected"></pre><table><thead><tr><th>名稱</th><th>game_mode</th><th>狀態</th><th></th></tr></thead><tbody id="rows"></tbody></table><script>let games=[];function draw(){const q=document.querySelector('#q').value.toLowerCase();const a=games.filter(g=>(g.name+' '+g.code).toLowerCase().includes(q));document.querySelector('#count').textContent=a.length+' 款';const rows=document.querySelector('#rows');rows.replaceChildren();for(const g of a){const tr=document.createElement('tr');for(const x of [g.name,g.code,g.coming_soon?'即將推出':'官網已列出']){const td=document.createElement('td');td.textContent=x;tr.append(td)}const td=document.createElement('td'),b=document.createElement('button');b.textContent='選這款';b.onclick=()=>document.querySelector('#selected').textContent=JSON.stringify(g,null,2);td.append(b);tr.append(td);rows.append(tr)}}fetch('/games.json').then(r=>r.json()).then(g=>{games=g;draw()});document.querySelector('#q').oninput=draw;</script></html>'''
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/':body=PAGE.encode();mime='text/html; charset=utf-8'
        elif self.path in ['/games.json','/catalog_meta.json']:body=(ROOT/self.path[1:]).read_bytes();mime='application/json'
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--list',action='store_true');p.add_argument('--port',type=int,default=9095);p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    if a.list:
        for g in json.loads((ROOT/'games.json').read_text()):print(g['code'],g['name'])
    else:
        server=ThreadingHTTPServer(('127.0.0.1',a.port),Handler)
        print(f'http://127.0.0.1:{a.port}/',flush=True)
        if not a.no_browser:webbrowser.open(f'http://127.0.0.1:{a.port}/')
        server.serve_forever()
