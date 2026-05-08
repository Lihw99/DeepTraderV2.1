# coding=utf-8
"""
providers/base.py — 数据源 Provider 抽象基类
=============================================
定义统一的 DataProvider 接口，所有数据源（Tushare / AkShare）都必须实现。
"""

from abc import ABC, abstractmethod
import pandas as pd


class DataProvider(ABC):
    """
    数据源Provider抽象基类。

    所有数据源必须实现以下方法，返回格式尽量统一为jq_trader约定：
    - date / trade_date 列：datetime或 "YYYY-MM-DD" 字符串
    - 股票代码：jq_trader格式如 "000001.SZ"
    """

    @property
    def name(self) -> str:
        """数据源名称，如 'tushare' / 'akshare'"""
        return "unknown"

    # ─────────────────────────────────────────────────────────
    # K线 / 日线数据
    # ─────────────────────────────────────────────────────────
    @abstractmethod
    def daily(self, ts_code: str, start_date: str, end_date: str, adjust: str = "front") -> pd.DataFrame:
        """
        获取日K线数据。

        Args:
            ts_code:  Tushare格式代码，如 "000001.SZ"
            start_date: "YYYYMMDD"
            end_date:   "YYYYMMDD"
            adjust:     "front" / "back" / "none"（复权方式）

        Returns:
            DataFrame，列名：[date, open, high, low, close, volume]
            空DataFrame表示失败
        """
        pass

    # ─────────────────────────────────────────────────────────
    # 交易日历
    # ─────────────────────────────────────────────────────────
    @abstractmethod
    def trade_cal(self, start_date: str = None, end_date: str = None, is_open: str = "1") -> pd.DataFrame:
        """
        获取交易日历。

        Args:
            start_date: "YYYYMMDD"
            end_date:   "YYYYMMDD"
            is_open:    "1"=仅交易日, "0"=仅非交易日

        Returns:
            DataFrame，包含 'cal_date' 列（如 Tushare 格式）
            空DataFrame表示失败
        """
        pass

    # ─────────────────────────────────────────────────────────
    # 股票列表
    # ─────────────────────────────────────────────────────────
    @abstractmethod
    def index_weight(self, index_code: str) -> pd.DataFrame:
        """
        获取指数成分股。

        Args:
            index_code: Tushare格式指数代码，如 "000300.SH"

        Returns:
            DataFrame，包含 'con_code' 列
            空DataFrame表示失败
        """
        pass

    @abstractmethod
    def stock_basic(self, fields: str = None) -> pd.DataFrame:
        """
        获取股票基本信息。

        Args:
            fields: 可选，需要的字段字符串

        Returns:
            DataFrame，包含 'ts_code' 和 'industry' 列
            空DataFrame表示失败
        """
        pass

    # ─────────────────────────────────────────────────────────
    # 概念股（开盘啦，Tushare特有）
    # ─────────────────────────────────────────────────────────
    @abstractmethod
    def kpl_concept_cons(self, ts_code: str = None, trade_date: str = None) -> pd.DataFrame:
        """
        获取概念股成分（开盘啦数据）。

        注意：AkShare没有此数据的等价实现。

        Args:
            ts_code:    概念代码，如 "000289.KP"
            trade_date: "YYYYMMDD"，查询特定日期的成分

        Returns:
            DataFrame，包含 'con_code' 列
            空DataFrame表示失败
        """
        pass

    # ─────────────────────────────────────────────────────────
    # 估值 / 财务
    # ─────────────────────────────────────────────────────────
    @abstractmethod
    def daily_basic(self, ts_code: str, start_date: str, end_date: str, fields: str) -> pd.DataFrame:
        """
        获取每日估值数据（PE/PB/市值等）。

        Returns:
            DataFrame，包含 'ts_code', 'trade_date', 'close', 'pe_ttm', 'pb' 等列
            空DataFrame表示失败
        """
        pass

    @abstractmethod
    def fina_indicator(self, ts_code: str, start_date: str = None, end_date: str = None) -> pd.DataFrame:
        """
        获取财务指标。

        Returns:
            DataFrame，包含财务指标列
            空DataFrame表示失败
        """
        pass

    # ─────────────────────────────────────────────────────────
    # 分笔 / 资金流 / 龙虎榜 / 涨跌停
    # ─────────────────────────────────────────────────────────
    @abstractmethod
    def tick_data(self, ts_code: str, trade_date: str) -> pd.DataFrame:
        """获取分笔数据"""
        pass

    @abstractmethod
    def moneyflow(self, ts_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        获取资金流向。

        Returns:
            DataFrame，包含 'ts_code', 'trade_date' 等列
            空DataFrame表示失败
        """
        pass

    @abstractmethod
    def top_list(self, trade_date: str) -> pd.DataFrame:
        """
        获取龙虎榜（top list）。

        Args:
            trade_date: "YYYYMMDD"

        Returns:
            DataFrame
            空DataFrame表示失败
        """
        pass

    @abstractmethod
    def stk_limit(self, ts_code: str = None, trade_date: str = None) -> pd.DataFrame:
        """
        获取涨跌停价格。

        Returns:
            DataFrame，包含 'ts_code', 'trade_date' 等列
            空DataFrame表示失败
        """
        pass

    # ─────────────────────────────────────────────────────────
    # AkShare 特有方法（Tushare 不用实现，raise NotImplementedError）
    # ─────────────────────────────────────────────────────────
    def index_zh_a_cons(self, symbol: str) -> pd.DataFrame:
        """AkShare: 指数成分股（直接用指数代码如 '000300'）"""
        raise NotImplementedError(f"{self.name} does not implement index_zh_a_cons")

    def stock_board_industry_cons(self, symbol: str) -> pd.DataFrame:
        """AkShare: 行业成分股（板块名称如 '华为概念'）"""
        raise NotImplementedError(f"{self.name} does not implement stock_board_industry_cons")

    def stock_board_concept_cons(self, symbol: str) -> pd.DataFrame:
        """AkShare: 概念成分股（东方财富概念板）"""
        raise NotImplementedError(f"{self.name} does not implement stock_board_concept_cons")

    def stock_a_valuation(self, symbol: str) -> pd.DataFrame:
        """AkShare: 个股估值"""
        raise NotImplementedError(f"{self.name} does not implement stock_a_valuation")

    def stock_zh_a_tick(self, symbol: str, date: str) -> pd.DataFrame:
        """AkShare: 分笔数据"""
        raise NotImplementedError(f"{self.name} does not implement stock_zh_a_tick")

    def stock_money_flow(self, symbol: str) -> pd.DataFrame:
        """AkShare: 资金流向"""
        raise NotImplementedError(f"{self.name} does not implement stock_money_flow")

    def daily_billboard(self, start_date: str, end_date: str) -> pd.DataFrame:
        """AkShare: 龙虎榜"""
        raise NotImplementedError(f"{self.name} does not implement daily_billboard")

    def stock_limit(self) -> pd.DataFrame:
        """AkShare: 涨跌停"""
        raise NotImplementedError(f"{self.name} does not implement stock_limit")

    def stock_info_a_code_name(self) -> pd.DataFrame:
        """AkShare: 全量股票代码和名称"""
        raise NotImplementedError(f"{self.name} does not implement stock_info_a_code_name")
