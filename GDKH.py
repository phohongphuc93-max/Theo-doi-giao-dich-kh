import streamlit as st
import pandas as pd
import os
from datetime import datetime

# Cấu hình lưu trữ
DATA_FILE = "smart_crm_data.csv"

def load_data():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE)
    return pd.DataFrame(columns=[
        "Ngày", "Mã số", "Biệt danh", "Tên Khách", "Tên Hàng", "Vận chuyển",
        "Khối lượng", "Giá Thực", "Giá HĐ", "VAT %", "Trạng thái HĐ", 
        "Số tiền ứng", "Thành tiền", "Tiền thuế", "Tổng thanh toán"
    ])

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

st.set_page_config(page_title="Hệ thống Quản lý Công nợ chuyên sâu", layout="wide")
st.title("📊 Quản lý Giao dịch & Công nợ Hóa đơn")

df = load_data()

# --- PHẦN NHẬP LIỆU ---
with st.sidebar:
    st.header("➕ Nhập Giao dịch Mới")
    with st.form("transaction_form"):
        date = st.date_input("Ngày giao dịch", datetime.now())
        ma_so = st.text_input("Mã số / Số phiếu", value=datetime.now().strftime('%H%M%S'))
        biet_danh = st.text_input("Biệt danh (Tìm nhanh)")
        ten_khach = st.text_input("Tên đầy đủ khách hàng")
        
        st.divider()
        ten_hang = st.text_input("Tên hàng hóa")
        van_chuyen = st.text_input("Đơn vị vận chuyển")
        
        col1, col2 = st.columns(2)
        khoi_luong = col1.number_input("Khối lượng", min_value=0.0, format="%.2f")
        don_gia_thuc = col2.number_input("Đơn giá thực", min_value=0)
        
        gia_hd = col1.number_input("Giá ghi Hóa đơn", min_value=0)
        vat_rate = col2.selectbox("Thuế GTGT", [0, 8, 10], index=1)
        
        status_hd = st.selectbox("Trạng thái HĐ", ["Chưa xuất", "Đã xuất", "Đang xử lý"])
        tien_ung = st.number_input("Số tiền đã ứng/trả", min_value=0)
        
        submitted = st.form_submit_button("Lưu Giao dịch")

if submitted and biet_danh:
    # Tính toán tự động
    thanh_tien = khoi_luong * don_gia_thuc
    tien_thue = gia_hd * (vat_rate / 100)
    tong_thanh_toan = thanh_tien + tien_thue
    
    new_row = pd.DataFrame([[
        date.strftime('%d/%m/%Y'), ma_so, biet_danh, ten_khach, ten_hang, van_chuyen,
        khoi_luong, don_gia_thuc, gia_hd, vat_rate, status_hd, 
        tien_ung, thanh_tien, tien_thue, tong_thanh_toan
    ]], columns=df.columns)
    
    df = pd.concat([df, new_row], ignore_index=True)
    save_data(df)
    st.success("Đã ghi sổ thành công!")
    st.rerun()

# --- PHẦN HIỂN THỊ & TÌM KIẾM ---
st.subheader("🔍 Tra cứu & Theo dõi")
search_query = st.text_input("Tìm kiếm theo Biệt danh hoặc Tên khách...")

# Lọc dữ liệu theo biệt danh hoặc tên
filtered_df = df.copy()
if search_query:
    filtered_df = df[(df['Biệt danh'].str.contains(search_query, case=False, na=False)) | 
                     (df['Tên Khách'].str.contains(search_query, case=False, na=False))]

# Ưu tiên hiển thị "Chưa xuất hóa đơn" lên đầu
if not filtered_df.empty:
    filtered_df['Sort_Order'] = filtered_df['Trạng thái HĐ'].apply(lambda x: 0 if x == "Chưa xuất" else 1)
    filtered_df = filtered_df.sort_values(by=['Sort_Order', 'Ngày'], ascending=[True, False]).drop(columns=['Sort_Order'])

st.write("**Danh sách giao dịch chi tiết (Ưu tiên nhắc nhở hóa đơn):**")
st.dataframe(filtered_df, use_container_width=True)

# --- TÍNH TOÁN CÔNG NỢ TỔNG HỢP ---
if search_query and not filtered_df.empty:
    st.divider()
    st.subheader(f"⚖️ Tổng hợp công nợ: {search_query}")
    
    tong_phai_tra = filtered_df['Tổng thanh toán'].sum()
    tong_da_ung = filtered_df['Số tiền ứng'].sum()
    du_no = tong_da_ung - tong_phai_tra
    
    c1, c2, c3 = st.columns(3)
    c1.metric("Tổng tiền cần thanh toán", f"{tong_phai_tra:,.0f} đ")
    c2.metric("Tổng tiền đã ứng/trả", f"{tong_da_ung:,.0f} đ")
    
    if du_no >= 0:
        c3.metric("Khách đang dư (Ứng thừa)", f"{du_no:,.0f} đ", delta_color="normal")
    else:
        c3.metric("Còn nợ thực tế", f"{abs(du_no):,.0f} đ", delta="-", delta_color="inverse")

    # Nhắc nhở hóa đơn cụ thể
    unfinished_invoices = filtered_df[filtered_df['Trạng thái HĐ'] == "Chưa xuất"]
    if not unfinished_invoices.empty:
        st.warning(f"⚠️ Có {len(unfinished_invoices)} giao dịch chưa xuất hóa đơn!")