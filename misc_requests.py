import re
import requests
import platform
from datetime import datetime
from .utils import gen_auth_cookies

INDICATORS = ['Recommend.Other', 'Recommend.All', 'Recommend.MA']
BUILT_IN_INDIC_LIST = []

def fetch_scan_data(tickers=None, columns=None):
    """Fetch scan data from scanner.tradingview.com"""
    if tickers is None:
        tickers = []
    if columns is None:
        columns = []
        
    resp = requests.post(
        'https://scanner.tradingview.com/global/scan',
        json={
            'symbols': {'tickers': tickers},
            'columns': columns
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    try:
        return resp.json()
    except Exception:
        return resp.text

def get_ta(market_id):
    """Get technical analysis advice for a symbol"""
    advice = {}
    periods = ['1', '5', '15', '60', '240', '1D', '1W', '1M']
    
    cols = []
    for t in periods:
        for i in INDICATORS:
            if t != '1D':
                cols.append(f"{i}|{t}")
            else:
                cols.append(i)
                
    rs = fetch_scan_data([market_id], cols)
    if not rs or 'data' not in rs or not rs['data']:
        return False
        
    for i, val in enumerate(rs['data'][0]['d']):
        col_split = cols[i].split('|')
        name = col_split[0]
        period = col_split[1] if len(col_split) > 1 else '1D'
        
        if period not in advice:
            advice[period] = {}
        # val is typically -1.0 to 1.0; we round it like in JS: Math.round(val * 1000) / 500
        advice[period][name.split('.')[-1]] = round(val * 1000) / 500.0
        
    return advice

def search_market(search, market_type=''):
    """Search for symbols (deprecated in JS API, use search_market_v3)"""
    resp = requests.get(
        'https://symbol-search.tradingview.com/symbol_search',
        params={
            'text': search,
            'type': market_type
        },
        headers={
            'Origin': 'https://www.tradingview.com'
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    results = []
    for s in data:
        exchange = s['exchange'].split(' ')[0]
        market_id = f"{exchange}:{s['symbol']}"
        results.append({
            'id': market_id,
            'exchange': exchange,
            'fullExchange': s['exchange'],
            'symbol': s['symbol'],
            'description': s['description'],
            'type': s['type'],
            'getTA': lambda m_id=market_id: get_ta(m_id)
        })
    return results

def search_market_v3(search, market_type='', offset=0):
    """Search for symbols using search v3 API"""
    splitted_search = search.upper().replace(' ', '+').split(':')
    exchange = splitted_search[0] if len(splitted_search) == 2 else None
    text = splitted_search[-1]
    
    params = {
        'text': text,
        'search_type': market_type,
        'start': offset
    }
    if exchange:
        params['exchange'] = exchange
        
    resp = requests.get(
        'https://symbol-search.tradingview.com/symbol_search/v3',
        params=params,
        headers={
            'Origin': 'https://www.tradingview.com'
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    results = []
    for s in data.get('symbols', []):
        exchange_val = s['exchange'].split(' ')[0]
        prefix = s.get('prefix')
        market_id = f"{prefix}:{s['symbol']}" if prefix else f"{exchange_val.upper()}:{s['symbol']}"
        results.append({
            'id': market_id,
            'exchange': exchange_val,
            'fullExchange': s['exchange'],
            'symbol': s['symbol'],
            'description': s['description'],
            'type': s['type'],
            'getTA': lambda m_id=market_id: get_ta(m_id)
        })
    return results

def search_indicator(search=''):
    """Search for TradingView indicator scripts (built-in and public)"""
    global BUILT_IN_INDIC_LIST
    if not BUILT_IN_INDIC_LIST:
        for t in ['standard', 'candlestick', 'fundamental']:
            resp = requests.get(
                'https://pine-facade.tradingview.com/pine-facade/list',
                params={'filter': t}
            )
            if resp.status_code < 500:
                BUILT_IN_INDIC_LIST.extend(resp.json())
                
    resp = requests.get(
        'https://www.tradingview.com/pubscripts-suggest-json',
        params={'search': search}
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    def norm(s):
        if not s:
            return ''
        return re.sub(r'[^A-Z]', '', s.upper())
        
    search_norm = norm(search)
    results = []
    
    # 1. Filter built-in indicators
    for ind in BUILT_IN_INDIC_LIST:
        script_name = ind.get('scriptName', '')
        short_desc = ind.get('extra', {}).get('shortDescription', '')
        if search_norm in norm(script_name) or search_norm in norm(short_desc):
            results.append({
                'id': ind['scriptIdPart'],
                'version': ind['version'],
                'name': ind['scriptName'],
                'author': {
                    'id': ind['userId'],
                    'username': '@TRADINGVIEW@'
                },
                'image': '',
                'access': 'closed_source',
                'source': '',
                'type': ind.get('extra', {}).get('kind', 'study') if ind.get('extra') else 'study',
                'get': lambda s_id=ind['scriptIdPart'], v=ind['version']: get_indicator(s_id, v)
            })
            
    # 2. Filter public indicators
    access_types = ['open_source', 'closed_source', 'invite_only']
    for ind in data.get('results', []):
        access_idx = ind.get('access', 1) - 1
        access = access_types[access_idx] if 0 <= access_idx < len(access_types) else 'other'
        
        results.append({
            'id': ind['scriptIdPart'],
            'version': ind['version'],
            'name': ind['scriptName'],
            'author': {
                'id': ind['author']['id'],
                'username': ind['author']['username']
            },
            'image': ind.get('imageUrl', ''),
            'access': access,
            'source': ind.get('scriptSource', ''),
            'type': ind.get('extra', {}).get('kind', 'study') if ind.get('extra') else 'study',
            'get': lambda s_id=ind['scriptIdPart'], v=ind['version']: get_indicator(s_id, v)
        })
        
    return results

def get_indicator(indicator_id, version='last', session='', signature=''):
    """Fetch and compile a TradingView indicator script"""
    from .classes.pine_indicator import PineIndicator
    
    indic_id_encoded = indicator_id.replace(' ', '%25').replace('%', '%25')
    
    headers = {}
    cookie_val = gen_auth_cookies(session, signature)
    if cookie_val:
        headers['Cookie'] = cookie_val
        
    resp = requests.get(
        f"https://pine-facade.tradingview.com/pine-facade/translate/{indic_id_encoded}/{version}",
        headers=headers
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    if not data.get('success') or 'result' not in data or 'metaInfo' not in data['result']:
        reason = data.get('reason', 'unknown reason')
        raise Exception(f"Inexistent or unsupported indicator: \"{reason}\"")
        
    meta_info = data['result']['metaInfo']
    if 'inputs' not in meta_info:
        raise Exception("Inexistent or unsupported indicator: missing inputs")
        
    inputs = {}
    for inp in meta_info['inputs']:
        inp_id = inp['id']
        if inp_id in ['text', 'pineId', 'pineVersion']:
            continue
            
        inline_name = re.sub(r'[^a-zA-Z0-9_]', '', inp['name'].replace(' ', '_'))
        
        inputs[inp_id] = {
            'name': inp['name'],
            'inline': inp.get('inline') or inline_name,
            'internalID': inp.get('internalID') or inline_name,
            'tooltip': inp.get('tooltip'),
            'type': inp['type'],
            'value': inp.get('defval'),
            'isHidden': bool(inp.get('isHidden')),
            'isFake': bool(inp.get('isFake'))
        }
        if 'options' in inp:
            inputs[inp_id]['options'] = inp['options']
            
    plots = {}
    styles = meta_info.get('styles', {})
    for plot_id in styles.keys():
        plot_title = re.sub(r'[^a-zA-Z0-9_]', '', styles[plot_id].get('title', '').replace(' ', '_'))
        titles = list(plots.values())
        if plot_title in titles:
            i = 2
            while f"{plot_title}_{i}" in titles:
                i += 1
            plots[plot_id] = f"{plot_title}_{i}"
        else:
            plots[plot_id] = plot_title
            
    for plot in meta_info.get('plots', []):
        if 'target' not in plot:
            continue
        target_val = plot['target']
        base_title = plots.get(target_val) or target_val
        plots[plot['id']] = f"{base_title}_{plot['type']}"
        
    return PineIndicator({
        'pineId': meta_info.get('scriptIdPart') or indicator_id,
        'pineVersion': meta_info.get('pine', {}).get('version') or version,
        'description': meta_info.get('description', ''),
        'shortDescription': meta_info.get('shortDescription', ''),
        'inputs': inputs,
        'plots': plots,
        'script': data['result']['ilTemplate']
    })

def login_user(username, password, remember=True, UA='TWAPI/3.0'):
    """Login user and retrieve credentials"""
    system_version = platform.version()
    system_platform = platform.system()
    system_arch = platform.machine()
    user_agent = f"{UA} ({system_version}; {system_platform}; {system_arch})"
    
    payload = f"username={username}&password={password}"
    if remember:
        payload += "&remember=on"
        
    resp = requests.post(
        'https://www.tradingview.com/accounts/signin/',
        data=payload,
        headers={
            'Referer': 'https://www.tradingview.com',
            'Content-Type': 'application/x-www-form-urlencoded',
            'User-Agent': user_agent
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
        
    data = resp.json()
    if 'error' in data:
        raise Exception(data['error'])
        
    session = resp.cookies.get('sessionid', '')
    signature = resp.cookies.get('sessionid_sign', '')
    
    # Fallback to manual Set-Cookie header parsing if needed
    if not session or not signature:
        cookies_header = resp.headers.get('Set-Cookie', '')
        import http.cookies
        cookie = http.cookies.SimpleCookie()
        cookie.load(cookies_header)
        if 'sessionid' in cookie:
            session = cookie['sessionid'].value
        if 'sessionid_sign' in cookie:
            signature = cookie['sessionid_sign'].value
            
    user_info = data['user']
    join_date_str = user_info.get('date_joined', '')
    try:
        join_date = datetime.fromisoformat(join_date_str.replace('Z', '+00:00'))
    except Exception:
        join_date = join_date_str
        
    return {
        'id': user_info['id'],
        'username': user_info['username'],
        'firstName': user_info.get('first_name', ''),
        'lastName': user_info.get('last_name', ''),
        'reputation': user_info.get('reputation', 0),
        'following': user_info.get('following', 0),
        'followers': user_info.get('followers', 0),
        'notifications': user_info.get('notification_count', {}),
        'session': session,
        'signature': signature,
        'sessionHash': user_info.get('session_hash', ''),
        'privateChannel': user_info.get('private_channel', ''),
        'authToken': user_info.get('auth_token', ''),
        'joinDate': join_date
    }

def get_user(session, signature='', location='https://www.tradingview.com/'):
    """Get user info from active session ID cookie"""
    cookie_val = gen_auth_cookies(session, signature)
    headers = {}
    if cookie_val:
        headers['Cookie'] = cookie_val
        
    resp = requests.get(
        location,
        headers=headers,
        allow_redirects=False
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
        
    data = resp.text
    if 'auth_token' in data:
        def get_match(pattern, text, default=None):
            m = re.search(pattern, text)
            return m.group(1) if m else default
            
        user_id_str = get_match(r'"id":([0-9]{1,10}),', data)
        user_id = int(user_id_str) if user_id_str else None
        
        username = get_match(r'"username":"(.*?)"', data)
        first_name = get_match(r'"first_name":"(.*?)"', data)
        last_name = get_match(r'"last_name":"(.*?)"', data)
        
        reputation_str = get_match(r'"reputation":(.*?),', data)
        reputation = float(reputation_str) if reputation_str else 0.0
        
        following_str = get_match(r',"following":([0-9]*?),', data)
        following = float(following_str) if following_str else 0.0
        
        followers_str = get_match(r',"followers":([0-9]*?),', data)
        followers = float(followers_str) if followers_str else 0.0
        
        following_notif_str = get_match(r'"notification_count":\{"following":([0-9]*),', data)
        following_notif = float(following_notif_str) if following_notif_str else 0.0
        
        user_notif_str = get_match(r'"notification_count":\{"following":[0-9]*,"user":([0-9]*)', data)
        user_notif = float(user_notif_str) if user_notif_str else 0.0
        
        session_hash = get_match(r'"session_hash":"(.*?)"', data)
        private_channel = get_match(r'"private_channel":"(.*?)"', data)
        auth_token = get_match(r'"auth_token":"(.*?)"', data)
        
        join_date_str = get_match(r'"date_joined":"(.*?)"', data)
        try:
            join_date = datetime.fromisoformat(join_date_str.replace('Z', '+00:00')) if join_date_str else None
        except Exception:
            join_date = join_date_str
            
        return {
            'id': user_id,
            'username': username,
            'firstName': first_name,
            'lastName': last_name,
            'reputation': reputation,
            'following': following,
            'followers': followers,
            'notifications': {
                'following': following_notif,
                'user': user_notif
            },
            'session': session,
            'signature': signature,
            'sessionHash': session_hash,
            'privateChannel': private_channel,
            'authToken': auth_token,
            'joinDate': join_date
        }
        
    redirect_loc = resp.headers.get('Location')
    if redirect_loc and redirect_loc != location:
        from urllib.parse import urljoin
        absolute_redirect = urljoin(location, redirect_loc)
        return get_user(session, signature, absolute_redirect)
        
    raise Exception("Wrong or expired sessionid/signature")

def get_private_indicators(session, signature=''):
    """Retrieve private/invite-only indicators of the user"""
    resp = requests.get(
        'https://pine-facade.tradingview.com/pine-facade/list',
        headers={
            'Cookie': gen_auth_cookies(session, signature)
        },
        params={
            'filter': 'saved'
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    results = []
    for ind in data:
        kind = ind.get('extra', {}).get('kind', 'study') if ind.get('extra') else 'study'
        script_id = ind['scriptIdPart']
        version = ind['version']
        results.append({
            'id': script_id,
            'version': version,
            'name': ind['scriptName'],
            'author': {
                'id': -1,
                'username': '@ME@'
            },
            'image': ind.get('imageUrl', ''),
            'access': 'private',
            'source': ind.get('scriptSource', ''),
            'type': kind,
            'get': lambda s_id=script_id, v=version, s=session, sig=signature: get_indicator(s_id, v, s, sig)
        })
    return results

def get_chart_token(layout, credentials=None):
    """Retrieve chart jwt token for a specific layout"""
    if credentials is None:
        credentials = {}
        
    user_id = credentials.get('id', -1)
    session = credentials.get('session')
    signature = credentials.get('signature')
    
    headers = {}
    cookie_val = gen_auth_cookies(session, signature)
    if cookie_val:
        headers['Cookie'] = cookie_val
        
    resp = requests.get(
        'https://www.tradingview.com/chart-token',
        headers=headers,
        params={
            'image_url': layout,
            'user_id': user_id
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    if 'token' not in data:
        raise Exception("Wrong layout or credentials")
    return data['token']

def get_drawings(layout, symbol='', credentials=None, chart_id='_shared'):
    """Get drawings for a chart layout"""
    chart_token = get_chart_token(layout, credentials)
    
    resp = requests.get(
        f"https://charts-storage.tradingview.com/charts-storage/get/layout/{layout}/sources",
        params={
            'chart_id': chart_id,
            'jwt': chart_token,
            'symbol': symbol
        }
    )
    if resp.status_code >= 500:
        resp.raise_for_status()
    data = resp.json()
    
    if 'payload' not in data:
        raise Exception("Wrong layout, user credentials, or chart id.")
        
    sources = data['payload'].get('sources', {})
    results = []
    for drawing in sources.values():
        res = dict(drawing)
        res.update(drawing.get('state', {}))
        results.append(res)
    return results
