import sys
import websocket
import threading
from . import protocol
from . import misc_requests
from .quote.session import QuoteSession
from .chart.session import ChartSession

class Client:
    def __init__(self, token=None, signature=None, server='data', location='https://www.tradingview.com/', debug=False):
        self.debug = debug
        self._logged = False
        self.sessions = {}
        self.send_queue = []
        self.callbacks = {
            'connected': [],
            'disconnected': [],
            'logged': [],
            'ping': [],
            'data': [],
            'error': [],
            'event': []
        }

        # Setup Session namespace matching JS structure
        class SessionNamespace:
            def __init__(self, client_inst):
                self.Quote = lambda options=None: QuoteSession(client_inst, options)
                self.Chart = lambda: ChartSession(client_inst)
        self.Session = SessionNamespace(self)

        # Authenticate if session token is provided
        if token:
            try:
                user = misc_requests.get_user(token, signature or '', location)
                auth_token = user['authToken']
            except Exception as e:
                self._handle_error('Credentials error:', str(e))
                auth_token = 'unauthorized_user_token'
        else:
            auth_token = 'unauthorized_user_token'

        # Add authentication packet
        self.send_queue.insert(0, protocol.format_ws_packet({
            'm': 'set_auth_token',
            'p': [auth_token]
        }))
        self._logged = True

        # Establish WebSocket Connection
        url = f"wss://{server}.tradingview.com/socket.io/websocket?type=chart"
        self.ws = websocket.WebSocketApp(
            url,
            header={"Origin": "https://www.tradingview.com"},
            on_open=self._on_open,
            on_message=self._on_message,
            on_close=self._on_close,
            on_error=self._on_error
        )

        # Start background polling thread
        self.wst = threading.Thread(target=self.ws.run_forever)
        self.wst.daemon = True
        self.wst.start()

    @property
    def is_logged(self):
        return self._logged

    @property
    def isLogged(self):
        return self.is_logged

    @property
    def is_open(self):
        return self.ws.sock and self.ws.sock.connected

    @property
    def isOpen(self):
        return self.is_open

    def send(self, t, p=None):
        """Queue and send packet"""
        if p is None:
            p = []
        formatted = protocol.format_ws_packet({'m': t, 'p': p})
        self.send_queue.append(formatted)
        self.send_queue_process()

    def send_queue_process(self):
        while self.is_open and self._logged and self.send_queue:
            packet = self.send_queue.pop(0)
            try:
                self.ws.send(packet)
                if self.debug:
                    print(f"CLIENT > {packet}")
            except Exception as e:
                self._handle_error('WebSocket send error:', str(e))
                break

    def _on_open(self, ws):
        self._handle_event('connected')
        self.send_queue_process()

    def _on_close(self, ws, close_status_code, close_msg):
        self._logged = False
        self._handle_event('disconnected')

    def _on_error(self, ws, error):
        import traceback
        traceback.print_exc()
        self._handle_error('WebSocket error:', str(error))

    def _on_message(self, ws, message):
        self._parse_packet(message)

    def _parse_packet(self, str_data):
        if not self.is_open:
            return

        packets = protocol.parse_ws_packet(str_data)
        for packet in packets:
            if self.debug:
                print(f"CLIENT PACKET: {packet}")

            # Heartbeat check
            if isinstance(packet, int):
                try:
                    self.ws.send(protocol.format_ws_packet(f"~h~{packet}"))
                except Exception:
                    pass
                self._handle_event('ping', packet)
                continue

            if isinstance(packet, dict):
                p_type = packet.get('m')
                p_data = packet.get('p')

                if p_type == 'protocol_error':
                    self._handle_error('Client critical error:', p_data)
                    self.ws.close()
                    return

                if p_type and p_data:
                    parsed = {
                        'type': p_type,
                        'data': p_data
                    }
                    session = p_data[0] if (isinstance(p_data, (list, tuple)) and len(p_data) > 0) else None
                    if session and session in self.sessions:
                        self.sessions[session]['onData'](parsed)
                        continue

            if not self._logged:
                self._handle_event('logged', packet)
                continue

            self._handle_event('data', packet)

    def _handle_event(self, ev, *data):
        for cb in self.callbacks.get(ev, []):
            try:
                cb(*data)
            except Exception as e:
                print(f"Error in client callback {ev}: {e}", file=sys.stderr)
        for cb in self.callbacks.get('event', []):
            try:
                cb(ev, *data)
            except Exception as e:
                print(f"Error in client callback event: {e}", file=sys.stderr)

    def _handle_error(self, *msgs):
        if not self.callbacks.get('error'):
            print(*msgs, file=sys.stderr)
        else:
            self._handle_event('error', *msgs)

    def on_connected(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['connected'].append(f) or f
        self.callbacks['connected'].append(cb)
        return cb

    def onConnected(self, cb):
        return self.on_connected(cb)

    def on_disconnected(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['disconnected'].append(f) or f
        self.callbacks['disconnected'].append(cb)
        return cb

    def onDisconnected(self, cb):
        return self.on_disconnected(cb)

    def on_logged(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['logged'].append(f) or f
        self.callbacks['logged'].append(cb)
        return cb

    def onLogged(self, cb):
        return self.on_logged(cb)

    def on_ping(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['ping'].append(f) or f
        self.callbacks['ping'].append(cb)
        return cb

    def onPing(self, cb):
        return self.on_ping(cb)

    def on_data(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['data'].append(f) or f
        self.callbacks['data'].append(cb)
        return cb

    def onData(self, cb):
        return self.on_data(cb)

    def on_error(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['error'].append(f) or f
        self.callbacks['error'].append(cb)
        return cb

    def onError(self, cb):
        return self.on_error(cb)

    def on_event(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['event'].append(f) or f
        self.callbacks['event'].append(cb)
        return cb

    def onEvent(self, cb):
        return self.on_event(cb)

    def end(self):
        """Gracefully close the websocket connection"""
        if self.is_open:
            self.ws.close()
        if self.wst.is_alive() and threading.current_thread() != self.wst:
            self.wst.join(timeout=1.0)
