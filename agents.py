"""Bộ điều phối gọi Gemini API và nối chuỗi 5 bước cho CrisisDrill AI."""

import json
import re
import time
from pathlib import Path
from typing import Callable, Optional, Type, TypeVar

from google import genai
from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)

BASE_DIR = Path(__file__).parent
PROMPTS_DIR = BASE_DIR / "prompts"
DATA_DIR = BASE_DIR / "data"

# Các model Free Tier gợi ý (có thể thay đổi theo chính sách Google AI Studio)
AVAILABLE_MODELS = [
    "gemini-4-hydrogen",
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
]
DEFAULT_MODEL = AVAILABLE_MODELS[0]


# ---------------------------------------------------------
# 1. Định nghĩa khuôn JSON đầu ra cho từng Agent (Pydantic)
# ---------------------------------------------------------
class PhanLoaiOut(BaseModel):
    loai_khung_hoang: str = Field(description="Loại khủng hoảng truyền thông chính")
    muc_do_nghiem_trong: int = Field(description="Mức độ nghiêm trọng từ 1 đến 5")
    doi_tuong_anh_huong: list[str] = Field(description="Các nhóm đối tượng chịu ảnh hưởng")
    tom_tat_rui_ro: str = Field(description="Tóm tắt rủi ro cốt lõi trong 1-2 câu")


class CauBiBatBe(BaseModel):
    cau: str = Field(description="Câu hoặc cụm từ trích nguyên văn từ bản nháp")
    ly_do: str = Field(description="Lý do dễ bị phản ứng hoặc cắt ghép")
    muc_do: int = Field(description="Mức độ nghiêm trọng từ 1 đến 5")


class PersonaOut(BaseModel):
    binh_luan: list[str] = Field(description="4-5 bình luận mô phỏng theo giọng điệu persona")
    cau_bi_bat_be: list[CauBiBatBe] = Field(description="Danh sách câu dễ bị bắt bẻ")
    diem_rui_ro: int = Field(description="Điểm rủi ro tổng thể từ 0 đến 100")


class VuViecItem(BaseModel):
    ten_vu: str = Field(description="Tên vụ đúng nguyên văn từ kho vụ việc")
    bai_hoc: str = Field(description="Bài học cốt lõi áp dụng cho tình huống hiện tại")
    cau_nen_tranh: str = Field(description="Câu chữ hoặc cách xử lý nên tránh")


class DoiChieuOut(BaseModel):
    co_vu_tuong_tu: bool = Field(description="True nếu có vụ phù hợp trong kho")
    danh_sach_vu: list[VuViecItem] = Field(description="Tối đa 3 vụ việc tương đồng")
    ghi_chu: str = Field(description="Ghi 'Chưa có vụ tương tự' nếu không có vụ khớp")


class QAItem(BaseModel):
    cau_hoi: str = Field(description="Câu hỏi dự phòng từ cộng đồng/báo chí")
    tra_loi: str = Field(description="Gợi ý câu trả lời thẳng thắn, minh bạch")


class VietLaiOut(BaseModel):
    thong_cao_moi: str = Field(description="Bản thông cáo/bài xin lỗi đã viết lại")
    qa_du_phong: list[QAItem] = Field(description="5-7 cặp câu hỏi Q&A dự phòng")
    diem_da_cai_thien: list[str] = Field(description="Các điểm chính đã sửa so với bản gốc")


# ---------------------------------------------------------
# 2. Tiện ích đọc file tiếng Việt, đếm số vụ, làm sạch JSON
# ---------------------------------------------------------
def doc_file_text(duong_dan: Path) -> str:
    """Đọc file văn bản chuẩn UTF-8 để giữ nguyên dấu tiếng Việt."""
    return duong_dan.read_text(encoding="utf-8").strip()


def dem_so_vu_trong_kho() -> int:
    """Đếm số vụ việc đang có trong data/kho_vu_viec.txt dựa trên dấu phân cách '---'."""
    kho_path = DATA_DIR / "kho_vu_viec.txt"
    if not kho_path.exists():
        return 0
    noi_dung = doc_file_text(kho_path)
    return sum(1 for dong in noi_dung.splitlines() if dong.strip() == "---")


def _lam_sach_json(text: str) -> str:
    """Bỏ cặp dấu ```json ... ``` nếu model vô tình bọc thêm."""
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _kep_thang_diem(gia_tri: int, thap: int, cao: int) -> int:
    return max(thap, min(cao, int(gia_tri)))


# ---------------------------------------------------------
# 3. Hàm gọi 1 Agent qua Gemini Interactions API
# ---------------------------------------------------------
def goi_agent(
    client: genai.Client,
    system_prompt: str,
    user_input: str,
    schema_cls: Type[T],
    model: str = DEFAULT_MODEL,
    temperature: float = 0.4,
    max_retries: int = 3,
) -> T:
    """Gửi yêu cầu tới 1 Agent (vai diễn = system_prompt) và ép trả về đúng khuôn Pydantic."""
    for lan_thu in range(max_retries):
        try:
            interaction = client.interactions.create(
                model=model,
                system_instruction=system_prompt,
                input=user_input,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema_cls.model_json_schema(),
                },
                generation_config={
                    "temperature": temperature,
                    "thinking_level": "low",  # Giảm độ trễ và tiết kiệm token
                },
            )
            raw = _lam_sach_json(interaction.output_text)
            return schema_cls.model_validate_json(raw)
        except Exception as exc:
            msg = str(exc)
            is_rate_limit = "429" in msg or "RESOURCE_EXHAUSTED" in msg.upper()
            if is_rate_limit and lan_thu < max_retries - 1:
                time.sleep(15 * (lan_thu + 1))
                continue
            raise RuntimeError(f"Lỗi khi gọi Agent ({schema_cls.__name__}): {msg}") from exc


# ---------------------------------------------------------
# 4. Chuỗi điều phối toàn bộ 5 bước CrisisDrill AI (9 lượt gọi)
# ---------------------------------------------------------
def chay_dien_tap(
    api_key: str,
    ban_nhap: str,
    su_co: str,
    loai_to_chuc: str,
    nen_tang: str,
    model: str = DEFAULT_MODEL,
    nghi_giay: float = 4.0,
    on_progress: Optional[Callable[[str, int], None]] = None,
) -> dict:
    """Chạy lần lượt 5 bước của CrisisDrill AI và trả về dictionary kết quả."""

    def bao(thong_bao: str, phan_tram: int):
        if on_progress:
            on_progress(thong_bao, phan_tram)

    client = genai.Client(api_key=api_key)

    # Đọc toàn bộ prompt và kho vụ việc từ thư mục
    p_phan_loai = doc_file_text(PROMPTS_DIR / "phan_loai.txt")
    p_doi_chieu = doc_file_text(PROMPTS_DIR / "doi_chieu.txt")
    p_viet_lai = doc_file_text(PROMPTS_DIR / "viet_lai.txt")
    kho_vu_viec = doc_file_text(DATA_DIR / "kho_vu_viec.txt")

    personas = {
        "Người soi logic": doc_file_text(PROMPTS_DIR / "persona_soi_logic.txt"),
        "Khách hàng phẫn nộ": doc_file_text(PROMPTS_DIR / "persona_khach_phan_no.txt"),
        "Báo chí / Trung lập": doc_file_text(PROMPTS_DIR / "persona_trung_lap.txt"),
    }

    # --- Bước 1: Phân loại khủng hoảng (1/9) ---
    bao("Bước 1/5: Đang phân loại sự cố và mức độ rủi ro...", 10)
    input_b1 = (
        f"Loại tổ chức: {loai_to_chuc}\n"
        f"Nền tảng dự kiến đăng: {nen_tang}\n"
        f"Mô tả sự cố: {su_co}\n\n"
        f"BẢN NHÁP:\n{ban_nhap}"
    )
    phan_loai = goi_agent(client, p_phan_loai, input_b1, PhanLoaiOut, model=model, temperature=0.2)
    phan_loai.muc_do_nghiem_trong = _kep_thang_diem(phan_loai.muc_do_nghiem_trong, 1, 5)
    time.sleep(nghi_giay)

    # --- Bước 2: Chạy lần lượt 3 Persona trên bản gốc (2-4/9) ---
    ket_qua_truoc: dict[str, PersonaOut] = {}
    for idx, (ten, p_prompt) in enumerate(personas.items(), start=1):
        bao(f"Bước 2/5: Persona '{ten}' đang phản biện bản gốc...", 15 + idx * 10)
        kq_p = goi_agent(client, p_prompt, input_b1, PersonaOut, model=model, temperature=0.6)
        kq_p.diem_rui_ro = _kep_thang_diem(kq_p.diem_rui_ro, 0, 100)
        for cb in kq_p.cau_bi_bat_be:
            cb.muc_do = _kep_thang_diem(cb.muc_do, 1, 5)
        ket_qua_truoc[ten] = kq_p
        time.sleep(nghi_giay)

    # --- Bước 3: Đối chiếu kho vụ việc Việt Nam (5/9) ---
    bao("Bước 3/5: Đang đối chiếu kho vụ việc...", 55)
    input_b3 = (
        f"KẾT QUẢ PHÂN LOẠI:\n{json.dumps(phan_loai.model_dump(), ensure_ascii=False, indent=2)}\n\n"
        f"MÔ TẢ SỰ CỐ:\n{su_co}\n\n"
        f"KHO VỤ VIỆC ĐƯỢC PHÉP TRÍCH DẪN:\n{kho_vu_viec}"
    )
    doi_chieu = goi_agent(client, p_doi_chieu, input_b3, DoiChieuOut, model=model, temperature=0.2)
    time.sleep(nghi_giay)

    # --- Bước 4: Viết lại thông cáo & 5-7 Q&A dự phòng (6/9) ---
    bao("Bước 4/5: Đang viết lại thông cáo & Q&A dự phòng...", 68)
    # Chỉ lọc câu bị bắt bẻ (bỏ phần bình luận dài) để tiết kiệm token
    tong_hop_bat_be = {
        ten: [item.model_dump() for item in kq.cau_bi_bat_be]
        for ten, kq in ket_qua_truoc.items()
    }
    input_b4 = (
        f"Loại tổ chức: {loai_to_chuc}\n"
        f"Nền tảng đăng: {nen_tang}\n"
        f"Mô tả sự cố: {su_co}\n\n"
        f"BẢN NHÁP GỐC:\n{ban_nhap}\n\n"
        f"CÁC CÂU BỊ 3 PERSONA BẮT BẺ:\n{json.dumps(tong_hop_bat_be, ensure_ascii=False, indent=2)}\n\n"
        f"BÀI HỌC TỪ KHO VỤ VIỆC:\n{json.dumps(doi_chieu.model_dump(), ensure_ascii=False, indent=2)}"
    )
    viet_lai = goi_agent(client, p_viet_lai, input_b4, VietLaiOut, model=model, temperature=0.4)
    time.sleep(nghi_giay)

    # --- Bước 5: Chấm lại 3 Persona trên bản mới (7-9/9) ---
    input_b5 = (
        f"Loại tổ chức: {loai_to_chuc}\n"
        f"Nền tảng dự kiến đăng: {nen_tang}\n"
        f"Mô tả sự cố: {su_co}\n\n"
        f"BẢN NHÁP:\n{viet_lai.thong_cao_moi}"
    )
    ket_qua_sau: dict[str, PersonaOut] = {}
    for idx, (ten, p_prompt) in enumerate(personas.items(), start=1):
        bao(f"Bước 5/5: Persona '{ten}' đang chấm lại bản viết lại...", 72 + idx * 9)
        kq_s = goi_agent(client, p_prompt, input_b5, PersonaOut, model=model, temperature=0.4)
        kq_s.diem_rui_ro = _kep_thang_diem(kq_s.diem_rui_ro, 0, 100)
        ket_qua_sau[ten] = kq_s
        if idx < len(personas):
            time.sleep(nghi_giay)

    bao("Hoàn tất chuỗi 5 Agent!", 100)
    return {
        "phan_loai": phan_loai,
        "truoc": ket_qua_truoc,
        "doi_chieu": doi_chieu,
        "viet_lai": viet_lai,
        "sau": ket_qua_sau,
        "meta": {
            "loai_to_chuc": loai_to_chuc,
            "nen_tang": nen_tang,
            "model": model,
            "so_vu_kho": dem_so_vu_trong_kho(),
        },
    }
