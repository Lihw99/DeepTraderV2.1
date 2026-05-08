# coding=utf-8
"""
简单均线策略 — 迁移版
原始策略：平安银行 5日均线策略（run_daily 分时段执行）
回测区间: 2020-03-01 ~ 2026-05-04, 本金 10000
"""
from jq_trader import JQStrategy, Backtester
from jq_trader.data import get_bars
from jq_trader.trade import get_trades


class SimpleMaStrategy(JQStrategy):
    def initialize(self, context):
        # 要操作的股票：平安银行
        self.g.security = '000001.SZ'

    def handle_data(self, context, data):
        security = self.g.security
        # 获取过去5天收盘价
        close_data = get_bars(security, count=5, frequency='1d', fields=['close'])
        if len(close_data) < 5:
            return

        # 取得过去五天的平均价格
        MA5 = close_data['close'].mean()
        # 取得上一时间点价格
        current_price = close_data['close'][-1]
        # 取得当前的现金
        cash = self.broker.get_cash()

        # 如果上一时间点价格高出五天平均价1%, 则全仓买入
        if (current_price > 1.01 * MA5) and (cash > 0):
            self.log("价格高于均价 1%%, 买入 %s" % (security))
            self.order_value(security, cash)
        # 如果上一时间点价格低于五天平均价, 则空仓卖出
        elif current_price < MA5:
            pos = self.get_position(security)
            if pos["amount"] > 0:
                self.log("价格低于均价, 卖出 %s" % (security))
                self.order_target(security, 0)

    def after_trading_end(self, context):
        trades = get_trades(self)
        if trades:
            for _trade in trades:
                self.log('成交记录：' + str(_trade))


if __name__ == "__main__":
    bt = Backtester(
        strategy=SimpleMaStrategy,
        stock="000001.SZ",
        start_date="20251009",
        end_date="20260401",
        initial_cash=100000,
    )
    bt.run()
