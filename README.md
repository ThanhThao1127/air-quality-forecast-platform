# AirSense – Nền tảng giám sát và dự báo chất lượng không khí

## 1. Giới thiệu dự án

**AirSense** là nền tảng giám sát và dự báo chất lượng không khí, tập trung vào chỉ số bụi mịn PM2.5 tại 12 trạm quan trắc thuộc khu vực Bắc Kinh, Trung Quốc.

Hệ thống kết nối với Beijing Observation Simulator để tiếp nhận dữ liệu quan trắc, xử lý dữ liệu đầu vào và sử dụng mô hình Machine Learning để dự báo nồng độ PM2.5 trong một giờ tiếp theo.

Dự án xây dựng một nền tảng trực tuyến tích hợp giữa xử lý dữ liệu, học máy, API, cơ sở dữ liệu và giao diện trực quan.

## 2. Mục tiêu dự án

- Thu thập và xử lý dữ liệu chất lượng không khí từ 12 trạm quan trắc.
- Xây dựng và đánh giá các mô hình Machine Learning dự báo PM2.5.
- Tích hợp mô hình đã huấn luyện vào ứng dụng FastAPI.
- Kết nối dữ liệu quan trắc realtime từ simulator.
- Thực hiện dự báo định kỳ theo yêu cầu hệ thống, khoảng 2–5 giây/lần.
- Lưu trữ dữ liệu quan trắc và kết quả dự báo trên Neon PostgreSQL.
- Xây dựng giao diện web để theo dõi chất lượng không khí, kết quả dự báo và thông tin mô hình.

## 3. Chức năng chính

- **Tổng quan:** Hiển thị thông tin tổng quan về chất lượng không khí.
- **Quan trắc:** Theo dõi dữ liệu tại 12 trạm.
- **Dự báo PM2.5:** Hiển thị kết quả dự báo cho giờ tiếp theo.
- **Mô hình:** Hiển thị thông tin và kết quả đánh giá mô hình.
- **Hoạt động:** Theo dõi hoạt động trên hệ thống.
- **Tài khoản:** Đăng ký, đăng nhập, đăng xuất và xem lịch sử hoạt động.
- **Giới thiệu:** Cung cấp thông tin về nền tảng AirSense.

## 4. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ lập trình | Python |
| Backend | FastAPI |
| Xử lý dữ liệu | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Lưu trữ mô hình | Joblib |
| Cơ sở dữ liệu | Neon PostgreSQL |
| ORM | SQLAlchemy |
| Giao diện | HTML, CSS, JavaScript |
| Giao diện template | Jinja2 |
| Triển khai | Render |
| Quản lý mã nguồn | Git, GitHub |

## 5. Dữ liệu sử dụng

Dự án sử dụng bộ dữ liệu Beijing Multi-Site Air Quality Dataset, bao gồm dữ liệu chất lượng không khí tại 12 trạm:

1. Aotizhongxin
2. Changping
3. Dingling
4. Dongsi
5. Guanyuan
6. Gucheng
7. Huairou
8. Nongzhanguan
9. Shunyi
10. Tiantan
11. Wanliu
12. Wanshouxigong

Các biến dữ liệu bao gồm PM2.5, PM10, SO2, NO2, CO, O3 và các yếu tố khí tượng như nhiệt độ, áp suất, độ ẩm, lượng mưa và tốc độ gió.

Ngoài dữ liệu huấn luyện, hệ thống kết nối với Beijing Observation Simulator để tiếp nhận dữ liệu quan trắc phục vụ quá trình vận hành.

## 6. Quy trình Machine Learning

Quy trình xây dựng mô hình gồm các bước:

1. Tải bộ dữ liệu.
2. Làm sạch và xử lý dữ liệu thiếu.
3. Xây dựng đặc trưng đầu vào.
4. Chia dữ liệu thành tập Training, Validation và Testing theo thời gian.
5. Huấn luyện và so sánh các mô hình.
6. Đánh giá hiệu quả bằng MAE, RMSE và R².
7. Lưu mô hình và metadata để sử dụng trong ứng dụng.

Các mô hình được xem xét trong quá trình thực nghiệm gồm Random Forest, Extra Trees, HistGradientBoosting và Voting Regressor.

**Mô hình đang được sử dụng trong luồng dự báo hiện tại: Random Forest.**

Voting Regressor được giữ lại trong phần thực nghiệm và đánh giá mô hình để phục vụ việc so sánh hiệu quả.

## 7. Kiến trúc hệ thống

Luồng hoạt động tổng quát:

```text
Beijing Observation Simulator
             |
             v
       Data Consumer
             |
             v
    Feature Engineering
             |
             v
      Random Forest
             |
             v
       PM2.5 Forecast
             |
       +-----+------+
       |            |
       v            v
   Neon Database   FastAPI
       |            |
       +-----+------+
             |
             v
        Web Dashboard
```

Hệ thống tiếp nhận dữ liệu từ simulator, xây dựng đặc trưng đầu vào, sử dụng Random Forest để dự báo PM2.5 và lưu kết quả vào cơ sở dữ liệu.

## 8. Cơ sở dữ liệu

Dự án sử dụng Neon PostgreSQL để lưu trữ dữ liệu lâu dài.

Các bảng chính:

| Bảng | Chức năng |
|---|---|
| users | Lưu thông tin tài khoản |
| user_activity | Lưu lịch sử hoạt động người dùng |
| observations | Lưu dữ liệu quan trắc |
| forecasts | Lưu kết quả dự báo PM2.5 |

Bảng `observations` và `forecasts` đều có trường `station` để phân biệt dữ liệu của từng trạm quan trắc.

Bảng `forecasts` lưu các thông tin như thời điểm dự báo, giá trị PM2.5 dự đoán, khoảng dự báo và tên mô hình.

## 9. Cấu trúc dự án

```text
air-quality-forecast-platform/
│
├── app/
│   ├── auth.py
│   ├── config.py
│   ├── consumer.py
│   ├── database.py
│   ├── db_models.py
│   ├── feature_builder.py
│   ├── main.py
│   ├── model_service.py
│   └── schemas.py
│
├── dashboard/
│   ├── app.py
│   ├── static/
│   │   ├── app.js
│   │   ├── forecast.js
│   │   ├── models.js
│   │   └── style.css
│   └── templates/
│       ├── about.html
│       ├── account_activity.html
│       ├── activity.html
│       ├── base.html
│       ├── dashboard.html
│       ├── forecast.html
│       ├── login.html
│       ├── models.html
│       ├── register.html
│       └── stations.html
│
├── training/
│   ├── build_features.py
│   ├── clean_data.py
│   ├── compress_model.py
│   ├── download_dataset.py
│   ├── prepare_training_data.py
│   ├── split_data.py
│   └── train_models.py
│
├── artifacts/
│   ├── feature_columns.json
│   ├── metrics.json
│   └── model.joblib
│
├── data/
│   ├── raw/
│   └── processed/
│
├── tests/
│   └── test_project_structure.py
│
├── create_tables.py
├── test_database.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 10. Giải thích các file Python

### 10.1. Thư mục `app/` – Backend và dự báo

| File | Chức năng |
|---|---|
| `__init__.py` | Đánh dấu thư mục `app` là Python package. |
| `auth.py` | Xử lý xác thực người dùng, mã hóa và kiểm tra mật khẩu, quản lý phiên đăng nhập và ghi nhận hoạt động. |
| `config.py` | Quản lý cấu hình ứng dụng và các biến môi trường. |
| `consumer.py` | Tiếp nhận và xử lý dữ liệu từ simulator, quản lý dữ liệu theo từng trạm và kích hoạt quá trình dự báo. |
| `database.py` | Thiết lập kết nối cơ sở dữ liệu và cung cấp phiên làm việc với database. |
| `db_models.py` | Khai báo các mô hình ORM tương ứng với các bảng trong cơ sở dữ liệu. |
| `feature_builder.py` | Xây dựng các đặc trưng đầu vào theo cấu trúc mà mô hình Machine Learning yêu cầu. |
| `main.py` | Khởi tạo ứng dụng FastAPI, cấu hình các thành phần và tích hợp các router. |
| `model_service.py` | Nạp mô hình Machine Learning đã huấn luyện và thực hiện dự báo PM2.5. |
| `schemas.py` | Khai báo các cấu trúc dữ liệu đầu vào và đầu ra sử dụng trong API. |

### 10.2. Thư mục `dashboard/` – Giao diện web

| File | Chức năng |
|---|---|
| `__init__.py` | Đánh dấu thư mục là Python package. |
| `app.py` | Khai báo các route của dashboard, xử lý trang web, tài khoản và các chức năng giao diện. |

### 10.3. Thư mục `training/` – Xây dựng mô hình

| File | Chức năng |
|---|---|
| `download_dataset.py` | Tải bộ dữ liệu Beijing Multi-Site Air Quality Dataset. |
| `clean_data.py` | Làm sạch dữ liệu và xử lý các giá trị thiếu. |
| `build_features.py` | Tạo các đặc trưng phục vụ huấn luyện mô hình. |
| `prepare_training_data.py` | Chuẩn bị dữ liệu đầu vào cho quá trình huấn luyện. |
| `split_data.py` | Chia dữ liệu thành các tập Training, Validation và Testing theo thời gian. |
| `train_models.py` | Huấn luyện, đánh giá và so sánh các mô hình Machine Learning. |
| `compress_model.py` | Thực hiện nén mô hình để hỗ trợ lưu trữ và triển khai. |

### 10.4. Các file Python ở thư mục gốc

| File | Chức năng |
|---|---|
| `create_tables.py` | Tạo các bảng cần thiết trong cơ sở dữ liệu. |
| `test_database.py` | Kiểm tra kết nối và hoạt động của cơ sở dữ liệu. |

### 10.5. Thư mục `tests/`

| File | Chức năng |
|---|---|
| `test_project_structure.py` | Kiểm tra một số yêu cầu về cấu trúc và thành phần của dự án. |

## 11. Hướng dẫn cài đặt và chạy

### Bước 1. Clone repository

```bash
git clone https://github.com/ThanhThao1127/air-quality-forecast-platform.git
cd air-quality-forecast-platform
```

### Bước 2. Tạo môi trường ảo

```bash
python -m venv .venv
```

Kích hoạt môi trường trên Windows:

```powershell
.venv\Scripts\activate
```

### Bước 3. Cài đặt thư viện

```bash
pip install -r requirements.txt
```

### Bước 4. Cấu hình môi trường

Tạo file `.env` từ `.env.example` và điền các biến môi trường cần thiết, bao gồm thông tin kết nối Neon PostgreSQL và khóa phiên đăng nhập.

Không chia sẻ hoặc đưa file `.env` chứa thông tin bí mật lên GitHub.

### Bước 5. Khởi chạy ứng dụng

```bash
uvicorn app.main:app --reload --port 8003
```

Sau khi khởi chạy, truy cập:

- Dashboard: http://127.0.0.1:8003/dashboard
- API Documentation: http://127.0.0.1:8003/docs
- Health Check: http://127.0.0.1:8003/health

## 12. Triển khai

Ứng dụng được triển khai trên Render.

Repository GitHub:

https://github.com/ThanhThao1127/air-quality-forecast-platform

Ứng dụng trực tuyến:

https://air-quality-forecast-platform-818y.onrender.com