# coding=utf-8
"""
双均线策略 — 回测验证
回测区间: 2020-03-01 ~ 2026-05-04, 本金 10000
"""
from jq_trader import JQStrategy, Backtester


class MaCrossStrategy(JQStrategy):
    def initialize(self, context):
        context.stock = "000001.SZ"
        self.g.short_ma = 5
        self.g.long_ma = 20

    def handle_data(self, context, data):
        closes = self.history(self.g.long_ma, fields="close", df=False)
        if isinstance(closes, list) and len(closes) < self.g.long_ma:
            return

        ma5 = sum(closes[-self.g.short_ma:]) / self.g.short_ma
        ma20 = sum(closes[-self.g.long_ma:]) / self.g.long_ma

        pos = self.get_position()
        if ma5 > ma20 and pos["amount"] == 0:
            self.order(context.stock, 100)
        elif ma5 < ma20 and pos["amount"] > 0:
            self.order(context.stock, -pos["amount"])


if __name__ == "__main__":
    bt = Backtester(
        strategy=MaCrossStrategy,
        stock="000001.SZ",
        start_date="20251009",
        end_date="20260401",
        initial_cash=100000,
    )
    bt.run()
