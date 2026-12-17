"""Giao diện web Streamlit cho CrisisDrill AI."""

import html
import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from agents import AVAILABLE_MODELS, chay_dien_tap, dem_so_vu_trong_kho

BASE_DIR = Path(__file__).parent
CSS_PATH = BASE_DIR / "style.css"
LOGO_PATH = BASE_DIR / "assets" / "logo.png"

st.set_page_config(
    page_title="CrisisDrill AI — Diễn tập khủng hoảng truyền thông",
    page_icon="📣",
    layout="wide",
)

if CSS_PATH.exists():
    st.markdown(f"<style>{CSS_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def lay_api_key() -> str:
    """Ưu tiên đọc từ Streamlit Secrets (local secrets.toml hoặc Streamlit Cloud), sau đó biến môi trường."""
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key and key != "DAN_API_KEY_CUA_NHOM_VAO_DAY":
            return str(key).strip()
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "").strip()


def esc(text: str) -> str:
    return html.escape(str(text))


def tao_bao_cao_markdown(kq: dict, ban_nhap_goc: str, su_co: str) -> str:
    pl = kq["phan_loai"]
    dc = kq["doi_chieu"]
    vl = kq["viet_lai"]
    lines = [
        "# Báo cáo diễn tập — CrisisDrill AI",
        "",
        f"- **Loại tổ chức:** {kq['meta']['loai_to_chuc']}",
        f"- **Nền tảng:** {kq['meta']['nen_tang']}",
        f"- **Model:** {kq['meta']['model']}",
        "",
        "## 1. Mô tả sự cố & Phân loại",
        f"- **Sự cố:** {su_co}",
        f"- **Loại khủng hoảng:** {pl.loai_khung_hoang} (Mức độ: {pl.muc_do_nghiem_trong}/5)",
        f"- **Đối tượng ảnh hưởng:** {', '.join(pl.doi_tuong_anh_huong)}",
        f"- **Tóm tắt rủi ro:** {pl.tom_tat_rui_ro}",
        "",
        "## 2. Bản nháp gốc",
        ban_nhap_goc,
        "",
        "## 3. Phản biện từ 3 Persona (Trước khi sửa)",
    ]
    for ten, p in kq["truoc"].items():
        lines.append(f"### {ten} — Rủi ro: {p.diem_rui_ro}/100")
        lines.append("**Bình luận mô phỏng:**")
        for bl in p.binh_luan:
            lines.append(f"- {bl}")
        lines.append("**Câu dễ bị bắt bẻ:**")
        for cb in p.cau_bi_bat_be:
            lines.append(f'- "{cb.cau}" ({cb.muc_do}/5) — {cb.ly_do}')
        lines.append("")

    lines.append("## 4. Đối chiếu kho vụ việc")
    if not dc.co_vu_tuong_tu or not dc.danh_sach_vu:
        lines.append(dc.ghi_chu or "Chưa có vụ tương tự.")
    else:
        for vu in dc.danh_sach_vu:
            lines.append(f"- **{vu.ten_vu}** — Bài học: {vu.bai_hoc} | Nên tránh: {vu.cau_nen_tranh}")

    lines.extend([
        "",
        "## 5. Thông cáo viết lại",
        vl.thong_cao_moi,
        "",
        "## 6. Q&A dự phòng",
    ])
    for i, qa in enumerate(vl.qa_du_phong, start=1):
        lines.append(f"{i}. **{qa.cau_hoi}**  \n   {qa.tra_loi}")

    lines.extend(["", "## 7. Điểm rủi ro Trước vs Sau"])
    for ten in kq["truoc"]:
        t = kq["truoc"][ten].diem_rui_ro
        s = kq["sau"][ten].diem_rui_ro
        lines.append(f"- {ten}: {t} → {s}")

    lines.extend([
        "",
        "---",
        "*Lưu ý: Kết quả mang tính tham khảo, không thay thế tư vấn truyền thông chuyên nghiệp.*",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------
# 3 bài mẫu để demo nhanh (không dùng tên thương hiệu/cá nhân thật)
# ---------------------------------------------------------
MAU_DEMO = {
    "Tự nhập": ("", "", "Quán ăn / F&B", "Facebook"),
    "Mẫu 1: Đổ lỗi nhân viên mới (F&B)": (
        "Sự việc xảy ra hôm qua là do bạn nhân viên mới chưa quen việc và lỗi hiểu lầm từ phía khách. "
        "Quán mong mọi người thông cảm và dừng chia sẻ thông tin chưa kiểm chứng kẻo ảnh hưởng uy tín quán.",
        "Khách hàng quay clip phát hiện dị vật trong món ăn tại quán và đăng lên mạng xã hội. "
        "Nhân viên phản ứng thiếu chuyên nghiệp khiến nhiều người bức xúc kêu gọi tẩy chay.",
        "Quán ăn / F&B",
        "TikTok",
    ),
    "Mẫu 2: Giọng bề trên & dọa pháp lý": (
        "Nếu trải nghiệm mua hàng chưa làm bạn hài lòng thì shop mong bạn thông cảm. "
        "Chúng tôi đã ẩn các bình luận tiêu cực và sẽ nhờ cơ quan chức năng xử lý nếu có thông tin gây ảnh hưởng danh dự shop.",
        "Nhiều khách phản ánh sản phẩm nhận được sai mẫu và kém chất lượng so với ảnh quảng cáo. "
        "Bình luận góp ý bị ẩn nên khách chụp màn hình đăng sang nhiều hội nhóm.",
        "Thương hiệu nhỏ",
        "Facebook",
    ),
    "Mẫu 3: Giải thích dài dòng, né hoàn tiền (CLB)": (
        "Ban tổ chức đã nỗ lực hết sức để mang lại sự kiện tốt nhất nhưng vì lý do khách quan ngoài ý muốn nên xảy ra tình trạng chờ đợi lâu. "
        "Mong các bạn hiểu cho tập thể sinh viên và tiếp tục ủng hộ các chương trình sau.",
        "Sự kiện có bán vé của câu lạc bộ bị quá tải khiến người tham dự chờ hơn 2 tiếng ngoài trời. "
        "Ban tổ chức đăng thông báo muộn sau 2 ngày và chưa đề cập phương án hoàn tiền vé.",
        "CLB / Tổ chức sinh viên",
        "Threads",
    ),
}

# ---------------------------------------------------------
# Thanh cảnh báo + Header thương hiệu
# ---------------------------------------------------------
st.markdown(
    '<div class="cd-banner">⚠️ Công cụ diễn tập & bắt lỗi câu chữ • '
    'Dành cho SMEs, CLB & Người sáng tạo • Kết quả mang tính tham khảo</div>',
    unsafe_allow_html=True,
)

h_col1, h_col2 = st.columns([0.8, 9.2])
with h_col1:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), width=76)
    else:
        st.markdown("## 📣")
with h_col2:
    st.markdown(
        '<div class="cd-title">CrisisDrill AI</div>'
        '<div class="cd-subtitle">Hệ thống Diễn tập Khủng hoảng Truyền thông bằng AI Agent • '
        'Lớp kiểm tra câu chữ tiếng Việt trước khi đăng</div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------
# Sidebar: Thông tin đầu vào
# ---------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚙️ THÔNG TIN ĐẦU VÀO")
    lua_chon_mau = st.selectbox("Chọn bài mẫu demo:", list(MAU_DEMO.keys()))
    mac_dinh_nhap, mac_dinh_suco, mac_dinh_loai, mac_dinh_nen = MAU_DEMO[lua_chon_mau]

    ban_nhap = st.text_area(
        "Bản nháp thông cáo / Bài xin lỗi",
        value=mac_dinh_nhap,
        height=170,
        placeholder="Dán bản nháp thông cáo hoặc bài xin lỗi cần kiểm tra...",
    )
    su_co = st.text_area(
        "Mô tả ngắn sự cố (3–5 câu)",
        value=mac_dinh_suco,
        height=135,
        placeholder="Tóm tắt chuyện gì đã xảy ra, ai bị ảnh hưởng, phản ứng hiện tại...",
    )

    ds_loai = ["Quán ăn / F&B", "KOL / Cá nhân", "CLB / Tổ chức sinh viên", "Thương hiệu nhỏ"]
    ds_nen = ["Facebook", "TikTok", "Threads"]
    loai_to_chuc = st.selectbox("Loại tổ chức:", ds_loai, index=ds_loai.index(mac_dinh_loai))
    nen_tang = st.selectbox("Nền tảng đăng:", ds_nen, index=ds_nen.index(mac_dinh_nen))
    model_chon = st.selectbox("Model:", AVAILABLE_MODELS, index=0)
    nghi_giay = st.slider(
        "Khoảng nghỉ giữa các bước (giây):",
        min_value=0,
        max_value=15,
        value=4,
        help="Tăng lên 8–12 giây nếu gặp lỗi 429 do giới hạn Free Tier.",
    )

    bam_chay = st.button("⚡ DIỄN TẬP (RUN DRILL)", type="primary", use_container_width=True)
    status_slot = st.empty()
    progress_slot = st.empty()

    if "ket_qua" in st.session_state:
        status_slot.success("✅ Hoàn tất chuỗi 5 Agent (100%)")
        progress_slot.progress(100)

# ---------------------------------------------------------
# Thực thi chuỗi 5 bước khi bấm nút
# ---------------------------------------------------------
if bam_chay:
    api_key = lay_api_key()
    if not api_key:
        st.error(
            "Chưa tìm thấy GEMINI_API_KEY. Hãy tạo file `.streamlit/secrets.toml` trên máy "
            "(sao chép từ `.streamlit/secrets.toml.example`) hoặc dán key vào mục **Secrets** "
            "trên Streamlit Community Cloud."
        )
    elif not ban_nhap.strip() or not su_co.strip():
        st.warning("Vui lòng nhập đầy đủ cả **Bản nháp** lẫn **Mô tả sự cố** trước khi chạy.")
    else:
        with st.spinner("Đang chạy chuỗi 5 bước AI Agent (khoảng 30–60 giây tùy khoảng nghỉ)..."):
            try:
                def cap_nhat(thong_bao: str, phan_tram: int):
                    status_slot.info(thong_bao)
                    progress_slot.progress(phan_tram)

                ket_qua = chay_dien_tap(
                    api_key=api_key,
                    ban_nhap=ban_nhap.strip(),
                    su_co=su_co.strip(),
                    loai_to_chuc=loai_to_chuc,
                    nen_tang=nen_tang,
                    model=model_chon,
                    nghi_giay=float(nghi_giay),
                    on_progress=cap_nhat,
                )
                st.session_state["ket_qua"] = ket_qua
                st.session_state["ban_nhap_da_chay"] = ban_nhap.strip()
                st.session_state["su_co_da_chay"] = su_co.strip()
                status_slot.success("✅ Hoàn tất chuỗi 5 Agent (100%)")
                progress_slot.progress(100)
            except Exception as e:
                status_slot.error("Có lỗi khi gọi AI Agent")
                st.error(str(e))

# ---------------------------------------------------------
# Khu vực hiển thị kết quả
# ---------------------------------------------------------
st.markdown('<div class="cd-section-title">📝 KẾT QUẢ DIỄN TẬP KHỦNG HOẢNG</div>', unsafe_allow_html=True)

if "ket_qua" not in st.session_state:
    so_vu = dem_so_vu_trong_kho()
    st.markdown(
        f"""
        <div class="cd-card">
            <b>Sẵn sàng diễn tập!</b> Hiện kho dữ liệu đang nạp <b>{so_vu}</b> vụ việc (đọc từ <code>data/kho_vu_viec.txt</code>).<br/>
            Hãy chọn một <b>Bài mẫu demo</b> ở cột bên trái (hoặc tự dán bản nháp của bạn), sau đó bấm
            <b>⚡ DIỄN TẬP (RUN DRILL)</b> để hệ thống chạy lần lượt 5 bước Agent.
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    kq = st.session_state["ket_qua"]
    pl = kq["phan_loai"]
    dc = kq["doi_chieu"]
    vl = kq["viet_lai"]

    # 1. Phân loại sự cố
    muc_badge = "cd-badge-red" if pl.muc_do_nghiem_trong >= 4 else ("cd-badge-amber" if pl.muc_do_nghiem_trong == 3 else "cd-badge-green")
    st.markdown(
        f"""
        <div class="cd-card">
            <div class="cd-section-title" style="margin-top:0;">1. PHÂN LOẠI SỰ CỐ</div>
            <div class="cd-card-blue">
                <div>
                    <span class="cd-badge cd-badge-blue">Loại: {esc(pl.loai_khung_hoang)}</span>
                    <span class="cd-badge {muc_badge}">Mức độ: {pl.muc_do_nghiem_trong}/5</span>
                    <span class="cd-badge cd-badge-slate">Ảnh hưởng: {esc(', '.join(pl.doi_tuong_anh_huong))}</span>
                </div>
                <div style="margin-top:6px; color:#0f172a; font-size:0.94rem;">{esc(pl.tom_tat_rui_ro)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 2. Phản biện từ 3 Persona (Bản gốc)
    st.markdown('<div class="cd-section-title">2. PHẢN BIỆN TỪ 3 PERSONA (BẢN GỐC)</div>', unsafe_allow_html=True)
    persona_meta = {
        "Người soi logic": ("🕵️", "cd-persona-logic", "cd-badge-red"),
        "Khách hàng phẫn nộ": ("😡", "cd-persona-angry", "cd-badge-red"),
        "Báo chí / Trung lập": ("📰", "cd-persona-neutral", "cd-badge-amber"),
    }
    cols = st.columns(3)
    for col, (ten, p_kq) in zip(cols, kq["truoc"].items()):
        icon, card_cls, badge_cls = persona_meta.get(ten, ("👤", "cd-persona-logic", "cd-badge-slate"))
        bl_html = "".join(f"<li>{esc(bl)}</li>" for bl in p_kq.binh_luan) or "<li>Không có bình luận.</li>"
        cb_html = "".join(
            f'<li>"{esc(cb.cau)}" <i>({esc(cb.ly_do)} — {cb.muc_do}/5)</i></li>'
            for cb in p_kq.cau_bi_bat_be
        ) or "<li>Không phát hiện câu bị bắt bẻ nghiêm trọng.</li>"
        with col:
            st.markdown(
                f"""
                <div class="cd-persona {card_cls}">
                    <div class="cd-persona-head">
                        <span class="cd-persona-name">{icon} {esc(ten)}</span>
                        <span class="cd-badge {badge_cls}" style="margin:0;">Rủi ro: {p_kq.diem_rui_ro}/100</span>
                    </div>
                    <div style="font-weight:700; font-size:0.86rem; color:#0f172a;">Bình luận mô phỏng:</div>
                    <ul class="cd-small-list">{bl_html}</ul>
                    <div style="font-weight:700; font-size:0.86rem; color:#0f172a;">Câu dễ bị bắt bẻ:</div>
                    <ul class="cd-small-list">{cb_html}</ul>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # Hàng dưới: Trái (3. Đối chiếu + 4. Viết lại & Q&A) | Phải (5. Biểu đồ Trước vs Sau)
    bot_left, bot_right = st.columns([1.1, 1.0])

    with bot_left:
        so_vu = kq["meta"]["so_vu_kho"]
        if not dc.co_vu_tuong_tu or not dc.danh_sach_vu:
            vu_html = f"<div>{esc(dc.ghi_chu or 'Chưa có vụ tương tự trong kho dữ liệu.')}</div>"
        else:
            vu_items = "".join(
                f"<li><b>{esc(vu.ten_vu)}</b> — <i>Bài học:</i> {esc(vu.bai_hoc)} "
                f"| <i>Nên tránh:</i> {esc(vu.cau_nen_tranh)}</li>"
                for vu in dc.danh_sach_vu
            )
            vu_html = f'<ul class="cd-small-list">{vu_items}</ul>'
        st.markdown(
            f"""
            <div class="cd-card">
                <div class="cd-section-title" style="margin-top:0;">3. ĐỐI CHIẾU KHO VỤ VIỆC ({so_vu} vụ)</div>
                {vu_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        cai_thien_html = "".join(f"<li>{esc(x)}</li>" for x in vl.diem_da_cai_thien)
        st.markdown(
            f"""
            <div class="cd-card">
                <div class="cd-section-title" style="margin-top:0;">4. THÔNG CÁO ĐÃ VIẾT LẠI & Q&A DỰ PHÒNG</div>
                <div class="cd-card-green">
                    <b>Bản thông cáo mới (Nhận trách nhiệm & Khắc phục):</b><br/>
                    <div style="margin-top:6px; white-space:pre-line; font-size:0.93rem;">{esc(vl.thong_cao_moi)}</div>
                </div>
                {f'<div style="margin-top:10px; font-weight:700; font-size:0.86rem;">Điểm đã cải thiện:</div><ul class="cd-small-list">{cai_thien_html}</ul>' if cai_thien_html else ''}
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander(f"▶ Xem {len(vl.qa_du_phong)} câu hỏi Q&A dự phòng"):
            for i, qa in enumerate(vl.qa_du_phong, start=1):
                st.markdown(f"**Câu {i}: {qa.cau_hoi}**")
                st.write(qa.tra_loi)
                if i < len(vl.qa_du_phong):
                    st.divider()

    with bot_right:
        with st.container(border=True):
            st.markdown('<div class="cd-section-title" style="margin-top:0;">5. SO SÁNH ĐIỂM RỦI RO TRƯỚC VS SAU</div>', unsafe_allow_html=True)
            rows = []
            truoc_vals = []
            sau_vals = []
            for ten in kq["truoc"]:
                t_val = kq["truoc"][ten].diem_rui_ro
                s_val = kq["sau"][ten].diem_rui_ro
                truoc_vals.append(t_val)
                sau_vals.append(s_val)
                rows.append({"Persona": ten, "Trạng thái": "Trước khi sửa", "Điểm": t_val})
                rows.append({"Persona": ten, "Trạng thái": "Sau khi sửa", "Điểm": s_val})

            df_long = pd.DataFrame(rows)
            thu_tu_persona = list(kq["truoc"].keys())

            bars = (
                alt.Chart(df_long)
                .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=34)
                .encode(
                    x=alt.X("Persona:N", sort=thu_tu_persona, title=None, axis=alt.Axis(labelAngle=0)),
                    xOffset=alt.XOffset("Trạng thái:N", sort=["Trước khi sửa", "Sau khi sửa"]),
                    y=alt.Y("Điểm:Q", scale=alt.Scale(domain=[0, 110]), title="Điểm rủi ro (thấp = an toàn)"),
                    color=alt.Color(
                        "Trạng thái:N",
                        scale=alt.Scale(domain=["Trước khi sửa", "Sau khi sửa"], range=["#ef4444", "#22c55e"]),
                        legend=alt.Legend(orient="top", title=None),
                    ),
                    tooltip=["Persona", "Trạng thái", "Điểm"],
                )
            )
            labels = (
                alt.Chart(df_long)
                .mark_text(dy=-8, fontWeight="bold", fontSize=12, color="#0f172a")
                .encode(
                    x=alt.X("Persona:N", sort=thu_tu_persona),
                    xOffset=alt.XOffset("Trạng thái:N", sort=["Trước khi sửa", "Sau khi sửa"]),
                    y=alt.Y("Điểm:Q"),
                    text="Điểm:Q",
                )
            )
            chart = (bars + labels).properties(height=300)
            st.altair_chart(chart, use_container_width=True)

            tb_truoc = sum(truoc_vals) / len(truoc_vals) if truoc_vals else 0.0
            tb_sau = sum(sau_vals) / len(sau_vals) if sau_vals else 0.0
            if tb_truoc > 0 and tb_sau < tb_truoc:
                giam_pct = ((tb_truoc - tb_sau) / tb_truoc) * 100
                pill_cls = "cd-pill-good"
                pill_text = f"Giảm rủi ro trung bình: -{giam_pct:.1f}% (từ {tb_truoc:.1f} xuống {tb_sau:.1f})"
            else:
                chenh = tb_sau - tb_truoc
                pill_cls = "cd-pill-warn"
                pill_text = f"Thay đổi rủi ro trung bình: {chenh:+.1f} điểm (từ {tb_truoc:.1f} → {tb_sau:.1f})"

            st.markdown(f'<div style="text-align:center;"><span class="cd-summary-pill {pill_cls}">{pill_text}</span></div>', unsafe_allow_html=True)

        bao_cao_md = tao_bao_cao_markdown(
            kq,
            st.session_state.get("ban_nhap_da_chay", ""),
            st.session_state.get("su_co_da_chay", ""),
        )
        st.download_button(
            label="📥 Tải báo cáo diễn tập (.md)",
            data=bao_cao_md,
            file_name="bao_cao_crisisdrill.md",
            mime="text/markdown",
            use_container_width=True,
        )
