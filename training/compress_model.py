
from pathlib import Path
import joblib

BASE_DIR = Path(__file__).resolve().parents[1]

original_path = BASE_DIR / "artifacts" / "model.joblib"
compressed_path = BASE_DIR / "artifacts" / "model_compressed.joblib"

print("Đang tải mô hình gốc...")

model = joblib.load(original_path)

print("Đang nén mô hình...")

joblib.dump(
    model,
    compressed_path,
    compress=3
)

original_size = original_path.stat().st_size / (1024 ** 2)
compressed_size = compressed_path.stat().st_size / (1024 ** 2)

print(f"Dung lượng gốc: {original_size:.2f} MB")
print(f"Dung lượng sau nén: {compressed_size:.2f} MB")
print("Đã hoàn thành!")
