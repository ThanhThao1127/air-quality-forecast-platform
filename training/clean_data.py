
from pathlib import Path

import pandas as pd


# 1. Đường dẫn dự án
BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "beijing_air_quality_processed.csv"
)

OUTPUT_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "beijing_air_quality_cleaned.csv"
)


# 2. Đọc dữ liệu
df = pd.read_csv(INPUT_PATH)

df["datetime"] = pd.to_datetime(df["datetime"])

df = df.sort_values(
    ["station", "datetime"]
).reset_index(drop=True)


# 3. Các cột dữ liệu đầu vào
numeric_features = [
    "PM2.5",
    "PM10",
    "SO2",
    "NO2",
    "CO",
    "O3",
    "TEMP",
    "PRES",
    "DEWP",
    "RAIN",
    "WSPM",
]

# PM2.5 là biến mục tiêu nên không điền giá trị thiếu.
target_column = "PM2.5"

# Các đặc trưng còn lại được xử lý riêng từng trạm.
input_features = [
    col for col in numeric_features
    if col != target_column
]


# 4. Xử lý dữ liệu thiếu theo từng trạm
cleaned_groups = []

for station, group in df.groupby("station", sort=False):

    group = group.copy()

    group = group.sort_values("datetime")

    group = group.set_index("datetime")

    # Nội suy chỉ theo chiều từ quá khứ đến hiện tại.
    for col in input_features:
        group[col] = group[col].ffill()

    # Mã hóa hướng gió: giữ dạng chuỗi để xử lý ở bước feature engineering.
    group["wd"] = group["wd"].ffill()

    cleaned_groups.append(group.reset_index())


# 5. Gộp lại dữ liệu
cleaned_df = pd.concat(
    cleaned_groups,
    ignore_index=True
)

cleaned_df = cleaned_df.sort_values(
    ["station", "datetime"]
).reset_index(drop=True)


# 6. Thống kê sau xử lý
print("=" * 60)
print("KẾT QUẢ XỬ LÝ DỮ LIỆU")
print("=" * 60)

print("Kích thước dữ liệu:", cleaned_df.shape)

print("\nSố trạm:", cleaned_df["station"].nunique())

print("\nSố giá trị thiếu sau xử lý:")
print(cleaned_df.isna().sum().sort_values(ascending=False))

print(
    "\nSố dòng thiếu PM2.5:",
    cleaned_df[target_column].isna().sum()
)


# 7. Lưu dữ liệu
cleaned_df.to_csv(
    OUTPUT_PATH,
    index=False
)

print("\nĐã lưu dữ liệu tại:")
print(OUTPUT_PATH)
