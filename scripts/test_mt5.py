import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from datetime import datetime

try:
    import MetaTrader5 as mt5
except ImportError:
    print("Error: MetaTrader5 package is not installed. Run: pip install metatrader5")
    sys.exit(1)

from aegis.config import settings


def main():
    print("=" * 65)
    print("       AEGIS // METATRADER 5 LIVE CONNECTION DIAGNOSTIC")
    print("=" * 65)

    print("\n[1] Initializing connection to MetaTrader 5 terminal...")
    if settings.mt5_path:
        init_ok = mt5.initialize(path=settings.mt5_path)
    else:
        init_ok = mt5.initialize()

    if not init_ok:
        err = mt5.last_error()
        print(f"[-] FAILED to initialize MT5: {err}")
        print("\nTroubleshooting tips:")
        print("  1. Make sure the MetaTrader 5 terminal is installed and running.")
        print("  2. In MT5, go to Tools -> Options -> Expert Advisors and check 'Allow Algo Trading'.")
        return

    print("[+] MetaTrader 5 Terminal initialized successfully!")
    term_info = mt5.terminal_info()
    if term_info:
        print(f"    Terminal Build: {term_info.build} | Connected: {term_info.connected} | Path: {term_info.path}")

    # Optional login
    if settings.mt5_account and settings.mt5_password and settings.mt5_server:
        print(f"\n[2] Logging in to account #{settings.mt5_account} on server {settings.mt5_server}...")
        login_ok = mt5.login(
            login=settings.mt5_account,
            password=settings.mt5_password,
            server=settings.mt5_server,
        )
        if not login_ok:
            print(f"[-] Login failed: {mt5.last_error()}")
        else:
            print("[+] Login successful!")

    # Account info
    acc = mt5.account_info()
    if acc:
        print("\n" + "-" * 65)
        print("               MT5 ACCOUNT STATUS SUMMARY")
        print("-" * 65)
        print(f" Account Number : {acc.login}")
        print(f" Trade Server   : {acc.server}")
        print(f" Account Name   : {acc.name}")
        print(f" Currency       : {acc.currency}")
        print(f" Leverage       : 1:{acc.leverage}")
        print(f" Balance        : ${acc.balance:,.2f}")
        print(f" Real Equity    : ${acc.equity:,.2f}")
        print(f" Free Margin    : ${acc.margin_free:,.2f}")
        print(f" Trade Allowed  : {acc.trade_allowed}")

    # Test Live Market Watch Quotes
    symbols_to_test = ["XAUUSD.ecn", "XAUUSD", "GOLD", "EURUSD.ecn", "EURUSD", "GBPUSD.ecn", "BTCUSD.ecn"]
    print("\n" + "-" * 65)
    print("               LIVE MARKET QUOTE TEST")
    print("-" * 65)

    found_any = False
    for sym in symbols_to_test:
        selected = mt5.symbol_select(sym, True)
        if selected:
            tick = mt5.symbol_info_tick(sym)
            sym_info = mt5.symbol_info(sym)
            if tick and sym_info:
                spread = round(tick.ask - tick.bid, sym_info.digits)
                print(f" [+] {sym:<10} | Bid: {tick.bid:<9} | Ask: {tick.ask:<9} | Spread: {spread} | Digits: {sym_info.digits}")
                found_any = True

    if not found_any:
        print(" [!] No default symbols found in Market Watch. Check your broker's symbol naming convention.")

    print("\n" + "=" * 65)
    print(" Diagnostic Complete. MT5 is ready for live AEGIS trading!")
    print("=" * 65)


if __name__ == "__main__":
    main()
