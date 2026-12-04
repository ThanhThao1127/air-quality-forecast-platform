
from pathlib import Path

import numpy as np
import pandas as pd


# 1. Đường dẫn
BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "data" / "processed"
    / "beijing_air_quality_cleaned.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "data" / "processed"
    / "beijing_air_quality_features.csv"
)


# 2. Đọc dữ liệu
df = pd.read_csv(INPUT_PATH)

df["datetime"] = pd.to_datetime(df["datetime"])

df = df.sort_values(
    ["station", "datetime"]
).reset_index(drop=True)


# 3. Hàm tạo đặc trưng

def create_features(group):

    group = group.copy()
    group = group.sort_values("datetime")

    # PM2.5 lag: chỉ sử dụng dữ liệu quá khứ
    for lag in [1, 2, 3, 6, 12, 24]:
        group[f"pm25_lag_{lag}"] = (
            group["PM2.5"].shift(lag)
        )

    # Rolling mean: loại trừ PM2.5 tại thời điểm hiện tại
    past_pm25 = group["PM2.5"].shift(1)

    for window in [3, 6, 12, 24]:
        group[f"pm25_rolling_mean_{window}"] = (
            past_pm25.rolling(
                window=window,
                min_periods=window
            ).mean()
        )

    # Đặc trưng thời gian
    hour = group["datetime"].dt.hour
    day = group["datetime"].dt.dayofweek
    month = group["datetime"].dt.month

    group["hour_sin"] = np.sin(
        2 * np.pi * hour / 24
    )
    group["hour_cos"] = np.cos(
        2 * np.pi * hour / 24
    )

    group["dayofweek_sin"] = np.sin(
        2 * np.pi * day / 7
    )
    group["dayofweek_cos"] = np.cos(
        2 * np.pi * day / 7
    )

    group["month_sin"] = np.sin(
        2 * np.pi * (month - 1) / 12
    )
    group["month_cos"] = np.cos(
        2 * np.pi * (month - 1) / 12
    )

    # Nhãn dự báo PM2.5 sau 1 giờ
    group["target_pm25"] = (
        group["PM2.5"].shift(-1)
    )

    group["target_datetime"] = (
        group["datetime"]
        + pd.Timedelta(hours=1)
    )

    return group

# 4. Xử lý riêng từng trạm
feature_groups = []

for station, group in df.groupby("station", sort=True):

    result = create_features(group)

    feature_groups.append(result)


feature_df = pd.concat(
    feature_groups,
    ignore_index=True
)


# 5. Loại dòng không đủ dữ liệu
required_columns = [
    "pm25_lag_1",
    "pm25_lag_2",
    "pm25_lag_3",
    "pm25_lag_6",
    "pm25_lag_12",
    "pm25_lag_24",
    "pm25_rolling_mean_3",
    "pm25_rolling_mean_6",
    "pm25_rolling_mean_12",
    "pm25_rolling_mean_24",
    "target_pm25"
]

feature_df = feature_df.dropna(
    subset=required_columns
).reset_index(drop=True)


# 6. One-Hot Encoding cho trạm
feature_df = pd.get_dummies(
    feature_df,
    columns=["station"],
    prefix="station",
    dtype=int
)


# 7. Sắp xếp dữ liệu
feature_df = feature_df.sort_values(
    ["datetime"]
).reset_index(drop=True)


# 8. Lưu dữ liệu
feature_df.to_csv(
    OUTPUT_PATH,
    index=False
)


# 9. Báo cáo
print("=" * 60)
print("KẾT QUẢ TẠO ĐẶC TRƯNG")
print("=" * 60)

print("Kích thước dữ liệu:", feature_df.shape)

station_columns = [
    col for col in feature_df.columns
    if col.startswith("station_")
]

print("\nSố trạm:", len(station_columns))

print("\nCác cột lag:")
print([col for col in feature_df.columns if "lag_" in col])

print("\nCác cột rolling:")
print([col for col in feature_df.columns if "rolling_mean_" in col])

print(
    "\nSố nhãn PM2.5 còn thiếu:",
    feature_df["target_pm25"].isna().sum()
)

print("\nKhoảng thời gian:")
print(
    feature_df["datetime"].min(),
    "đến",
    feature_df["datetime"].max()
)

print("\nĐã lưu dữ liệu tại:")
print(OUTPUT_PATH)
