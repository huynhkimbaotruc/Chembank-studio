"""Giai đoạn 4: trợ lý AI sinh câu hỏi Hóa học tương tự.

- Claude (Anthropic) qua SDK `anthropic`; Gemini (Google AI) qua SDK `google-genai`.
- Cả hai đều được ép trả JSON theo `OUTPUT_SCHEMA` (structured output), sau đó được
  chuẩn hóa và kiểm tra bằng đúng quy tắc của `question_service.validate_payload`.
- Không ghi gì vào CSDL: kết quả là bản nháp, giáo viên sửa rồi lưu bằng POST /api/questions.
"""
from __future__ import annotations

import json
import re
from typing import Any

from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.config import AI_MAX_SIMILAR, AI_TIMEOUT_SECONDS, ANTHROPIC_BASE_URL, GEMINI_BASE_URL
from backend.models import Question
from backend.schemas import GenerateSimilarIn, QuestionCreate
from backend.services import question_service
from backend.services import settings_service as cfg
from backend.services.image_service import IMG_REF_RE
from backend.services.taxonomy_service import load_nodes

LEVELS = ["NB", "TH", "VD", "VDC"]
LEVEL_NAMES = {"NB": "Nhận biết", "TH": "Thông hiểu", "VD": "Vận dụng", "VDC": "Vận dụng cao"}
QTYPE_NAMES = {
    "MCQ": "trắc nghiệm nhiều lựa chọn (4 phương án A, B, C, D; 1 đáp án đúng)",
    "TF": "trắc nghiệm Đúng/Sai (1 đoạn dẫn + 4 mệnh đề a, b, c, d)",
    "SHORT": "trắc nghiệm trả lời ngắn (đáp số tối đa 4 ký tự)",
    "ESSAY": "tự luận",
}
CLAUDE_MAX_TOKENS = 32000
# Model hỗ trợ tham số `fallbacks` phía máy chủ (chuyển model khi bị từ chối do bộ lọc an toàn)
CLAUDE_FALLBACK_MODELS = {"claude-fable-5-2", "claude-fable-5-1", "claude-opus-5-5", "claude-opus-5", "claude-sonnet-5-5"}

SYSTEM_PROMPT = """Bạn là chuyên gia ra đề Hóa học THPT Việt Nam, am hiểu Chương trình Giáo dục phổ thông 2018 (sách Kết nối tri thức, Chân trời sáng tạo, Cánh diều) và cấu trúc đề thi tốt nghiệp THPT từ năm 2025. Nhiệm vụ: soạn câu hỏi MỚI tương tự một câu hỏi mẫu, theo yêu cầu biến đổi của giáo viên.

DANH PHÁP (bắt buộc)
- Dùng danh pháp IUPAC theo chương trình GDPT 2018 như trong SGK hiện hành: tên nguyên tố và hợp chất vô cơ bằng tiếng Anh (iron, copper, aluminium/aluminum, sodium, potassium, calcium, magnesium, zinc, silver, sulfur, nitrogen, chlorine; sodium hydroxide, iron(III) oxide, copper(II) sulfate, sulfuric acid, nitric acid, hydrochloric acid, ammonia...).
- Hữu cơ dùng tên IUPAC và tên nhóm chức theo SGK 2018: alkane, alkene, alkyne, arene, alcohol, phenol, aldehyde, ketone, carboxylic acid, ester, amine, amino acid, carbohydrate (glucose, fructose, saccharose, tinh bột, cellulose), polymer... Ví dụ: ethanol, ethanoic acid (acetic acid), methyl acetate, ethyl formate, methylamine, aniline, glycine, alanine.
- Không dùng tên cũ kiểu "sắt", "đồng", "axit sunfuric", "rượu etylic", "este", "anđehit" khi gọi tên chất (từ thông dụng như "kim loại", "dung dịch", "kết tủa" vẫn viết tiếng Việt).

ĐỘ CHÍNH XÁC (bắt buộc)
- Mọi phản ứng phải có thật, cân bằng đúng, ghi đúng điều kiện (nhiệt độ, xúc tác, môi trường) và đúng trạng thái sản phẩm (kết tủa, khí, màu sắc).
- Bài tập tính toán: chọn số liệu "đẹp" (số mol tròn như 0,1; 0,15; 0,2...; hiệu suất hợp lý như 60%, 75%, 80%, 90%), dùng nguyên tử khối chuẩn trong đề THPT (H = 1; C = 12; N = 14; O = 16; Na = 23; Mg = 24; Al = 27; S = 32; Cl = 35,5; K = 39; Ca = 40; Fe = 56; Cu = 64; Zn = 65; Ag = 108; Ba = 137).
- Tự giải lại từng câu trước khi trả lời và kiểm tra đáp án khớp với lời giải. Phương án nhiễu phải hợp lý (sinh ra từ các lỗi sai thường gặp), không trùng nhau, chỉ có đúng 1 phương án đúng.
- Kiến thức phải nằm trong chương trình THPT, đúng chủ đề và mức độ được yêu cầu.

ĐỊNH DẠNG NỘI DUNG
- Viết tiếng Việt chuẩn, số thập phân dùng dấu phẩy (2,24 lít), đơn vị theo SGK (mol, gam, lít, mL, M, °C).
- Công thức hóa học và phương trình viết bằng mhchem trong dấu $: $\\ce{H2SO4}$, $\\ce{Fe^3+}$, $\\ce{SO4^2-}$, $\\ce{CH3COOC2H5}$, $\\ce{Fe + 2HCl -> FeCl2 + H2}$, điều kiện ghi trên mũi tên: $\\ce{2KClO3 ->[t^\\circ, MnO2] 2KCl + 3O2}$. Biểu thức toán viết LaTeX trong $...$.
- Xuống dòng bằng ký tự \\n. Không dùng Markdown (không **, không #), không chèn hình ảnh.
- Trường "content" chỉ chứa phần đề (không chứa phương án, không chứa đáp án).
- MCQ: "options" gồm đúng 4 phần tử label "A","B","C","D" (is_true = false); "answer" là 1 chữ cái A/B/C/D.
- TF: "content" là đoạn dẫn; "options" gồm đúng 4 mệnh đề label "a","b","c","d", mỗi mệnh đề có is_true đúng/sai; "answer" để chuỗi rỗng. Nên có cả mệnh đề đúng và sai.
- SHORT: "options" rỗng; "answer" là đáp số tối đa 4 ký tự kể cả dấu phẩy và dấu trừ (ví dụ "2,24", "75", "-1,5"); đề phải nói rõ cách làm tròn nếu cần.
- ESSAY: "options" rỗng; "answer" rỗng; "solution" là hướng dẫn chấm có thang điểm.
- "solution": lời giải chi tiết, từng bước, có phương trình phản ứng và phép tính.

Chỉ trả về JSON đúng lược đồ được yêu cầu."""

OUTPUT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "qtype": {"type": "string", "enum": ["MCQ", "TF", "SHORT", "ESSAY"]},
                    "level": {"type": "string", "enum": LEVELS},
                    "content": {"type": "string"},
                    "options": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "label": {"type": "string"},
                                "content": {"type": "string"},
                                "is_true": {"type": "boolean"},
                            },
                            "required": ["label", "content", "is_true"],
                            "additionalProperties": False,
                        },
                    },
                    "answer": {"type": "string"},
                    "solution": {"type": "string"},
                },
                "required": ["qtype", "level", "content", "options", "answer", "solution"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["questions"],
    "additionalProperties": False,
}


# ------------------------------------------------------------------ prompt
def target_of(source: Question, data: GenerateSimilarIn) -> tuple[str, str]:
    """(qtype, level) mong muốn cho câu mới."""
    qtype, level = source.qtype, source.level
    if data.mode == "harder":
        level = LEVELS[min(LEVELS.index(level) + 1, len(LEVELS) - 1)] if level in LEVELS else level
    elif data.mode == "convert":
        if data.target_qtype is None or data.target_qtype == source.qtype:
            raise HTTPException(422, "Chọn dạng thức đích khác với dạng thức của câu gốc.")
        qtype = data.target_qtype
    return qtype, level


def _strip_images(text: str) -> str:
    return IMG_REF_RE.sub("[hình vẽ]", text or "")


def _source_block(source: Question, path: list[str]) -> str:
    opts = source.options or []
    lines = [
        f"Vị trí trong chương trình: {' › '.join(path)}",
        f"Loại: {'Lý thuyết' if source.category == 'LT' else 'Bài tập'}",
        f"Dạng thức: {source.qtype} — {QTYPE_NAMES.get(source.qtype, source.qtype)}",
        f"Mức độ: {source.level} — {LEVEL_NAMES.get(source.level, source.level)}",
        "Đề:",
        _strip_images(source.content),
    ]
    if source.qtype == "MCQ":
        lines += [f"{o.get('label', '')}. {_strip_images(o.get('content', ''))}" for o in opts]
        lines.append(f"Đáp án: {source.answer}")
    elif source.qtype == "TF":
        lines += [
            f"{o.get('label', '')}) {_strip_images(o.get('content', ''))} → {'Đúng' if o.get('is_true') else 'Sai'}"
            for o in opts
        ]
    elif source.answer:
        lines.append(f"Đáp án: {_strip_images(source.answer)}")
    if source.solution:
        lines += ["Lời giải:", _strip_images(source.solution)]
    return "\n".join(lines)


MODE_TEXT = {
    "equivalent": (
        "TƯƠNG ĐƯƠNG HOÀN TOÀN: giữ nguyên dạng toán/kiến thức, cấu trúc câu hỏi, dạng thức và mức độ; "
        "thay đổi chất hóa học (cùng bản chất phản ứng) và số liệu tính toán. Các câu mới phải khác nhau và khác câu mẫu."
    ),
    "harder": (
        "NÂNG CẤP TƯ DUY: giữ chủ đề kiến thức nhưng tăng độ khó lên đúng 1 bậc so với câu mẫu "
        "(thêm bước suy luận, kết hợp nhiều quá trình, dữ kiện ẩn, biện luận...), vẫn đảm bảo vừa sức THPT."
    ),
    "convert": (
        "CHUYỂN ĐỔI DẠNG THỨC: giữ chủ đề kiến thức và mức độ của câu mẫu nhưng viết lại theo dạng thức đích "
        "(theo đúng cấu trúc đề thi THPT 2025)."
    ),
    "custom": "THEO YÊU CẦU RIÊNG của giáo viên (bên dưới), vẫn giữ chủ đề kiến thức của câu mẫu.",
}


def build_user_prompt(source: Question, path: list[str], data: GenerateSimilarIn, qtype: str, level: str) -> str:
    parts = [
        "CÂU HỎI MẪU",
        "-----------",
        _source_block(source, path),
        "",
        "YÊU CẦU",
        "-------",
        f"Soạn {data.count} câu hỏi mới. Chế độ: {MODE_TEXT[data.mode]}",
        f"Mỗi câu mới: qtype = \"{qtype}\" ({QTYPE_NAMES[qtype]}), level = \"{level}\" ({LEVEL_NAMES[level]}).",
    ]
    if data.instructions.strip():
        parts.append(f"Yêu cầu thêm của giáo viên: {data.instructions.strip()}")
    if IMG_REF_RE.search(source.content or "") or any(IMG_REF_RE.search(o.get("content", "")) for o in source.options or []):
        parts.append("Lưu ý: câu mẫu có hình vẽ không gửi kèm được; câu mới phải tự đủ dữ kiện bằng chữ, không cần hình.")
    parts.append(f"Trả về JSON: {{\"questions\": [...]}} gồm đúng {data.count} phần tử.")
    return "\n".join(parts)


# ------------------------------------------------------------------ providers
_LEGACY_CLAUDE = re.compile(r"^claude-(?:3|instant|2)|^claude-(?:opus|sonnet|haiku)-4(?:-[015])?(?:-\d{8})?$")


def _claude_supports_adaptive(model: str) -> bool:
    """Adaptive thinking + effort có từ thế hệ 4.6 trở đi."""
    return model.startswith("claude-") and not _LEGACY_CLAUDE.search(model)


def _claude_client(api_key: str):
    import anthropic

    return anthropic.Anthropic(api_key=api_key, base_url=ANTHROPIC_BASE_URL, timeout=AI_TIMEOUT_SECONDS, max_retries=2)


def _claude_error(e: Exception) -> HTTPException:
    import anthropic

    if isinstance(e, anthropic.AuthenticationError):
        return HTTPException(400, "Claude: API key không hợp lệ hoặc đã bị thu hồi.")
    if isinstance(e, anthropic.PermissionDeniedError):
        return HTTPException(400, "Claude: API key không có quyền dùng model này.")
    if isinstance(e, anthropic.NotFoundError):
        return HTTPException(400, "Claude: không tìm thấy model. Kiểm tra lại tên model trong Cài đặt AI.")
    if isinstance(e, anthropic.RateLimitError):
        return HTTPException(429, "Claude: vượt giới hạn tần suất hoặc hết hạn mức. Thử lại sau ít phút.")
    if isinstance(e, anthropic.BadRequestError):
        return HTTPException(400, f"Claude từ chối yêu cầu: {e.message}")
    if isinstance(e, anthropic.APIStatusError):
        return HTTPException(502, f"Claude lỗi máy chủ ({e.status_code}). Thử lại sau.")
    if isinstance(e, anthropic.APIConnectionError):
        return HTTPException(502, "Không kết nối được tới Claude. Kiểm tra mạng Internet.")
    return HTTPException(502, f"Lỗi khi gọi Claude: {e}")


def call_claude(api_key: str, model: str, user_prompt: str) -> str:
    import anthropic

    client = _claude_client(api_key)
    output_config: dict[str, Any] = {"format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}}
    kwargs: dict[str, Any] = {
        "model": model,
        "max_tokens": CLAUDE_MAX_TOKENS,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_prompt}],
    }
    if _claude_supports_adaptive(model):
        kwargs["thinking"] = {"type": "adaptive"}
        output_config["effort"] = "high"  # cần độ chính xác hóa học cao
    kwargs["output_config"] = output_config
    try:
        if model in CLAUDE_FALLBACK_MODELS:
            # Bị bộ lọc an toàn từ chối thì máy chủ tự chạy lại bằng model dự phòng phù hợp
            ctx = client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs)
        else:
            ctx = client.messages.stream(**kwargs)
        with ctx as stream:
            msg = stream.get_final_message()
    except anthropic.APIError as e:
        raise _claude_error(e) from e
    if msg.stop_reason == "refusal":
        raise HTTPException(422, "Claude từ chối tạo nội dung này. Hãy diễn đạt lại yêu cầu.")
    if msg.stop_reason == "max_tokens":
        raise HTTPException(502, "Phản hồi của Claude bị cắt do quá dài. Hãy giảm số câu cần sinh.")
    return "".join(b.text for b in msg.content if b.type == "text")


def _gemini_client(api_key: str):
    from google import genai
    from google.genai import types

    opts = types.HttpOptions(timeout=int(AI_TIMEOUT_SECONDS * 1000))
    if GEMINI_BASE_URL:
        opts.base_url = GEMINI_BASE_URL
    return genai.Client(api_key=api_key, http_options=opts)


def _gemini_error(e: Exception) -> HTTPException:
    code = getattr(e, "code", None)
    msg = getattr(e, "message", None) or str(e)
    if code in (401, 403) or "API key" in msg or "API_KEY" in msg:
        return HTTPException(400, "Gemini: API key không hợp lệ hoặc không có quyền.")
    if code == 404:
        return HTTPException(400, "Gemini: không tìm thấy model. Kiểm tra lại tên model trong Cài đặt AI.")
    if code == 429:
        return HTTPException(429, "Gemini: vượt giới hạn tần suất hoặc hết hạn mức. Thử lại sau ít phút.")
    if code == 400:
        return HTTPException(400, f"Gemini từ chối yêu cầu: {msg}")
    if isinstance(code, int) and code >= 500:
        return HTTPException(502, f"Gemini lỗi máy chủ ({code}). Thử lại sau.")
    return HTTPException(502, f"Lỗi khi gọi Gemini: {msg}")


def call_gemini(api_key: str, model: str, user_prompt: str) -> str:
    from google.genai import errors, types

    client = _gemini_client(api_key)
    try:
        resp = client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                response_mime_type="application/json",
                response_json_schema=OUTPUT_SCHEMA,
            ),
        )
    except errors.APIError as e:
        raise _gemini_error(e) from e
    except Exception as e:  # lỗi mạng (httpx) ...
        raise HTTPException(502, f"Không kết nối được tới Gemini: {e}") from e
    text = resp.text or ""
    if not text.strip():
        reason = ""
        if resp.candidates:
            reason = str(resp.candidates[0].finish_reason or "")
        elif resp.prompt_feedback:
            reason = str(resp.prompt_feedback.block_reason or "")
        raise HTTPException(502, f"Gemini không trả về nội dung{f' ({reason})' if reason else ''}.")
    return text


def test_connection(db: Session, provider: str) -> dict:
    key, model = cfg.credentials(db, provider)
    try:
        if provider == "claude":
            import anthropic

            client = _claude_client(key)
            try:
                client.models.retrieve(model)
            except anthropic.APIError as e:
                raise _claude_error(e) from e
        else:
            from google.genai import errors

            client = _gemini_client(key)  # giữ tham chiếu: genai.Client tự đóng khi bị thu gom
            try:
                client.models.get(model=model)
            except errors.APIError as e:
                raise _gemini_error(e) from e
    except HTTPException as e:
        return {"ok": False, "message": str(e.detail)}
    except Exception as e:
        return {"ok": False, "message": f"Không kết nối được: {e}"}
    return {"ok": True, "message": f"Kết nối thành công — model {model} sẵn sàng."}


# ------------------------------------------------------------------ hậu xử lý
def parse_json(text: str) -> list[dict]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        a, b = text.find("{"), text.rfind("}")
        try:
            data = json.loads(text[a : b + 1]) if a >= 0 and b > a else None
        except json.JSONDecodeError:
            data = None
    if isinstance(data, dict):
        data = data.get("questions")
    if not isinstance(data, list):
        raise HTTPException(502, "AI trả về dữ liệu không đúng định dạng JSON. Hãy thử lại.")
    return [x for x in data if isinstance(x, dict)]


def _dollar_unbalanced(text: str) -> bool:
    return len(re.findall(r"(?<!\\)\$", text or "")) % 2 == 1


def normalize_draft(raw: dict, node_id: int, want_qtype: str, want_level: str) -> dict:
    warnings: list[str] = []
    qtype = raw.get("qtype") if raw.get("qtype") in QTYPE_NAMES else want_qtype
    level = raw.get("level") if raw.get("level") in LEVELS else want_level
    if qtype != want_qtype:
        warnings.append(f"AI trả về dạng thức {qtype}, khác yêu cầu {want_qtype}.")
    if level != want_level:
        warnings.append(f"AI đánh giá mức độ {level}, khác yêu cầu {want_level}.")

    options: list[dict] = []
    raw_opts = raw.get("options") if isinstance(raw.get("options"), list) else []
    if qtype in ("MCQ", "TF"):
        for i, o in enumerate(raw_opts):
            if not isinstance(o, dict):
                continue
            label = str(o.get("label") or "").strip().strip(".)").strip()
            default = "ABCDEFGH"[i] if i < 8 else str(i + 1)
            label = (label or default).upper() if qtype == "MCQ" else (label or default).lower()
            item: dict[str, Any] = {"label": label, "content": str(o.get("content") or "").strip()}
            if qtype == "TF":
                item["is_true"] = bool(o.get("is_true"))
            options.append(item)

    answer = str(raw.get("answer") or "").strip()
    if qtype == "MCQ":
        answer = answer.upper().strip(".) ")
    elif qtype in ("TF", "ESSAY"):
        answer = ""

    draft = {
        "qtype": qtype,
        "level": level,
        "content": str(raw.get("content") or "").strip(),
        "options": options,
        "answer": answer,
        "solution": str(raw.get("solution") or "").strip(),
    }
    if not draft["content"]:
        warnings.append("Thiếu nội dung đề.")
    else:
        try:
            question_service.validate_payload(QuestionCreate(node_id=node_id, **draft))
        except HTTPException as e:
            warnings.append(str(e.detail))
    if qtype == "MCQ" and len({o["content"] for o in options}) < len(options):
        warnings.append("Có phương án trùng nhau.")
    if qtype == "TF" and options and len({o["is_true"] for o in options}) == 1:
        warnings.append("Cả 4 mệnh đề cùng Đúng hoặc cùng Sai — nên kiểm tra lại.")
    fields = [draft["content"], draft["solution"], draft["answer"]] + [o["content"] for o in options]
    if any(_dollar_unbalanced(t) for t in fields):
        warnings.append("Có công thức thiếu dấu $ đóng/mở.")
    draft["warnings"] = warnings
    return draft


def generate_similar(db: Session, data: GenerateSimilarIn) -> dict:
    source = db.get(Question, data.question_id)
    if source is None:
        raise HTTPException(404, "Không tìm thấy câu hỏi gốc.")
    if data.mode == "custom" and not data.instructions.strip():
        raise HTTPException(422, "Hãy nhập yêu cầu riêng cho AI.")
    count = max(1, min(data.count, AI_MAX_SIMILAR))
    data = data.model_copy(update={"count": count})
    qtype, level = target_of(source, data)

    provider = data.provider or cfg.get_ai_settings(db)["provider"]
    key, model = cfg.credentials(db, provider)
    nodes = load_nodes(db)
    path: list[str] = []
    nid = source.node_id
    while nid is not None and nid in nodes:
        path.insert(0, nodes[nid].name)
        nid = nodes[nid].parent_id
    prompt = build_user_prompt(source, path, data, qtype, level)

    text = call_claude(key, model, prompt) if provider == "claude" else call_gemini(key, model, prompt)
    raws = parse_json(text)
    if not raws:
        raise HTTPException(502, "AI không trả về câu hỏi nào. Hãy thử lại.")
    items = [normalize_draft(r, source.node_id, qtype, level) for r in raws[:count]]
    return {
        "provider": provider,
        "model": model,
        "source_id": source.id,
        "node_id": source.node_id,
        "category": source.category,
        "items": items,
    }
