import streamlit as st
import pandas as pd
import akshare as ak
import google.generativeai as genai
import plotly.graph_objects as go
from datetime import datetime, timedelta

# --- 1. 页面基本配置 ---
st.set_page_config(page_title="Ragnarok AI 选股助手", layout="wide")
st.title("🚀 A股 Gemini AI 情绪选股终端")
st.markdown("结合 **量价数据** 与 **搜索热度** 的智能投资决策系统")

# --- 2. 侧边栏配置 ---
st.sidebar.header("控制面板")
# 从 Streamlit Secrets 获取 API Key，如果没有则手动输入
api_key = st.sidebar.text_input("Gemini API Key", type="password", 
                               help="在 secrets.toml 或 Streamlit Cloud 中配置可免输入")
stock_code = st.sidebar.text_input("股票代码 (如 000001)", value="000001")
days_to_look = st.sidebar.slider("分析天数", 15, 60, 30)

# 强制使用 Secret 逻辑（如果本地有 secrets.toml）
if not api_key and "GEMINI_API_KEY" in st.secrets:
    api_key = st.secrets["GEMINI_API_KEY"]

# --- 3. 数据获取函数 ---
@st.cache_data(ttl=3600)  # 缓存一小时，避免频繁请求被封 IP
def fetch_data(symbol, days):
    # 获取行情
    df = ak.stock_zh_a_hist(symbol=symbol, period="daily", 
                            start_date=(datetime.now() - timedelta(days=days*2)).strftime("%Y%m%d"),
                            adjust="qfq").tail(days)
    
    # 模拟搜索指数（此处暂用成交量变动率模拟情绪波动，稍后可接入真实 API）
    # 微信指数和百度指数的真实爬虫逻辑建议放在 utils/data_fetcher.py 中
    df['search_index'] = df['成交量'] / df['成交量'].mean() * 100 
    return df

# --- 4. 主程序逻辑 ---
if st.sidebar.button("启动多维分析"):
    if not api_key:
        st.error("❌ 错误：缺少 Gemini API Key。请在侧边栏输入或配置 Secrets。")
    else:
        try:
            with st.spinner("正在抓取行情数据并分析情绪指数..."):
                # 获取数据
                data = fetch_data(stock_code, days_to_look)
                
                # --- 可视化图表 ---
                st.subheader(f"📊 {stock_code} 量价与情绪对比图")
                fig = go.Figure()
                # 绘制股价
                fig.add_trace(go.Scatter(x=data['日期'], y=data['收盘'], name="收盘价", line=dict(color="#00ffcc")))
                # 绘制模拟搜索指数（次坐标轴）
                fig.add_trace(go.Scatter(x=data['日期'], y=data['search_index'], name="搜索热度(拟)", 
                                         line=dict(color="#ff9900", dash='dot'), yaxis="y2"))
                
                fig.update_layout(
                    template="plotly_dark",
                    yaxis=dict(title="股价 (CNY)"),
                    yaxis2=dict(title="搜索指数", overlaying="y", side="right"),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig, use_container_width=True)

                # --- Gemini AI 分析 ---
                st.divider()
                st.subheader("🤖 Gemini 深度决策报告")
                
                # 配置 AI
                genai.configure(api_key=api_key)
                model = genai.GenerativeModel('gemini-1.5-flash')
                
                # 准备 Prompt
                recent_data_str = data[['日期', '收盘', '成交量', 'search_index']].tail(10).to_string()
                prompt = f"""
                你是专业的 A股 首席分析师。请分析股票 {stock_code} 最近 {days_to_look} 天的数据：
                {recent_data_str}
                
                分析要求：
                1. 结合量价关系判断目前所处阶段（震荡、吸筹、拉升、派发）。
                2. 观察搜索热度（search_index）是否异常波动。如果搜索量大增但股价未涨，可能是潜伏机会；如果搜索量大增且股价已处于高位，可能是散户接盘。
                3. 给出明确的买入/卖出建议，并设定止损位。
                请用简洁的 Markdown 格式输出。
                """
                
                response = model.generate_content(prompt)
                st.info(response.text)

        except Exception as e:
            st.error(f"发生错误: {str(e)}")
            st.warning("提示：请检查股票代码是否正确（6位数字），或 API Key 是否有效。")

else:
    st.write("👈 请在侧边栏配置参数并点击『启动多维分析』")