"""Khung chương trình Hóa học THPT — GDPT 2018, bộ "Kết nối tri thức với cuộc sống"
+ nhánh Bồi dưỡng Học sinh giỏi.

Cấu trúc: (mã, tên, [con...]). Giáo viên có thể chỉnh sửa trực tiếp trên giao diện.
Số bài theo đánh số trong SGK.
"""
from __future__ import annotations

# (code, name, [(code, name), ...])  — Chương -> Bài
KNTT_10 = [
    ("C01", "Chương 1. Cấu tạo nguyên tử", [
        ("B01", "Bài 1. Thành phần của nguyên tử"),
        ("B02", "Bài 2. Nguyên tố hóa học"),
        ("B03", "Bài 3. Cấu trúc lớp vỏ electron nguyên tử"),
        ("B04", "Bài 4. Ôn tập chương 1"),
    ]),
    ("C02", "Chương 2. Bảng tuần hoàn các nguyên tố hóa học và định luật tuần hoàn", [
        ("B05", "Bài 5. Cấu tạo của bảng tuần hoàn các nguyên tố hóa học"),
        ("B06", "Bài 6. Xu hướng biến đổi một số tính chất của nguyên tử các nguyên tố trong một chu kì và trong một nhóm"),
        ("B07", "Bài 7. Xu hướng biến đổi thành phần và một số tính chất của hợp chất trong một chu kì"),
        ("B08", "Bài 8. Định luật tuần hoàn. Ý nghĩa của bảng tuần hoàn các nguyên tố hóa học"),
        ("B09", "Bài 9. Ôn tập chương 2"),
    ]),
    ("C03", "Chương 3. Liên kết hóa học", [
        ("B10", "Bài 10. Quy tắc octet"),
        ("B11", "Bài 11. Liên kết ion"),
        ("B12", "Bài 12. Liên kết cộng hóa trị"),
        ("B13", "Bài 13. Liên kết hydrogen và tương tác van der Waals"),
        ("B14", "Bài 14. Ôn tập chương 3"),
    ]),
    ("C04", "Chương 4. Phản ứng oxi hóa – khử", [
        ("B15", "Bài 15. Phản ứng oxi hóa – khử"),
        ("B16", "Bài 16. Ôn tập chương 4"),
    ]),
    ("C05", "Chương 5. Năng lượng hóa học", [
        ("B17", "Bài 17. Biến thiên enthalpy trong các phản ứng hóa học"),
        ("B18", "Bài 18. Ôn tập chương 5"),
    ]),
    ("C06", "Chương 6. Tốc độ phản ứng", [
        ("B19", "Bài 19. Tốc độ phản ứng"),
        ("B20", "Bài 20. Ôn tập chương 6"),
    ]),
    ("C07", "Chương 7. Nguyên tố nhóm VIIA – Halogen", [
        ("B21", "Bài 21. Nhóm halogen"),
        ("B22", "Bài 22. Hydrogen halide. Muối halide"),
        ("B23", "Bài 23. Ôn tập chương 7"),
    ]),
]

KNTT_11 = [
    ("C01", "Chương 1. Cân bằng hóa học", [
        ("B01", "Bài 1. Khái niệm về cân bằng hóa học"),
        ("B02", "Bài 2. Cân bằng trong dung dịch nước"),
        ("B03", "Bài 3. Ôn tập chương 1"),
    ]),
    ("C02", "Chương 2. Nitrogen và sulfur", [
        ("B04", "Bài 4. Nitrogen"),
        ("B05", "Bài 5. Ammonia. Muối ammonium"),
        ("B06", "Bài 6. Một số hợp chất của nitrogen với oxygen"),
        ("B07", "Bài 7. Sulfur và sulfur dioxide"),
        ("B08", "Bài 8. Sulfuric acid và muối sulfate"),
        ("B09", "Bài 9. Ôn tập chương 2"),
    ]),
    ("C03", "Chương 3. Đại cương về hóa học hữu cơ", [
        ("B10", "Bài 10. Hợp chất hữu cơ và hóa học hữu cơ"),
        ("B11", "Bài 11. Phương pháp tách biệt và tinh chế hợp chất hữu cơ"),
        ("B12", "Bài 12. Công thức phân tử hợp chất hữu cơ"),
        ("B13", "Bài 13. Cấu tạo hóa học hợp chất hữu cơ"),
        ("B14", "Bài 14. Ôn tập chương 3"),
    ]),
    ("C04", "Chương 4. Hydrocarbon", [
        ("B15", "Bài 15. Alkane"),
        ("B16", "Bài 16. Hydrocarbon không no"),
        ("B17", "Bài 17. Arene (Hydrocarbon thơm)"),
        ("B18", "Bài 18. Ôn tập chương 4"),
    ]),
    ("C05", "Chương 5. Dẫn xuất halogen – Alcohol – Phenol", [
        ("B19", "Bài 19. Dẫn xuất halogen"),
        ("B20", "Bài 20. Alcohol"),
        ("B21", "Bài 21. Phenol"),
        ("B22", "Bài 22. Ôn tập chương 5"),
    ]),
    ("C06", "Chương 6. Hợp chất carbonyl (Aldehyde – Ketone) – Carboxylic acid", [
        ("B23", "Bài 23. Hợp chất carbonyl"),
        ("B24", "Bài 24. Carboxylic acid"),
        ("B25", "Bài 25. Ôn tập chương 6"),
    ]),
]

KNTT_12 = [
    ("C01", "Chương 1. Ester – Lipid", [
        ("B01", "Bài 1. Ester – Lipid"),
        ("B02", "Bài 2. Xà phòng và chất giặt rửa"),
        ("B03", "Bài 3. Ôn tập chương 1"),
    ]),
    ("C02", "Chương 2. Carbohydrate", [
        ("B04", "Bài 4. Giới thiệu về carbohydrate. Glucose và fructose"),
        ("B05", "Bài 5. Saccharose và maltose"),
        ("B06", "Bài 6. Tinh bột và cellulose"),
        ("B07", "Bài 7. Ôn tập chương 2"),
    ]),
    ("C03", "Chương 3. Hợp chất chứa nitrogen", [
        ("B08", "Bài 8. Amine"),
        ("B09", "Bài 9. Amino acid và peptide"),
        ("B10", "Bài 10. Protein và enzyme"),
        ("B11", "Bài 11. Ôn tập chương 3"),
    ]),
    ("C04", "Chương 4. Polymer", [
        ("B12", "Bài 12. Đại cương về polymer"),
        ("B13", "Bài 13. Vật liệu polymer"),
        ("B14", "Bài 14. Ôn tập chương 4"),
    ]),
    ("C05", "Chương 5. Pin điện và điện phân", [
        ("B15", "Bài 15. Thế điện cực và nguồn điện hóa học"),
        ("B16", "Bài 16. Điện phân"),
        ("B17", "Bài 17. Ôn tập chương 5"),
    ]),
    ("C06", "Chương 6. Đại cương về kim loại", [
        ("B18", "Bài 18. Cấu tạo và liên kết trong tinh thể kim loại"),
        ("B19", "Bài 19. Tính chất vật lí và tính chất hóa học của kim loại"),
        ("B20", "Bài 20. Kim loại trong tự nhiên và phương pháp tách kim loại"),
        ("B21", "Bài 21. Hợp kim"),
        ("B22", "Bài 22. Sự ăn mòn kim loại"),
        ("B23", "Bài 23. Ôn tập chương 6"),
    ]),
    ("C07", "Chương 7. Nguyên tố nhóm IA và nhóm IIA", [
        ("B24", "Bài 24. Nguyên tố nhóm IA"),
        ("B25", "Bài 25. Nguyên tố nhóm IIA"),
        ("B26", "Bài 26. Ôn tập chương 7"),
    ]),
    ("C08", "Chương 8. Sơ lược về dãy kim loại chuyển tiếp thứ nhất và phức chất", [
        ("B27", "Bài 27. Đại cương về kim loại chuyển tiếp dãy thứ nhất"),
        ("B28", "Bài 28. Sơ lược về phức chất"),
        ("B29", "Bài 29. Một số tính chất và ứng dụng của phức chất"),
        ("B30", "Bài 30. Ôn tập chương 8"),
    ]),
]

GRADES = [
    ("H10", "Hóa học 10 (KNTT)", KNTT_10),
    ("H11", "Hóa học 11 (KNTT)", KNTT_11),
    ("H12", "Hóa học 12 (KNTT)", KNTT_12),
]

# Nhánh HSG: Chuyên đề -> Dạng (cấp 3) -> LT/BT (cấp 4)
HSG = ("HSG", "Bồi dưỡng Học sinh giỏi", [
    ("DH", "Điện hóa học", [("D01", "Thế điện cực & phương trình Nernst"), ("D02", "Pin điện hóa & sức điện động")]),
    ("DP", "Điện phân", [("D01", "Định luật Faraday"), ("D02", "Điện phân dung dịch hỗn hợp")]),
    ("KLCT", "Kim loại chuyển tiếp", [("D01", "Cấu hình electron & tính chất")]),
    ("PC", "Phức chất", [("D01", "Danh pháp, số phối trí"), ("D02", "Thuyết trường tinh thể")]),
    ("CCHC", "Cơ chế phản ứng hữu cơ", [("D01", "Thế nucleophile SN1/SN2"), ("D02", "Cộng electrophile")]),
])

# Dạng câu hỏi (cấp 4) tạo sẵn cho một số bài — key: (mã khối, mã chương, mã bài)
LESSON_FORMS: dict[tuple[str, str, str], list[tuple[str, str]]] = {
    ("H10", "C01", "B01"): [("D01", "Thành phần cấu tạo nguyên tử"), ("D02", "Bài toán số hạt")],
    ("H10", "C05", "B17"): [("D01", "Tính biến thiên enthalpy phản ứng")],
    ("H11", "C01", "B01"): [("D01", "Chuyển dịch cân bằng")],
    ("H11", "C01", "B02"): [("D01", "pH dung dịch")],
    ("H11", "C02", "B04"): [("D01", "Tính chất của nitrogen")],
    ("H11", "C04", "B15"): [("D01", "Phản ứng đốt cháy alkane")],
    ("H12", "C01", "B01"): [("D01", "Tính chất ester – lipid")],
    ("H12", "C05", "B15"): [("D01", "Sức điện động của pin")],
    ("H12", "C06", "B19"): [("D01", "Kim loại tác dụng với acid")],
}
