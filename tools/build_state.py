#!/usr/bin/env python3
"""Gera data/state.json do site NEXcripto a partir dos arquivos do painel.
Uso: python3 build_state.py <trades.json> <equity.json> <data_btc.csv> <data_eth.csv> <saida state.json>
"""
import csv, json, sys
from datetime import datetime, timezone

def main(trades_p, equity_p, btc_p, eth_p, out_p):
    trades = json.load(open(trades_p))["rows"]
    equity = json.load(open(equity_p))["rows"]

    def candles(path, keep=120):
        rows = list(csv.DictReader(open(path)))
        rows = rows[-keep:]
        return [{"t": r["date"], "c": float(r["close"])} for r in rows]

    fechadas = [t for t in trades if t["status"] == "FECHADA"]
    wins = [t for t in fechadas if (t.get("resultado_usd") or 0) > 0]
    tot = sum(t.get("resultado_usd") or 0 for t in fechadas)
    eq_now = equity[-1]["equity"] if equity else 1000.0
    eq_vals = [r["equity"] for r in equity]
    peak, mdd = 1000.0, 0.0
    for v in eq_vals:
        peak = max(peak, v)
        mdd = min(mdd, (v - peak) / peak)

    state = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "capital_inicial": 1000.0,
        "resumo": {
            "equity": round(eq_now, 2),
            "resultado_usd": round(eq_now - 1000.0, 2),
            "resultado_pct": round((eq_now - 1000.0) / 10.0, 2),
            "trades_fechados": len(fechadas),
            "taxa_acerto": round(100.0 * len(wins) / len(fechadas), 1) if fechadas else None,
            "expectativa_r": round(sum(t.get("resultado_r") or 0 for t in fechadas) / len(fechadas), 2) if fechadas else None,
            "drawdown_max_pct": round(mdd * 100.0, 2),
            "posicoes_abertas": sum(1 for t in trades if t["status"] == "ABERTA"),
        },
        "equity": [{"t": r["data"], "v": r["equity"]} for r in equity],
        "trades": trades,
        "candles": {"BTC": candles(btc_p), "ETH": candles(eth_p)},
    }
    json.dump(state, open(out_p, "w"), ensure_ascii=False, separators=(",", ":"))
    print("ok", out_p, "equity", eq_now, "trades", len(trades))

if __name__ == "__main__":
    main(*sys.argv[1:6])
