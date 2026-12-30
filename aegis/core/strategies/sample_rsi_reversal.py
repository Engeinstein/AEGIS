class SampleRSIReversal:
    id = "sample_rsi_reversal"
    name = "Sample RSI Reversal (Demo)"
    tag = "Reversal"
    regime = "MEAN_REVERSION"

    def evaluate(self, df, prev, latest) -> dict:
        """
        Evaluates a simple RSI reversal strategy.
        - Buy Setup: RSI crosses below 30 and price is above EMA 50 (momentum pullback).
        - Sell Setup: RSI crosses above 70 and price is below EMA 50.
        """
        price = float(latest["close"])
        rsi = float(latest["rsi"])
        ema_50 = float(latest["ema_50"])

        is_buy = rsi < 30 and price > ema_50
        is_sell = rsi > 70 and price < ema_50

        # Define individual checklist rules
        conds = {
            "rsi_extreme": rsi < 30 or rsi > 70,
            "ema_filter": (price > ema_50 if rsi < 30 else price < ema_50) if (rsi < 30 or rsi > 70) else False
        }

        rules = [
            f"[{'✓' if rsi < 30 or rsi > 70 else '×'}] RSI Extreme Check (RSI: {rsi:.1f} vs Limits 30/70)",
            f"[{'✓' if conds['ema_filter'] else '×'}] Trend Alignment (Price: {price:.2f} vs EMA50: {ema_50:.2f})"
        ]

        direction = "buy" if is_buy else ("sell" if is_sell else None)

        return {
            "is_trigger": is_buy or is_sell,
            "direction": direction,
            "conditions": conds,
            "rules": rules
        }
