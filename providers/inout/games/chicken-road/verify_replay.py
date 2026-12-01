#!/usr/bin/env python3
"""Meaningful adapter, conflict-protection, and loopback Socket.IO replay tests."""
import asyncio,copy,json,subprocess,tempfile,sys
from pathlib import Path
from decimal import Decimal
from aiohttp import ClientSession,web
from math_adapter import loads,rewrite,math_round_to_wire,round_to_math
from mock_server import create_app
ROOT=Path(__file__).resolve().parent
async def connect(client,base):
    ws=await client.ws_connect(base+'/io/?EIO=4&transport=websocket');frame=await ws.receive_str();assert frame.startswith('0')
    await ws.send_str('40{"token":"LOCALMOCK_ONLY"}')
    while not (await ws.receive_str()).startswith('40'):pass
    return ws
async def request(ws,n,req):
    await ws.send_str('42'+str(n)+req)
    while True:
        f=await ws.receive_str()
        if f=='2':await ws.send_str('3');continue
        if f.startswith('43'+str(n)+'['):return loads(f[2+len(str(n)):])
async def network_test(source,paths,math_dir=None,changed=False):
    app=create_app(0,source,math_dir);runner=web.AppRunner(app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();port=site._server.sockets[0].getsockname()[1];base=f'http://127.0.0.1:{port}';count=0
    try:
        async with ClientSession() as client:
            async with client.get(base+'/game') as r:
                assert r.status==200;assert '本機離線回放' in await r.text();assert 'frame-src' in r.headers['Content-Security-Policy']
            async with client.post(base+'/api/auth',json={}) as r:assert (await r.json())['data']=='LOCALMOCK_ONLY'
            for p in paths:
                app['rounds'].clear();app['rounds'].add(p.stem)
                m=loads(p.read_text());w=loads((ROOT/'wire'/p.name).read_text());encoded=w['exchanges'] if source=='wire' else math_round_to_wire(m,w)
                ws=await connect(client,base)
                try:
                    for i,x in enumerate(encoded,1):
                        reply=await request(ws,i,x['request_json']);assert reply==loads(x['response_json']);count+=1
                    # Subsequent play begins a second cycle; math must be re-read on every round.
                    reply=await request(ws,100,encoded[0]['request_json']);assert reply==loads(encoded[0]['response_json']);count+=1
                finally:await ws.close()
            if changed:
                assert app['status']['last_result']['isFinished'] is False
        return count
    finally:await runner.cleanup()
def test_adapter(paths):
    total=0;payloads=[]
    for p in paths:
        m=loads(p.read_text());w=loads((ROOT/'wire'/p.name).read_text());out=math_round_to_wire(m,w)
        assert len(out)==len(w['exchanges'])
        for x,y in zip(out,w['exchanges']):
            assert x['request_json'].encode()==y['request_json'].encode();assert x['response_json'].encode()==y['response_json'].encode();total+=1;payloads.extend([x['request_json'],x['response_json']])
    # Unknown keys, unusual number spellings, whitespace and Unicode must survive.
    raw=' [ { "unknown" : [1e0, -0, "雙向"], "value": 2.00 } ] '
    data=loads(raw);assert rewrite(raw,data)==raw;data[0]['value']=3;changed=rewrite(raw,data);assert '[1e0, -0, "雙向"]' in changed;assert loads(changed)[0]['value']==3
    script="const fs=require('fs');const a=JSON.parse(fs.readFileSync(0,'utf8'));for(const x of a)JSON.parse(x);process.stdout.write(String(a.length));"
    p=subprocess.run(['node','-e',script],input=json.dumps(payloads).encode(),capture_output=True,check=True);assert int(p.stdout)==len(payloads)
    
    original=loads(paths[0].read_text());wire=loads((ROOT/'wire'/paths[0].name).read_text());edited=copy.deepcopy(original);edited['spinReq']['payload']['betAmount']='9.000000000';edited['substeps'][0]['spinReq']['payload']['betAmount']='9.000000000'
    try:math_round_to_wire(edited,wire)
    except ValueError:pass
    else:raise AssertionError('Changed input must be rejected')
    edited=copy.deepcopy(original);edited['data']['coeff']=3.33
    try:math_round_to_wire(edited,wire)
    except ValueError:pass
    else:raise AssertionError('Money/multiplier string types must be preserved')
    return total,len(payloads)
async def hot_reload_test(path):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/path.name;p.write_bytes(path.read_bytes())
        app=create_app(0,'math',Path(td),[path.stem]);runner=web.AppRunner(app);await runner.setup();site=web.TCPSite(runner,'127.0.0.1',0);await site.start();base='http://127.0.0.1:'+str(site._server.sockets[0].getsockname()[1])
        try:
            async with ClientSession() as client:
                ws=await connect(client,base)
                original=loads(p.read_text());wire=loads((ROOT/'wire'/p.name).read_text())
                for i,x in enumerate(math_round_to_wire(original,wire),1):await request(ws,i,x['request_json'])
                edited=copy.deepcopy(original);edited['substeps'][1]['data'].update(coeff='3.33',winAmount='0.39');edited['data'].update(coeff='3.33',winAmount='0.39');p.write_text(json.dumps(edited))
                for i,x in enumerate(math_round_to_wire(edited,wire),100):
                    reply=await request(ws,i,x['request_json']);assert reply==loads(x['response_json'])
                assert app['status']['last_result']['winAmount']=='0.39' and app['status']['balance']=='1000.27'
                # Original UI adds the explicitly matching gameType identifier.
                req=loads(wire['exchanges'][0]['request_json']);req[1]['payload']['countryCode']=None;reply=await request(ws,200,json.dumps(req));assert reply[0]['isFinished'] is False
                await ws.close()
            return True
        finally:await runner.cleanup()

async def main():
    paths=sorted(p for p in (ROOT/'math').glob('*.json') if p.name!='schema.json');assert len(paths)==10 and all(loads(p.read_text())['complete'] for p in paths)
    import jsonschema
    schema=loads((ROOT/'math/schema.json').read_text())
    for p in paths:jsonschema.validate(loads(p.read_text()),schema)
    exchanges,node_payloads=test_adapter(paths)
    math_count=await network_test('math',paths);wire_count=await network_test('wire',paths)
    win=next(p for p in paths if loads(p.read_text())['data'].get('isWin') is True and len(loads(p.read_text())['substeps'])==2)
    hot_reload=await hot_reload_test(win)
    with tempfile.TemporaryDirectory() as td:
        m=loads(win.read_text());m['substeps'][1]['data'].update(coeff='3.33',winAmount='0.39');m['data'].update(coeff='3.33',winAmount='0.39')
        p=Path(td)/win.name;p.write_text(json.dumps(m));changed_count=await network_test('math',[p],Path(td),True)
    # Isolated target: simulated team edit must survive live exporter re-run.
    import live_export
    saved=live_export.ROOT
    with tempfile.TemporaryDirectory() as td:
        live_export.ROOT=Path(td)
        session=next(p for p in (ROOT/'sessions').iterdir() if p.is_dir() and (p/'application.private.jsonl').exists() and any(loads(loads(line)['request_json'])[1].get('action')=='bet' for line in (p/'application.private.jsonl').read_text().splitlines()))
        first=live_export.export_session(session);target=next((Path(td)/'math').glob('*.json'));edited=loads(target.read_text());edited['data']['winAmount']='123.45';target.write_text(json.dumps(edited));before=target.read_bytes()
        second=live_export.export_session(session);assert target.read_bytes()==before and target.stem in second['conflicts']
    live_export.ROOT=saved
    report={'rounds':len(paths),'game_exchanges_byte_roundtrip':exchanges,'native_JSON_parse_payloads':node_payloads,'math_socketio_actions':math_count,'wire_socketio_actions':wire_count,'modified_math_socketio_actions':changed_count,'modified_coeff':3.33,'modified_winAmount':'0.39','modified_team_json_overwrite_prevented':True,'sample_cycle_verified':True,'same_server_math_hot_reload_verified':hot_reload,'application_signatures':'No signature/encryption field in observed game ACKs; TLS transport is separate.','browser_validation_report':'browser_validation.json (manual original-frontend visual QA)'}
    (ROOT/'replay_validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':asyncio.run(main())
