# CrisisDrill AI

Công cụ diễn tập và bắt lỗi câu chữ trong bài xin lỗi / thông cáo khủng hoảng bằng tiếng Việt, xây dựng cho dự án AI Agent (nhóm 10 người, chạy trên gói miễn phí Gemini API + Streamlit Community Cloud).

> **Lưu ý:** Kết quả mang tính tham khảo, hỗ trợ rà soát câu chữ trước khi đăng — không thay thế tư vấn truyền thông chuyên nghiệp.

## Quy trình 5 bước (9 lượt gọi AI)

1. **Phân loại sự cố:** xác định loại khủng hoảng, mức độ (1–5), đối tượng ảnh hưởng.
2. **3 Persona phản biện bản gốc:** Người soi logic, Khách hàng phẫn nộ, Báo chí / Trung lập.
3. **Đối chiếu kho vụ việc (`data/kho_vu_viec.txt`):** chỉ trích dẫn vụ có trong kho (không có thì báo *"Chưa có vụ tương tự"*).
4. **Viết lại thông cáo & 5–7 Q&A dự phòng:** nhận trách nhiệm rõ ràng, không đổ lỗi hay che giấu sự thật.
5. **Chấm lại 3 Persona trên bản mới:** so sánh điểm rủi ro Trước vs Sau bằng biểu đồ cột nhóm.

## Cấu trúc thư mục

```text
app.py                         # Giao diện web Streamlit
agents.py                      # Hàm gọi Gemini API & nối chuỗi 5 bước
requirements.txt               # Thư viện Python cần cài
.gitignore                     # Chặn đẩy file secrets.toml lên GitHub
style.css                      # CSS tùy chỉnh giao diện
assets/logo.png                # Logo dự án
.streamlit/config.toml         # Cấu hình giao diện sáng
.streamlit/secrets.toml.example # File mẫu API Key (an toàn để up GitHub)
prompts/                       # 6 file hướng dẫn vai trò cho từng Agent
data/kho_vu_viec.txt           # Kho vụ việc (thay 3 mẫu mô phỏng bằng 10–15 vụ thật trước demo)
```

## Cách gắn API Key & chạy thử trên máy cá nhân

1. Cài Python **3.11 hoặc 3.12**, mở Terminal tại thư mục dự án và chạy:
   ```bash
   pip install -r requirements.txt
   ```
2. Vào `.streamlit/`, sao chép file `secrets.toml.example` và đổi tên thành `secrets.toml`.
3. Dán API Key lấy từ Google AI Studio (`aistudio.google.com`) vào dòng:
   ```toml
   GEMINI_API_KEY = "DAN_API_KEY_CUA_NHOM_VAO_DAY"
   ```
4. Chạy ứng dụng:
   ```bash
   streamlit run app.py
   ```

> **Cảnh báo bảo mật:** KHÔNG bao giờ đẩy file `.streamlit/secrets.toml` lên GitHub. File này đã được chặn sẵn trong `.gitignore`.

## Triển khai lên Streamlit Community Cloud

1. Đẩy các file ở thư mục gốc lên GitHub (kiểm tra lại chắc chắn không có API Key thật (chuỗi khóa bắt đầu bằng tiền tố Google API Key) nào trên repo).
2. Truy cập `share.streamlit.io` → **Create app** → chọn repository, nhánh `main`, file chính `app.py`.
3. Trong **Advanced settings**: chọn Python `3.12`, dán dòng `GEMINI_API_KEY = "DAN_API_KEY_CUA_NHOM_VAO_DAY"` vào ô **Secrets** rồi bấm **Save** → **Deploy**.

## Lưu ý trước buổi demo

- Thay thế 3 mục `[MẪU TEST]` trong `data/kho_vu_viec.txt` bằng 10–15 vụ việc Việt Nam đã kiểm chứng qua tối thiểu 2 báo uy tín (không ghi tên cá nhân thật).
- Lưu lại phiên bản mỗi lần sửa prompt trong nhật ký riêng trên Drive/Sheet.
- Chuẩn bị video quay màn hình dự phòng và phương án chạy tay trên Google AI Studio.
