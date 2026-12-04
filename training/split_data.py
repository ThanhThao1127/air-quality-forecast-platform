
from pathlib import Path

import pandas as pd


# 1. Đường dẫn
BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "data" / "processed"
    / "beijing_air_quality_features.csv"
)

OUTPUT_DIR = BASE_DIR / "data" / "processed"

# 2. Đọc dữ liệu
df = pd.read_csv(INPUT_PATH)

df["datetime"] = pd.to_datetime(df["datetime"])
df["target_datetime"] = pd.to_datetime(
    df["target_datetime"]
)

# 3. Chia theo thời điểm cần dự báo
train = df[
    (df["target_datetime"] >= "2013-03-01")
    & (df["target_datetime"] < "2016-01-01")
].copy()

validation = df[
    (df["target_datetime"] >= "2016-01-01")
    & (df["target_datetime"] < "2016-09-01")
].copy()

test = df[
    (df["target_datetime"] >= "2016-09-01")
    & (df["target_datetime"] < "2017-03-01")
].copy()


# 4. Lưu từng tập dữ liệu
train.to_csv(
    OUTPUT_DIR / "train.csv",
    index=False
)

validation.to_csv(
    OUTPUT_DIR / "validation.csv",
    index=False
)

test.to_csv(
    OUTPUT_DIR / "test.csv",
    index=False
)


# 5. Báo cáo kết quả
print("=" * 60)
print("KẾT QUẢ CHIA DỮ LIỆU THEO THỜI GIAN")
print("=" * 60)

datasets = {
    "TRAIN": train,
    "VALIDATION": validation,
    "TEST": test
}

for name, data in datasets.items():

    print(f"\n{name}")
    print("-" * 40)

    print("Số dòng:", len(data))

    print(
        "Thời gian nhãn:",
        data["target_datetime"].min(),
        "đến",
        data["target_datetime"].max()
    )

    print(
        "Số trạm:",
        data.filter(
            regex=r"^station_"
        ).shape[1]
    )


# 6. Kiểm tra dữ liệu không bị chồng lấn
assert (
    train["target_datetime"].max()
    < validation["target_datetime"].min()
)

assert (
    validation["target_datetime"].max()
    < test["target_datetime"].min()
)

print("\nKiểm tra thời gian: KHÔNG BỊ CHỒNG LẤN")

print("\nĐã lưu 3 tập dữ liệu tại:")
print(OUTPUT_DIR)
