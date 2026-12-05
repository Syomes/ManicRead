from nicegui import ui, app
from fastapi import Query
from fastapi.responses import JSONResponse, FileResponse
from datetime import datetime
from data_fetch import DataBase
from ui_show import UIRenderer
import os
import glob

db_path = os.path.expanduser("~/.config/manictime/ManicTimeReports.db")
db = DataBase(db_path)
renderer = UIRenderer(db)

# 加载 Highcharts 模块
ui.add_css("""
    @keyframes fade-out {
        from {
           opacity: 0;
        }
        to {
           opacity: 1;
        }
    }

    body.body--dark .highcharts-background,
    body.body--dark .highcharts-label-box,
    body.body--dark .highcharts-tooltip-box { fill: #1d1d1d !important; }
    body.body--dark .highcharts-plot-border { stroke: #404040; }
    body.body--dark .highcharts-axis-line,
    body.body--dark .highcharts-tick { stroke: #6b6b6b; }
    body.body--dark .highcharts-grid-line { stroke: #333333; }
    body.body--dark .highcharts-series .highcharts-point { stroke: #1d1d1d; }
    body.body--dark .highcharts-text-outline { fill: #1d1d1d !important; stroke: #1d1d1d !important; }
    body.body--dark .highcharts-tooltip-box { stroke: rgba(255, 255, 255, 0.28) !important; }
    body.body--dark .highcharts-button-box { fill: #2b2b2b !important; stroke: #5a5a5a !important; }
    body.body--dark .highcharts-button-symbol { stroke: #c8c8c8 !important; }
    body.body--dark .highcharts-contextmenu ul { background: #1d1d1d; }
    body.body--dark .highcharts-menu-item:hover { background: #333333; }
""")

ui.add_head_html("""
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highcharts/11.4.3/highcharts.js" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highcharts/11.4.3/highcharts-more.js" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highcharts/11.4.3/modules/xrange.js" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highcharts/11.4.3/modules/exporting.js" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highcharts/11.4.3/modules/accessibility.js" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
    <script>
        function hcTheme() {
            const dark = document.body.classList.contains('body--dark');
            const text = dark ? '#ffffff' : '#333333';
            const muted = dark ? '#9e9e9e' : '#666666';
            return {
                chart: {
                    backgroundColor: dark ? '#1d1d1d' : '#ffffff',
                    plotBorderColor: dark ? '#404040' : '#cccccc',
                    style: { color: text },
                },
                title: { style: { color: text } },
                subtitle: { style: { color: muted } },
                credits: { style: { color: muted } },
                xAxis: {
                    lineColor: dark ? '#6b6b6b' : '#333333',
                    tickColor: dark ? '#6b6b6b' : '#333333',
                    gridLineColor: dark ? '#333333' : '#e6e6e6',
                    labels: { style: { color: text } },
                    title: { style: { color: muted } },
                },
                yAxis: {
                    lineColor: dark ? '#6b6b6b' : '#333333',
                    tickColor: dark ? '#6b6b6b' : '#333333',
                    gridLineColor: dark ? '#333333' : '#e6e6e6',
                    labels: { style: { color: text } },
                    title: { style: { color: muted } },
                },
                legend: {
                    itemStyle: { color: text },
                    itemHoverStyle: { color: dark ? '#ffffff' : '#000000' },
                },
                tooltip: {
                    backgroundColor: dark ? 'rgba(43, 43, 43, 0.95)' : 'rgba(255, 255, 255, 0.85)',
                    borderColor: dark ? 'rgba(255, 255, 255, 0.28)' : '#666666',
                    style: { color: text },
                },
                plotOptions: {
                    series: {
                        dataLabels: { style: { color: text, textOutline: '4px contrast' } },
                    },
                    column: {
                        dataLabels: { style: { color: text, textOutline: '4px contrast' } },
                    },
                },
            };
        }
        function hcRefreshTheme() {
            Highcharts.setOptions(hcTheme());
            [window.dailyChart, window.periodChart].forEach(chart => {
                if (chart) chart.update(hcTheme());
            });
        }
    </script>
""")

@app.get('/api/screenshot')
def get_screenshot(date: str = Query(...), time: str = Query(...)):
    """
    date = "YYYY-MM-DD", time = "HH-MM"
    """
    pattern = f"{date}_{time}*.jpg"
    screenshot_dir = os.path.expanduser(f"~/.config/manictime/Screenshots/{date}/")
    minute_prefix = time[:5]  # 只取 HH-MM，构造模糊匹配
    pattern = f"{date}_{minute_prefix}-*.jpg"
    candidate_paths = glob.glob(os.path.join(screenshot_dir, pattern))

    if not candidate_paths:
        return None

    # 提取出每个文件对应的时间戳，选出与目标最接近的
    if len(time.split("-")) == 2:
        time_full = time + "-00"
    else:
        time_full = time

    target_time = datetime.strptime(time_full, "%H-%M-%S")

    def extract_seconds(path):
        parts = os.path.basename(path).split("_")
        if len(parts) < 2:
            return float('inf')
        try:
            t = datetime.strptime(parts[1], "%H-%M-%S")
            return abs((t - target_time).total_seconds())
        except:
            return float('inf')

    nearest_path = min(candidate_paths, key=extract_seconds)
    if nearest_path is None:
        return JSONResponse(status_code=404, content={"message": "No matching screenshot found"})

    return FileResponse(nearest_path, media_type="image/jpeg")

renderer.create_interface()

ui.run(title='ManicRead', port=8125)