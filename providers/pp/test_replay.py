"""Behavioral checks using captured payloads and a loopback-only HTTP server."""
import copy
import json
import tempfile
import threading
import unittest
from decimal import Decimal
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import replay
from replay import adapter, GAME


def req(action, index):
    data={'symbol':'ar1limboplus','action':action,'index':str(index),'counter':str(2*index-1),'repeat':'0','mgckey':'LOCALMOCK'}
    if action in ('doBet','doPlay'):
        data.update(c='2000',l='1',inp='200')
    return data


class ReplayTests(unittest.TestCase):
    def test_complete_private_payload_roundtrip_and_settlement(self):
        import base64
        session=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip()
        checked=0
        for line in (session/'exchanges.jsonl').read_text().splitlines():
            row=json.loads(line)
            if not row['url'].split('?')[0].endswith('/gameService'):continue
            for key in ['request_body_b64','response_body_b64']:
                raw=base64.b64decode(row[key]);values,template=adapter.parse_wire(raw)
                self.assertEqual(adapter.encode_wire(values,template),raw)
            checked+=1
        self.assertEqual(checked,17)

    def test_20_round_cycle_balance_collect_and_client_isolation(self):
        for source in ('math','wire'):
            server=replay.Replay(source=source)
            init,_=adapter.parse_wire(server.handle(req('doInit',1),'one'))
            expected=Decimal(str(init['balance']));index=2;seen=[]
            for turn in range(20):
                q=req('doBet',index);response=server.handle(q,'one');data,_=adapter.parse_wire(response)
                self.assertEqual(server.handle(dict(q,repeat='1'),'one'),response)
                expected-=Decimal('2000');index+=1;seen.append(data['rid'])
                self.assertEqual(Decimal(str(data['balance'])),expected)
                if data['na']=='c':
                    with self.assertRaises(ValueError):server.handle(req('doBet',index),'one')
                    settled,_=adapter.parse_wire(server.handle(req('doCollect',index),'one'));index+=1
                    expected+=Decimal(str(data['tw']))
                    self.assertEqual(Decimal(str(settled['balance'])),expected)
            self.assertEqual(seen[:10],seen[10:])
            self.assertEqual(len(set(seen)),10)
            self.assertEqual(server.clients['one']['played'],20)
            other,_=adapter.parse_wire(server.handle(req('doInit',1),'two'))
            self.assertEqual(other['balance'],init['balance'])

    def test_hot_reload_mutation_unknown_fields_and_rejection(self):
        rid='929777464000'
        original=json.loads((GAME/'math'/f'{rid}.json').read_text())
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/f'{rid}.json';path.write_text(json.dumps(original))
            server=replay.Replay([rid],math_dir=temp)
            server.handle(req('doInit',1),'one')
            first,_=adapter.parse_wire(server.handle(req('doBet',2),'one'))
            self.assertEqual(first['trail']['rm'],4.44)
            server.handle(req('doCollect',3),'one')
            edit=copy.deepcopy(original);edit['data']['trail']['rm']=3.33;path.write_text(json.dumps(edit))
            second,_=adapter.parse_wire(server.handle(req('doBet',4),'one'))
            self.assertEqual(second['trail']['rm'],3.33)
            self.assertEqual(second['tw'],4000)
            server.handle(req('doCollect',5),'one')
            edit['data']['tw']=-1;path.write_text(json.dumps(edit))
            with self.assertRaises(ValueError):server.handle(req('doBet',6),'one')
            self.assertEqual(server.clients['one']['played'],2)
        raw=b'action=doBet&symbol=ar1limboplus&c=2000&l=1&inp=200&unknown=x'
        out=b'tw=0.00&rid=1&trail=rm~1.23;tr_rtp~97.50&na=bt&unknown=neutral'
        doc,template=adapter.to_math(raw,out,'IDR')
        self.assertEqual(adapter.from_math(doc,template),(raw,out))
        self.assertEqual(doc['data']['unknown'],'neutral')

    def test_http_cookie_transport_and_no_upstream(self):
        replay_server=replay.Replay()
        server=ThreadingHTTPServer(('127.0.0.1',0),replay.handler_for(replay_server))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        try:
            cookie=None
            for index,action in enumerate(['doInit','doBet','doBet','doCollect'],1):
                headers={'Cookie':cookie} if cookie else {}
                with urlopen(Request(base+'/p/zf758.prerelease-env.biz/gs2c/ge/v4/gameService',data=urlencode(req(action,index)).encode(),headers=headers)) as response:
                    cookie=response.headers['Set-Cookie'].split(';')[0]
                    values,_=adapter.parse_wire(response.read())
                    self.assertEqual(values['index'],index)
                    self.assertEqual(values['counter'],index*2)
            with urlopen(base+'/status') as response:
                status=json.load(response);self.assertEqual(status['upstream_requests'],0)
            with urlopen(base+'/game') as response:
                page=response.read();self.assertIn('本機回放'.encode(),page)
                self.assertNotIn(b'AUTHTOKEN@',page)
            with self.assertRaises(HTTPError):urlopen(base+'/p/evil.example/gs2c/common/unknown.js')
        finally:
            server.shutdown();server.server_close();thread.join()

    def test_live_export_collect_update_and_edited_file_conflict(self):
        import base64
        import finish_capture
        source=GAME/'sessions'/(GAME/'sessions/latest.txt').read_text().strip()
        api=[]
        for line in (source/'exchanges.jsonl').read_text().splitlines():
            row=json.loads(line)
            if row['url'].split('?')[0].endswith('/gameService'):
                q,_=adapter.parse_wire(base64.b64decode(row['request_body_b64']))
                api.append((q['action'],row))
        init=next(r for a,r in api if a=='doInit')
        win_index=next(i for i,(a,r) in enumerate(api) if a=='doBet' and b'na=c' in base64.b64decode(r['response_body_b64']))
        bet=api[win_index][1];collect=api[win_index+1][1]
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);session=root/'sessions/probe';session.mkdir(parents=True)
            (session/'game_config.private.json').write_text('{"currencyOriginal":"IDR"}')
            log=session/'exchanges.jsonl'
            old=finish_capture.GAME;finish_capture.GAME=root
            try:
                log.write_text('\n'.join(json.dumps(r) for r in [init,bet])+'\n')
                report=finish_capture.export(session);self.assertEqual(report['rounds'],1)
                path=root/'math'/f'{report["round_ids"][0]}.json'
                self.assertNotIn('settlement',json.loads(path.read_text()))
                with log.open('a') as out:out.write(json.dumps(collect)+'\n')
                report=finish_capture.export(session);self.assertEqual(report['collections'],1)
                edit=json.loads(path.read_text());edit['data']['trail']['rm']=3.33;path.write_text(json.dumps(edit))
                report=finish_capture.export(session)
                self.assertEqual(report['edited_math_conflicts'],[path.stem])
                self.assertEqual(json.loads(path.read_text()),edit)
                self.assertNotEqual(json.loads((session/'math_original'/path.name).read_text())['data']['trail']['rm'],3.33)
            finally:finish_capture.GAME=old


if __name__=='__main__':unittest.main(verbosity=2)
