"""Validate an explicitly configured 573 UAT launch; never infer currency."""
from urllib.parse import parse_qs, urlsplit

ROUTES = {
    'uat-wbgame.tadagaming.com': ('tada', 'uat-wbwebapi.tadagaming.com',
                                'uat-wbslot-fd.tadagaming.com',
                                ('uat-platform.tadagaming.com', 'uat-wbslot-fd.tadagaming.com')),
    'uat-wbgame.jlfafafa3.com': ('jili', 'uat-wbwebapi.jlfafafa2.com',
                              'uat-wbslot-fd.jlfafafa1.com', 'uat-wbslot-platform.jlfafafa3.com'),
}


def launch_profile(launch):
    if str(launch.get('game_id')) != '111000573':
        raise ValueError('Unexpected aggregate game ID')
    u = urlsplit(launch['game_url'])
    q = parse_qs(u.query)
    if (u.scheme != 'https' or u.hostname not in ROUTES or u.port not in (None, 443)
            or u.username or u.password or u.path != '/rc2/' or q.get('gameID') != ['573']):
        raise ValueError('Unexpected 573 UAT document destination')
    brand, backend, game, platform_options = ROUTES[u.hostname]
    for field, expected in [('be', backend), ('gs', game), ('domain_platform', platform_options)]:
        if len(q.get(field, [])) != 1 or q[field][0][::-1] not in (expected if isinstance(expected, tuple) else (expected,)):
            raise ValueError('Unexpected 573 UAT routing field: ' + field)
    platform = q['domain_platform'][0][::-1]
    currency = launch.get('capture_currency')
    if currency not in ('BRL', 'IDR', 'THB', 'USD', 'PHP'):
        raise ValueError('Capture currency must be explicitly configured')
    return {'provider_game_id': 573, 'aggregate_game_id': launch.get('game_id'),
            'player_id': launch['player_id'], 'expected_currency': currency,
            'actual_currency': None, 'brand': brand, 'document_host': u.hostname,
            'backend_host': backend, 'game_host': game, 'platform_host': platform,
            'origin': 'https://' + u.hostname}
