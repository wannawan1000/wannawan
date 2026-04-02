#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import mysql.connector
import pandas as pd
import logging
from apscheduler.schedulers.blocking import BlockingScheduler

# ========== 配置区 ==========
# 数据库连接配置
DB_CONFIG = {
    "host": "192.168.40.83",
    "port": 3306,
    "database": "homework_db",
    "user": "student",
    "password": "mlbb2026"          # 请根据实际情况修改
}

# 导出文件路径
EXCEL_FILENAME = "hero_winrate.xlsx"

# ========== 日志配置 ==========
# 同时输出到屏幕和文件 task.log
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("task.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ========== 业务函数 ==========
def connect_to_database():
    """连接到 MySQL 数据库，返回连接对象，失败返回None"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        logger.info("✅ 数据库连接成功")
        return connection
    except mysql.connector.Error as err:
        logger.error(f"❌ 数据库连接失败：{err}")
        return None


def query_hero_winrate(connection):
    """
    查询每个英雄的战绩统计并计算胜率（仅统计总场次>=30的英雄）
    返回 pandas DataFrame
    """
    cursor = connection.cursor(dictionary=True)
    
    # 按照真实的表结构修改的 SQL 语句
    query = """
    SELECT 
        h.hero_id AS 英雄ID,
        h.hero_name AS 英雄名称,
        h.role AS 角色,
        COUNT(br.record_id) AS 总场次,
        SUM(CASE WHEN br.is_win = 1 THEN 1 ELSE 0 END) AS 胜场数,
        ROUND(SUM(CASE WHEN br.is_win = 1 THEN 1 ELSE 0 END) / COUNT(br.record_id) * 100, 1) AS 胜率
    FROM 
        hero h
    LEFT JOIN 
        battle_record br ON h.hero_id = br.hero_id
    GROUP BY 
        h.hero_id, h.hero_name, h.role
    HAVING 
        COUNT(br.record_id) >= 30
    ORDER BY 
        胜率 DESC
    """
    
    try:
        cursor.execute(query)
        results = cursor.fetchall()
        cursor.close()
        
        logger.info(f"✅ 查询成功，获取 {len(results)} 条符合条件的英雄记录")
        return pd.DataFrame(results)
    
    except mysql.connector.Error as err:
        logger.error(f"❌ 查询失败：{err}")
        cursor.close()
        return None


def export_to_excel(df, filename):
    """将数据导出为 Excel 文件，成功返回True"""
    try:
        df.to_excel(filename, index=False, sheet_name="英雄胜率")
        logger.info(f"✅ 数据已成功导出到 {filename}")
        return True
    except Exception as e:
        logger.error(f"❌ 导出 Excel 失败：{e}")
        return False


def print_summary(df):
    """打印统计摘要信息"""
    if df is None or df.empty:
        logger.warning("❌ 无数据可统计")
        return
    
    total_heroes = len(df)
    avg_winrate = df["胜率"].mean()
    # 胜率最高的英雄是第一行（已排序）
    max_winrate_hero = df.iloc[0]
    
    summary = "\n" + "=" * 50 + "\n"
    summary += "【英雄战绩统计摘要】\n"
    summary += "=" * 50 + "\n"
    summary += f"统计英雄总数：{total_heroes} 人 (总场次>=30的英雄)\n"
    summary += f"平均胜率：{avg_winrate:.1f}%\n"
    summary += f"胜率最高的英雄：{max_winrate_hero['英雄名称']} (胜率：{max_winrate_hero['胜率']}%)\n"
    summary += "=" * 50 + "\n"
    logger.info(summary)
    
    # 打印前 5 条数据预览
    logger.info("【前 5 名高胜率英雄预览】")
    logger.info("\n" + df.head().to_string(index=False))


def run_analysis():
    """执行一次完整的数据分析流程（供定时任务调用）"""
    logger.info("========== 定时任务开始 ==========")
    
    # 1. 连接数据库
    conn = connect_to_database()
    if not conn:
        logger.error("数据库连接失败，本次任务终止")
        return
    
    # 2. 查询数据
    df = query_hero_winrate(conn)
    conn.close()
    
    if df is None or df.empty:
        logger.error("未获取到有效数据，本次任务终止")
        return
    
    # 3. 导出 Excel
    export_to_excel(df, EXCEL_FILENAME)
    
    # 4. 打印统计摘要
    print_summary(df)
    
    logger.info("========== 定时任务结束 ==========\n")


def main():
    """主程序：启动定时任务"""
    scheduler = BlockingScheduler()
    # 每 2 分钟执行一次 run_analysis
    scheduler.add_job(run_analysis, 'interval', minutes=2)
    logger.info("定时任务已启动，每2分钟执行一次")
    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("用户中断，定时任务已停止")


if __name__ == "__main__":
    main()