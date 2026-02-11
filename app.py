import streamlit as st
import google.generativeai as genai
import akshare as ak
import pandas as pd

# 1. 配置 Gemini
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel('gemini-1.5-flash')

st.title("🚀 A股 AI 情绪选股助手")

# 2. 获取数据 (以 akshare 为例)
ticker = st.sidebar.text_input("输入股票代码", value="000001")
if st.sidebar.button("开始分析"):
    # 获取行情
    stock_df = ak.stock_zh_a_hist(symbol=ticker, period="daily", adjust="qfq").tail(30)
    
    # 获取百度指数 (伪代码, 需替换为具体爬虫逻辑)
    # index_data = get_baidu_index(keyword="平安银行") 

    # 3. 构建 Prompt 发送给 Gemini
    prompt = f"""
    分析以下股票数据并给出买入/卖出策略建议：
    股票代码：{ticker}
    近期价格：{stock_df['收盘'].tolist()}
    成交量：{stock_df['成交量'].tolist()}
    [假设此处传入了搜索指数数据]
    
    请结合量价关系和市场关注度（指数），分析该股是处于“过热”、“启动”还是“被冷落”阶段。
    """
    
    response = model.generate_content(prompt)
    st.write("### AI 决策建议")
    st.info(response.text)
    
    # 4. 可视化
    st.line_chart(stock_df.set_index('日期')['收盘'])