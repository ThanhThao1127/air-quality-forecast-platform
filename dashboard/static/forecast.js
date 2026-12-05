
let forecastChart = null;

const FORECAST_API = {
    status: "/api/status",
    forecasts: "/api/forecasts",
    observations: "/api/observations"
};

// Định dạng thời gian theo kiểu Việt Nam
function formatForecastTime(value) {
    if (!value) return "--";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "--";

    return date.toLocaleString("vi-VN", {
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit"
    });
}

// Chuyển thông báo lỗi thành nội dung thân thiện
function formatForecastError(error) {
    if (!error) return "Không thể thực hiện dự báo";

    const errorText = String(error);

    const missingMatch = errorText.match(
        /(?:thiếu các đặc trưng|thiếu đặc trưng|missing features|missing values|van con thieu|còn thiếu).*?\[([^\]]+)\]/i
    );

    if (missingMatch) {
        const missingFeatures = missingMatch[1]
            .replace(/['"]/g, "")
            .split(",")
            .map(item => item.trim())
            .filter(Boolean);

        if (missingFeatures.length) {
            return `Chưa đủ dữ liệu đầu vào (thiếu ${missingFeatures.join(", ")})`;
        }
    }

    if (/\bCO\b/i.test(errorText) &&
        /(thiếu|thieu|missing|not found|van con thieu|còn thiếu)/i.test(errorText)) {
        return "Chưa đủ dữ liệu đầu vào (thiếu CO)";
    }

    return "Không thể thực hiện dự báo";
}

// Xác định trạng thái dự báo của từng trạm
function getStatusInfo(stationStatus, forecast) {
    if (forecast) {
        return {
            label: "Hoàn tất dự báo",
            className: "status-success"
        };
    }

    if (stationStatus?.forecast_error) {
        return {
            label: formatForecastError(stationStatus.forecast_error),
            className: "status-error"
        };
    }

    if (stationStatus?.ready_for_forecast) {
        return {
            label: "Đang chờ dự báo",
            className: "status-warning"
        };
    }

    return {
        label: "Đang chờ dữ liệu",
        className: "status-warning"
    };
}

// Hiển thị bảng kết quả dự báo
function renderForecastTable(statusData, forecastData) {
    const table = document.getElementById("forecast-table");
    if (!table) return;

    const stations = statusData?.stations || {};
    const forecasts = forecastData?.forecasts || {};

    const stationNames = Object.keys(stations);

    if (!stationNames.length) {
        table.innerHTML = `
            <tr>
                <td colspan="4" class="empty-cell">
                    Chưa có thông tin trạm quan trắc.
                </td>
            </tr>
        `;
        return;
    }

    table.innerHTML = stationNames.map(station => {
        const stationStatus = stations[station];

        // Ưu tiên kết quả dự báo mới nhất trong trạng thái hệ thống
        const forecast =
            stationStatus.latest_forecast ||
            forecasts[station] ||
            null;

        const status = getStatusInfo(stationStatus, forecast);

        const predictedValue = forecast &&
            Number.isFinite(Number(forecast.predicted_pm25))
                ? Number(forecast.predicted_pm25).toFixed(2)
                : "--";

        const forecastTime = forecast
            ? formatForecastTime(forecast.forecast_datetime)
            : "--";

        return `
            <tr>
                <td>${station}</td>
                <td>${predictedValue}</td>
                <td>${forecastTime}</td>
                <td>
                    <span class="${status.className}">
                        ${status.label}
                    </span>
                </td>
            </tr>
        `;
    }).join("");
}

// Biểu đồ so sánh PM2.5 quan trắc và dự báo
function renderForecastChart(statusData, forecastData, observationData) {
    const canvas = document.getElementById("forecast-chart");
    if (!canvas) return;

    const stations = statusData?.stations || {};
    const forecasts = forecastData?.forecasts || {};
    const observations = observationData?.observations || {};

    const labels = [];
    const observedValues = [];
    const predictedValues = [];

    Object.keys(stations).forEach(station => {
        const stationStatus = stations[station];

        const forecast =
            stationStatus.latest_forecast ||
            forecasts[station] ||
            null;

        const observation = observations[station];

        if (!forecast || !observation) return;

        const observed = Number(observation.pm25);
        const predicted = Number(forecast.predicted_pm25);

        if (
            !Number.isFinite(observed) ||
            !Number.isFinite(predicted)
        ) {
            return;
        }

        labels.push(station);
        observedValues.push(observed);
        predictedValues.push(predicted);
    });

    if (forecastChart) {
        forecastChart.destroy();
        forecastChart = null;
    }

    if (!labels.length) {
        const context = canvas.getContext("2d");
        context.clearRect(0, 0, canvas.width, canvas.height);

        const parent = canvas.parentElement;

        if (parent) {
            let message = parent.querySelector(".chart-empty-message");

            if (!message) {
                message = document.createElement("p");
                message.className = "chart-empty-message muted";
                parent.appendChild(message);
            }

            message.textContent =
                "Hiện chưa có trạm nào có đầy đủ dữ liệu quan trắc và dự báo.";
        }

        return;
    }

    const oldMessage = canvas.parentElement?.querySelector(
        ".chart-empty-message"
    );

    if (oldMessage) oldMessage.remove();

    if (typeof Chart === "undefined") {
        console.error("Chưa tải được thư viện Chart.js.");
        return;
    }

    forecastChart = new Chart(canvas, {
        type: "bar",

        data: {
            labels,

            datasets: [
                {
                    label: "PM2.5 quan trắc",
                    data: observedValues,
                    backgroundColor: "rgba(59, 130, 246, 0.75)",
                    borderRadius: 5
                },
                {
                    label: "PM2.5 dự báo",
                    data: predictedValues,
                    backgroundColor: "rgba(34, 160, 107, 0.75)",
                    borderRadius: 5
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            interaction: {
                intersect: false,
                mode: "index"
            },

            plugins: {
                legend: {
                    position: "top"
                },

                tooltip: {
                    callbacks: {
                        label: context =>
                            `${context.dataset.label}: ${context.parsed.y.toFixed(2)} µg/m³`
                    }
                }
            },

            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: "Nồng độ PM2.5 (µg/m³)"
                    }
                },

                x: {
                    title: {
                        display: true,
                        text: "Các trạm quan trắc"
                    }
                }
            }
        }
    });
}

// Cập nhật dữ liệu trang dự báo
async function updateForecastPage() {
    const table = document.getElementById("forecast-table");

    try {
        const [statusResponse, forecastResponse, observationResponse] =
            await Promise.all([
                fetch(FORECAST_API.status),
                fetch(FORECAST_API.forecasts),
                fetch(FORECAST_API.observations)
            ]);

        if (
            !statusResponse.ok ||
            !forecastResponse.ok ||
            !observationResponse.ok
        ) {
            throw new Error("Không thể lấy dữ liệu dự báo từ máy chủ.");
        }

        const [statusData, forecastData, observationData] =
            await Promise.all([
                statusResponse.json(),
                forecastResponse.json(),
                observationResponse.json()
            ]);

        // Cập nhật các thẻ thống kê dự báo
        const stations = Object.values(statusData.stations || {});

        const available = stations.filter(
            station => station.latest_forecast
        ).length;

        const waiting = stations.filter(
            station =>
                !station.latest_forecast &&
                !station.forecast_error
        ).length;

        const errors = stations.filter(
            station => station.forecast_error
        ).length;

        document.getElementById("forecast-available").textContent = available;
        document.getElementById("forecast-waiting").textContent = waiting;
        document.getElementById("forecast-error-count").textContent = errors;

        // Hiển thị bảng kết quả dự báo
        renderForecastTable(statusData, forecastData);

        // Hiển thị biểu đồ so sánh
        renderForecastChart(
            statusData,
            forecastData,
            observationData
        );

    } catch (error) {
        console.error("Lỗi cập nhật trang dự báo:", error);

        if (table) {
            table.innerHTML = `
                <tr>
                    <td colspan="4" class="empty-cell">
                        Không thể tải kết quả dự báo.
                        Vui lòng kiểm tra kết nối máy chủ.
                    </td>
                </tr>
            `;
        }
    }
}

// Tự động cập nhật dữ liệu mỗi 15 giây
document.addEventListener("DOMContentLoaded", () => {
    updateForecastPage();

    setInterval(updateForecastPage, 15000);
});
