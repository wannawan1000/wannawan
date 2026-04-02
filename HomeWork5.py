import mysql.connector
import pandas as pd

# 数据库连接配置
DB_CONFIG = {
    "host": "192.168.40.83",
    "port": 3306,
    "database": "homework_db",
    "user": "student",
    "password": "mlbb2026"
}


def connect_to_database():
    """连接到 MySQL 数据库"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        print("✅ 数据库连接成功")
        return connection
    except mysql.connector.Error as err:
        print(f"❌ 数据库连接失败：{err}")
        return None


def query_hero_winrate(connection):
    """
    查询每个英雄的战绩统计并计算胜率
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
        
        print(f"✅ 查询成功，获取 {len(results)} 条符合条件的英雄记录")
        return pd.DataFrame(results)
    
    except mysql.connector.Error as err:
        print(f"❌ 查询失败：{err}")
        cursor.close()
        return None


def export_to_excel(df, filename):
    """将数据导出为 Excel 文件"""
    try:
        df.to_excel(filename, index=False, sheet_name="英雄胜率")
        print(f"✅ 数据已成功导出到 {filename}")
        return True
    except Exception as e:
        print(f"❌ 导出 Excel 失败：{e}")
        return False


def print_summary(df):
    """打印统计摘要信息"""
    if df is None or df.empty:
        print("❌ 无数据可统计")
        return
    
    total_heroes = len(df)
    avg_winrate = df["胜率"].mean()
    # 找到胜率最高的英雄（第一行的数据，因为之前已经 ORDER BY 胜率 DESC 排序过了）
    max_winrate_hero = df.iloc[0]
    
    print("\n" + "=" * 50)
    print("【英雄战绩统计摘要】")
    print("=" * 50)
    print(f"统计英雄总数：{total_heroes} 人 (总场次>=30的英雄)")
    print(f"平均胜率：{avg_winrate:.1f}%")
    print(f"胜率最高的英雄：{max_winrate_hero['英雄名称']} (胜率：{max_winrate_hero['胜率']}%)")
    print("=" * 50 + "\n")


def main():
    """主程序流程"""
    
    print("[1/4] 正在连接数据库...")
    connection = connect_to_database()
    if not connection:
        return
    
    print("[2/4] 正在查询并计算英雄战绩数据...")
    df = query_hero_winrate(connection)
    connection.close()  # 查询完毕，关闭数据库连接
    
    if df is None or df.empty:
        print("❌ 获取数据失败或没有符合条件的数据，程序退出")
        return
    
    print("[3/4] 正在导出数据到 Excel...")
    export_to_excel(df, "hero_winrate.xlsx")
    
    print("[4/4] 打印统计摘要...")
    print_summary(df)
    
    # 打印前 5 条数据预览（让终端输出更好看一点）
    print("【前 5 名高胜率英雄预览】")
    print(df.head().to_string(index=False))
    
    print("\n🎉 作业 A 运行成功！")


if __name__ == "__main__":
    main()
