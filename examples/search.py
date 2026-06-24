import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tradingviewApiPython import search_market_v3, search_indicator

print("--- Searching Market Symbols for 'Apple' ---")
markets = search_market_v3('Apple')
for m in markets[:5]:
    print(f"[{m['exchange']}:{m['symbol']}] -> {m['description']} ({m['type']})")

print("\n--- Searching Indicators for 'Nadaraya' ---")
indicators = search_indicator('Nadaraya-Watson')
for ind in indicators[:3]:
    print(f"Indicator: {ind['name']} | Access: {ind['access']} | ID: {ind['id']}")
