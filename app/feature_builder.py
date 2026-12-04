
import numpy as np
import pandas as pd

from app.config import STATIONS


class FeatureBuilder:

    def __init__(self, feature_columns):
        self.feature_columns = feature_columns

    def build_features(self, observations, station):

        # 1. Kiem tra tram
        if station not in STATIONS:
            raise ValueError(f"Tram khong hop le: {station}")

        # Can 25 gio de tinh lag 24 va rolling mean 24
        required_hours = 25

        if len(observations) < required_hours:
            raise ValueError(
                f"Can it nhat {required_hours} gio du lieu"
            )

        # 2. Chuyen du lieu thanh DataFrame
        df = pd.DataFrame(observations)

        if "datetime" not in df.columns:
            raise ValueError("Thieu cot datetime")

        df["datetime"] = pd.to_datetime(df["datetime"])

        if df["datetime"].dt.tz is not None:
            df["datetime"] = df["datetime"].dt.tz_localize(None)

        df = df.sort_values("datetime").reset_index(drop=True)

        # 3. Doi ten cot theo du lieu huan luyen
        rename_columns = {
            "pm25": "PM2.5",
            "pm10": "PM10",
            "so2": "SO2",
            "no2": "NO2",
            "co": "CO",
            "o3": "O3",
            "temperature": "TEMP",
            "pressure": "PRES",
            "dew_point": "DEWP",
            "rain": "RAIN",
            "wind_speed": "WSPM"
        }

        df = df.rename(columns=rename_columns)

        # 4. Kiem tra cac cot dau vao
        required_columns = [
            "PM2.5", "PM10", "SO2", "NO2", "CO", "O3",
            "TEMP", "PRES", "DEWP", "RAIN", "WSPM"
        ]

        missing_columns = [
            col for col in required_columns
            if col not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Thieu cac cot dau vao: {missing_columns}"
            )

        # 5. Chuyen cac cot ve dang so
        for column in required_columns:
            df[column] = pd.to_numeric(
                df[column],
                errors="coerce"
            )

        # 6. Kiem tra thoi diem trung lap
        if df["datetime"].duplicated().any():
            raise ValueError("Du lieu co thoi diem trung lap")

        # 7. Tim chuoi du lieu lien tuc gan nhat
        time_differences = df["datetime"].diff()

        breaks = time_differences[
            time_differences != pd.Timedelta(hours=1)
        ].index.tolist()

        if breaks:
            df = df.iloc[breaks[-1]:].reset_index(drop=True)

        if len(df) < required_hours:
            raise ValueError(
                f"Chi co {len(df)} gio lien tuc gan nhat, "
                f"can {required_hours} gio"
            )

        # 8. Lay 25 gio gan nhat
        df = df.tail(required_hours).reset_index(drop=True)

        # 9. Dien du lieu moi truong bi thieu
        # Chi dien cac bien moi truong, khong dien PM2.5
        environment_columns = [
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

        df[environment_columns] = (
            df[environment_columns].ffill()
        )

        # 10. Kiem tra PM2.5
        if df["PM2.5"].isna().any():
            raise ValueError(
                "Du lieu PM2.5 bi thieu trong 25 gio gan nhat"
            )

        # Chi kiem tra du lieu moi truong tai thoi diem moi nhat
        missing_values = [
            col for col in environment_columns
            if pd.isna(df.iloc[-1][col])
        ]

        if missing_values:
            raise ValueError(
                f"Du lieu dau vao van con thieu: {missing_values}"
            )

        # 11. PM2.5 lag
        # Chi su dung du lieu truoc thoi diem hien tai
        for lag in [1, 2, 3, 6, 12, 24]:
            df[f"pm25_lag_{lag}"] = (
                df["PM2.5"].shift(lag)
            )

        # 12. Rolling mean
        # Loai tru PM2.5 tai thoi diem hien tai
        past_pm25 = df["PM2.5"].shift(1)

        for window in [3, 6, 12, 24]:
            df[f"pm25_rolling_mean_{window}"] = (
                past_pm25.rolling(
                    window=window,
                    min_periods=window
                ).mean()
            )

        # 13. Dac trung thoi gian
        hour = df["datetime"].dt.hour
        day = df["datetime"].dt.day_of_week
        month = df["datetime"].dt.month

        df["hour_sin"] = np.sin(2 * np.pi * hour / 24)
        df["hour_cos"] = np.cos(2 * np.pi * hour / 24)

        df["dayofweek_sin"] = np.sin(2 * np.pi * day / 7)
        df["dayofweek_cos"] = np.cos(2 * np.pi * day / 7)

        df["month_sin"] = np.sin(
            2 * np.pi * (month - 1) / 12
        )
        df["month_cos"] = np.cos(
            2 * np.pi * (month - 1) / 12
        )

        # 14. One-hot encoding cho tram
        for station_name in STATIONS:
            df[f"station_{station_name}"] = int(
                station == station_name
            )

        # 15. Lay ban ghi moi nhat
        latest = df.iloc[-1]

        # 16. Kiem tra cac dac trung cua mo hinh
        missing_columns = [
            column
            for column in self.feature_columns
            if column not in latest.index
        ]

        if missing_columns:
            raise ValueError(
                f"Khong tim thay dac trung: {missing_columns}"
            )

        # 17. Tao DataFrame dau vao cho mo hinh
        features = pd.DataFrame(
            [[latest[column] for column in self.feature_columns]],
            columns=self.feature_columns
        )

        # 18. Kiem tra gia tri thieu
        if features.isnull().any().any():
            missing_features = features.columns[
                features.isnull().any()
            ].tolist()

            raise ValueError(
                f"Du lieu thieu cac dac trung: {missing_features}"
            )

        # 19. Kiem tra gia tri vo cuc
        if not np.isfinite(
            features.to_numpy(dtype=float)
        ).all():
            raise ValueError(
                "Feature chua gia tri khong hop le"
            )

        return features
