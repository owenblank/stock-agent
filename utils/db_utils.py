"""
数据库工具类
提供SQLite数据库连接管理和表操作
"""

import sqlite3
import os
from datetime import datetime
from contextlib import contextmanager
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path: str = "data/sqlite/stock_quant.db"):
        """
        初始化数据库管理器

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self._ensure_directory()
        self._init_database()

    def _ensure_directory(self):
        """确保数据库目录存在"""
        db_dir = os.path.dirname(self.db_path)
        if not os.path.exists(db_dir):
            os.makedirs(db_dir)
            logger.info(f"Created database directory: {db_dir}")

    @contextmanager
    def get_connection(self):
        """
        获取数据库连接的上下文管理器

        Yields:
            sqlite3.Connection: 数据库连接对象
        """
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # 返回字典格式
            yield conn
            conn.commit()
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()

    def _init_database(self):
        """初始化数据库表"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 创建市场数据表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    current_price REAL,
                    price_change REAL,
                    price_change_pct REAL,
                    volume_ratio REAL,
                    turnover_rate REAL,
                    circulating_cap REAL,
                    volume BIGINT,
                    amount REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, stock_code)
                )
            """)

            # 创建选股标的池表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS stock_pool (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    select_reason TEXT,
                    position_size REAL,
                    target_price REAL,
                    stop_loss_price REAL,
                    take_profit_price REAL,
                    risk_level TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, stock_code)
                )
            """)

            # 创建推送日志表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS push_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    push_time TIMESTAMP NOT NULL,
                    stock_count INTEGER NOT NULL,
                    push_content TEXT,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建模拟交易记录表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS trade_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    trade_type TEXT NOT NULL,
                    trade_price REAL NOT NULL,
                    trade_amount REAL NOT NULL,
                    trade_time TIMESTAMP NOT NULL,
                    exit_price REAL,
                    exit_time TIMESTAMP,
                    profit_loss REAL,
                    profit_loss_pct REAL,
                    hold_days INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # 创建黑名单表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS blacklist (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stock_code TEXT NOT NULL,
                    stock_name TEXT NOT NULL,
                    blacklist_type TEXT NOT NULL,
                    reason TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(stock_code)
                )
            """)

            # 创建每日复盘报告表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    market_environment TEXT,
                    stock_pool_count INTEGER,
                    push_count INTEGER,
                    trade_count INTEGER,
                    win_rate REAL,
                    profit_loss REAL,
                    max_drawdown REAL,
                    report_content TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date)
                )
            """)

            # 创建板块数据表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sector_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_date TEXT NOT NULL,
                    sector_name TEXT NOT NULL,
                    sector_code TEXT,
                    avg_price_change REAL,
                    total_volume REAL,
                    total_amount REAL,
                    leading_stocks TEXT,
                    rank INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(trade_date, sector_name)
                )
            """)

            # 创建索引
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_market_date ON market_data(trade_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_stock_pool_date ON stock_pool(trade_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_push_logs_date ON push_logs(trade_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_trade_records_date ON trade_records(trade_date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_sector_data_date ON sector_data(trade_date)")

            logger.info("Database initialized successfully")

    def insert_market_data(self, data: List[Dict[str, Any]]) -> int:
        """
        批量插入市场数据

        Args:
            data: 市场数据列表

        Returns:
            int: 插入的记录数
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                insert_count = 0

                for item in data:
                    try:
                        cursor.execute("""
                            INSERT OR REPLACE INTO market_data
                            (trade_date, stock_code, stock_name, current_price, price_change,
                             price_change_pct, volume_ratio, turnover_rate, circulating_cap,
                             volume, amount)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            item.get('trade_date'),
                            item.get('stock_code'),
                            item.get('stock_name'),
                            item.get('current_price'),
                            item.get('price_change'),
                            item.get('price_change_pct'),
                            item.get('volume_ratio'),
                            item.get('turnover_rate'),
                            item.get('circulating_cap'),
                            item.get('volume'),
                            item.get('amount')
                        ))
                        insert_count += 1
                    except sqlite3.Error as e:
                        logger.warning(f"Failed to insert market data for {item.get('stock_code')}: {e}")

                logger.info(f"Inserted {insert_count} market data records")
                return insert_count
        except Exception as e:
            logger.error(f"Failed to insert market data: {e}")
            raise

    def insert_stock_pool(self, data: List[Dict[str, Any]]) -> int:
        """
        批量插入选股标的池数据

        Args:
            data: 选股标的池数据列表

        Returns:
            int: 插入的记录数
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                insert_count = 0

                for item in data:
                    try:
                        cursor.execute("""
                            INSERT OR REPLACE INTO stock_pool
                            (trade_date, stock_code, stock_name, select_reason, position_size,
                             target_price, stop_loss_price, take_profit_price, risk_level)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            item.get('trade_date'),
                            item.get('stock_code'),
                            item.get('stock_name'),
                            item.get('select_reason'),
                            item.get('position_size'),
                            item.get('target_price'),
                            item.get('stop_loss_price'),
                            item.get('take_profit_price'),
                            item.get('risk_level')
                        ))
                        insert_count += 1
                    except sqlite3.Error as e:
                        logger.warning(f"Failed to insert stock pool data for {item.get('stock_code')}: {e}")

                logger.info(f"Inserted {insert_count} stock pool records")
                return insert_count
        except Exception as e:
            logger.error(f"Failed to insert stock pool data: {e}")
            raise

    def insert_push_log(self, log_data: Dict[str, Any]) -> bool:
        """
        插入推送日志

        Args:
            log_data: 推送日志数据

        Returns:
            bool: 是否成功
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO push_logs
                    (trade_date, push_time, stock_count, push_content, status, error_message)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    log_data.get('trade_date'),
                    log_data.get('push_time'),
                    log_data.get('stock_count', 0),
                    log_data.get('push_content'),
                    log_data.get('status'),
                    log_data.get('error_message')
                ))
                logger.info("Push log inserted successfully")
                return True
        except Exception as e:
            logger.error(f"Failed to insert push log: {e}")
            return False

    def insert_trade_record(self, record: Dict[str, Any]) -> bool:
        """
        插入交易记录

        Args:
            record: 交易记录数据

        Returns:
            bool: 是否成功
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO trade_records
                    (trade_date, stock_code, stock_name, trade_type, trade_price,
                     trade_amount, trade_time, exit_price, exit_time,
                     profit_loss, profit_loss_pct, hold_days)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    record.get('trade_date'),
                    record.get('stock_code'),
                    record.get('stock_name'),
                    record.get('trade_type'),
                    record.get('trade_price'),
                    record.get('trade_amount'),
                    record.get('trade_time'),
                    record.get('exit_price'),
                    record.get('exit_time'),
                    record.get('profit_loss'),
                    record.get('profit_loss_pct'),
                    record.get('hold_days')
                ))
                logger.info(f"Trade record inserted for {record.get('stock_code')}")
                return True
        except Exception as e:
            logger.error(f"Failed to insert trade record: {e}")
            return False

    def insert_daily_report(self, report: Dict[str, Any]) -> bool:
        """
        插入每日复盘报告

        Args:
            report: 复盘报告数据

        Returns:
            bool: 是否成功
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO daily_reports
                    (trade_date, market_environment, stock_pool_count, push_count,
                     trade_count, win_rate, profit_loss, max_drawdown, report_content)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    report.get('trade_date'),
                    report.get('market_environment'),
                    report.get('stock_pool_count', 0),
                    report.get('push_count', 0),
                    report.get('trade_count', 0),
                    report.get('win_rate'),
                    report.get('profit_loss'),
                    report.get('max_drawdown'),
                    report.get('report_content')
                ))
                logger.info(f"Daily report inserted for {report.get('trade_date')}")
                return True
        except Exception as e:
            logger.error(f"Failed to insert daily report: {e}")
            return False

    def insert_sector_data(self, data: List[Dict[str, Any]]) -> int:
        """
        批量插入板块数据

        Args:
            data: 板块数据列表

        Returns:
            int: 插入的记录数
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                insert_count = 0

                for item in data:
                    try:
                        cursor.execute("""
                            INSERT OR REPLACE INTO sector_data
                            (trade_date, sector_name, sector_code, avg_price_change,
                             total_volume, total_amount, leading_stocks, rank)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            item.get('trade_date'),
                            item.get('sector_name'),
                            item.get('sector_code'),
                            item.get('avg_price_change'),
                            item.get('total_volume'),
                            item.get('total_amount'),
                            item.get('leading_stocks'),
                            item.get('rank')
                        ))
                        insert_count += 1
                    except sqlite3.Error as e:
                        logger.warning(f"Failed to insert sector data for {item.get('sector_name')}: {e}")

                logger.info(f"Inserted {insert_count} sector data records")
                return insert_count
        except Exception as e:
            logger.error(f"Failed to insert sector data: {e}")
            raise

    def get_market_data(self, trade_date: str, stock_code: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        查询市场数据

        Args:
            trade_date: 交易日期
            stock_code: 股票代码（可选）

        Returns:
            List[Dict]: 市场数据列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                if stock_code:
                    cursor.execute("""
                        SELECT * FROM market_data
                        WHERE trade_date = ? AND stock_code = ?
                    """, (trade_date, stock_code))
                else:
                    cursor.execute("""
                        SELECT * FROM market_data
                        WHERE trade_date = ?
                    """, (trade_date,))

                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Failed to get market data: {e}")
            return []

    def get_stock_pool(self, trade_date: str) -> List[Dict[str, Any]]:
        """
        查询选股标的池

        Args:
            trade_date: 交易日期

        Returns:
            List[Dict]: 选股标的池数据列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM stock_pool
                    WHERE trade_date = ?
                    ORDER BY id
                """, (trade_date,))

                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Failed to get stock pool: {e}")
            return []

    def get_blacklist(self) -> List[Dict[str, Any]]:
        """
        查询黑名单

        Returns:
            List[Dict]: 黑名单数据列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM blacklist")

                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Failed to get blacklist: {e}")
            return []

    def get_recent_reports(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        查询最近的复盘报告

        Args:
            days: 查询天数

        Returns:
            List[Dict]: 复盘报告列表
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT * FROM daily_reports
                    WHERE trade_date >= date('now', '-' || ? || ' days')
                    ORDER BY trade_date DESC
                """, (str(days),))

                rows = cursor.fetchall()
                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Failed to get recent reports: {e}")
            return []

    def cleanup_old_data(self, sqlite_days: int = 90, parquet_days: int = 30):
        """
        清理旧数据

        Args:
            sqlite_days: SQLite数据保留天数
            parquet_days: Parquet数据保留天数
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()

                # 清理SQLite数据
                tables = [
                    'market_data',
                    'stock_pool',
                    'push_logs',
                    'trade_records',
                    'sector_data'
                ]

                for table in tables:
                    cursor.execute(f"""
                        DELETE FROM {table}
                        WHERE trade_date < date('now', '-' || ? || ' days')
                    """, (str(sqlite_days),))
                    deleted = cursor.rowcount
                    logger.info(f"Deleted {deleted} records from {table}")

                logger.info("Old data cleanup completed")

        except Exception as e:
            logger.error(f"Failed to cleanup old data: {e}")


# 全局数据库管理器实例
db_manager = DatabaseManager()
