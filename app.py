# app.py

import os
import sys
import json
import time
import random
import asyncio
import pyfiglet
import requests
from datetime import datetime, timezone, timedelta
from quotexapi.utils.indicators import TechnicalIndicators  # Corrected import statement
from pathlib import Path
from quotexapi.expiration import (
    timestamp_to_date,
    get_timestamp_days_ago
)
from quotexapi.config import credentials
from quotexapi.stable_api import Quotex
from quotexapi.utils.processor import process_candles, get_color

__author__ = "Cleiton Leonel Creton"
__version__ = "1.0.0"

__message__ = f"""
Use in moderation, because management is everything!
Support: cleiton.leonel@gmail.com or +55 (27) 9 9577-2291
"""

USER_AGENT = "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/119.0"

custom_font = pyfiglet.Figlet(font="ansi_shadow")
ascii_art = custom_font.renderText("PyQuotex")
art_effect = f"""{ascii_art}

        author: {__author__} versão: {__version__}
        {__message__}
"""

print(art_effect)

# After the first access, the user's credentials will be available in this function.
email, password = credentials()

client = Quotex(
    email=email,
    password=password,
    lang="pt",  # Default pt -> Português.
)


# client.debug_ws_enable = True


def get_all_options():
    return """Available options:
    - test_connection
    - get_profile
    - get_balance
    - get_signal_data
    - trade_and_monitor
    - get_payment
    - get_payout
    - get_payout_by_asset
    - get_candle
    - get_candle_v2
    - get_candle_progressive
    - get_realtime_candle
    - get_candles_all_asset
    - get_realtime_sentiment
    - get_realtime_price
    - assets_open
    - get_all_assets
    - buy_simple
    - buy_and_check_win
    - buy_multiple
    - buy_pending
    - balance_refill
    - signal_machine     ← NEW: Flask UI sniper (http://localhost:5000)
    - help
    """


async def connect(attempts=5):
    check, reason = await client.connect()
    if not check:
        attempt = 0
        while attempt <= attempts:
            if not await client.check_connect():
                check, reason = await client.connect()
                if check:
                    print("Reconnected successfully!!!")
                    break
                else:
                    print("Error when reconnecting.")
                    attempt += 1
                    if Path(os.path.join(".", "session.json")).is_file():
                        Path(os.path.join(".", "session.json")).unlink()
                    print(f"Reconnecting, attempt {attempt} de {attempts}")
            elif not check:
                attempt += 1
            else:
                break

            await asyncio.sleep(5)

        return check, reason

    print(reason)

    return check, reason


async def test_connection():
    check_connect, message = await client.connect()
    is_connected = await client.check_connect()
    if not is_connected:
        check_connect, message = await client.connect()
        if check_connect:
            print(f"Reconnected successfully!!!")
        else:
            print("Error when reconnecting.")
    else:
        print(f"Connected: {is_connected}")

    print("Exiting...")

    client.close()


async def get_balance():
    check_connect, message = await client.connect()
    if check_connect:
        client.change_account("PRACTICE")
        print("Current Balance: ", await client.get_balance())

    print("Exiting...")

    client.close()


async def buy_simple():
    check_connect, message = await client.connect()
    if check_connect:
        client.change_account("PRACTICE")
        amount = 50
        asset = "BRLUSD_otc"  # "EURUSD_otc"
        direction = "call"
        duration = 180  # in seconds
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)
        if asset_data[2]:
            print("OK: Asset is open.")
            status, buy_info = await client.buy(amount, asset_name, direction, duration, time_mode="TIME")
            print(status, buy_info)
        else:
            print("ERRO: Asset is closed.")

        print("Current Balance: ", await client.get_balance())

    print("Exiting...")

    client.close()


async def get_result():
    check_connect, reason = await client.connect()
    if check_connect:
        status, operation_info = await client.get_result('3ca7d99f-744e-4d5b-9780-27e50575290d')
        print(status, operation_info)
    print("Exiting...")

    client.close()


async def get_profile():
    check_connect, message = await client.connect()
    if check_connect:
        client.change_account("REAL")
        client.set_account_mode("PRACTICE")
        profile = await client.get_profile()
        description = (
            f"\nUser: {profile.nick_name}\n"
            f"Demo Balance: {profile.demo_balance}\n"
            f"Real Balance: {profile.live_balance}\n"
            f"ID: {profile.profile_id}\n"
            f"Avatar: {profile.avatar}\n"
            f"Country: {profile.country_name}\n"
            f"Timezone: {profile.offset}"
        )
        print(description)

    print("Exiting...")

    client.close()


async def balance_refill():
    check_connect, message = await client.connect()
    if check_connect:
        # client.change_account("REAL")
        result = await client.edit_practice_balance(5000)

        print(result)

    client.close()


async def buy_and_check_win():
    check_connect, message = await client.connect()
    if check_connect:
        # client.change_account("REAL")
        print("Current Balance: ", await client.get_balance())
        amount = 50
        asset = "EURUSD_otc"  # "EURUSD_otc"
        direction = "put"
        duration = 60  # in seconds
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)
        if asset_data[2]:
            print("OK: Asset is open.")
            status, buy_info = await client.buy(amount, asset_name, direction, duration)
            print(status, buy_info)
            if status:
                print("Waiting for result...")
                if await client.check_win(buy_info["id"]):
                    print(f"\nWin!!! \nWe won, buddy!!!\nProfit: R$ {client.get_profit()}")
                else:
                    print(f"\nLoss!!! \nWe lost, buddy!!!\nLoss: R$ {client.get_profit()}")
            else:
                print("Operation failed!!!")
        else:
            print("ERRO: Asset is closed.")

        print("Current Balance: ", await client.get_balance())

    print("Exiting...")

    client.close()


async def trade_and_monitor():
    # Attempt to connect to the client
    check_connect, message = await client.connect()
    if check_connect:
        # Define trade parameters
        amount = 50
        asset = "AUDCAD_otc"
        direction = "call"
        duration = 60  # in seconds

        # Check if the asset is available for trading
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)

        if asset_data[2]:  # If the asset is open for trading
            print("OK: Asset is open.")
            try:
                # Calculate the expiration time for the trade in UTC
                expiration_time = datetime.utcnow() + timedelta(seconds=duration)
                print(f"Expiration Time (UTC): {expiration_time.strftime('%Y-%m-%d %H:%M:%S')}")

                # Attempt to execute the trade using UTC time
                status, buy_info = await client.buy(amount, asset_name, direction, duration, time_mode="TIME")
                if status:
                    # If the trade was successful, get the open price and close timestamp
                    open_price = buy_info.get('openPrice')
                    close_timestamp = buy_info.get('closeTimestamp')
                    print("Open Price:", open_price)

                    # Wait for the duration of the trade
                    await asyncio.sleep(duration)

                    # Start monitoring the real-time price of the asset
                    await client.start_realtime_price(asset_name, 60)
                    
                    # Give a small buffer for the websocket to sync the latest price
                    await asyncio.sleep(2)

                    # Get the real-time prices of the asset
                    prices = await client.get_realtime_price(asset_name)

                    if prices:
                        # Get the current price and timestamp
                        current_price = prices[-1]['price']
                        current_timestamp = prices[-1]['time']
                        print(f"Current Price: {current_price}, Open Price: {open_price}")

                        # Determine the result of the trade
                        if (direction == "call" and current_price > open_price) or (
                                direction == "put" and current_price < open_price):
                            print("Result: WIN")
                            return 'Win'
                        elif (direction == "call" and current_price <= open_price) or (
                                direction == "put" and current_price >= open_price):
                            print("Result: LOSS")
                            return 'Loss'
                        else:
                            print("Result: DOJI")
                            return 'Doji'
                    else:
                        print("Not a price direction.")
                else:
                    print("Operation failed!!!")
                    print("Buy Info:", buy_info)
            except Exception as e:
                print(f"An error occurred during the trade: {e}")
        else:
            print("ERRO: Asset is closed.")

    else:
        print("Unable to connect to client.")

    print("Exiting...")

    client.close()


async def buy_multiple(orders=10):
    order_list = [
        {"amount": 5, "asset": "EURUSD", "direction": "call", "duration": 60},
        {"amount": 10, "asset": "AUDCAD_otc", "direction": "put", "duration": 60},
        {"amount": 15, "asset": "AUDJPY_otc", "direction": "call", "duration": 60},
        {"amount": 20, "asset": "AUDUSD_otc", "direction": "put", "duration": 60},
        {"amount": 25, "asset": "CADJPY", "direction": "call", "duration": 60},
        {"amount": 30, "asset": "EURCHF_otc", "direction": "put", "duration": 60},
        {"amount": 35, "asset": "EURGBP_otc", "direction": "call", "duration": 60},
        {"amount": 40, "asset": "EURJPY", "direction": "put", "duration": 60},
        {"amount": 45, "asset": "GBPAUD_otc", "direction": "call", "duration": 60},
        {"amount": 50, "asset": "GBPJPY_otc", "direction": "put", "duration": 60},
    ]
    check_connect, message = await client.connect()
    for i in range(0, orders):
        print("\n/", 80 * "=", "/", end="\n")
        print(f"OPEND ORDER: {i + 1}")
        order = random.choice(order_list)
        print(order)
        if check_connect:
            # client.change_account("REAL")
            asset_name, asset_data = await client.get_available_asset(order['asset'], force_open=True)
            print(asset_name, asset_data)
            if asset_data[2]:
                print("OK: Asset is open.")
                status, buy_info = await client.buy(**order)
                print(status, buy_info)
            else:
                print("ERRO: Asset is closed.")
            print("Current Balance: ", await client.get_balance())
            await asyncio.sleep(2)

    print("\n/", 80 * "=", "/", end="\n")

    print("Exiting...")

    client.close()


async def buy_pending():
    check_connect, message = await client.connect()
    if check_connect:
        # client.change_account("REAL")
        amount = 50
        asset = "AUDCAD"  # "EURUSD_otc"
        direction = "call"
        duration = 60  # in seconds

        # Format d/m h:m
        open_time = "17/12 22:23" # If None, then this will be set to the equivalent of one minute in duration

        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)
        if asset_data[2]:
            print("OK: Asset is open.")
            status, buy_info = await client.open_pending(amount, asset_name, direction, duration, open_time)
            print(status, buy_info)
        else:
            print("ERRO: Asset is closed.")

        print("Current Balance: ", await client.get_balance())

    print("Exiting...")

    client.close()


async def sell_option():
    check_connect, message = await client.connect()
    if check_connect:
        # client.change_account("REAL")
        amount = 30
        asset = "EURUSD_otc"  # "EURUSD_otc"
        direction = "put"
        duration = 1000  # in seconds
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)
        if asset_data[2]:
            print("OK: Asset is open.")
            status, buy_info = await client.buy(amount, asset_name, direction, duration)
            print(status, buy_info)
            await client.sell_option(buy_info["id"])

        print("Current Balance: ", await client.get_balance())

    print("Exiting...")

    client.close()


def asset_parse(asset: str):
    new_asset = f"{asset[:3]}/{asset[3:]}"
    if "_otc" in asset:
        return new_asset.replace("_otc", " (OTC)")

    return new_asset


async def assets_open():
    check_connect, reason = await client.connect()
    if check_connect:
        print("Asset Open")
        for i in client.get_all_asset_name():
            print(i[1])
            print(i[1], await client.check_asset_open(i[0]))

    print("Exiting...")

    client.close()


async def get_all_assets():
    """
    Continuously fetches and prints all asset.

    This function connects to the client, checks if the asset.
    It waits for a specified interval between requests.
    """
    check_connect, message = await client.connect()
    if check_connect:
        codes_asset = await client.get_all_assets()
        print(codes_asset)


async def get_candle():
    candles_color = []
    check_connect, message = await client.connect()
    if check_connect:
        asset = "CHFJPY_otc"
        offset = 3600  # in seconds
        period = 60  # in seconds [5, 10, 15, 30, 60, 120, 180, 240, 300, 600, 900, 1800, 3600, 14400, 86400]
        end_from_time = time.time()
        candles = await client.get_candles(asset, end_from_time, offset, period)
        candles_data = candles
        if len(candles_data) > 0:

            if not candles_data[0].get("open"):
                candles = process_candles(candles_data, period)
                candles_data = candles

            print(asset, candles_data[-1])

            for candle in candles_data:
                color = get_color(candle)
                candles_color.append(color)

            # print(candles)
            # print(candles_color if len(candles_color) > 0 else "")
        else:
            print("No candles.")

    print("Exiting...")

    client.close()


async def get_candle_progressive():
    check_connect, reason = await client.connect()
    if check_connect:
        asset = "EURUSD_otc"
        offset = 3600  # in seconds
        period = 60  # in seconds [5, 10, 15, 30, 60, 120, 180, 240, 300, 600, 900, 1800, 3600, 14400, 86400]
        days_of_candle = 1
        list_candles = []
        size = days_of_candle * 24
        timestamp = get_timestamp_days_ago(days_of_candle)
        end_from_time = (int(timestamp) - int(timestamp) % period) + offset
        epoch_candle = timestamp_to_date(end_from_time)
        print(f"Searching for historical data from {epoch_candle} to now...")
        for i in range(size):
            epoch_candle = timestamp_to_date(end_from_time)
            # print(epoch_candle)
            candles = await client.get_candles(asset, end_from_time, offset, period, progressive=True)
            if candles:
                list_candles += candles
            if i >= size:
                offset *= 2
            end_from_time = end_from_time + offset

        lista_limpa = list({frozenset(d.items()): d for d in list_candles}.values())
        print(lista_limpa, len(lista_limpa))

    print("Exiting...")

    client.close()


async def get_payout():
    check_connect, reason = await client.connect()
    if check_connect:
        asset_data = await client.check_asset_open("EURUSD_otc")
        print(asset_data)

    print("Exiting...")

    client.close()


# Function suggested by https://t.me/Suppor_Mk in the message https://t.me/c/2215782682/1/2990
async def get_payout_by_asset():
    check_connect, reason = await client.connect()
    if check_connect:
        asset_data = client.get_payout_by_asset("AUDCAD_otc")
        print(asset_data)

    print("Exiting...")

    client.close()


async def get_payment():
    check_connect, message = await client.connect()
    if check_connect:
        all_data = client.get_payment()
        for asset_name in all_data:
            asset_data = all_data[asset_name]
            profit = f'\nProfit 1+ : {asset_data["profit"]["1M"]} | Profit 5+ : {asset_data["profit"]["5M"]}'
            status = " ==> Opened" if asset_data["open"] else " ==> Closed"
            print(asset_name, status, profit)
            print("-" * 35)

    print("Exiting...")

    client.close()


async def get_candle_v2():
    check_connect, message = await client.connect()
    if check_connect:
        asset = "EURUSD_otc"
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)
        if asset_data[2]:
            print("OK: Asset is open.")
            # 60 at 180 seconds
            candles = await client.get_candle_v2(asset_name, 60)
            print(candles)
        else:
            print("ERRO: Asset is closed.")

    print("Exiting...")

    client.close()


async def get_candles_all_asset():
    check_connect, message = await client.connect()
    if check_connect:
        offset = 3600  # in seconds
        period = 60  # in seconds
        codes_asset = await client.get_all_assets()
        for asset in codes_asset.keys():
            asset_name, asset_data = await client.get_available_asset(asset)
            if asset_data[2]:
                print(asset_name, asset_data)
                print("OK: Asset is open.")
                end_from_time = time.time()
                candles = await client.get_candles(asset, end_from_time, offset, period)
                print(candles)
            await asyncio.sleep(1)

    print("Exiting...")

    client.close()


async def get_realtime_candle():
    check_connect, message = await client.connect()
    if check_connect:
        period = 5  # in seconds [60, 120, 180, 240, 300, 600, 900, 1800, 3600, 14400, 86400]
        asset = "EURUSD_otc"
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        print(asset_name, asset_data)
        if asset_data[2]:
            print("Asset Open")
            client.start_candles_stream(asset_name, 60)
            while True:
                candles = await client.get_realtime_candles(asset_name, period)
                print(candles)
                """for _, candle in candles.items():
                    open_price = candle["open"]
                    print(f"Vela atual ({asset_name}): abertura = {open_price}", end="\r")"""
                await asyncio.sleep(1)
        else:
            print("ERRO: Asset is closed.")

    print("Exiting...")

    client.close()


async def get_realtime_sentiment():
    check_connect, message = await client.connect()
    if check_connect:
        asset = "EURUSD_otc"
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        if asset_data[2]:
            print("OK: Asset is open.")
            client.start_candles_stream(asset, 60)
            while True:
                print(await client.get_realtime_sentiment(asset_name), end="\r")
                await asyncio.sleep(0.5)
        else:
            print("ERRO: Asset is closed.")

    print("Exiting...")

    client.close()


async def get_realtime_price():
    check_connect, message = await client.connect()
    if check_connect:
        asset = "EURJPY_otc"
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        if asset_data[2]:
            print("OK: Asset is open.")
            await client.start_realtime_price(asset, 60)
            while True:
                candle_price = await client.get_realtime_price(asset_name)
                print(
                    f"Asset: {asset} "
                    f"Time: {candle_price[-1]['time']} "
                    f"Price: {candle_price[-1]['price']}",
                    end="\r"
                )
                await asyncio.sleep(0.1)
        else:
            print("ERRO: Asset is closed.")

    print("Exiting...")

    client.close()


async def get_signal_data():
    check_connect, message = await client.connect()
    if check_connect:
        client.start_signals_data()
        while True:
            signals = client.get_signal_data()
            if signals:
                print(json.dumps(signals, indent=4))
            await asyncio.sleep(1)

    print("Exiting...")

    client.close()


async def display_utc_time():
    while True:
        print(f"UTC Time: {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())}", end="\r")
        await asyncio.sleep(1)

from config.settings import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

async def send_telegram_message(message):
    """ Sends a message to your Telegram bot """
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    data = {"chat_id": TELEGRAM_CHAT_ID, "text": message}
    try:
        response = requests.post(url, data=data)
        if response.status_code == 200:
            print("📩 Telegram Alert Sent!")
        else:
            print(f"⚠️ Telegram Error: {response.text}")
    except Exception as e:
        print(f"❌ Telegram Exception: {e}")

async def synchronize_time(client):
    """Synchronize local time with Quotex server time."""
    server_time = client.api.timesync.server_timestamp
    local_time = time.time()
    time_difference = server_time - local_time
    if abs(time_difference) > 1:
        if time_difference > 0:
            time.sleep(time_difference)
        else:
            await asyncio.sleep(abs(time_difference))

async def live_utc_clock():
    """Continuously prints UTC time like a digital clock."""
    while True:
        utc_now = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        print(f"⏰ {utc_now}", end='\r', flush=True)
        await asyncio.sleep(1)

# ================== NEW STRATEGY CLASS ==================
import asyncio, time
from datetime import datetime, timezone

class QuotexKeltnerStrategyV2:
    """Adaptive EMA + Adaptive RSI + Keltner Channel Strategy"""
    def __init__(self, client, asset="EURUSD_otc"):
        self.client = client
        self.asset = asset
        self.trade_amount = 5
        self.good_hours = [13,14,15,16,17,18,19,20]

    def ema(self, prices, period=10):
        if len(prices) < period: return None
        k = 2 / (period + 1)
        ema = sum(prices[:period]) / period
        for p in prices[period:]:
            ema = (p * k) + (ema * (1 - k))
        return ema

    def keltner(self, candles, ema_period=20, atr_period=10, mult=1.5):
        if len(candles) < max(ema_period, atr_period) + 1: return None
        closes = [c['close'] for c in candles]
        highs = [c['high'] for c in candles]
        lows  = [c['low']  for c in candles]
        mid = self.ema(closes, ema_period)
        trs = []
        for i in range(1, len(candles)):
            h, l, pc = highs[i], lows[i], closes[i-1]
            trs.append(max(h-l, abs(h-pc), abs(l-pc)))
        atr = sum(trs[-atr_period:]) / atr_period
        return {'upper': mid + mult * atr, 'middle': mid, 'lower': mid - mult * atr, 'atr': atr}

    def rsi(self, prices, period=14):
        if len(prices) < period + 1:
            return None
        changes = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        gains = [max(c, 0) for c in changes]
        losses = [abs(min(c, 0)) for c in changes]
        avg_gain = sum(gains[:period]) / period
        avg_loss = sum(losses[:period]) / period
        for i in range(period, len(gains)):
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rs = float('inf') if avg_gain != 0 else 0.0
        else:
            rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))

    def structure(self, candles):
        if len(candles) < 20: return "unknown"
        highs = [c['high'] for c in candles[-20:]]
        lows  = [c['low']  for c in candles[-20:]]
        if max(highs[-10:]) > max(highs[:10]) and min(lows[-10:]) > min(lows[:10]): return "uptrend"
        if min(lows[-10:]) < min(lows[:10]) and max(highs[-10:]) < max(highs[:10]): return "downtrend"
        return "ranging"

    async def analyze(self):
        c5 = await self.client.get_candles(self.asset, time.time(), 3600, 300)
        c1 = await self.client.get_candles(self.asset, time.time(), 3600, 60)
        if not c5 or not c1 or len(c5) < 20 or len(c1) < 20:
            print("⚠️ Not enough candles yet...")
            return None

        p5 = [c['close'] for c in c5]
        highs = [c['high'] for c in c5]
        lows  = [c['low'] for c in c5]

        # 🔹 Market volatility
        avg_range = sum(h - l for h, l in zip(highs, lows)) / len(c5)
        avg_price = sum(p5) / len(p5)
        volatility = avg_range / avg_price

        # 🔹 Adaptive EMA + RSI periods
        if volatility > 0.0015:
            ema_period = 6
            rsi_period = 7
        elif volatility > 0.0008:
            ema_period = 8
            rsi_period = 10
        else:
            ema_period = 10
            rsi_period = 14

        print(f"⚙️ Adaptive EMA: {ema_period} | Adaptive RSI: {rsi_period} | Volatility: {volatility:.6f}")

        # 🔹 EMA Calculation
        ema_values = []
        for i in range(ema_period, len(p5) + 1):
            ema_values.append(self.ema(p5[:i], ema_period))

        above = sum(1 for j in range(1, 7) if p5[-j] > ema_values[-j])
        trend = "bullish" if above >= 4 else "bearish"

        kc = self.keltner(c1)
        r = self.rsi([c['close'] for c in c1], rsi_period)
        if not kc or not r:
            print("⚠️ Indicator calculation failed.")
            return None

        structure = self.structure(c1)
        price = c1[-1]['close']

        last_candle = c1[-1]
        candle_time = (
            last_candle.get('from')
            or last_candle.get('timestamp')
            or last_candle.get('open_time')
            or time.time()
        )

        # 🟡 Print live analysis
        print("\n" + "=" * 80)
        print(f"🕐 Candle Time (UTC): {datetime.utcfromtimestamp(candle_time).strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📊 Candle → Open: {last_candle.get('open', 0):.5f}, High: {last_candle.get('high', 0):.5f}, Low: {last_candle.get('low', 0):.5f}, Close: {last_candle.get('close', 0):.5f}")
        print(f"📈 Trend (5m EMA): {trend.upper()} | Structure: {structure}")
        print(f"📊 EMA({ema_period}): {ema_values[-1]:.5f} | Candles above EMA: {above}/6")
        print(f"📊 Keltner → Upper: {kc['upper']:.5f}, Middle: {kc['middle']:.5f}, Lower: {kc['lower']:.5f}")
        print(f"💹 RSI({rsi_period}): {r:.2f} | ATR: {kc['atr']:.5f}")
        print(f"💰 Current Price: {price:.5f}")
        print("=" * 80)

        return {'trend': trend, 'struct': structure, 'price': price, 'kc': kc, 'rsi': r}

    async def generate_signal(self, data):
        if not data: return None
        t, s, p, r, k = data['trend'], data['struct'], data['price'], data['rsi'], data['kc']

        if k['atr'] > p * 0.02: return None  # avoid extreme volatility

        if t == "bullish" and s != "downtrend" and p <= k['lower'] and r < 35:
            return {'act': 'CALL', 'reason': 'Bullish trend + oversold', 'conf': 'HIGH'}
        if t == "bearish" and s != "uptrend" and p >= k['upper'] and r > 65:
            return {'act': 'PUT', 'reason': 'Bearish trend + overbought', 'conf': 'HIGH'}

        if s == "ranging":
            if p <= k['lower'] and r < 30:
                return {'act': 'CALL', 'reason': 'Range bounce low', 'conf': 'MED'}
            if p >= k['upper'] and r > 70:
                return {'act': 'PUT', 'reason': 'Range reject high', 'conf': 'MED'}

        return None

    async def execute(self, signal):
        if not signal: return
        direction = "call" if signal['act'] == "CALL" else "put"
        status, info = await self.client.buy(self.trade_amount, self.asset, direction, 60)
        msg = f"🎯 {signal['act']} {self.asset} | {signal['reason']} | ${self.trade_amount}"
        print(msg)
        if not status:
            print("Trade failed:", info)

    async def run(self):
        print(f"🚀 Running Adaptive Keltner Strategy v2 on {self.asset}")
        while True:
            try:
                now = time.time(); nxt = (now // 60 + 1) * 60
                await asyncio.sleep(nxt - now + 2)
                data = await self.analyze()
                sig = await self.generate_signal(data)
                await self.execute(sig)
                await asyncio.sleep(30)
            except Exception as e:
                print("❌ Error in loop:", e)
                await asyncio.sleep(60)

# REMOVE OLD STRATEGY FUNCTIONS:
# async def run_strategy(client, asset="USDARS_otc"):
# async def test_strategy():
# (delete both functions completely)

# ================== SIGNAL MACHINE STRATEGY (Flask UI) ==================
import threading
from flask import Flask, request as flask_request, jsonify, render_template
from flask_cors import CORS

flask_app = Flask(__name__, template_folder="templates")
CORS(flask_app)

# Persistence file
TARGETS_FILE = os.path.join(os.path.dirname(__file__), "signal_targets.json")

# Shared state
signal_machine_targets = []
signal_machine_connected = False


def save_targets():
    """Save targets to disk for persistence across restarts."""
    safe = [{k: v for k, v in t.items() if k != 'last_price'} for t in signal_machine_targets]
    with open(TARGETS_FILE, 'w') as f:
        json.dump(safe, f, indent=2)


def load_targets():
    """Load targets from disk on startup."""
    global signal_machine_targets
    if os.path.exists(TARGETS_FILE):
        try:
            with open(TARGETS_FILE, 'r') as f:
                signal_machine_targets = json.load(f)
            for t in signal_machine_targets:
                t['last_price'] = None  # Reset tracking on load
            print(f"📂 [SignalMachine] Loaded {len(signal_machine_targets)} saved targets.")
        except Exception:
            signal_machine_targets = []


@flask_app.route('/')
def sm_index():
    return render_template('index.html')


@flask_app.route('/api/targets', methods=['GET'])
def sm_get_targets():
    safe = [{k: v for k, v in t.items() if k != 'last_price'} for t in signal_machine_targets]
    return jsonify(safe)


@flask_app.route('/api/targets', methods=['POST'])
def sm_add_target():
    data = flask_request.json
    data['last_price'] = None
    data['paused'] = False  # Active by default
    signal_machine_targets.append(data)
    save_targets()
    print(f"📡 [SignalMachine] New Target: {data['asset']} @ {data['price']}")
    return jsonify({"status": "deployed"})


@flask_app.route('/api/targets/<int:index>', methods=['PUT'])
def sm_update_target(index):
    """Edit/update an existing target."""
    if 0 <= index < len(signal_machine_targets):
        data = flask_request.json
        old = signal_machine_targets[index]
        # Update fields, preserve internal state
        old['asset'] = data.get('asset', old['asset'])
        old['price'] = data.get('price', old['price'])
        old['amount'] = data.get('amount', old['amount'])
        old['direction'] = data.get('direction', old['direction'])
        old['account'] = data.get('account', old['account'])
        old['duration'] = data.get('duration', old['duration'])
        old['last_price'] = None  # Reset crossing detection after edit
        save_targets()
        print(f"✏️ [SignalMachine] Updated: {old['asset']} @ {old['price']}")
        return jsonify({"status": "updated"})
    return jsonify({"status": "not_found"}), 404


@flask_app.route('/api/targets/<int:index>/toggle', methods=['POST'])
def sm_toggle_target(index):
    """Pause or resume a target."""
    if 0 <= index < len(signal_machine_targets):
        t = signal_machine_targets[index]
        t['paused'] = not t.get('paused', False)
        t['last_price'] = None  # Reset on resume
        save_targets()
        state = "PAUSED" if t['paused'] else "ACTIVE"
        print(f"⏯️ [SignalMachine] {t['asset']} → {state}")
        return jsonify({"status": state.lower()})
    return jsonify({"status": "not_found"}), 404


@flask_app.route('/api/targets/<int:index>', methods=['DELETE'])
def sm_delete_target(index):
    if 0 <= index < len(signal_machine_targets):
        removed = signal_machine_targets.pop(index)
        save_targets()
        print(f"🗑️ [SignalMachine] Removed: {removed['asset']}")
    return jsonify({"status": "removed"})


@flask_app.route('/api/status', methods=['GET'])
def sm_status():
    return jsonify({"connected": signal_machine_connected})


def run_flask_server():
    # Disable Flask's default request logging to keep terminal clean for price
    import logging
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)
    print("🌐 [SignalMachine] Dashboard: http://localhost:5000")
    flask_app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)


async def signal_machine_engine():
    """Core async engine: connects, monitors prices, fires trades on target hit."""
    global signal_machine_connected

    # Load saved targets from disk
    load_targets()

    # Start Flask in background thread
    flask_thread = threading.Thread(target=run_flask_server, daemon=True)
    flask_thread.start()

    print("🚀 [SignalMachine] Sniper Engine starting...")

    # Connect to Quotex
    check, reason = await client.connect()
    if not check:
        print(f"❌ [SignalMachine] Connection failed: {reason}")
        return
    signal_machine_connected = True
    print("✅ [SignalMachine] Connected to Quotex.")

    # Track which assets have been validated & subscribed
    validated_assets = {}

    while True:
        try:
            # Reconnect if needed
            if not await client.check_connect():
                print("\n🔄 [SignalMachine] Reconnecting...")
                check, reason = await client.connect()
                signal_machine_connected = check
                if not check:
                    await asyncio.sleep(10)
                    continue
                validated_assets.clear()

            signal_machine_connected = True

            if not signal_machine_targets:
                await asyncio.sleep(1)
                continue

            # Build output lines for all active targets
            price_lines = []

            for target in signal_machine_targets[:]:
                # Skip paused targets
                if target.get('paused', False):
                    continue

                asset = target['asset']
                target_price = float(target['price'])

                # Validate & subscribe to asset (only once)
                if asset not in validated_assets:
                    try:
                        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
                        if asset_data[2]:
                            validated_assets[asset] = asset_name
                            print(f"\n✅ Asset validated: {asset} → {asset_name}")
                            client.start_candles_stream(asset_name, 60)
                            await client.start_realtime_price(asset_name, 60)
                            await asyncio.sleep(2)  # Wait for stream to start
                        else:
                            print(f"\n❌ Asset CLOSED: {asset}")
                            continue
                    except Exception as e:
                        print(f"\n⚠️ Asset validation failed for {asset}: {e}")
                        continue

                resolved_asset = validated_assets.get(asset, asset)

                # Get live price
                try:
                    prices = await client.get_realtime_price(resolved_asset)
                except:
                    prices = None

                if not prices:
                    price_lines.append(f"  {asset} | Waiting for price data...")
                    continue

                current_price = prices[-1]['price']
                last_price = target.get('last_price')
                target['last_price'] = current_price

                # Build live price line
                diff = current_price - target_price
                arrow = "▲" if diff > 0 else "▼" if diff < 0 else "●"
                pct = abs(diff / target_price) * 100 if target_price else 0
                price_lines.append(
                    f"  📊 {asset} | {current_price:.5f} | Target: {target_price:.5f} | {diff:+.5f} {arrow} ({pct:.3f}%)"
                )

                if last_price is None:
                    continue

                # Crossing detection (handles jumps like 156.442 → 156.447 crossing 156.445)
                triggered = False
                if (last_price < target_price <= current_price):
                    triggered = True  # Crossed upward
                elif (last_price > target_price >= current_price):
                    triggered = True  # Crossed downward
                elif abs(current_price - target_price) < 0.00001:
                    triggered = True  # Exact hit

                if triggered:
                    now_str = datetime.now().strftime('%H:%M:%S')
                    print(f"\n{'='*70}")
                    print(f"🎯 TARGET HIT! {asset} = {current_price} @ {now_str}")
                    print(f"{'='*70}")

                    # Send Telegram notification
                    tg_msg = (
                        f"🎯 TARGET HIT!\n"
                        f"Asset: {asset}\n"
                        f"Target: {target_price}\n"
                        f"Hit at: {current_price}\n"
                        f"Direction: {target['direction'].upper()}\n"
                        f"Amount: ${target['amount']}\n"
                        f"Account: {target['account']}"
                    )
                    try:
                        tg_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
                        requests.post(tg_url, data={"chat_id": TELEGRAM_CHAT_ID, "text": tg_msg})
                        print("📩 Telegram alert sent!")
                    except Exception as tg_err:
                        print(f"⚠️ Telegram error: {tg_err}")

                    # Switch account
                    client.change_account(target['account'])

                    # Fixed Time Expiry: round up to next minute boundary
                    now_ts = time.time()
                    duration_min = int(target['duration'])
                    expiration_ts = (int(now_ts / 60) + duration_min) * 60

                    exp_str = datetime.fromtimestamp(expiration_ts).strftime('%H:%M:%S')
                    print(f"🔥 Executing {target['direction'].upper()} | ${target['amount']} | Expiry: {exp_str}")

                    status, info = await client.buy(
                        amount=float(target['amount']),
                        asset=resolved_asset,
                        direction=target['direction'],
                        duration=int(expiration_ts),
                        time_mode="TIME"
                    )

                    if status:
                        print(f"✅ Trade Placed! ID: {info.get('id')}")
                        try:
                            conf_msg = f"✅ Trade Placed!\nID: {info.get('id')}\n{asset} {target['direction'].upper()} ${target['amount']}\nExpiry: {exp_str}"
                            requests.post(tg_url, data={"chat_id": TELEGRAM_CHAT_ID, "text": conf_msg})
                        except:
                            pass
                    else:
                        print(f"❌ Trade Failed: {info}")

                    # Auto-pause target after hit
                    target['paused'] = True
                    target['last_price'] = None
                    save_targets()
                    print(f"⏸️ Target auto-paused. Resume from dashboard when ready.")
                    break

            # Print all price lines (clear screen effect)
            if price_lines:
                sys.stdout.write("\033[2K\r" + " | ".join([l.strip() for l in price_lines]))
                sys.stdout.flush()

            await asyncio.sleep(0.5)

        except Exception as e:
            print(f"\n⚠️ [SignalMachine] Error: {e}")
            await asyncio.sleep(3)



async def execute(argument):
    match argument:
        case "test_connection":
            return await test_connection()
        case "get_profile":
            return await get_profile()
        case "get_balance":
            return await get_balance()
        case "get_signal_data":
            return await get_signal_data()
        case "trade_and_monitor":
            return await trade_and_monitor()
        case "get_payout":
            return await get_payout()
        case "get_payout_by_asset":
            return await get_payout_by_asset()
        case "get_payment":
            return await get_payment()
        case "assets_open":
            return await assets_open()
        case "get_all_assets":
            return await get_all_assets()
        case "sell_option":
            return await sell_option()
        case "get_candle":
            return await get_candle()
        case "get_candle_v2":
            return await get_candle_v2()
        case "get_candles_all_asset":
            return await get_candles_all_asset()
        case "get_candle_progressive":
            return await get_candle_progressive()
        case "get_realtime_candle":
            return await get_realtime_candle()
        case "get_realtime_sentiment":
            return await get_realtime_sentiment()
        case "get_realtime_price":
            return await get_realtime_price()
        case "buy_simple":
            return await buy_simple()
        case "get_result":
            return await get_result()
        case "buy_and_check_win":
            return await buy_and_check_win()
        case "buy_multiple":
            return await buy_multiple()
        case "buy_pending":
            return await buy_pending()
        case "balance_refill":
            return await balance_refill()
        case "run_strategy":
            check_connect, message = await client.connect()
            if not check_connect:
                print(f"❌ Login failed: {message}")
                return
            print("✅ Logged in successfully!")
            strategy = QuotexKeltnerStrategyV2(client, asset="CADCHF_otc")
            return await strategy.run()
        case "signal_machine":
            return await signal_machine_engine()
        case "help":
            print(f"Use: {'./app' if getattr(sys, 'frozen', False) else 'python app.py'} <option>")
            return print(get_all_options())
        case _:
            return print("Invalid option. Use 'help' to get a list of options.")


async def main():
    if len(sys.argv) != 2:
        # await test_connection()
        # await get_balance()
        # await get_profile()
        # await buy_simple()
        # await get_candle()
        # await get_candles_all_asset()
        return

    option = sys.argv[1]
    await execute(option)


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(main())
    except KeyboardInterrupt:
        print("Closing at program.")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        loop.close()

# To run the new Keltner+EMA+RSI strategy, use this command in your terminal:
# 
#     python app.py run_strategy
#
# This will start the strategy with asset="XAUUSD_otc" by default.
# If you want to change the asset, edit the line in the execute() function:
#     strategy = QuotexKeltnerStrategy(client, asset="XAUUSD_otc")
# and replace "XAUUSD_otc" with your desired asset symbol.