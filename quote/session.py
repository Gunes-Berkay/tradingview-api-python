import json
from ..utils import gen_session_id
from .market import QuoteMarket

def get_quote_fields(fields_type='all'):
    if fields_type == 'price':
        return ['lp']
    return [
        'base-currency-logoid', 'ch', 'chp', 'currency-logoid',
        'currency_code', 'current_session', 'description',
        'exchange', 'format', 'fractional', 'is_tradable',
        'language', 'local_description', 'logoid', 'lp',
        'lp_time', 'minmov', 'minmove2', 'original_name',
        'pricescale', 'pro_name', 'short_name', 'type',
        'update_mode', 'volume', 'ask', 'bid', 'fundamentals',
        'high_price', 'low_price', 'open_price', 'prev_close_price',
        'rch', 'rchp', 'rtc', 'rtc_time', 'status', 'industry',
        'basic_eps_net_income', 'beta_1_year', 'market_cap_basic',
        'earnings_per_share_basic_ttm', 'price_earnings_ttm',
        'sector', 'dividends_yield', 'timezone', 'country_code',
        'provider_id',
    ]

class QuoteSession:
    def __init__(self, client, options=None):
        if options is None:
            options = {}

        self.client = client
        self.session_id = gen_session_id('qs')
        self.symbol_listeners = {}

        self.client.sessions[self.session_id] = {
            'type': 'quote',
            'onData': self._on_data
        }

        custom_fields = options.get('customFields', [])
        fields = custom_fields if custom_fields else get_quote_fields(options.get('fields', 'all'))

        self.client.send('quote_create_session', [self.session_id])
        self.client.send('quote_set_fields', [self.session_id] + fields)

        # Dynamic nested constructor similar to JS
        self.Market = lambda symbol, session='regular': QuoteMarket(self, symbol, session)

    def _on_data(self, packet):
        p_type = packet.get('type')
        p_data = packet.get('data')

        if p_type == 'quote_completed':
            if len(p_data) <= 1:
                return
            symbol_key = p_data[1]
            if symbol_key not in self.symbol_listeners:
                self.client.send('quote_remove_symbols', [self.session_id, symbol_key])
                return
            for handler in list(self.symbol_listeners[symbol_key].values()):
                if handler:
                    handler(packet)

        elif p_type == 'qsd':
            if len(p_data) <= 1:
                return
            symbol_key = p_data[1].get('n') if isinstance(p_data[1], dict) else None
            if not symbol_key:
                return
            if symbol_key not in self.symbol_listeners:
                self.client.send('quote_remove_symbols', [self.session_id, symbol_key])
                return
            for handler in list(self.symbol_listeners[symbol_key].values()):
                if handler:
                    handler(packet)

    def send(self, t, p):
        self.client.send(t, p)

    def delete(self):
        self.client.send('quote_delete_session', [self.session_id])
        if self.session_id in self.client.sessions:
            del self.client.sessions[self.session_id]
