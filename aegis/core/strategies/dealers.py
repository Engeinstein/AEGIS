class DealerInventoryMap:
    id = "dealer_inventory_map"
    name = "Dealer Inventory Map (Spot)"
    tag = "Dealer Skew"
    regime = "ANY"

    def evaluate(self, df, prev, latest) -> dict:
        """
        Evaluates current Spot price against the mapped dealer inventory walls
        cached in our State Manager.
        """
        orch = getattr(self, "orch", None)
        if not orch or not hasattr(orch, "state_manager"):
            return self._default_inactive()

        cached_signals = getattr(orch.state_manager, "investing_greeks_signals", None)
        if not cached_signals:
            return self._default_inactive()

        price = float(latest["close"])
        session = cached_signals.get("session", "Asian")
        pivot = cached_signals.get("main_reclaim_pivot")
        support = cached_signals.get("active_dealers_support")
        shelf = cached_signals.get("dealers_absorption_shelf")
        wall = cached_signals.get("immediate_hedge_wall")
        ceiling = cached_signals.get("upper_inventory_ceiling")

        if not pivot:
            return self._default_inactive()

        # Proximity Checks
        near_support = support and abs(price - support) <= 2.5
        near_wall = wall and abs(price - wall) <= 2.5

        is_buy = near_support and price > support
        is_sell = near_wall and price < wall

        conds = {
            "greeks_data_present": True,
            "session_active": True,
            "price_reclaiming_pivot": price >= pivot
        }

        rules = [
            f"[✓] Spot Option Chain Active ({session} Session)",
            f"[✓] Main Reclaim Pivot Balance Line: ${pivot:.1f}",
            f"[{'✓' if price >= pivot else '×'}] Spot Price (${price:.2f}) Above Pivot"
        ]

        if is_buy:
            rules.append(f"[✓] Proximity Trigger: Near Dealers Support Floor (${support:.1f})")
        elif is_sell:
            rules.append(f"[✓] Proximity Trigger: Near Overhead Hedge Wall Cap (${wall:.1f})")
        else:
            rules.append(f"[×] Range Bounds: Floor (${support or 0:.1f}) | Cap (${wall or 0:.1f})")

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
                "session_active": False,
                "price_reclaiming_pivot": False
            },
            "rules": [
                "[×] Awaiting Spot Options Dealer Map import",
                "[×] Use the Dealer Map tab on your sidebar to paste data",
                "[×] Session Inventory walls check: PENDING"
            ],
            "force_status": "AWAITING FEED"
        }
