
from pathlib import Path
import json

import joblib
import pandas as pd


# Đường dẫn đến thư mục chứa mô hình và các tệp thông tin
BASE_DIR = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = BASE_DIR / "artifacts"

MODEL_PATH = ARTIFACT_DIR / "model.joblib"
FEATURE_PATH = ARTIFACT_DIR / "feature_columns.json"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"


class ModelService:
    def __init__(self):
        # Kiểm tra các tệp cần thiết trước khi nạp mô hình
        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Không tìm thấy tệp mô hình: {MODEL_PATH}"
            )

        if not FEATURE_PATH.exists():
            raise FileNotFoundError(
                f"Không tìm thấy danh sách đặc trưng: {FEATURE_PATH}"
            )

        # Nạp mô hình Random Forest dùng trong ứng dụng
        self.model = joblib.load(MODEL_PATH)

        # Đọc danh sách đặc trưng theo đúng thứ tự khi huấn luyện
        with open(FEATURE_PATH, "r", encoding="utf-8") as f:
            self.feature_columns = json.load(f)

        # Đọc thông tin đánh giá mô hình
        self.metrics = {}

        if METRICS_PATH.exists():
            with open(METRICS_PATH, "r", encoding="utf-8") as f:
                self.metrics = json.load(f)

        # Xác định tên mô hình đang được triển khai
        self.model_name = self.metrics.get(
            "deployment_model",
            self.metrics.get("best_model", "Unknown")
        )

        self.forecast_horizon = self.metrics.get(
            "forecast_horizon_hours",
            1
        )

        self.lookback_hours = self.metrics.get(
            "lookback_hours",
            24
        )

    # Kiểm tra tính hợp lệ của dữ liệu đầu vào
    def validate_features(self, features):
        if not isinstance(features, dict):
            raise ValueError(
                "Dữ liệu đầu vào phải có định dạng dictionary."
            )

        # Xác định các đặc trưng còn thiếu
        missing_features = [
            col for col in self.feature_columns
            if col not in features
        ]

        if missing_features:
            ten_dac_trung = ", ".join(missing_features)

            raise ValueError(
                f"Chưa đủ dữ liệu đầu vào (thiếu thông số: {ten_dac_trung})."
            )

    # Dự báo nồng độ PM2.5 cho giờ tiếp theo
    def predict(self, features):
        self.validate_features(features)

        # Sắp xếp dữ liệu theo đúng thứ tự đặc trưng của mô hình
        input_data = pd.DataFrame(
            [[features[col] for col in self.feature_columns]],
            columns=self.feature_columns
        )

        # Thực hiện dự báo
        prediction = self.model.predict(input_data)[0]

        return {
            "predicted_pm25": float(prediction),
            "forecast_horizon_hours": self.forecast_horizon,
            "model_name": self.model_name
        }

    # Cung cấp thông tin mô hình cho API và Dashboard
    def get_model_info(self):
        return {
            "model_name": self.model_name,
            "target": self.metrics.get(
                "target",
                "target_pm25"
            ),
            "forecast_horizon_hours": self.forecast_horizon,
            "lookback_hours": self.lookback_hours,
            "feature_count": len(self.feature_columns),
            "validation_metrics": self.metrics.get(
                "validation_metrics",
                {}
            ),
            "test_metrics": self.metrics.get(
                "test_metrics",
                {}
            ),
            "deployment_test_metrics": self.metrics.get(
                "deployment_test_metrics",
                {}
            )
        }


# Khởi tạo đối tượng dùng chung cho toàn bộ ứng dụng
model_service = ModelService()
