
const API = {
    status: "/api/status",
    forecasts: "/api/forecasts",
    observations: "/api/observations"
};

async function fetchJSON(url) {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Lỗi API: ${response.status}`);
    return response.json();
}

function getStations(data) {
    if (Array.isArray(data)) return data;
    if (data && typeof data === "object") return Object.values(data);
    return [];
}

function formatValue(value, digits = 1) {
    if (value === null || value === undefined || value === "") return "—";
    const number = Number(value);
    return Number.isFinite(number) ? number.toFixed(digits) : String(value);
}

function findValue(obj, keys) {
    if (!obj) return null;
    for (const key of keys) {
        if (obj[key] !== undefined && obj[key] !== null) return obj[key];
    }
    return null;
}

function stationName(item, fallback = "Không xác định") {
    return findValue(item, ["station", "station_name", "name"]) || fallback;
}

function pm25Value(item) {
    return findValue(item, ["pm25", "PM2.5", "PM2_5", "pm2_5", "value", "prediction", "predicted_pm25"]);
}

function observationTime(item) {
    return findValue(item, ["datetime", "timestamp", "time", "recorded_at", "observed_at"]) || "—";
}

function renderForecastTable(data, elementId, dashboard = false) {
    const element = document.getElementById(elementId);
    if (!element) return;

    const rows = getStations(data);

    if (!rows.length) {
        element.innerHTML = `<tr><td colspan="${dashboard ? 3 : 4}" class="empty-cell">Chưa có dữ liệu dự báo.</td></tr>`;
        return;
    }

    element.innerHTML = rows.map((item, index) => {
        const name = stationName(item, `Trạm ${index + 1}`);
        const value = formatValue(pm25Value(item));
        const time = findValue(item, ["forecast_datetime", "forecast_time", "datetime", "timestamp"]) || "—";

        if (dashboard) {
            return `<tr><td>${name}</td><td><strong>${value}</strong></td><td>µg/m³</td></tr>`;
        }

        return `<tr><td>${name}</td><td><strong>${value}</strong></td><td>${time}</td><td><span class="soft-tag">Đã có dự báo</span></td></tr>`;
    }).join("");
}

function renderObservationTable(data) {
    const element = document.getElementById("station-table");
    if (!element) return;

    const rows = getStations(data);

    if (!rows.length) {
        element.innerHTML = `<tr><td colspan="8" class="empty-cell">Chưa có dữ liệu quan trắc.</td></tr>`;
        return;
    }

    const fields = [
        ["pm25", "PM2.5"], ["pm10", "PM10"], ["no2", "NO2"],
        ["so2", "SO2"], ["co", "CO"], ["o3", "O3"]
    ];

    element.innerHTML = rows.map((item, index) => {
        const cells = fields.map(([key, alt]) => {
            return `<td>${formatValue(findValue(item, [key, key.toUpperCase(), alt]))}</td>`;
        }).join("");

        return `<tr>
            <td><strong>${stationName(item, `Trạm ${index + 1}`)}</strong></td>
            ${cells}
            <td>${observationTime(item)}</td>
        </tr>`;
    }).join("");

    const ready = document.getElementById("stations-ready-count");
    if (ready) ready.textContent = rows.length;
}

function renderStatus(data) {
    const connected = Boolean(data.connected);
    const stations = data.stations || {};
    const stationEntries = Object.entries(stations);

    updateStationMapStatuses(stations);

    const readyCount = stationEntries.filter(
        ([, value]) => value.ready_for_forecast
    ).length;

    setText("connection-status", connected ? "Đã kết nối" : "Mất kết nối");
    setText("ready-stations", `${readyCount} / ${stationEntries.length || 12}`);
    setText("last-sequence", data.last_sequence ?? "—");
    setText("forecast-errors", data.error ? "Có 1 lỗi" : "0");

    setText("activity-connection", connected ? "Trực tuyến" : "Ngoại tuyến");
    setText("activity-sequence", data.last_sequence ?? "—");
    setText("activity-ready", `${readyCount} / ${stationEntries.length || 12}`);
    setText("activity-session", data.session_id ? String(data.session_id).slice(0, 8) : "—");
    setText("activity-last-received", data.last_received_at || "—");
    setText("activity-connected", connected ? "Có" : "Không");

    setText(
        "connection-message",
        connected
            ? "Bộ tiếp nhận dữ liệu đã kết nối"
            : "Bộ tiếp nhận dữ liệu đã mất kết nối"
    );

    const readiness = document.getElementById("readiness-list");

    if (readiness) {
        readiness.innerHTML = stationEntries.map(([name, value]) => `
            <div class="readiness-item">
                <span>${name}</span>
                <span>${value.ready_for_forecast ? "Sẵn sàng dự báo" : "Đang chờ dữ liệu"}</span>
            </div>
        `).join("") || `<p class="empty-cell">Chưa có thông tin trạm.</p>`;
    }

    const json = document.getElementById("status-json");
    if (json) json.textContent = JSON.stringify(data, null, 2);
}

function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value;
}

function renderAveragePM25(data) {
    const rows = getStations(data);

    const values = rows
        .map(item => Number(pm25Value(item)))
        .filter(value => Number.isFinite(value));

    if (values.length) {
        const average = values.reduce((sum, value) => sum + value, 0) / values.length;
        setText("average-pm25", average.toFixed(1));
    }
}

// Biểu đồ PM2.5 mới nhất của 12 trạm
let dashboardPM25Chart = null;

function renderDashboardPM25Chart(data) {
    const canvas = document.getElementById("dashboard-pm25-chart");

    if (!canvas || typeof Chart === "undefined") return;

    const rows = getStations(data);

    const validRows = rows
        .map((item, index) => ({
            name: stationName(item, `Trạm ${index + 1}`),
            value: Number(pm25Value(item))
        }))
        .filter(item => Number.isFinite(item.value));

    if (!validRows.length) return;

    const labels = validRows.map(item => item.name);
    const values = validRows.map(item => item.value);

    if (dashboardPM25Chart) {
        dashboardPM25Chart.data.labels = labels;
        dashboardPM25Chart.data.datasets[0].data = values;
        dashboardPM25Chart.update();
        return;
    }

    dashboardPM25Chart = new Chart(canvas, {
        type: "bar",

        data: {
            labels: labels,
            datasets: [{
                label: "Nồng độ PM2.5",
                data: values,
                backgroundColor: "#16866a",
                hoverBackgroundColor: "#106c56",
                borderRadius: 6,
                maxBarThickness: 38
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return ` ${context.parsed.y.toFixed(1)} µg/m³`;
                        }
                    }
                }
            },

            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: "Nồng độ PM2.5 (µg/m³)"
                    },
                    grid: {
                        color: "#edf1ef"
                    }
                },

                x: {
                    grid: {
                        display: false
                    },
                    ticks: {
                        autoSkip: false,
                        maxRotation: 45,
                        minRotation: 30
                    }
                }
            }
        }
    });
}

async function updateDashboard() {
    try {
        const [status, forecasts, observations] = await Promise.all([
            fetchJSON(API.status),
            fetchJSON(API.forecasts),
            fetchJSON(API.observations)
        ]);

        renderStatus(status);

        const forecastData = forecasts.forecasts ?? forecasts;
        const observationData = observations.observations ?? observations;

        renderForecastTable(forecastData, "dashboard-forecast-table", true);
        renderForecastTable(forecastData, "forecast-table");
        renderObservationTable(observationData);
        renderAveragePM25(observationData);
        renderDashboardPM25Chart(observationData);

    } catch (error) {
        console.error("Lỗi cập nhật trang tổng quan:", error);
        setText("connection-status", "Không khả dụng");
        setText("connection-message", "Không thể nhận dữ liệu từ máy chủ.");
    }
}

function createModelCharts() {
    if (typeof Chart === "undefined") return;

    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
            y: {
                beginAtZero: true,
                grid: { color: "#edf1ef" }
            },
            x: {
                grid: { display: false }
            }
        }
    };

    const maeCanvas = document.getElementById("mae-chart");

    if (maeCanvas) {
        new Chart(maeCanvas, {
            type: "bar",
            data: {
                labels: ["Persistence", "Random Forest", "Voting", "Stacking"],
                datasets: [{
                    label: "Sai số tuyệt đối trung bình (MAE)",
                    data: [13.9552, 10.6256, 10.5279, 10.6651],
                    backgroundColor: ["#aab8b2", "#79a9d4", "#16866a", "#9d8bcf"],
                    borderRadius: 6
                }]
            },
            options: commonOptions
        });
    }

    const r2Canvas = document.getElementById("r2-chart");

    if (r2Canvas) {
        new Chart(r2Canvas, {
            type: "bar",
            data: {
                labels: ["Persistence", "Random Forest", "Voting", "Stacking"],
                datasets: [{
                    label: "Hệ số xác định (R²)",
                    data: [0.8142, 0.8973, 0.8984, 0.8964],
                    backgroundColor: ["#aab8b2", "#79a9d4", "#16866a", "#9d8bcf"],
                    borderRadius: 6
                }]
            },
            options: {
                ...commonOptions,
                scales: {
                    ...commonOptions.scales,
                    y: {
                        min: 0,
                        max: 1,
                        grid: { color: "#edf1ef" }
                    }
                }
            }
        });
    }
}

// Tọa độ địa lý của 12 trạm quan trắc tại Bắc Kinh
const STATION_LOCATIONS = [
    { name: "Aotizhongxin", lat: 39.982, lng: 116.397 },
    { name: "Changping", lat: 40.217, lng: 116.230 },
    { name: "Dingling", lat: 40.292, lng: 116.220 },
    { name: "Dongsi", lat: 39.929, lng: 116.417 },
    { name: "Guanyuan", lat: 39.929, lng: 116.339 },
    { name: "Gucheng", lat: 39.914, lng: 116.184 },
    { name: "Huairou", lat: 40.328, lng: 116.628 },
    { name: "Nongzhanguan", lat: 39.937, lng: 116.461 },
    { name: "Shunyi", lat: 40.127, lng: 116.655 },
    { name: "Tiantan", lat: 39.886, lng: 116.407 },
    { name: "Wanliu", lat: 39.987, lng: 116.287 },
    { name: "Wanshouxigong", lat: 39.878, lng: 116.352 }
];

// Khởi tạo bản đồ các trạm quan trắc
let stationMap = null;
const stationMarkers = {};

function getStationStatus(stationName, stations) {
    const station = stations[stationName];

    if (!station) return "unknown";
    if (station.forecast_error) return "error";
    if (station.ready_for_forecast) return "ready";

    return "warming";
}

function createStationIcon(number, status = "unknown") {
    return L.divIcon({
        className: "airsense-marker-wrapper",
        html: `<div class="airsense-marker ${status}">${String(number).padStart(2, "0")}</div>`,
        iconSize: [34, 34],
        iconAnchor: [17, 17],
        popupAnchor: [0, -17]
    });
}

function updateStationMapStatuses(stations) {
    if (!stationMap) return;

    STATION_LOCATIONS.forEach((station, index) => {
        const marker = stationMarkers[station.name];

        if (!marker) return;

        const status = getStationStatus(station.name, stations);

        marker.setIcon(createStationIcon(index + 1, status));

        const statusText = {
            ready: "Sẵn sàng dự báo",
            warming: "Đang chờ dữ liệu",
            error: "Có lỗi dự báo",
            unknown: "Chưa có trạng thái"
        };

        marker.setPopupContent(`
            <div class="station-popup">
                <strong>${String(index + 1).padStart(2, "0")} · ${station.name}</strong>
                <p>Trạm quan trắc</p>
                <span>${statusText[status]}</span>
            </div>
        `);
    });
}


function createStationMap() {
    const mapElement = document.getElementById("station-map");

    if (!mapElement || typeof L === "undefined") return;

    if (stationMap) {
        stationMap.invalidateSize();
        return;
    }

    try {
        stationMap = L.map(mapElement).setView(
            [39.95, 116.40],
            9
        );

        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            maxZoom: 19
        }).addTo(stationMap);

        STATION_LOCATIONS.forEach((station, index) => {
            const number = index + 1;

            const marker = L.marker(
                [station.lat, station.lng],
                { icon: createStationIcon(number) }
            ).addTo(stationMap);

            marker.bindPopup(`
                <div class="station-popup">
                    <strong>${String(number).padStart(2, "0")} · ${station.name}</strong>
                    <p>Trạm quan trắc</p>
                    <span>Đang chờ trạng thái...</span>
                </div>
            `);

            stationMarkers[station.name] = marker;
        });

        const bounds = L.latLngBounds(
            STATION_LOCATIONS.map(station => [
                station.lat,
                station.lng
            ])
        );

        stationMap.fitBounds(bounds, {
            padding: [30, 30]
        });

        // Xóa thông báo tải khi bản đồ đã được khởi tạo
        const loading = mapElement.querySelector(".map-loading");
        if (loading) loading.remove();

        setTimeout(() => stationMap.invalidateSize(), 100);

    } catch (error) {
        console.error("Không thể khởi tạo bản đồ trạm:", error);
    }
}

document.addEventListener("DOMContentLoaded", () => {
    updateDashboard();
    createModelCharts();
    createStationMap();

    setInterval(updateDashboard, 15000);
});
