# coding=utf-8
"""
providers/akshare_provider.py — AkShare 数据源Provider
=====================================================
使用 AkShare 库实现 DataProvider 接口，无需 token。
依赖: pip install akshare
"""

import pandas as pd
from .base import DataProvider


def _to_ak_symbol(code: str) -> str:
    """将 jq_trader 代码（000001.SZ）转为 AkShare 格式（000001）"""
    if "." in code:
        return code.split(".")[0]
    return code


def _to_ak_date(date_str: str) -> str:
    """将日期统一转为 YYYYMMDD 格式"""
    if not date_str:
        return None
    return date_str.replace("-", "")


class AkShareProvider(DataProvider):
    """AkShare 数据源Provider（无需token）"""

    @property
    def name(self) -> str:
        return "akshare"

    def daily(self, ts_code: str, start_date: str, end_date: str, adjust: str = "front") -> pd.DataFrame:
        """
        AkShare: ak.stock_zh_a_hist(symbol, period="daily", start_date, end_date, adjust)
        """
        try:
            import akshare as ak

            symbol = _to_ak_symbol(ts_code)
            start_date = _to_ak_date(start_date)
            end_date = _to_ak_date(end_date)

            adjust_map = {"front": "qfq", "back": "hfq", "none": "none"}
            adj = adjust_map.get(adjust, "qfq")

            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust=adj,
            )
            if df is None or df.empty:
                return pd.DataFrame()

            # AkShare 列名：日期, 开盘, 收盘, 最高, 最低, 成交量, ...
            rename_map = {
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
            }
            df = df.rename(columns=rename_map)
            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

            return df[["date", "open", "high", "low", "close", "volume"]]

        except Exception as e:
            print(f"[AkShareProvider] daily failed: {e}")
            return pd.DataFrame()

    def trade_cal(self, start_date: str = None, end_date: str = None, is_open: str = "1") -> pd.DataFrame:
        """AkShare: ak.toolTradeCal()"""
        try:
            import akshare as ak

            start_date = _to_ak_date(start_date)
            end_date = _to_ak_date(end_date)

            df = ak.toolTradeCal(start_date=start_date, end_date=end_date)
            if df is None or df.empty:
                return pd.DataFrame()

            # AkShare 返回列: calendar_date, is_trading_day
            # 转为 Tushare 格式的 cal_date
            if "calendar_date" in df.columns:
                df = df.rename(columns={"calendar_date": "cal_date"})
            if is_open == "1":
                df = df[df["is_trading_day"] == True]
            elif is_open == "0":
                df = df[df["is_trading_day"] == False]

            return df

        except Exception as e:
            print(f"[AkShareProvider] trade_cal failed: {e}")
            return pd.DataFrame()

    def index_weight(self, index_code: str) -> pd.DataFrame:
        """AkShare: 不直接支持，用 index_zh_a_cons 代替（见下面 AkShare 特有方法）"""
        return pd.DataFrame()  # AkShare 没有 index_weight 等价物

    def stock_basic(self, fields: str = None) -> pd.DataFrame:
        """AkShare: ak.stock_info_a_code_name()"""
        try:
            import akshare as ak

            df = ak.stock_info_a_code_name()
            if df is not None and not df.empty:
                df = df.rename(columns={"code": "ts_code", "name": "name"})
            return df

        except Exception as e:
            print(f"[AkShareProvider] stock_basic failed: {e}")
            return pd.DataFrame()

    def kpl_concept_cons(self, ts_code: str = None, trade_date: str = None) -> pd.DataFrame:
        """AkShare: 无开盘啦数据等价物"""
        return pd.DataFrame()

    def daily_basic(self, ts_code: str, start_date: str, end_date: str, fields: str = None) -> pd.DataFrame:
        """AkShare: ak.stock_a_valuation()（单只股票）"""
        try:
            import akshare as ak

            symbol = _to_ak_symbol(ts_code)
            start_date = _to_ak_date(start_date)
            end_date = _to_ak_date(end_date)

            df = ak.stock_a_valuation(symbol=symbol)
            if df is None or df.empty:
                return pd.DataFrame()

            rename_map = {
                "股票代码": "ts_code",
                "交易日期": "trade_date",
                "收盘": "close",
                "市盈率(动态)": "pe_ttm",
                "市净率": "pb",
            }
            df = df.rename(columns=rename_map)
            if "trade_date" in df.columns:
                df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.strftime("%Y-%m-%d")
            return df

        except Exception as e:
            print(f"[AkShareProvider] daily_basic failed: {e}")
            return pd.DataFrame()

    def fina_indicator(self, ts_code: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """AkShare: ak.stock_financial_indicator_sina()"""
        try:
            import akshare as ak

            symbol = _to_ak_symbol(ts_code)
            df = ak.stock_financial_indicator_sina(symbol=symbol)
            if df is not None and not df.empty and "报告日期" in df.columns:
                df["trade_date"] = pd.to_datetime(df["报告日期"]).dt.strftime("%Y-%m-%d")
            return df

        except Exception as e:
            print(f"[AkShareProvider] fina_indicator failed: {e}")
            return pd.DataFrame()

    def tick_data(self, ts_code: str, trade_date: str) -> pd.DataFrame:
        """AkShare: ak.stock_zh_a_tick()"""
        try:
            import akshare as ak

            symbol = _to_ak_symbol(ts_code)
            trade_date = _to_ak_date(trade_date)
            df = ak.stock_zh_a_tick(symbol=symbol, date=trade_date)
            return df if df is not None else pd.DataFrame()

        except Exception as e:
            print(f"[AkShareProvider] tick_data failed: {e}")
            return pd.DataFrame()

    def moneyflow(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """AkShare: ak.stock_money_flow()"""
        try:
            import akshare as ak

            symbol = _to_ak_symbol(ts_code)
            df = ak.stock_money_flow(symbol=symbol)
            if df is not None and not df.empty:
                rename_map = {
                    "股票代码": "code",
                    "交易日期": "trade_date",
                }
                df = df.rename(columns=rename_map)
                if "trade_date" in df.columns:
                    df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.strftime("%Y-%m-%d")
                return df
            return pd.DataFrame()

        except Exception as e:
            print(f"[AkShareProvider] moneyflow failed: {e}")
            return pd.DataFrame()

    def top_list(self, trade_date: str) -> pd.DataFrame:
        """AkShare: ak.daily_billboard()"""
        try:
            import akshare as ak

            trade_date = _to_ak_date(trade_date)
            df = ak.daily_billboard(start_date=trade_date, end_date=trade_date)
            return df if df is not None else pd.DataFrame()

        except Exception as e:
            print(f"[AkShareProvider] top_list failed: {e}")
            return pd.DataFrame()

    def stk_limit(self, ts_code: str = None, trade_date: str = None) -> pd.DataFrame:
        """AkShare: ak.stock_limit()"""
        try:
            import akshare as ak

            df = ak.stock_limit()
            if df is not None and not df.empty:
                rename_map = {
                    "代码": "ts_code",
                    "交易日期": "trade_date",
                }
                df = df.rename(columns=rename_map)
            return df

        except Exception as e:
            print(f"[AkShareProvider] stk_limit failed: {e}")
            return pd.DataFrame()

    # ─────────────────────────────────────────────────────────
    # AkShare 特有方法（不是 DataProvider 抽象方法，Tushare 不用管）
    # ─────────────────────────────────────────────────────────

    def index_zh_a_cons(self, symbol: str) -> pd.DataFrame:
        """AkShare: 指数成分股"""
        try:
            import akshare as ak
            return ak.index_zh_a_cons(symbol=symbol)
        except Exception as e:
            print(f"[AkShareProvider] index_zh_a_cons failed: {e}")
            return pd.DataFrame()

    def stock_board_industry_cons(self, symbol: str) -> pd.DataFrame:
        """AkShare: 行业成分股"""
        try:
            import akshare as ak
            return ak.stock_board_industry_cons(symbol=symbol)
        except Exception as e:
            print(f"[AkShareProvider] stock_board_industry_cons failed: {e}")
            return pd.DataFrame()

    def stock_board_concept_cons(self, symbol: str) -> pd.DataFrame:
        """AkShare: 概念成分股（东方财富概念板）"""
        try:
            import akshare as ak
            return ak.stock_board_concept_cons(symbol=symbol)
        except Exception as e:
            print(f"[AkShareProvider] stock_board_concept_cons failed: {e}")
            return pd.DataFrame()

    def stock_a_valuation(self, symbol: str) -> pd.DataFrame:
        """AkShare: 个股估值"""
        try:
            import akshare as ak
            return ak.stock_a_valuation(symbol=symbol)
        except Exception as e:
            print(f"[AkShareProvider] stock_a_valuation failed: {e}")
            return pd.DataFrame()

    def stock_zh_a_tick(self, symbol: str, date: str) -> pd.DataFrame:
        """AkShare: 分笔数据"""
        return self.tick_data(symbol, date)

    def stock_money_flow(self, symbol: str) -> pd.DataFrame:
        """AkShare: 资金流向"""
        try:
            import akshare as ak
            return ak.stock_money_flow(symbol=symbol)
        except Exception as e:
            print(f"[AkShareProvider] stock_money_flow failed: {e}")
            return pd.DataFrame()

    def daily_billboard(self, start_date: str, end_date: str) -> pd.DataFrame:
        """AkShare: 龙虎榜"""
        try:
            import akshare as ak
            return ak.daily_billboard(start_date=start_date, end_date=end_date)
        except Exception as e:
            print(f"[AkShareProvider] daily_billboard failed: {e}")
            return pd.DataFrame()

    def stock_limit(self) -> pd.DataFrame:
        """AkShare: 涨跌停"""
        try:
            import akshare as ak
            return ak.stock_limit()
        except Exception as e:
            print(f"[AkShareProvider] stock_limit failed: {e}")
            return pd.DataFrame()

    def stock_info_a_code_name(self) -> pd.DataFrame:
        """AkShare: 全量股票代码和名称"""
        try:
            import akshare as ak
            return ak.stock_info_a_code_name()
        except Exception as e:
            print(f"[AkShareProvider] stock_info_a_code_name failed: {e}")
            return pd.DataFrame()
