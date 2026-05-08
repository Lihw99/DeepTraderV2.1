# coding=utf-8
"""
providers/tushare_provider.py — Tushare Pro 数据源Provider
========================================================
将现有 get_tushare_api() 的所有逻辑封装为 DataProvider 接口。
"""

import pandas as pd
from .base import DataProvider

# 延迟加载 token（避免循环导入）
_pro_api = None


def _get_pro():
    global _pro_api
    if _pro_api is None:
        from jq_trader.utils import TUSHARE_TOKEN, TUSHARE_URL, get_tushare_api
        _pro_api = get_tushare_api()
    return _pro_api


class TushareProvider(DataProvider):
    """Tushare Pro 数据源Provider（保持现有行为）"""

    @property
    def name(self) -> str:
        return "tushare"

    def daily(self, ts_code: str, start_date: str, end_date: str, adjust: str = "front") -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            adjust_map = {"front": "1", "back": "2", "none": "3"}
            adj = adjust_map.get(adjust, "1")

            df = pro.daily(
                ts_code=ts_code,
                start_date=start_date.replace("-", ""),
                end_date=end_date.replace("-", ""),
            )
            if df is None or df.empty:
                return pd.DataFrame()

            df = df.sort_values("trade_date")
            df["trade_date"] = pd.to_datetime(df["trade_date"])
            df = df.rename(columns={
                "trade_date": "date",
                "vol": "volume",
            })
            df["date"] = df["date"].dt.strftime("%Y-%m-%d")
            return df[["date", "open", "high", "low", "close", "volume"]]

        except Exception as e:
            print(f"[TushareProvider] daily failed: {e}")
            return pd.DataFrame()

    def trade_cal(self, start_date: str = None, end_date: str = None, is_open: str = "1") -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.trade_cal(
                exchange="",
                start_date=start_date.replace("-", "") if start_date else None,
                end_date=end_date.replace("-", "") if end_date else None,
                is_open=is_open,
            )
        except Exception as e:
            print(f"[TushareProvider] trade_cal failed: {e}")
            return pd.DataFrame()

    def index_weight(self, index_code: str) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.index_weight(index_code=index_code)
        except Exception as e:
            print(f"[TushareProvider] index_weight failed: {e}")
            return pd.DataFrame()

    def stock_basic(self, fields: str = None) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.stock_basic(fields=fields)
        except Exception as e:
            print(f"[TushareProvider] stock_basic failed: {e}")
            return pd.DataFrame()

    def kpl_concept_cons(self, ts_code: str = None, trade_date: str = None) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.kpl_concept_cons(ts_code=ts_code, trade_date=trade_date)
        except Exception as e:
            print(f"[TushareProvider] kpl_concept_cons failed: {e}")
            return pd.DataFrame()

    def daily_basic(self, ts_code: str, start_date: str, end_date: str, fields: str = None) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.daily_basic(
                ts_code=ts_code,
                start_date=start_date.replace("-", "") if start_date else None,
                end_date=end_date.replace("-", "") if end_date else None,
                fields=fields,
            )
        except Exception as e:
            print(f"[TushareProvider] daily_basic failed: {e}")
            return pd.DataFrame()

    def fina_indicator(self, ts_code: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.fina_indicator(ts_code=ts_code, start_date=start_date, end_date=end_date)
        except Exception as e:
            print(f"[TushareProvider] fina_indicator failed: {e}")
            return pd.DataFrame()

    def tick_data(self, ts_code: str, trade_date: str) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.tick_data(ts_code=ts_code, trade_date=trade_date)
        except Exception as e:
            print(f"[TushareProvider] tick_data failed: {e}")
            return pd.DataFrame()

    def moneyflow(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            df = pro.moneyflow(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if df is not None and not df.empty:
                df = df.rename(columns={"ts_code": "code"})
                df["trade_date"] = pd.to_datetime(df["trade_date"]).dt.strftime("%Y-%m-%d")
            return df if df is not None else pd.DataFrame()
        except Exception as e:
            print(f"[TushareProvider] moneyflow failed: {e}")
            return pd.DataFrame()

    def top_list(self, trade_date: str) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.top_list(trade_date=trade_date)
        except Exception as e:
            print(f"[TushareProvider] top_list failed: {e}")
            return pd.DataFrame()

    def stk_limit(self, ts_code: str = None, trade_date: str = None) -> pd.DataFrame:
        pro = _get_pro()
        if pro is None:
            return pd.DataFrame()

        try:
            return pro.stk_limit(ts_code=ts_code, trade_date=trade_date)
        except Exception as e:
            print(f"[TushareProvider] stk_limit failed: {e}")
            return pd.DataFrame()
