import random
import string

def gen_session_id(session_type='xs'):
    """Generates a session id"""
    chars = string.ascii_letters + string.digits
    rand_str = ''.join(random.choice(chars) for _ in range(12))
    return f"{session_type}_{rand_str}"

def gen_auth_cookies(session_id='', signature=''):
    """Generates cookie header value for authorization"""
    if not session_id:
        return ''
    if not signature:
        return f"sessionid={session_id}"
    return f"sessionid={session_id};sessionid_sign={signature}"
