
from pathlib import Path
import json
import time

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import (
    RandomForestRegressor,
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    VotingRegressor,
    StackingRegressor
)
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# Lấy đường dẫn thư mục chính của dự án
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data" / "processed"
ARTIFACT_DIR = BASE_DIR / "artifacts"

TRAIN_PATH = DATA_DIR / "train.csv"
VAL_PATH = DATA_DIR / "validation.csv"
TEST_PATH = DATA_DIR / "test.csv"

ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)


# Đọc dữ liệu đã được xử lý và chia theo thời gian
print("=" * 60)
print("HUẤN LUYỆN MÔ HÌNH DỰ BÁO PM2.5")
print("=" * 60)

train_df = pd.read_csv(TRAIN_PATH)
val_df = pd.read_csv(VAL_PATH)
test_df = pd.read_csv(TEST_PATH)

print("\nKích thước dữ liệu:")
print("Train:", train_df.shape)
print("Validation:", val_df.shape)
print("Test:", test_df.shape)


# Chọn các đặc trưng dùng để dự báo PM2.5
feature_columns = [
    "PM10", "SO2", "NO2", "CO", "O3",
    "TEMP", "PRES", "DEWP", "RAIN", "WSPM",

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

    "hour_sin",
    "hour_cos",
    "dayofweek_sin",
    "dayofweek_cos",
    "month_sin",
    "month_cos",
]

# Thêm các cột đại diện cho từng trạm sau khi mã hóa One-Hot
station_columns = sorted(
    col for col in train_df.columns
    if col.startswith("station_")
)

feature_columns.extend(station_columns)

TARGET = "target_pm25"

# Kiểm tra xem các tập dữ liệu có đủ cột cần thiết không
required_columns = feature_columns + [TARGET]

for name, df in [
    ("Train", train_df),
    ("Validation", val_df),
    ("Test", test_df)
]:
    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Tập {name} đang thiếu các cột: {missing_columns}"
        )

print("\nSố lượng đặc trưng:", len(feature_columns))
print("Số lượng đặc trưng trạm:", len(station_columns))


# Loại bỏ giá trị vô hạn và những dòng bị thiếu dữ liệu đầu vào
train_df = train_df.replace([np.inf, -np.inf], np.nan)
val_df = val_df.replace([np.inf, -np.inf], np.nan)
test_df = test_df.replace([np.inf, -np.inf], np.nan)

train_df = train_df.dropna(
    subset=required_columns
).copy()

val_df = val_df.dropna(
    subset=required_columns
).copy()

test_df = test_df.dropna(
    subset=required_columns
).copy()

# Sắp xếp theo thời gian để giữ đúng thứ tự của dữ liệu
train_df = train_df.sort_values("target_datetime").reset_index(drop=True)
val_df = val_df.sort_values("target_datetime").reset_index(drop=True)
test_df = test_df.sort_values("target_datetime").reset_index(drop=True)

X_train = train_df[feature_columns]
y_train = train_df[TARGET]

X_val = val_df[feature_columns]
y_val = val_df[TARGET]

X_test = test_df[feature_columns]
y_test = test_df[TARGET]

print("\nSố dòng sau khi xử lý dữ liệu:")
print("Train:", X_train.shape)
print("Validation:", X_val.shape)
print("Test:", X_test.shape)


# Tính các chỉ số MAE, RMSE và R2 để đánh giá mô hình
def calculate_metrics(y_true, predictions):
    return {
        "MAE": float(mean_absolute_error(y_true, predictions)),
        "RMSE": float(np.sqrt(mean_squared_error(y_true, predictions))),
        "R2": float(r2_score(y_true, predictions))
    }


# In kết quả đánh giá ra màn hình
def print_metrics(name, metrics):
    print(f"\n{name}")
    print("-" * 40)
    print(f"MAE  : {metrics['MAE']:.4f}")
    print(f"RMSE : {metrics['RMSE']:.4f}")
    print(f"R2   : {metrics['R2']:.4f}")


# Tạo các mô hình cơ sở dùng trong Voting và Stacking
def create_base_models():
    return [
        ("rf", RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_split=5,
            min_samples_leaf=2,
            max_features=0.8,
            n_jobs=-1,
            random_state=42
        )),

        ("extra", ExtraTreesRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_leaf=2,
            max_features=0.8,
            n_jobs=-1,
            random_state=42
        )),

        ("hist", HistGradientBoostingRegressor(
            max_iter=100,
            max_leaf_nodes=31,
            learning_rate=0.1,
            random_state=42
        ))
    ]


# Persistence lấy giá trị PM2.5 hiện tại làm dự báo cho giờ tiếp theo
print("\n" + "=" * 60)
print("1. PERSISTENCE BASELINE")
print("=" * 60)

baseline_predictions = X_val["pm25_lag_1"]

baseline_metrics = calculate_metrics(
    y_val,
    baseline_predictions
)

print_metrics("Persistence Baseline", baseline_metrics)


# Huấn luyện Random Forest
print("\n" + "=" * 60)
print("2. RANDOM FOREST")
print("=" * 60)

rf_model = RandomForestRegressor(
    n_estimators=100,
    max_depth=20,
    min_samples_split=5,
    min_samples_leaf=2,
    max_features=0.8,
    n_jobs=-1,
    random_state=42
)

start = time.time()

rf_model.fit(X_train, y_train)

print(f"Thời gian huấn luyện: {time.time() - start:.2f} giây")

rf_metrics = calculate_metrics(
    y_val,
    rf_model.predict(X_val)
)

print_metrics("Random Forest", rf_metrics)


# Voting kết hợp kết quả dự báo từ ba mô hình cơ sở
print("\n" + "=" * 60)
print("3. VOTING REGRESSOR")
print("=" * 60)

voting_model = VotingRegressor(
    estimators=create_base_models()
)

start = time.time()

voting_model.fit(X_train, y_train)

print(f"Thời gian huấn luyện: {time.time() - start:.2f} giây")

voting_metrics = calculate_metrics(
    y_val,
    voting_model.predict(X_val)
)

print_metrics("Voting Regressor", voting_metrics)


# Chia tập Train theo thời gian để huấn luyện Stacking
# Phần đầu dùng để huấn luyện mô hình cơ sở
# Phần sau dùng để huấn luyện mô hình kết hợp Ridge
print("\n" + "=" * 60)
print("4. STACKING REGRESSOR")
print("=" * 60)

unique_times = np.sort(train_df["target_datetime"].unique())

split_position = int(len(unique_times) * 0.8)

if split_position <= 0 or split_position >= len(unique_times):
    raise ValueError("Không đủ dữ liệu để chia phần huấn luyện Stacking.")

base_train_times = unique_times[:split_position]
meta_train_times = unique_times[split_position:]

base_train_mask = train_df["target_datetime"].isin(base_train_times)
meta_train_mask = train_df["target_datetime"].isin(meta_train_times)

X_base = train_df.loc[base_train_mask, feature_columns]
y_base = train_df.loc[base_train_mask, TARGET]

X_meta = train_df.loc[meta_train_mask, feature_columns]
y_meta = train_df.loc[meta_train_mask, TARGET]

print("Dữ liệu huấn luyện mô hình cơ sở:", X_base.shape)
print("Dữ liệu huấn luyện Ridge:", X_meta.shape)

# Huấn luyện các mô hình cơ sở bằng dữ liệu ở giai đoạn trước
base_models = create_base_models()

start = time.time()

for name, model in base_models:
    print(f"Đang huấn luyện mô hình {name}...")
    model.fit(X_base, y_base)

# cv='prefit' sử dụng các mô hình cơ sở đã được huấn luyện sẵn
# Ridge học cách kết hợp dự báo trên giai đoạn thời gian tiếp theo
stacking_model = StackingRegressor(
    estimators=base_models,
    final_estimator=Ridge(alpha=1.0),
    cv="prefit",
    n_jobs=1
)

stacking_model.fit(X_meta, y_meta)

print(f"Thời gian huấn luyện: {time.time() - start:.2f} giây")

stacking_metrics = calculate_metrics(
    y_val,
    stacking_model.predict(X_val)
)

print_metrics("Stacking Regressor", stacking_metrics)


# So sánh các mô hình dựa trên MAE của tập Validation
validation_results = {
    "Persistence Baseline": baseline_metrics,
    "Random Forest": rf_metrics,
    "Voting Regressor": voting_metrics,
    "Stacking Regressor": stacking_metrics
}

model_candidates = {
    "Random Forest": rf_model,
    "Voting Regressor": voting_model,
    "Stacking Regressor": stacking_model
}

best_name = min(
    model_candidates,
    key=lambda name: validation_results[name]["MAE"]
)

best_model = model_candidates[best_name]

print("\n" + "=" * 60)
print("MÔ HÌNH TỐT NHẤT TRÊN VALIDATION")
print("=" * 60)

print("Tên mô hình:", best_name)
print("MAE:", validation_results[best_name]["MAE"])



# Đánh giá kết quả dự báo riêng cho từng trạm
def evaluate_by_station(model, df):
    station_results = {}

    for station_col in station_columns:
        # Lấy những dòng thuộc trạm đang xét
        station_mask = df[station_col] == 1
        station_df = df.loc[station_mask]

        if station_df.empty:
            continue

        # Lấy tên trạm từ tên cột One-Hot Encoding
        station_name = station_col.replace("station_", "")

        X_station = station_df[feature_columns]
        y_station = station_df[TARGET]

        predictions = model.predict(X_station)

        station_results[station_name] = calculate_metrics(
            y_station,
            predictions
        )

    return station_results

# Đánh giá mô hình đã chọn trên tập Test
print("\n" + "=" * 60)
print("ĐÁNH GIÁ TRÊN TẬP TEST")
print("=" * 60)

test_predictions = best_model.predict(X_test)

test_metrics = calculate_metrics(
    y_test,
    test_predictions
)

print_metrics("Kết quả trên Test", test_metrics)

print("\nKết quả theo từng trạm trên Validation:")
validation_station_metrics = evaluate_by_station(
    best_model,
    val_df
)

for station, metrics in validation_station_metrics.items():
    print(f"\n{station}")
    print(
        f"MAE: {metrics['MAE']:.4f} | "
        f"RMSE: {metrics['RMSE']:.4f} | "
        f"R2: {metrics['R2']:.4f}"
    )

print("\nKết quả theo từng trạm trên Test:")
test_station_metrics = evaluate_by_station(
    best_model,
    test_df
)

for station, metrics in test_station_metrics.items():
    print(f"\n{station}")
    print(
        f"MAE: {metrics['MAE']:.4f} | "
        f"RMSE: {metrics['RMSE']:.4f} | "
        f"R2: {metrics['R2']:.4f}"
    )


# Lưu mô hình tốt nhất và danh sách đặc trưng để sử dụng khi dự báo
joblib.dump(
    best_model,
    ARTIFACT_DIR / "model.joblib",
    compress=3
)

with open(
    ARTIFACT_DIR / "feature_columns.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        feature_columns,
        f,
        ensure_ascii=False,
        indent=4
    )

# Lưu các chỉ số đánh giá để dashboard có thể sử dụng sau này
metrics = {
    "best_model": best_name,
    "target": TARGET,
    "forecast_horizon_hours": 1,
    "lookback_hours": 24,
    "train_samples": int(len(X_train)),
    "validation_samples": int(len(X_val)),
    "test_samples": int(len(X_test)),
    "feature_count": len(feature_columns),
    "validation_metrics": validation_results,
    "test_metrics": test_metrics,
    "validation_station_metrics": validation_station_metrics,
    "test_station_metrics": test_station_metrics
}

with open(
    ARTIFACT_DIR / "metrics.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        metrics,
        f,
        ensure_ascii=False,
        indent=4
    )

print("\nĐã lưu thành công:")
print("- artifacts/model.joblib")
print("- artifacts/feature_columns.json")
print("- artifacts/metrics.json")

print("\nHOÀN THÀNH HUẤN LUYỆN!")
