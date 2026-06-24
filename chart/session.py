import json
import sys
import threading
from ..utils import gen_session_id
from .study import ChartStudy

CHART_TYPES = {
    'HeikinAshi': 'BarSetHeikenAshi@tv-basicstudies-60!',
    'Renko': 'BarSetRenko@tv-prostudies-40!',
    'LineBreak': 'BarSetPriceBreak@tv-prostudies-34!',
    'Kagi': 'BarSetKagi@tv-prostudies-34!',
    'PointAndFigure': 'BarSetPnF@tv-prostudies-34!',
    'Range': 'BarSetRange@tv-basicstudies-72!',
}

class ChartSession:
    def __init__(self, client):
        self.client = client
        self._chart_session_id = gen_session_id('cs')
        self._replay_session_id = gen_session_id('rs')
        self._replay_mode = False
        self._replay_ok_cb = {}
        self.study_listeners = {}
        self._periods = {}
        self.indexes = {}
        self._infos = {}
        self._series_created = False
        self._current_series = 0

        self.callbacks = {
            'seriesLoaded': [],
            'symbolLoaded': [],
            'update': [],
            'replayLoaded': [],
            'replayPoint': [],
            'replayResolution': [],
            'replayEnd': [],
            'event': [],
            'error': []
        }

        # Dynamic nested study constructor
        self.Study = lambda indicator: ChartStudy(self, indicator)

        self.client.sessions[self._chart_session_id] = {
            'type': 'chart',
            'onData': self._on_chart_data
        }

        self.client.sessions[self._replay_session_id] = {
            'type': 'replay',
            'onData': self._on_replay_data
        }

        self.client.send('chart_create_session', [self._chart_session_id])

    @property
    def periods(self):
        """Sorted list of chart period bars (OHLCV)"""
        return sorted(self._periods.values(), key=lambda p: p['time'], reverse=True)

    @property
    def infos(self):
        """Symbol resolving metadata info"""
        return self._infos

    def _on_chart_data(self, packet):
        p_type = packet.get('type')
        p_data = packet.get('data')

        # If key is string and listener matches, dispatch
        if isinstance(p_data, (list, tuple)) and len(p_data) > 1 and isinstance(p_data[1], str) and p_data[1] in self.study_listeners:
            self.study_listeners[p_data[1]](packet)
            return

        if p_type == 'symbol_resolved':
            if isinstance(p_data, (list, tuple)) and len(p_data) > 2:
                self._infos = dict(p_data[2])
                self._infos['series_id'] = p_data[1]
            self._handle_event('symbolLoaded')
            return

        if p_type in ['timescale_update', 'du']:
            changes = []
            updates = p_data[1] if (isinstance(p_data, (list, tuple)) and len(p_data) > 1) else {}
            for k in updates.keys():
                changes.append(k)
                if k == '$prices':
                    periods = updates['$prices']
                    if not periods or 's' not in periods:
                        continue
                    for p in periods['s']:
                        val = p['v']
                        # map index to timestamp
                        self.indexes[p['i']] = val[0]
                        self._periods[val[0]] = {
                            'time': val[0],
                            'open': val[1] if len(val) > 1 else None,
                            'max': val[2] if len(val) > 2 else None,
                            'min': val[3] if len(val) > 3 else None,
                            'close': val[4] if len(val) > 4 else None,
                            'volume': round(val[5] * 100) / 100 if (len(val) > 5 and val[5] is not None) else 0.0
                        }
                    continue

                if k in self.study_listeners:
                    self.study_listeners[k](packet)

            self._handle_event('update', changes)
            return

        if p_type == 'symbol_error':
            self._handle_error(
                f"({p_data[1]}) Symbol error:" if (isinstance(p_data, (list, tuple)) and len(p_data) > 1) else "Symbol error:",
                p_data[2] if (isinstance(p_data, (list, tuple)) and len(p_data) > 2) else ""
            )
            return

        if p_type == 'series_error':
            self._handle_error('Series error:', p_data[3] if (isinstance(p_data, (list, tuple)) and len(p_data) > 3) else "")
            return

        if p_type == 'critical_error':
            self._handle_error(
                'Critical error:',
                p_data[1] if (isinstance(p_data, (list, tuple)) and len(p_data) > 1) else "",
                p_data[2] if (isinstance(p_data, (list, tuple)) and len(p_data) > 2) else ""
            )

    def _on_replay_data(self, packet):
        p_type = packet.get('type')
        p_data = packet.get('data')
        
        if not isinstance(p_data, (list, tuple)):
            return

        if p_type == 'replay_ok':
            req_id = p_data[1] if len(p_data) > 1 else None
            if req_id in self._replay_ok_cb:
                self._replay_ok_cb[req_id]()
                del self._replay_ok_cb[req_id]
            return

        if p_type == 'replay_instance_id':
            self._handle_event('replayLoaded', p_data[1] if len(p_data) > 1 else None)
            return

        if p_type == 'replay_point':
            self._handle_event('replayPoint', p_data[1] if len(p_data) > 1 else None)
            return

        if p_type == 'replay_resolutions':
            self._handle_event(
                'replayResolution',
                p_data[1] if len(p_data) > 1 else None,
                p_data[2] if len(p_data) > 2 else None
            )
            return

        if p_type == 'replay_data_end':
            self._handle_event('replayEnd')
            return

        if p_type == 'critical_error':
            self._handle_error(
                'Critical error:',
                p_data[1] if len(p_data) > 1 else "",
                p_data[2] if len(p_data) > 2 else ""
            )

    def set_series(self, timeframe='240', range_val=100, reference=None):
        """Set timeframe and candle count range"""
        if not self._current_series:
            self._handle_error('Please set the market before setting series')
            return

        calc_range = range_val if reference is None else ['bar_count', reference, range_val]
        self._periods = {}

        cmd = 'modify_series' if self._series_created else 'create_series'
        self.client.send(cmd, [
            self._chart_session_id,
            '$prices',
            's1',
            f"ser_{self._current_series}",
            timeframe,
            '' if self._series_created else calc_range
        ])
        self._series_created = True

    def set_market(self, symbol, options=None):
        """Set chart target symbol and settings"""
        if options is None:
            options = {}

        self._periods = {}

        if self._replay_mode:
            self._replay_mode = False
            self.client.send('replay_delete_session', [self._replay_session_id])

        symbol_init = {
            'symbol': symbol or 'BTCEUR',
            'adjustment': options.get('adjustment', 'splits')
        }

        if options.get('backadjustment'):
            symbol_init['backadjustment'] = 'default'
        if options.get('session'):
            symbol_init['session'] = options['session']
        if options.get('currency'):
            symbol_init['currency-id'] = options['currency']

        if options.get('replay'):
            if not self._replay_mode:
                self._replay_mode = True
                self.client.send('replay_create_session', [self._replay_session_id])

            self.client.send('replay_add_series', [
                self._replay_session_id,
                'req_replay_addseries',
                f"={json.dumps(symbol_init, separators=(',', ':'))}",
                options.get('timeframe', '240')
            ])

            self.client.send('replay_reset', [
                self._replay_session_id,
                'req_replay_reset',
                options['replay']
            ])

        complex_mode = options.get('type') or options.get('replay')
        chart_init = {} if complex_mode else symbol_init

        if complex_mode:
            if options.get('replay'):
                chart_init['replay'] = self._replay_session_id
            chart_init['symbol'] = symbol_init
            chart_type_val = options.get('type')
            if chart_type_val:
                chart_init['type'] = CHART_TYPES.get(chart_type_val, chart_type_val)
                if options.get('inputs'):
                    chart_init['inputs'] = dict(options['inputs'])

        self._current_series += 1

        self.client.send('resolve_symbol', [
            self._chart_session_id,
            f"ser_{self._current_series}",
            f"={json.dumps(chart_init, separators=(',', ':'))}"
        ])

        self.set_series(options.get('timeframe', '240'), options.get('range', 100), options.get('to'))

    def set_timezone(self, timezone):
        """Set chart timezone"""
        self._periods = {}
        self.client.send('switch_timezone', [self._chart_session_id, timezone])

    def fetch_more(self, number=1):
        """Fetch additional historical candle bars"""
        self.client.send('request_more_data', [self._chart_session_id, '$prices', number])

    def replay_step(self, number=1):
        """Trigger replay mode forward step"""
        if not self._replay_mode:
            self._handle_error('No replay session')
            return False

        req_id = gen_session_id('rsq_step')
        event = threading.Event()
        self._replay_ok_cb[req_id] = lambda: event.set()
        self.client.send('replay_step', [self._replay_session_id, req_id, number])
        return event.wait(timeout=10)

    def replay_start(self, interval=1000):
        """Start replay mode autoplay"""
        if not self._replay_mode:
            self._handle_error('No replay session')
            return False

        req_id = gen_session_id('rsq_start')
        event = threading.Event()
        self._replay_ok_cb[req_id] = lambda: event.set()
        self.client.send('replay_start', [self._replay_session_id, req_id, interval])
        return event.wait(timeout=10)

    def replay_stop(self):
        """Pause replay mode autoplay"""
        if not self._replay_mode:
            self._handle_error('No replay session')
            return False

        req_id = gen_session_id('rsq_stop')
        event = threading.Event()
        self._replay_ok_cb[req_id] = lambda: event.set()
        self.client.send('replay_stop', [self._replay_session_id, req_id])
        return event.wait(timeout=10)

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

    def on_symbol_loaded(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['symbolLoaded'].append(f) or f
        self.callbacks['symbolLoaded'].append(cb)
        return cb

    def on_update(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['update'].append(f) or f
        self.callbacks['update'].append(cb)
        return cb

    def on_replay_loaded(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['replayLoaded'].append(f) or f
        self.callbacks['replayLoaded'].append(cb)
        return cb

    def on_replay_resolution(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['replayResolution'].append(f) or f
        self.callbacks['replayResolution'].append(cb)
        return cb

    def on_replay_end(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['replayEnd'].append(f) or f
        self.callbacks['replayEnd'].append(cb)
        return cb

    def on_replay_point(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['replayPoint'].append(f) or f
        self.callbacks['replayPoint'].append(cb)
        return cb

    def on_error(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['error'].append(f) or f
        self.callbacks['error'].append(cb)
        return cb

    def send(self, t, p):
        self.client.send(t, p)

    def delete(self):
        """Close/Delete chart and replay sessions"""
        if self._replay_mode:
            self.client.send('replay_delete_session', [self._replay_session_id])
        self.client.send('chart_delete_session', [self._chart_session_id])
        if self._chart_session_id in self.client.sessions:
            del self.client.sessions[self._chart_session_id]
        if self._replay_session_id in self.client.sessions:
            del self.client.sessions[self._replay_session_id]
        self._replay_mode = False
