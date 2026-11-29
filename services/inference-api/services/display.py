"""UI-compatible display fields owned by the inference gateway."""

from __future__ import annotations

import base64
from typing import Any

import cv2
import numpy as np

VIETNAMESE_BASE_NAMES = {
    "car": "Ô tô con", "van": "Xe van / khách nhỏ", "truck": "Xe tải",
    "bus": "Xe buýt / khách", "motorcycle": "Xe máy / mô tô", "bicycle": "Xe đạp",
    "pedestrian": "Người đi bộ", "person": "Người đi bộ", "airplane": "Máy bay quân sự",
    "aircraft": "Máy bay quân sự", "boat": "Tàu chiến / tàu thủy", "warship": "Tàu chiến",
}
VIETNAMESE_SUBTYPE_NAMES = {
    "sedan": "Sedan", "suv": "SUV", "crossover": "Crossover", "hatchback": "Hatchback",
    "coupe": "Coupe", "station wagon": "Station Wagon", "convertible": "Convertible",
    "taxi": "Taxi", "police car": "Xe cảnh sát", "minivan": "Minivan",
    "passenger van": "Xe van chở khách", "cargo van": "Xe van chở hàng", "ambulance": "Xe cứu thương",
    "camper van": "Camper Van", "city bus": "Xe buýt đô thị", "coach": "Xe khách đường dài",
    "minibus": "Minibus", "school bus": "Xe buýt trường học", "double-decker bus": "Xe buýt 2 tầng",
    "pickup truck": "Bán tải (Pickup)", "box truck": "Xe tải thùng kín", "dump truck": "Xe tải ben",
    "tanker truck": "Xe bồn", "tractor-trailer": "Xe đầu kéo container", "flatbed truck": "Xe tải sàn phẳng",
    "garbage truck": "Xe chở rác", "tow truck": "Xe cứu hộ", "cement mixer": "Xe trộn bê tông",
    "fire engine": "Xe cứu hỏa", "scooter": "Xe tay ga (Scooter)", "moped": "Xe máy nhỏ (Moped)",
    "sport motorcycle": "Mô tô thể thao", "cruiser motorcycle": "Mô tô phân khối lớn",
    "commuter motorcycle": "Xe máy phổ thông", "touring motorcycle": "Mô tô đường trường",
    "adult pedestrian": "Người đi bộ (người lớn)", "child pedestrian": "Người đi bộ (trẻ em)",
    "road worker": "Công nhân giao thông", "traffic officer": "Cảnh sát giao thông",
    "road bicycle": "Xe đạp đua", "mountain bicycle": "Xe đạp địa hình", "city bicycle": "Xe đạp đô thị",
    "cargo bicycle": "Xe đạp chở hàng",
}
VIETNAMESE_COLOR_NAMES = {
    "white": "Trắng", "black": "Đen", "silver": "Bạc", "gray": "Xám", "grey": "Xám",
    "red": "Đỏ", "blue": "Xanh dương", "green": "Xanh lá", "yellow": "Vàng", "orange": "Cam",
    "brown": "Nâu", "beige": "Be", "gold": "Vàng kim", "purple": "Tím", "pink": "Hồng", "maroon": "Đỏ sẫm",
}


def crop_thumbnail(frame: np.ndarray, bbox: list[int], target_width: int = 120) -> str:
    try:
        height, width = frame.shape[:2]
        x1 = max(0, min(width - 1, int(bbox[0])))
        y1 = max(0, min(height - 1, int(bbox[1])))
        x2 = max(x1 + 1, min(width, int(bbox[2])))
        y2 = max(y1 + 1, min(height, int(bbox[3])))
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            return ""
        out_height = max(1, int(round(target_width * (y2 - y1) / max(x2 - x1, 1))))
        resized = cv2.resize(crop, (target_width, out_height), interpolation=cv2.INTER_AREA)
        ok, buf = cv2.imencode(".jpg", resized, [int(cv2.IMWRITE_JPEG_QUALITY), 70])
        return f"data:image/jpeg;base64,{base64.b64encode(buf.tobytes()).decode('ascii')}" if ok else ""
    except Exception:
        return ""


def display_fields(track_id: int, base_class: str, semantic: dict[str, Any] | None, status: str) -> tuple[str, str, str]:
    base = (base_class or "vehicle").strip().lower()
    vn_base = VIETNAMESE_BASE_NAMES.get(base, base_class.capitalize() if base_class else "Đối tượng")
    if semantic and semantic.get("accepted"):
        sem_base = str(semantic.get("class_label") or base).strip()
        fine = str(semantic.get("fine_label") or "unknown").strip()
        fine_ok = bool(semantic.get("fine_accepted")) and fine.casefold() not in {"", "unknown", "object"}
        attrs = semantic.get("attributes") or {}
        color = str(attrs.get("color") or "").strip()
        color_ok = color.casefold() not in {"", "unknown"}
        chosen = fine if fine_ok else sem_base
        chosen = "SUV" if chosen.casefold() == "suv" else chosen
        full = f"{color} {chosen}" if color_ok and not chosen.casefold().startswith(color.casefold() + " ") else chosen
        vn_sem = VIETNAMESE_BASE_NAMES.get(sem_base.casefold(), vn_base)
        vn_sub = VIETNAMESE_SUBTYPE_NAMES.get(fine.casefold(), fine) if fine_ok else vn_sem
        vn_color = VIETNAMESE_COLOR_NAMES.get(color.casefold(), color) if color_ok else ""
        if fine_ok and vn_color:
            title = f"{vn_sub} — Màu {vn_color} (ID #{track_id})"
        elif fine_ok:
            title = f"{vn_sub} (ID #{track_id})"
        elif vn_color:
            title = f"{vn_sem} — Màu {vn_color} (ID #{track_id})"
        else:
            title = f"{vn_sem} (ID #{track_id})"
        return f"#{track_id} {full}", title, full
    suffix = " [VLM...]" if status in {"pending", "waiting"} else ""
    return f"#{track_id} {base}{suffix}", f"{vn_base} (ID #{track_id}){suffix}", base.capitalize()
