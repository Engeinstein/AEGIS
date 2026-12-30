class BarchartGoldGreeks:
    id = "barchart_gold_greeks"
    name = "Barchart Options Greeks Engine"
    tag = "Options Greeks"
    regime = "ANY"

    def evaluate(self, df, prev, latest) -> dict:
        """
        Evaluates Barchart options greeks signals cached in the State Manager.
        Determines highest-conviction Reversal Buy (Calls), Reversal Sell (Puts),
        and Breakout levels, fully mapped to Spot XAUUSD using the basis spread.
        """
        # Retrieve state from injected orchestrator reference
        orch = getattr(self, "orch", None)
        if not orch or not hasattr(orch, "state_manager"):
            return self._default_inactive()

        cached_signals = getattr(orch.state_manager, "barchart_greeks_signals", None)
        if not cached_signals:
            return self._default_inactive()

        reversal_buys = cached_signals.get("reversal_buys", [])
        reversal_sells = cached_signals.get("reversal_sells", [])
        breakouts = cached_signals.get("breakouts", [])
        atm_iv = cached_signals.get("atm_iv", 0.0)
        basis_offset = cached_signals.get("basis_offset", 0.0)

        is_buy = len(reversal_buys) > 0
        is_sell = len(reversal_sells) > 0

        conds = {
            "greeks_data_present": True,
            "reversal_skew": is_buy or is_sell,
            "implied_vol_checked": atm_iv > 0.0
        }

        rules = [
            "[✓] Barchart Options Greeks Cache Loaded",
            f"[✓] Basis Offset Spread: ${basis_offset:.2f}",
            f"[✓] ATM Implied Volatility: {atm_iv:.2f}%"
        ]

        if is_buy:
            top = reversal_buys[0]
            rules.append(f"[✓] Call Reversal Skew: Buy Spot at ${top['spot_strike']:.2f} (Score: {top['score']}/11, Strike: {top['strike']})")
        elif is_sell:
            top = reversal_sells[0]
            rules.append(f"[✓] Put Reversal Skew: Sell Spot at ${top['spot_strike']:.2f} (Score: {top['score']}/11, Strike: {top['strike']})")
        else:
            rules.append("[×] Call/Put Skew is neutral (Threshold score >= 9 not met)")

        if breakouts:
            rules.append(f"[✓] Active Breakouts Scored: {len(breakouts)} strikes detected")

        direction = "buy" if is_buy else ("sell" if is_sell else None)

        return {
            "is_trigger": is_buy or is_sell,
            "direction": direction,
            "conditions": conds,
            "rules": rules
        }

    def _default_inactive(self) -> dict:
        return {
            "is_trigger": False,
            "direction": None,
            "conditions": {
                "greeks_data_present": False,
                "reversal_skew": False,
                "implied_vol_checked": False
            },
            "rules": [
                "[×] Awaiting COMEX Gold Options Greeks data feed",
                "[×] Use the Options Greeks panel to import/paste Barchart data",
                "[×] Spot-Futures Basis Spread check: PENDING"
            ],
            "force_status": "AWAITING FEED"
        }
