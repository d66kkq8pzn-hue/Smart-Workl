import streamlit as st
import pandas as pd
import pdf2image
import pytesseract
import re

st.title("事務機使用量批次統計工具 (含圖片 PDF 辨識) 🚀")
st.write("請上傳 CSV、Excel 或 **掃描版 PDF** 報表。")

uploaded_files = st.file_uploader("選擇檔案", type=['csv', 'xlsx', 'pdf'], accept_multiple_files=True)

target_cols = [
    'UserID', 
    '複印(黑白)累積頁數', '複印(彩色)累積頁數', 
    '列印(黑白)累積頁數', '列印(彩色)累積頁數'
]

if uploaded_files:
    all_data = []
    
    for file in uploaded_files:
        try:
            # --- 1. 處理 CSV ---
            if file.name.lower().endswith('.csv'):
                df = pd.read_csv(file)
                
            # --- 2. 處理 Excel ---
            elif file.name.lower().endswith('.xlsx'):
                df = pd.read_excel(file)
                
            # --- 3. 處理 掃描版 PDF (OCR 辨識) ---
            elif file.name.lower().endswith('.pdf'):
                st.info(f"正在使用 AI 辨識掃描檔：{file.name} (這可能需要幾十秒，請稍候...)")
                
                # 將 PDF 轉為圖片
                images = pdf2image.convert_from_bytes(file.read())
                
                pdf_extracted_rows = []
                
                for img in images:
                    # 使用 Tesseract 進行 OCR 辨識
                    text = pytesseract.image_to_string(img, lang='eng+chi_tra')
                    lines = text.split('\n')
                    
                    for line in lines:
                        # 【優化核心】: 精準鎖定固定格式的資料列
                        # 邏輯：從行首開始搜尋，尋找連續 5 組數字，中間以空白隔開
                        # \d+ 代表數字，\s+ 代表空白。這樣無論 UserID 有幾碼都能精準抓到！
                        match = re.search(r'^\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)', line.strip())
                        
                        if match:
                            row_data = {
                                'UserID': match.group(1),
                                '複印(黑白)累積頁數': match.group(2),
                                '複印(彩色)累積頁數': match.group(3),
                                '列印(黑白)累積頁數': match.group(4),
                                '列印(彩色)累積頁數': match.group(5)
                            }
                            pdf_extracted_rows.append(row_data)
                
                if pdf_extracted_rows:
                    df = pd.DataFrame(pdf_extracted_rows)
                else:
                    st.warning(f"檔案 {file.name} 辨識完成，但沒有找到符合格式的數據。可能是掃描太模糊。")
                    continue

            # --- 資料清理與合併 ---
            available_cols = [col for col in target_cols if col in df.columns]
            if 'UserID' not in available_cols:
                continue
                
            df = df[available_cols]
            all_data.append(df)
            
        except Exception as e:
            st.error(f"處理檔案 {file.name} 時發生錯誤: {e}")

    # --- 最終統計 ---
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        
        numeric_cols = [col for col in target_cols if col != 'UserID' and col in combined_df.columns]
        for col in numeric_cols:
            combined_df[col] = pd.to_numeric(combined_df[col], errors='coerce').fillna(0)
            
        summary_df = combined_df.groupby('UserID', as_index=False).sum()
        
        st.success("🎉 統計完成！")
        st.dataframe(summary_df)
        
        csv = summary_df.to_csv(index=False).encode('utf-8-sig')
        st.download_button("📥 下載統計結果 (CSV)", data=csv, file_name="事務機彙整統計表_OCR.csv", mime="text/csv")
