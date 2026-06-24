import os
import sys
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from tradingviewApiPython import Client, get_indicator

# Steps to obtain session credentials:
# 1. Open TradingView in your web browser and log in.
# 2. Open Developer Tools (F12) -> Application/Storage tab -> Cookies.
# 3. Locate the 'sessionid' and 'sessionid_sign' cookie values and copy them below.
SESSION_ID = 'f5xzhe5fut83lojnxgegf5vefanibiff'
SIGNATURE = 'v3:hLReZZdku/u24IM3McehFirbQMYEfDV/0fyiOOKsSuY='

def start():
    try:
        # Initialize client with credentials to bypass CAPTCHAs/limits
        client = Client(token=SESSION_ID, signature=SIGNATURE)
        chart = client.Session.Chart()

        chart.set_market('BINANCE:ETHUSDT', {
            'timeframe': '60',  # 1 hour chart
        })

        @chart.on_symbol_loaded
        def on_symbol_loaded():
            print(f"Market loaded: {chart.infos.get('description')}")
            
            try:
                print("Fetching custom indicator details...")
                # Fetch Nadaraya-Watson indicator metadata by public ID
                target_ind = get_indicator('PUB;c2a817e7470b41c2bed3d9fe8ed1a18a', '1')
                
                # Create study on the chart
                study = chart.Study(target_ind)

                @study.on_ready
                def on_study_ready():
                    print(f"Indicator ({target_ind.shortDescription}) is active and ready!")

                @study.on_update
                def on_study_update(changes):
                    if study.periods:
                        print("--- LIVE INDICATOR VALUES ---")
                        print(study.periods[0])

                @study.on_error
                def on_study_error(err):
                    print("Indicator Error:", err)

            except Exception as ind_err:
                print("Error loading indicator:", ind_err)

        @chart.on_error
        def on_chart_error(*err):
            print("Chart Error:", *err)

        # Let the client stream for 15 seconds
        time.sleep(15)
        
        # Cleanup
        chart.delete()
        client.end()

    except Exception as e:
        print("General error:", e)

if __name__ == '__main__':
    start()
