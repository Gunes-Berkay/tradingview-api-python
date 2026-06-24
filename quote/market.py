import json
import sys

class QuoteMarket:
    def __init__(self, quote_session, symbol, session='regular'):
        self.quote_session = quote_session
        self.symbol = symbol
        self.session = session
        
        # Ensure exact key format matching JavaScript's stringify
        symbol_dict = {'session': session, 'symbol': symbol}
        self.symbol_key = f"={json.dumps(symbol_dict, separators=(',', ':'))}"

        self.last_data = {}
        self.callbacks = {
            'loaded': [],
            'data': [],
            'event': [],
            'error': []
        }

        listeners = self.quote_session.symbol_listeners
        if self.symbol_key not in listeners:
            listeners[self.symbol_key] = {}
            self.quote_session.send('quote_add_symbols', [
                self.quote_session.session_id,
                self.symbol_key
            ])

        self.listener_id = len(listeners[self.symbol_key])
        listeners[self.symbol_key][self.listener_id] = self._on_packet

    def _on_packet(self, packet):
        p_type = packet.get('type')
        p_data = packet.get('data')

        if p_type == 'qsd' and p_data[1]['s'] == 'ok':
            self.last_data.update(p_data[1].get('v', {}))
            self._handle_event('data', self.last_data)

        elif p_type == 'quote_completed':
            self._handle_event('loaded')

        elif p_type == 'qsd' and p_data[1]['s'] == 'error':
            self._handle_error('Market error', p_data)

    def _handle_event(self, event_name, *args):
        for cb in self.callbacks.get(event_name, []):
            try:
                cb(*args)
            except Exception as e:
                print(f"Error in callback {event_name}: {e}", file=sys.stderr)
        for cb in self.callbacks.get('event', []):
            try:
                cb(event_name, *args)
            except Exception as e:
                print(f"Error in callback event: {e}", file=sys.stderr)

    def _handle_error(self, *msgs):
        if not self.callbacks.get('error'):
            print(*msgs, file=sys.stderr)
        else:
            self._handle_event('error', *msgs)

    def on_loaded(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['loaded'].append(f) or f
        self.callbacks['loaded'].append(cb)
        return cb

    def on_data(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['data'].append(f) or f
        self.callbacks['data'].append(cb)
        return cb

    def on_event(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['event'].append(f) or f
        self.callbacks['event'].append(cb)
        return cb

    def on_error(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['error'].append(f) or f
        self.callbacks['error'].append(cb)
        return cb

    def close(self):
        listeners = self.quote_session.symbol_listeners
        if self.symbol_key in listeners:
            if self.listener_id in listeners[self.symbol_key]:
                del listeners[self.symbol_key][self.listener_id]
            if not listeners[self.symbol_key]:
                self.quote_session.send('quote_remove_symbols', [
                    self.quote_session.session_id,
                    self.symbol_key
                ])
                del listeners[self.symbol_key]
