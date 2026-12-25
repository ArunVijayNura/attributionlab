"""Creates messy raw tables for a made-up shop, plus the one thing real data never has: the truth.

The same 60,000 people are simulated again with one channel switched off. Every random draw is reused, so the
difference in orders is caused by that channel and nothing else.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

START = pd.Timestamp("2026-07-01")
# Cost of one click, in dollars. All numbers in this file are invented.
CHANNELS = {"video": 0.35, "social": 0.60, "generic_search": 1.10, "retargeting": 0.55, "email": 0.04, "brand_search": 0.80}


# How much a brand-search click raises the chance of buying. Nobody can see this number in a real report.
WORLDS = {"free_rider": 0.01, "works": 0.20}


def _people(n: int, seed: int) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    names = ["want", "video", "video_works", "social", "social_works", "generic", "retarget", "email", "brand", "buy"]
    return {k: rng.random(n) for k in names} | {"day": rng.uniform(0, 60, n), "value": rng.gamma(4, 15, n) + 10}


def _behave(p: dict[str, np.ndarray], off: str | None = None, world: str = "free_rider") -> dict[str, np.ndarray]:
    """Who touches what, and who buys. ``off`` switches one channel off."""
    on = {c: c != off for c in CHANNELS}
    video = (p["video"] < 0.22) & on["video"]
    social = (p["social"] < 0.18) & on["social"]
    # Video and social create interest in people who had none.
    interested = (p["want"] < 0.08) | (video & (p["video_works"] < 0.07)) | (social & (p["social_works"] < 0.05))
    # The other channels mostly meet people who are already interested.
    generic = (p["generic"] < np.where(interested, 0.35, 0.03)) & on["generic_search"]
    retarget = (p["retarget"] < np.where(interested, 0.45, 0.01)) & on["retargeting"]
    email = (p["email"] < np.where(interested, 0.40, 0.02)) & on["email"]
    brand = (p["brand"] < np.where(interested, 0.55, 0.0)) & on["brand_search"]
    chance = np.where(interested, 0.30 + 0.14 * generic + 0.03 * retarget + 0.05 * email + WORLDS[world] * brand, 0.001)
    return {"video": video, "social": social, "generic_search": generic, "retargeting": retarget, "email": email,
            "brand_search": brand, "buys": p["buy"] < chance}


def truth(n: int = 60_000, seed: int = 11, world: str = "free_rider") -> pd.DataFrame:
    """Orders that would vanish if a channel were switched off."""
    p = _people(n, seed)
    base = int(_behave(p, world=world)["buys"].sum())
    return pd.DataFrame([{"channel": c, "true_orders": base - int(_behave(p, c, world)["buys"].sum())} for c in CHANNELS])


def raw_tables(n: int = 60_000, seed: int = 11, world: str = "free_rider") -> dict[str, pd.DataFrame]:
    """Raw tables as they arrive: duplicate rows, missing ids, mixed-case channel names and a bot."""
    p, rng = _people(n, seed), np.random.default_rng(seed + 1)
    b = _behave(p, world=world)
    # Usual order of events, in days after the person first appears.
    delay = {"video": (0, 1), "social": (0, 4), "generic_search": (3, 8), "email": (6, 11), "retargeting": (6, 11), "brand_search": (10, 13)}
    events = []
    for channel, (lo, hi) in delay.items():
        who = np.flatnonzero(b[channel])
        day = p["day"][who] + rng.uniform(lo, hi, len(who))
        events.append(pd.DataFrame({"user_id": who, "day": day, "channel": channel, "event": "ad_click"}))
    touched = np.flatnonzero(np.any([b[c] for c in CHANNELS], axis=0) | b["buys"])
    direct = touched[rng.random(len(touched)) < 0.35]
    events.append(pd.DataFrame({"user_id": direct, "day": p["day"][direct] + rng.uniform(1, 13, len(direct)), "channel": None, "event": "visit"}))
    buyers = np.flatnonzero(b["buys"])
    order_day = p["day"][buyers] + rng.uniform(13.05, 14, len(buyers))
    for event, before in (("product_view", 0.012), ("add_to_cart", 0.006)):
        events.append(pd.DataFrame({"user_id": buyers, "day": order_day - before, "channel": None, "event": event}))
    lookers = np.setdiff1d(np.flatnonzero(b["generic_search"] | b["brand_search"] | b["email"] | b["retargeting"]), buyers)
    for event, share in (("product_view", 0.6), ("add_to_cart", 0.2)):
        who = lookers[rng.random(len(lookers)) < share]
        events.append(pd.DataFrame({"user_id": who, "day": p["day"][who] + 13.5 + (event == "add_to_cart") * 0.004, "channel": None, "event": event}))

    ev = pd.concat(events, ignore_index=True)
    ev["user_id"] = "u" + ev["user_id"].astype(str).str.zfill(6)
    bot = pd.DataFrame({"user_id": "u_bot", "day": np.sort(rng.uniform(0, 60, 4_000)), "channel": "social", "event": "ad_click"})
    ev = pd.concat([ev, bot], ignore_index=True).sort_values("day", kind="stable").reset_index(drop=True)
    ev.insert(0, "event_id", np.arange(len(ev)))
    ev["ts"] = (START + pd.to_timedelta((ev.pop("day") * 86_400).round().astype(int), unit="s")).astype("datetime64[us]")
    shout = rng.random(len(ev)) < 0.10
    ev.loc[shout, "channel"] = ev.loc[shout, "channel"].str.upper()
    ev.loc[rng.random(len(ev)) < 0.005, "user_id"] = None
    ev = pd.concat([ev, ev.sample(frac=0.03, random_state=seed)], ignore_index=True)  # sent twice

    orders = pd.DataFrame({
        "order_id": np.arange(len(buyers)), "user_id": [f"u{i:06d}" for i in buyers],
        "ts": (START + pd.to_timedelta((order_day * 86_400).round().astype(int), unit="s")).astype("datetime64[us]"),
        "revenue": p["value"][buyers].round(2),
    })
    spend = pd.DataFrame([{"channel": c, "spend": round(float(b[c].sum() * cpc), 2)} for c, cpc in CHANNELS.items()])
    return {"raw_events": ev, "raw_orders": orders, "raw_spend": spend, "truth": truth(n, seed, world)}
