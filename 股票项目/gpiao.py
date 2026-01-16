import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime

# 初始化数据库
def init_db():
    conn = sqlite3.connect('stocks.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS stocks
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  volume_ratio REAL,
                  turnover_rate REAL,
                  external_disk REAL,
                  internal_disk REAL,
                  increase_rate REAL,
                  is_limit_up INTEGER,
                  date TEXT)''')
    conn.commit()
    conn.close()

# 添加股票数据
def add_stock(name, volume_ratio, turnover_rate, external_disk, internal_disk, increase_rate, is_limit_up):
    conn = sqlite3.connect('stocks.db')
    c = conn.cursor()
    current_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    c.execute("INSERT INTO stocks (name, volume_ratio, turnover_rate, external_disk, internal_disk, increase_rate, is_limit_up, date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
              (name, volume_ratio, turnover_rate, external_disk, internal_disk, increase_rate, is_limit_up, current_date))
    conn.commit()
    conn.close()

# 获取所有股票数据
def get_all_stocks():
    conn = sqlite3.connect('stocks.db')
    df = pd.read_sql_query("SELECT * FROM stocks", conn)
    conn.close()
    return df

# 数据分析函数
def analyze_data(df):
    st.subheader("数据分析")

    # 基本统计信息
    st.write("### 基本统计信息")
    st.write(df.describe())

    # 涨幅分布
    st.write("### 涨幅分布")
    fig = px.histogram(df, x="increase_rate", nbins=20, title="涨幅分布")
    st.plotly_chart(fig)

    # 量比与涨幅关系
    st.write("### 量比与涨幅关系")
    fig = px.scatter(df, x="volume_ratio", y="increase_rate", color="is_limit_up",
                     title="量比与涨幅关系", hover_data=["name"])
    st.plotly_chart(fig)

    # 涨停股票分析
    limit_up = df[df['is_limit_up'] == 1]
    if not limit_up.empty:
        st.write("### 涨停股票特征")
        st.write(f"涨停股票数量: {len(limit_up)}")
        st.write("涨停股票平均换手率:", limit_up['turnover_rate'].mean())
        st.write("涨停股票平均量比:", limit_up['volume_ratio'].mean())

        # 涨停股票换手率分布
        fig = px.box(limit_up, y="turnover_rate", title="涨停股票换手率分布")
        st.plotly_chart(fig)
    else:
        st.write("当前没有涨停股票数据")

# 主应用
def main():
    st.title("股票分析系统")

    # 初始化数据库
    init_db()

    # 侧边栏导航
    menu = ["添加股票数据", "查看股票数据", "数据分析"]
    choice = st.sidebar.selectbox("菜单", menu)

    if choice == "添加股票数据":
        st.subheader("添加股票数据")

        with st.form("stock_form"):
            name = st.text_input("股票名称", max_chars=10)
            col1, col2 = st.columns(2)
            with col1:
                volume_ratio = st.number_input("量比", min_value=0.0, format="%.2f")
                turnover_rate = st.number_input("换手率(%)", min_value=0.0, format="%.2f")
                external_disk = st.number_input("外盘(万手)", min_value=0.0, format="%.2f")
            with col2:
                internal_disk = st.number_input("内盘(万手)", min_value=0.0, format="%.2f")
                increase_rate = st.number_input("涨幅(%)", min_value=-10.0, max_value=10.0, format="%.2f")
                is_limit_up = st.checkbox("是否涨停")

            submitted = st.form_submit_button("提交")
            if submitted:
                if name:
                    add_stock(name, volume_ratio, turnover_rate, external_disk, internal_disk, increase_rate, int(is_limit_up))
                    st.success("股票数据添加成功!")
                else:
                    st.warning("请输入股票名称")

    elif choice == "查看股票数据":
        st.subheader("股票数据")
        df = get_all_stocks()
        if not df.empty:
            st.dataframe(df)

            # 提供数据下载
            st.download_button(
                label="下载数据为CSV",
                data=df.to_csv(index=False).encode('utf-8'),
                file_name='stock_data.csv',
                mime='text/csv'
            )
        else:
            st.info("暂无股票数据，请先添加数据")

    elif choice == "数据分析":
        st.subheader("股票数据分析")
        df = get_all_stocks()
        if not df.empty:
            analyze_data(df)
        else:
            st.info("暂无股票数据，请先添加数据")

if __name__ == "__main__":
    main()