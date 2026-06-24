import requests
from datetime import datetime
from ..utils import gen_auth_cookies

class PinePermManager:
    def __init__(self, session_id, signature, pine_id):
        if not session_id:
            raise Exception('Please provide a SessionID')
        if not signature:
            raise Exception('Please provide a Signature')
        if not pine_id:
            raise Exception('Please provide a PineID')

        self.session_id = session_id
        self.signature = signature
        self.pine_id = pine_id

    def get_users(self, limit=10, order='-created'):
        """Get list of authorized users"""
        resp = None
        try:
            pine_id_encoded = self.pine_id.replace(';', '%3B')
            resp = requests.post(
                f"https://www.tradingview.com/pine_perm/list_users/?limit={limit}&order_by={order}",
                data=f"pine_id={pine_id_encoded}",
                headers={
                    'Origin': 'https://www.tradingview.com',
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'Cookie': gen_auth_cookies(self.session_id, self.signature)
                }
            )
            data = resp.json()
            return data.get('results', [])
        except Exception as e:
            if resp is not None:
                try:
                    detail = resp.json().get('detail')
                    if detail:
                        raise Exception(detail)
                except Exception:
                    pass
            raise Exception('Wrong credentials or pineId') from e

    def add_user(self, username, expiration=None):
        """Add a user to the authorized list"""
        resp = None
        try:
            pine_id_encoded = self.pine_id.replace(';', '%3B')
            payload = f"pine_id={pine_id_encoded}&username_recip={username}"
            if expiration and isinstance(expiration, datetime):
                payload += f"&expiration={expiration.isoformat()}"

            resp = requests.post(
                'https://www.tradingview.com/pine_perm/add/',
                data=payload,
                headers={
                    'Origin': 'https://www.tradingview.com',
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'Cookie': gen_auth_cookies(self.session_id, self.signature)
                }
            )
            data = resp.json()
            return data.get('status')
        except Exception as e:
            if resp is not None:
                try:
                    detail = resp.json().get('detail')
                    if detail:
                        raise Exception(detail)
                except Exception:
                    pass
            raise Exception('Wrong credentials or pineId') from e

    def modify_expiration(self, username, expiration=None):
        """Modify user permission expiration date"""
        resp = None
        try:
            pine_id_encoded = self.pine_id.replace(';', '%3B')
            payload = f"pine_id={pine_id_encoded}&username_recip={username}"
            if expiration and isinstance(expiration, datetime):
                payload += f"&expiration={expiration.isoformat()}"

            resp = requests.post(
                'https://www.tradingview.com/pine_perm/modify_user_expiration/',
                data=payload,
                headers={
                    'Origin': 'https://www.tradingview.com',
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'Cookie': gen_auth_cookies(self.session_id, self.signature)
                }
            )
            data = resp.json()
            return data.get('status')
        except Exception as e:
            if resp is not None:
                try:
                    detail = resp.json().get('detail')
                    if detail:
                        raise Exception(detail)
                except Exception:
                    pass
            raise Exception('Wrong credentials or pineId') from e

    def remove_user(self, username):
        """Remove user from authorized list"""
        resp = None
        try:
            pine_id_encoded = self.pine_id.replace(';', '%3B')
            resp = requests.post(
                'https://www.tradingview.com/pine_perm/remove/',
                data=f"pine_id={pine_id_encoded}&username_recip={username}",
                headers={
                    'Origin': 'https://www.tradingview.com',
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'Cookie': gen_auth_cookies(self.session_id, self.signature)
                }
            )
            data = resp.json()
            return data.get('status')
        except Exception as e:
            if resp is not None:
                try:
                    detail = resp.json().get('detail')
                    if detail:
                        raise Exception(detail)
                except Exception:
                    pass
            raise Exception('Wrong credentials or pineId') from e
