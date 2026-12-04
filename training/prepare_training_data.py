
from pathlib import Path
import pandas as pd


# ==========================================
# 1. KHAI BÁO ĐƯỜNG DẪN
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. ĐỌC VÀ HỢP NHẤT 12 TRẠM
# ==========================================

def load_and_merge_data():

    csv_files = sorted(RAW_DIR.glob("*.csv"))

    if len(csv_files) != 12:
        raise ValueError(
            f"Yêu cầu 12 file CSV, hiện có {len(csv_files)} file."
        )

    data_frames = []

    for file in csv_files:

        print(f"Đang đọc: {file.name}")

        df = pd.read_csv(file)

        # Kiểm tra các cột thời gian
        required_columns = [
            "year", "month", "day", "hour", "PM2.5", "station"
        ]

        missing_columns = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"File {file.name} thiếu cột: {missing_columns}"
            )

        # Tạo cột thời gian
        df["datetime"] = pd.to_datetime(
            df[["year", "month", "day", "hour"]],
            errors="coerce"
        )

        # Loại bỏ cột No không phục vụ dự báo
        df = df.drop(columns=["No"], errors="ignore")

        # Loại bỏ bản ghi không có thời gian hoặc tên trạm
        df = df.dropna(subset=["datetime", "station"])

        data_frames.append(df)

    # Hợp nhất dữ liệu
    combined_df = pd.concat(
        data_frames,
        ignore_index=True
    )

    # Sắp xếp theo trạm và thời gian
    combined_df = combined_df.sort_values(
        by=["station", "datetime"]
    ).reset_index(drop=True)

    # Kiểm tra và loại bỏ bản ghi trùng
    combined_df = combined_df.drop_duplicates(
        subset=["station", "datetime"]
    ).reset_index(drop=True)

    return combined_df


# ==========================================
# 3. THỐNG KÊ DỮ LIỆU
# ==========================================

def inspect_data(df):

    print("\n" + "=" * 60)
    print("THỐNG KÊ DỮ LIỆU SAU KHI HỢP NHẤT")
    print("=" * 60)

    print(f"Tổng số dòng: {len(df):,}")
    print(f"Tổng số cột: {len(df.columns)}")

    print(
        f"Số trạm: {df['station'].nunique()}"
    )

    print(
        f"Thời gian bắt đầu: {df['datetime'].min()}"
    )

    print(
        f"Thời gian kết thúc: {df['datetime'].max()}"
    )

    print("\nSố dòng theo từng trạm:")

    print(
        df.groupby("station").size()
    )

    print("\nSố lượng giá trị thiếu theo cột:")

    print(
        df.isnull().sum().sort_values(ascending=False)
    )

    print("\nSố bản ghi trùng:")
    print(
        df.duplicated(
            subset=["station", "datetime"]
        ).sum()
    )


# ==========================================
# 4. LƯU DỮ LIỆU ĐÃ XỬ LÝ
# ==========================================

def main():

    print("=" * 60)
    print("TIỀN XỬ LÝ DỮ LIỆU BEIJING MULTI-SITE")
    print("=" * 60)

    df = load_and_merge_data()

    inspect_data(df)

    output_file = (
        PROCESSED_DIR / "beijing_air_quality_processed.csv"
    )

    df.to_csv(
        output_file,
        index=False,
        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("TIỀN XỬ LÝ HOÀN TẤT!")
    print(f"Đã lưu dữ liệu tại: {output_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
