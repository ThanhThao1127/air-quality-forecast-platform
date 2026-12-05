
from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"

ZIP_PATH = RAW_DIR / "beijing_dataset.zip"
OBSERVATIONS_PATH = DATA_DIR / "observations.parquet"

DATA_URL = (
    "https://archive.ics.uci.edu/ml/"
    "machine-learning-databases/00501/"
    "PRSA2017_Data_20130301-20170228.zip"
)


def download_dataset():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("BEIJING MULTI-SITE DATASET")
    print("=" * 60)

    # 1. Tải dữ liệu
    if not ZIP_PATH.exists():
        print("\n[1/4] Dang tai du lieu tu UCI...")
        urlretrieve(DATA_URL, ZIP_PATH)
        print("Tai du lieu thanh cong!")
    else:
        print("\n[1/4] Da co file ZIP, bo qua tai xuong.")

    # 2. Giải nén và đọc 12 trạm
    print("\n[2/4] Dang giai nen va doc du lieu...")

    frames = []

    with ZipFile(ZIP_PATH, "r") as archive:
        csv_files = [
            name for name in archive.namelist()
            if Path(name).name.startswith("PRSA_Data_")
            and name.endswith(".csv")
        ]

        if not csv_files:
            raise ValueError(
                "Khong tim thay cac file PRSA_Data trong file ZIP."
            )

        for file_name in sorted(csv_files):
            print("Dang doc:", Path(file_name).name)

            with archive.open(file_name) as file:
                station_df = pd.read_csv(file)

            frames.append(station_df)

    df = pd.concat(frames, ignore_index=True)

    # 3. Chuẩn hóa tên cột
    print("\n[3/4] Dang chuan hoa du lieu...")

    df.columns = df.columns.str.strip()

    rename_columns = {
        "station": "station",
        "PM2.5": "pm25",
        "PM10": "pm10",
        "SO2": "so2",
        "NO2": "no2",
        "CO": "co",
        "O3": "o3",
        "TEMP": "temperature",
        "PRES": "pressure",
        "DEWP": "dew_point",
        "RAIN": "rain",
        "WSPM": "wind_speed",
    }

    df = df.rename(columns=rename_columns)

    required_columns = [
        "station",
        "year",
        "month",
        "day",
        "hour",
        "pm25",
        "pm10",
        "so2",
        "no2",
        "co",
        "o3",
        "temperature",
        "pressure",
        "dew_point",
        "rain",
        "wind_speed",
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            "Du lieu thieu cac cot: " + ", ".join(missing)
        )

    df["source_datetime"] = pd.to_datetime(
        df[["year", "month", "day", "hour"]],
        errors="coerce"
    )

    numeric_columns = [
        "pm25",
        "pm10",
        "so2",
        "no2",
        "co",
        "o3",
        "temperature",
        "pressure",
        "dew_point",
        "rain",
        "wind_speed",
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    output_columns = [
        "station",
        "source_datetime",
        *numeric_columns,
    ]

    df = df[output_columns].dropna(
        subset=["station", "source_datetime"]
    )

    df = df.drop_duplicates(
        subset=["station", "source_datetime"],
        keep="last"
    )

    df = df.sort_values(
        ["station", "source_datetime"]
    ).reset_index(drop=True)

    # 4. Lưu Parquet
    print("\n[4/4] Dang luu observations.parquet...")

    df.to_parquet(
        OBSERVATIONS_PATH,
        index=False
    )

    print("\n" + "=" * 60)
    print("TAO DU LIEU THANH CONG!")
    print("=" * 60)

    print("So file tram:", len(frames))
    print("So ban ghi:", f"{len(df):,}")
    print("So tram:", df["station"].nunique())
    print("Tu:", df["source_datetime"].min())
    print("Den:", df["source_datetime"].max())
    print("File:", OBSERVATIONS_PATH)


if __name__ == "__main__":
    download_dataset()
