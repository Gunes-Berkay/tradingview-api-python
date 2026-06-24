import json
import sys
from ..utils import gen_session_id
from ..classes.pine_indicator import PineIndicator
from ..classes.built_in_indicator import BuiltInIndicator
from .graphic_parser import graphic_parse

def get_inputs(options):
    if isinstance(options, PineIndicator):
        pine_inputs = {'text': options.script}
        if options.pine_id:
            pine_inputs['pineId'] = options.pine_id
        if options.pine_version:
            pine_inputs['pineVersion'] = options.pine_version

        for n, input_id in enumerate(options.inputs.keys()):
            inp = options.inputs[input_id]
            pine_inputs[input_id] = {
                'v': inp['value'] if inp['type'] != 'color' else n,
                'f': inp['isFake'],
                't': inp['type']
            }
        return pine_inputs
    elif isinstance(options, BuiltInIndicator):
        return options.options
    return options

def parse_trades(trades):
    parsed = []
    # Reverse trade execution log like JS API
    for t in reversed(trades):
        entry_tp = t['e'].get('tp', '')
        entry_type = 'short' if (entry_tp and entry_tp[0] == 's') else 'long'
        parsed.append({
            'entry': {
                'name': t['e'].get('c'),
                'type': entry_type,
                'value': t['e'].get('p'),
                'time': t['e'].get('tm'),
            },
            'exit': {
                'name': t['x'].get('c'),
                'value': t['x'].get('p'),
                'time': t['x'].get('tm'),
            },
            'quantity': t.get('q'),
            'profit': t.get('tp'),
            'cumulative': t.get('cp'),
            'runup': t.get('rn'),
            'drawdown': t.get('dd')
        })
    return parsed

class ChartStudy:
    def __init__(self, chart_session, indicator):
        if not isinstance(indicator, (PineIndicator, BuiltInIndicator)):
            raise Exception("Indicator argument must be an instance of PineIndicator or BuiltInIndicator.")

        self.chart_session = chart_session
        self.instance = indicator
        self.stud_id = gen_session_id('st')
        self._periods = {}
        self._indexes = []
        self._graphic = {}
        self._strategy_report = {
            'trades': [],
            'history': {},
            'performance': {},
        }

        self.callbacks = {
            'studyCompleted': [],
            'update': [],
            'event': [],
            'error': []
        }

        self.chart_session.study_listeners[self.stud_id] = self._on_packet

        self.chart_session.send('create_study', [
            self.chart_session.session_id,
            self.stud_id,
            'st1',
            '$prices',
            self.instance.type,
            get_inputs(self.instance)
        ])

    @property
    def periods(self):
        """Sorted list of study output values"""
        return sorted(self._periods.values(), key=lambda p: b if (b := p.get('$time')) is not None else 0, reverse=True)

    @property
    def graphic(self):
        """Parsed graphic drawings (lines, boxes, tables, labels)"""
        translator = {}
        sorted_indexes = sorted(self.chart_session.indexes.keys(), 
                                key=lambda k: self.chart_session.indexes[k], 
                                reverse=True)
        for n, r in enumerate(sorted_indexes):
            translator[r] = n

        mapped_indexes = [translator.get(i, i) for i in self._indexes]
        return graphic_parse(self._graphic, mapped_indexes)

    @property
    def strategyReport(self):
        """Strategy report summary"""
        return self._strategy_report

    @property
    def strategy_report(self):
        return self.strategyReport

    def _on_packet(self, packet):
        p_type = packet.get('type')
        p_data = packet.get('data')

        if p_type == 'study_completed':
            self._handle_event('studyCompleted')
            return

        if p_type in ['timescale_update', 'du']:
            changes = []
            data = p_data[1].get(self.stud_id) if (isinstance(p_data, (list, tuple)) and len(p_data) > 1) else None
            if not data:
                return

            if 'st' in data and data['st']:
                for p in data['st']:
                    period = {}
                    for i, plot in enumerate(p['v']):
                        if not self.instance.plots:
                            period['$time' if i == 0 else f"plot_{i - 1}"] = plot
                        else:
                            plot_name = '$time' if i == 0 else self.instance.plots.get(f"plot_{i - 1}")
                            if plot_name and plot_name not in period:
                                period[plot_name] = plot
                            else:
                                period[f"plot_{i - 1}"] = plot
                    self._periods[p['v'][0]] = period
                changes.append('plots')

            if 'ns' in data and 'd' in data['ns']:
                parsed = json.loads(data['ns']['d'])

                if 'graphicsCmds' in parsed:
                    g_cmds = parsed['graphicsCmds']
                    if 'erase' in g_cmds:
                        for instruction in g_cmds['erase']:
                            action = instruction.get('action')
                            i_type = instruction.get('type')
                            if action == 'all':
                                if not i_type:
                                    for draw_type in list(self._graphic.keys()):
                                        self._graphic[draw_type] = {}
                                elif i_type in self._graphic:
                                    del self._graphic[i_type]
                            elif action == 'one':
                                if i_type in self._graphic and instruction.get('id') in self._graphic[i_type]:
                                    del self._graphic[i_type][instruction['id']]

                    if 'create' in g_cmds:
                        for draw_type, groups in g_cmds['create'].items():
                            if draw_type not in self._graphic:
                                self._graphic[draw_type] = {}
                            for group in groups:
                                for item in group.get('data', []):
                                    self._graphic[draw_type][item['id']] = item

                    changes.append('graphic')

                def update_strategy_report(report):
                    if 'currency' in report:
                        self._strategy_report['currency'] = report['currency']
                        changes.append('report.currency')
                    if 'settings' in report:
                        self._strategy_report['settings'] = report['settings']
                        changes.append('report.settings')
                    if 'performance' in report:
                        self._strategy_report['performance'] = report['performance']
                        changes.append('report.perf')
                    if 'trades' in report:
                        self._strategy_report['trades'] = parse_trades(report['trades'])
                        changes.append('report.trades')
                    if 'equity' in report:
                        self._strategy_report['history'] = {
                            'buyHold': report.get('buyHold'),
                            'buyHoldPercent': report.get('buyHoldPercent'),
                            'drawDown': report.get('drawDown'),
                            'drawDownPercent': report.get('drawDownPercent'),
                            'equity': report.get('equity'),
                            'equityPercent': report.get('equityPercent'),
                        }
                        changes.append('report.history')

                if 'dataCompressed' in parsed:
                    from ..protocol import parse_compressed
                    decompressed = parse_compressed(parsed['dataCompressed'])
                    if 'report' in decompressed:
                        update_strategy_report(decompressed['report'])

                if 'data' in parsed and 'report' in parsed['data']:
                    update_strategy_report(parsed['data']['report'])

            if 'ns' in data and 'indexes' in data['ns'] and isinstance(data['ns']['indexes'], list):
                self._indexes = data['ns']['indexes']

            self._handle_event('update', changes)

        elif p_type == 'study_error':
            self._handle_error(
                p_data[3] if (isinstance(p_data, (list, tuple)) and len(p_data) > 3) else "",
                p_data[4] if (isinstance(p_data, (list, tuple)) and len(p_data) > 4) else ""
            )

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

    def set_indicator(self, indicator):
        """Modify current indicator inputs"""
        if not isinstance(indicator, (PineIndicator, BuiltInIndicator)):
            raise Exception("Indicator must be a PineIndicator or BuiltInIndicator.")

        self.instance = indicator
        self.chart_session.send('modify_study', [
            self.chart_session.session_id,
            self.stud_id,
            'st1',
            get_inputs(self.instance)
        ])

    def on_ready(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['studyCompleted'].append(f) or f
        self.callbacks['studyCompleted'].append(cb)
        return cb

    def on_update(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['update'].append(f) or f
        self.callbacks['update'].append(cb)
        return cb

    def on_error(self, cb=None):
        if cb is None:
            return lambda f: self.callbacks['error'].append(f) or f
        self.callbacks['error'].append(cb)
        return cb

    def remove(self):
        """Remove indicator from chart session"""
        self.chart_session.send('remove_study', [
            self.chart_session.session_id,
            self.stud_id
        ])
        if self.stud_id in self.chart_session.study_listeners:
            del self.chart_session.study_listeners[self.stud_id]
