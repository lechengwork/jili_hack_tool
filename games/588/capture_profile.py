"""588 THB diagnostic route; no other game, player, currency or brand accepted."""
from urllib.parse import urlsplit,parse_qs
import re

def launch_profile(launch):
    if launch.get('game_id')!='111000588' or launch.get('player_id')!='player001' or launch.get('capture_currency')!='THB':
        raise ValueError('Unexpected 588 diagnostic account/game/currency')
    u=urlsplit(launch['game_url']);q=parse_qs(u.query)
    if u.scheme!='https' or u.hostname!='uat-wbgame.jlfafafa3.com' or u.port not in (None,443) or u.username or u.password or u.path!='/fullhouse9/' or q.get('gameID')!=['588']:
        raise ValueError('Unexpected 588 document route')
    expected={'be':('uat-wbwebapi.jlfafafa2.com',),'gs':('uat-wbslot-fd.jlfafafa1.com',),'domain_platform':('uat-wbslot-platform.jlfafafa3.com','uat-platform.jlfafafa3.com')}
    hosts={}
    for key,allowed in expected.items():
        values=q.get(key,[])
        if len(values)!=1 or values[0][::-1] not in allowed:raise ValueError('Unexpected 588 routing field: '+key)
        hosts[key]=values[0][::-1]
    remote=q.get('remoteVersion',[''])
    if len(remote)!=1 or not re.fullmatch(r'[A-Za-z0-9_.-]{0,24}',remote[0]):
        raise ValueError('Unexpected SDK version prefix')
    # Current original 588 LoadVersion uses astarte2 + prefix + engine major.minor.
    # Its iu override applies only to 258/379/558/623, not 588.
    sdk_base='astarte2/'+remote[0]+'3.6/web-mobile'
    return {'provider_game_id':588,'aggregate_game_id':'111000588','player_id':'player001','expected_currency':'THB','actual_currency':None,'brand':'jili','document_host':u.hostname,'backend_host':hosts['be'],'game_host':hosts['gs'],'platform_host':hosts['domain_platform'],'origin':'https://'+u.hostname,'sdk_base_path':sdk_base}
