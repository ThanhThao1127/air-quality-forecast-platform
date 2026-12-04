
document.addEventListener("DOMContentLoaded", function () {
    // Tên các mô hình học máy
    const modelNames = [
        "Persistence",
        "Random Forest",
        "Voting Regressor",
        "Stacking Regressor"
    ];

    // Biểu đồ so sánh MAE
    const maeCanvas = document.getElementById("mae-chart");

    if (maeCanvas) {
        new Chart(maeCanvas, {
            type: "bar",
            data: {
                labels: modelNames,
                datasets: [{
                    label: "MAE (µg/m³) - Sai số tuyệt đối trung bình",
                    data: [13.9552, 10.6256, 10.5279, 10.6651],
                    borderRadius: 7,
                    backgroundColor: [
                        "#b8c5d6",
                        "#8bb8a5",
                        "#4c9b78",
                        "#8bb8a5"
                    ]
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
                                return `MAE: ${context.parsed.y.toFixed(4)} µg/m³`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        title: {
                            display: true,
                            text: "Sai số tuyệt đối trung bình (µg/m³)"
                        }
                    }
                }
            }
        });
    }

    // Biểu đồ so sánh R²
    const r2Canvas = document.getElementById("r2-chart");

    if (r2Canvas) {
        new Chart(r2Canvas, {
            type: "bar",
            data: {
                labels: modelNames,
                datasets: [{
                    label: "R² - Hệ số xác định",
                    data: [0.8142, 0.8973, 0.8984, 0.8964],
                    borderRadius: 7,
                    backgroundColor: [
                        "#b8c5d6",
                        "#8bb8a5",
                        "#4c9b78",
                        "#8bb8a5"
                    ]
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
                                return `R²: ${context.parsed.y.toFixed(4)}`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        min: 0,
                        max: 1,
                        title: {
                            display: true,
                            text: "Hệ số xác định (R²)"
                        }
                    }
                }
            }
        });
    }
});
