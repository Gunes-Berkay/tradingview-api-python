import os
import sys
import time

# Add the parent directory of the package to sys.path so the example runs without installing
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tradingviewApiPython import Client

# Create a WebSocket client
client = Client()

# Initialize a Chart session
chart = client.Session.Chart()

# Set symbol and timeframe ('D' for Daily)
chart.set_market('BINANCE:BTCEUR', {
    'timeframe': 'D',
})

@chart.on_error
def on_error(*err):
    print('Chart error:', *err)

@chart.on_symbol_loaded
def on_loaded():
    print(f'Market "{chart.infos.get("description")}" successfully loaded!')

@chart.on_update
def on_update(changes):
    if not chart.periods:
        return
    last_bar = chart.periods[0]
    print(f"[{chart.infos.get('description')}]: Close: {last_bar['close']} | Open: {last_bar['open']}")

# Wait 5 seconds and update symbol to ETHEUR
time.sleep(5)
print('\nSetting market to BINANCE:ETHEUR...')
chart.set_market('BINANCE:ETHEUR', {
    'timeframe': 'D',
})

# Wait 5 seconds and change timeframe to 15 minutes
time.sleep(5)
print('\nSetting timeframe to 15 minutes...')
chart.set_series('15')

# Wait 5 seconds and delete/close the session
time.sleep(5)
print('\nClosing chart...')
chart.delete()

# End client WebSocket thread
print('Closing client...')
client.end()
