import streamlit as st
import ccxt
import pandas as pd
import pandas_ta as ta
import requests
from datetime import datetime

# --- 用戶已提供的 Telegram 參數 ---
TG_TOKEN = "8224467786:AAHp6bJrfCWjNi_qYPKteYdhc7RzF2-2ezg"
TG_CHAT_ID = "1303259816"

def send_msg(text):
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"})
    except:
        pass

st.set_page_config(page_title="10% 獲利導航", layout="wide")
st.title("🏹 現貨 10% 爆發預警系統 (分批指令版)")
st.write("目標：偵測 5 分鐘成交量爆發 | 監控範圍：300-500 檔主流幣")

exchange = ccxt.binance()

@st.cache_data(ttl=120)
def scan_now():
    tickers = exchange.fetch_tickers()
    symbols = [s for s in tickers if '/USDT' in s and 'UP/' not in s and 'DOWN/' not in s]
    symbols = sorted(symbols, key=lambda x: tickers[x]['quoteVolume'], reverse=True)[:500]
    
    hits = []
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, s in enumerate(symbols):
        try:
            status_text.text(f"正在分析: {s} ({i+1}/{len(symbols)})")
            ohlcv = exchange.fetch_ohlcv(s, '5m', 50)
            df = pd.DataFrame(ohlcv, columns=['t','o','h','l','c','v'])
            vol_ma = df['v'].rolling(20).mean().iloc[-1]
            curr_vol = df['v'].iloc[-1]
            curr_price = df['c'].iloc[-1]
            open_price = df['o'].iloc[-1]
            
            # 偵測爆發：5分鐘成交量>3倍均量，漲幅1.5%-3%之間 (預警期)
            if curr_vol > vol_ma * 3 and 0.015 < (curr_price/open_price - 1) < 0.03:
                # 計算指令
                e1, e2 = curr_price, curr_price * 0.992
                tp1, tp2 = curr_price * 1.04, curr_price * 1.10
                sl = curr_price * 0.96
                
                msg = (f"🚨 *【現貨 10% 預警通知】*\n💎 幣種: `{s}`\n\n"
                       f"📍 *分批進場:*\n1. 頭倉: `{e1}`\n2. 補倉: `{e2}`\n\n"
                       f"🎯 *分批賣出:*\n- 目標 A (+4%): `{tp1}`\n- 目標 B (+10%): `{tp2}`\n\n"
                       f"🛑 *止損位:* `{sl}`")
                send_msg(msg)
                hits.append({"幣種": s, "價格": curr_price, "狀態": "🔥 指令已發送"})
        except: 
            continue
        progress_bar.progress((i + 1) / len(symbols))
    
    status_text.empty()
    return pd.DataFrame(hits)

st.markdown("---")
if st.button('🚀 啟動掃描 (300-500檔)'):
    with st.spinner('正在分析市場爆發動能...'):
        res = scan_now()
        if not res.empty:
            st.success(f"找到 {len(res)} 個符合爆發條件的標的！")
            st.table(res)
        else:
            st.info("目前無符合爆發條件標的。")

st.markdown("---")
st.caption("註：本工具僅供技術分析參考，現貨交易請務必嚴格執行止損。")
