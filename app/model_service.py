
from pathlib import Path
import json

import joblib
import pandas as pd


# Lấy đường dẫn đến thư mục chứa mô hình và các file thông tin
BASE_DIR = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = BASE_DIR / "artifacts"

MODEL_PATH = ARTIFACT_DIR / "model_compressed.joblib"
FEATURE_PATH = ARTIFACT_DIR / "feature_columns.json"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"


class ModelService:
    def __init__(self):
        # Kiểm tra các file cần thiết trước khi nạp mô hình
        if not MODEL_PATH.exists():
            raise FileNotFoundError(f"Không tìm thấy mô hình: {MODEL_PATH}")

        if not FEATURE_PATH.exists():
            raise FileNotFoundError(f"Không tìm thấy danh sách đặc trưng: {FEATURE_PATH}")

        # Nạp mô hình đã được huấn luyện
        self.model = joblib.load(MODEL_PATH)

        # Đọc danh sách đặc trưng theo đúng thứ tự lúc huấn luyện
        with open(FEATURE_PATH, "r", encoding="utf-8") as f:
            self.feature_columns = json.load(f)

        # Đọc thông tin đánh giá mô hình
        self.metrics = {}

        if METRICS_PATH.exists():
            with open(METRICS_PATH, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)

        self.model_name = self.metrics.get(
            "best_model",
            "Unknown"
        )

        self.forecast_horizon = self.metrics.get(
            "forecast_horizon_hours",
            1
        )

        self.lookback_hours = self.metrics.get(
            "lookback_hours",
            25
        )
    # Kiểm tra dữ liệu đầu vào trước khi dự báo
    def validate_features(self, features):
        if not isinstance(features, dict):
            raise ValueError("Dữ liệu đầu vào phải có dạng dictionary.")

        missing_features = [
            col for col in self.feature_columns
            if col not in features
        ]

        if missing_features:
            raise ValueError(
                f"Thiếu các đặc trưng: {missing_features}"
            )

    # Dự báo giá trị PM2.5 cho giờ tiếp theo
    def predict(self, features):
        self.validate_features(features)

        # Sắp xếp dữ liệu theo đúng thứ tự đặc trưng của mô hình
        input_data = pd.DataFrame(
            [[features[col] for col in self.feature_columns]],
            columns=self.feature_columns
        )

        # Thực hiện dự báo bằng mô hình đã nạp
        prediction = self.model.predict(input_data)[0]

        return {
            "predicted_pm25": float(prediction),
            "forecast_horizon_hours": self.forecast_horizon,
            "model_name": self.model_name
        }

    # Trả về thông tin mô hình để API hoặc dashboard sử dụng
    def get_model_info(self):
        return {
            "model_name": self.model_name,
            "target": self.metrics.get("target", "target_pm25"),
            "forecast_horizon_hours": self.forecast_horizon,
            "lookback_hours": self.lookback_hours,
            "feature_count": len(self.feature_columns),
            "validation_metrics": self.metrics.get(
                "validation_metrics", {}
            ),
            "test_metrics": self.metrics.get(
                "test_metrics", {}
            )
        }


# Tạo một đối tượng dùng chung để các phần khác của ứng dụng gọi
model_service = ModelService()
