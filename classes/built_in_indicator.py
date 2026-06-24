import time
import math

DEFAULT_VALUES = {
    'Volume@tv-basicstudies-241': {
        'length': 20,
        'col_prev_close': False,
    },
    'VbPFixed@tv-basicstudies-241': {
        'rowsLayout': 'Number Of Rows',
        'rows': 24,
        'volume': 'Up/Down',
        'vaVolume': 70,
        'subscribeRealtime': False,
        'first_bar_time': float('nan'),
        'last_bar_time': int(time.time() * 1000),
        'extendToRight': False,
        'mapRightBoundaryToBarStartTime': True,
    },
    'VbPFixed@tv-basicstudies-241!': {
        'rowsLayout': 'Number Of Rows',
        'rows': 24,
        'volume': 'Up/Down',
        'vaVolume': 70,
        'subscribeRealtime': False,
        'first_bar_time': float('nan'),
        'last_bar_time': int(time.time() * 1000),
    },
    'VbPFixed@tv-volumebyprice-53!': {
        'rowsLayout': 'Number Of Rows',
        'rows': 24,
        'volume': 'Up/Down',
        'vaVolume': 70,
        'subscribeRealtime': False,
        'first_bar_time': float('nan'),
        'last_bar_time': int(time.time() * 1000),
    },
    'VbPSessions@tv-volumebyprice-53': {
        'rowsLayout': 'Number Of Rows',
        'rows': 24,
        'volume': 'Up/Down',
        'vaVolume': 70,
        'extendPocRight': False,
    },
    'VbPSessionsRough@tv-volumebyprice-53!': {
        'volume': 'Up/Down',
        'vaVolume': 70,
    },
    'VbPSessionsDetailed@tv-volumebyprice-53!': {
        'volume': 'Up/Down',
        'vaVolume': 70,
        'subscribeRealtime': False,
        'first_visible_bar_time': float('nan'),
        'last_visible_bar_time': int(time.time() * 1000),
    },
    'VbPVisible@tv-volumebyprice-53': {
        'rowsLayout': 'Number Of Rows',
        'rows': 24,
        'volume': 'Up/Down',
        'vaVolume': 70,
        'subscribeRealtime': False,
        'first_visible_bar_time': float('nan'),
        'last_visible_bar_time': int(time.time() * 1000),
    },
}

class BuiltInIndicator:
    def __init__(self, indicator_type=''):
        if not indicator_type:
            raise Exception(f"Wrong built-in indicator type \"{indicator_type}\".")

        self._type = indicator_type
        self._options = {}
        if indicator_type in DEFAULT_VALUES:
            self._options = dict(DEFAULT_VALUES[indicator_type])

    @property
    def type(self):
        return self._type

    @property
    def options(self):
        return self._options

    def set_option(self, key, value, force=False):
        """Set an indicator option"""
        if force:
            self._options[key] = value
            return

        defaults = DEFAULT_VALUES.get(self._type, {})
        if key in defaults:
            required_type = type(defaults[key])
            val_type = type(value)
            
            # Allow numeric cross assignment (int to float and vice-versa)
            is_numeric_check = (required_type in (int, float)) and (val_type in (int, float))
            if not is_numeric_check and required_type != val_type:
                raise Exception(f"Wrong '{key}' value type '{val_type.__name__}' (must be '{required_type.__name__}')")
        else:
            raise Exception(f"Option '{key}' is denied with '{self._type}' indicator")

        self._options[key] = value
