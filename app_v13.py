import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
import time
import datetime
import folium
from streamlit_folium import folium_static
import math
import random
from streamlit_javascript import st_javascript

st.set_page_config(page_title="无人机溯源实战系统", page_icon="🚁", layout="wide")

st.markdown("""
<style>
    .stButton button {width: 100%;}
    .report-box {background-color: #f0f2f6; border-radius: 10px; padding: 20px; margin: 10px 0; border-left: 5px solid #4CAF50;}
    .warning-box {background-color: #fff3cd; border-radius: 10px; padding: 15px; margin: 10px 0; border-left: 5px solid #ffc107;}
    .info-box {background-color: #d1ecf1; border-radius: 10px; padding: 15px; margin: 10px 0; border-left: 5px solid #17a2b8;}
    .history-item {background-color: white; border-left: 4px solid #4CAF50; padding: 8px 12px; margin: 5px 0; border-radius: 4px;}
</style>
""", unsafe_allow_html=True)

st.title("🚁 无人机溯源实战系统 (BDS/GPS版)")
st.markdown("基于AI轨迹分析的黑飞无人机溯源与飞手定位平台 ")
# ------------------------------
# 浦东足球场黑飞事件默认参数
DEFAULT_CASE_LON = 121.5512
DEFAULT_CASE_LAT = 31.1972
DEFAULT_DURATION = 180
DEFAULT_SPEED = 12
DEFAULT_WIND = 3
DEFAULT_DRONE_BRAND = "大疆 DJI"

# 初始化session_state
if 'case_lon' not in st.session_state:
    st.session_state.case_lon = DEFAULT_CASE_LON
if 'case_lat' not in st.session_state:
    st.session_state.case_lat = DEFAULT_CASE_LAT
if 'duration' not in st.session_state:
    st.session_state.duration = DEFAULT_DURATION
if 'max_speed' not in st.session_state:
    st.session_state.max_speed = DEFAULT_SPEED
if 'wind_speed' not in st.session_state:
    st.session_state.wind_speed = DEFAULT_WIND
if 'wind_direction' not in st.session_state:
    st.session_state.wind_direction = 90
if 'drone_brand' not in st.session_state:
    st.session_state.drone_brand = DEFAULT_DRONE_BRAND
if 'detection_method' not in st.session_state:
    st.session_state.detection_method = "无源侦测（推荐）"
if 'detection_range' not in st.session_state:
    st.session_state.detection_range = 4
if 'freq_band' not in st.session_state:
    st.session_state.freq_band = ["2.4G", "5.8G"]
if 'spoof_rid' not in st.session_state:
    st.session_state.spoof_rid = False
if 'signal_block' not in st.session_state:
    st.session_state.signal_block = False
if 'gps_spoof' not in st.session_state:
    st.session_state.gps_spoof = False
if 'visibility' not in st.session_state:
    st.session_state.visibility = "良好"
if 'analysis_trigger' not in st.session_state:
    st.session_state.analysis_trigger = False
if 'last_data' not in st.session_state:
    st.session_state.last_data = None
if 'est_lon' not in st.session_state:
    st.session_state.est_lon = None
if 'est_lat' not in st.session_state:
    st.session_state.est_lat = None
if 'err' not in st.session_state:
    st.session_state.err = 0
if 'history' not in st.session_state:
    st.session_state.history = []
if 'case_reports' not in st.session_state:
    st.session_state.case_reports = []
# 重置为浦东足球场事件参数
def reset_to_pudong():
    st.session_state.case_lon = DEFAULT_CASE_LON
    st.session_state.case_lat = DEFAULT_CASE_LAT
    st.session_state.duration = DEFAULT_DURATION
    st.session_state.max_speed = DEFAULT_SPEED
    st.session_state.wind_speed = DEFAULT_WIND
    st.session_state.wind_direction = 90
    st.session_state.drone_brand = DEFAULT_DRONE_BRAND
    st.session_state.detection_method = "无源侦测（推荐）"
    st.session_state.detection_range = 4
    st.session_state.freq_band = ["2.4G", "5.8G"]
    st.session_state.spoof_rid = False
    st.session_state.signal_block = False
    st.session_state.gps_spoof = False
    st.session_state.visibility = "良好"
    st.session_state.analysis_trigger = True
    st.session_state.scenario_selector = "自定义"
    st.rerun()

# 获取高精度GPS坐标
def get_gps_location():
    js_code = """
    async function getLocation() {
        return new Promise((resolve) => {
            if (!navigator.geolocation) {
                resolve({error: "浏览器不支持地理定位"});
                return;
            }
            navigator.geolocation.getCurrentPosition(
                (pos) => {
                    resolve({
                        latitude: pos.coords.latitude,
                        longitude: pos.coords.longitude,
                        accuracy: pos.coords.accuracy
                    });
                },
                (err) => {
                    resolve({error: err.message});
                },
                {
                    enableHighAccuracy: true,
                    timeout: 15000,
                    maximumAge: 0
                }
            );
        });
    }
    getLocation();
    """
    result = st_javascript(js_code)
    if result and isinstance(result, dict):
        if 'error' in result:
            st.warning(f"定位失败：{result['error']}，可手动输入坐标")
            return None, None, result['error']
        else:
            return result['longitude'], result['latitude'], result['accuracy']
    return None, None, "未知错误"

def update_scenario():
    selected = st.session_state.scenario_selector
    if selected == "浦东足球场黑飞事件":
        reset_to_pudong()
    elif selected == "美墨边境走私":
        st.session_state.case_lon = -106.5
        st.session_state.case_lat = 31.8
        st.session_state.duration = 900
        st.session_state.max_speed = 18
        st.session_state.wind_speed = 5
        st.session_state.wind_direction = 90
        st.session_state.drone_brand = "自制/未知"
        st.session_state.analysis_trigger = True
    elif selected == "机场净空区":
        st.session_state.case_lon = 116.6036
        st.session_state.case_lat = 40.0781
        st.session_state.duration = 240
        st.session_state.max_speed = 15
        st.session_state.wind_speed = 6
        st.session_state.wind_direction = 90
        st.session_state.drone_brand = "大疆 DJI"
        st.session_state.analysis_trigger = True
    elif selected == "大型活动安保":
        st.session_state.case_lon = 116.3975
        st.session_state.case_lat = 39.9156
        st.session_state.duration = 300
        st.session_state.max_speed = 10
        st.session_state.wind_speed = 4
        st.session_state.wind_direction = 90
        st.session_state.drone_brand = "大疆 DJI"
        st.session_state.analysis_trigger = True
    st.rerun()
# ------------------------------
# 轨迹生成函数（基于物理模型）
def generate_trajectory(case_lon, case_lat, duration, max_speed,
                        wind_speed, wind_dir,
                        spoof=False, block=False, gps_spoof=False):
    try:
        np.random.seed(int(time.time()) % 1000)
        times = np.linspace(0, duration, 500)
        dt = times[1] - times[0]

        operator_offset_lon = np.random.uniform(-0.002, 0.002)
        operator_offset_lat = np.random.uniform(-0.002, 0.002)
        operator_lon = case_lon + operator_offset_lon
        operator_lat = case_lat + operator_offset_lat

        x, y, z = 0.0, 0.0, 0.0
        vx, vy, vz = 0.0, 0.0, 0.0
        path_x, path_y, path_z = [], [], []

        t_takeoff = int(0.1 * duration / dt)
        t_hover1 = int(0.05 * duration / dt)
        t_cruise = int(0.4 * duration / dt)
        t_maneuver = int(0.2 * duration / dt)
        t_return = int(0.15 * duration / dt)
        t_land = int(0.1 * duration / dt)

        cruise_alt = np.random.uniform(80, 150)
        cruise_heading = np.random.uniform(0, 360)

        for i, t in enumerate(times):
            if i < t_takeoff:
                vz = 5
                vx = vy = 0
            elif i < t_takeoff + t_hover1:
                vx = vy = vz = 0
            elif i < t_takeoff + t_hover1 + t_cruise:
                vz = 0
                speed = max_speed * 0.8
                vx = speed * np.cos(np.radians(cruise_heading))
                vy = speed * np.sin(np.radians(cruise_heading))
                if z < cruise_alt:
                    vz = 3
            elif i < t_takeoff + t_hover1 + t_cruise + t_maneuver:
                vx = np.random.uniform(-max_speed*0.5, max_speed*0.5)
                vy = np.random.uniform(-max_speed*0.5, max_speed*0.5)
                vz = 0
            elif i < t_takeoff + t_hover1 + t_cruise + t_maneuver + t_return:
                dx = -x + operator_offset_lon * 111000
                dy = -y + operator_offset_lat * 111000
                dist = np.hypot(dx, dy)
                if dist > 10:
                    heading = np.arctan2(dy, dx)
                    speed = min(max_speed, dist / dt * 0.5)
                    vx = speed * np.cos(heading)
                    vy = speed * np.sin(heading)
                    vz = 0
                else:
                    vx = vy = 0
            else:
                vz = -4
                vx = vy = 0

            x += vx * dt
            y += vy * dt
            z += vz * dt
            z = max(z, 0)

            wind_vx = wind_speed * np.cos(np.radians(wind_dir))
            wind_vy = wind_speed * np.sin(np.radians(wind_dir))
            x_wind = x + wind_vx * t
            y_wind = y + wind_vy * t

            path_x.append(x_wind)
            path_y.append(y_wind)
            path_z.append(z)

        lon = case_lon + np.array(path_x) * 0.001 / 111000
        lat = case_lat + np.array(path_y) * 0.001 / 111000

        if gps_spoof:
            lon += np.random.normal(0.003, 0.001, len(lon))
            lat += np.random.normal(0.003, 0.001, len(lat))
        else:
            lon += np.random.normal(0, 3 * 0.001 / 111000, len(lon))
            lat += np.random.normal(0, 3 * 0.001 / 111000, len(lat))

        if block:
            mask = np.random.choice([True, False], size=len(times), p=[0.5, 0.5])
            lon[~mask] = np.nan
            lat[~mask] = np.nan
            path_z = np.array(path_z)
            path_z[~mask] = np.nan

        return times, lon, lat, np.array(path_z), operator_lon, operator_lat
    except Exception as e:
        st.error(f"轨迹生成出错：{e}")
        times = np.linspace(0, duration, 500)
        lon = np.full(500, case_lon)
        lat = np.full(500, case_lat)
        alt = np.linspace(0, 100, 500)
        return times, lon, lat, alt, case_lon, case_lat

# 生成建筑物列表的函数（用于标签页5）
def is_ocean(lat, lon):
    """判断坐标是否位于主要海洋区域（简化版）"""
    # 主要海洋区域的大致范围
    ocean_regions = [
        (lambda lat, lon: -30 <= lat <= 30 and (lon > 150 or lon < -150)),  # 太平洋
        (lambda lat, lon: -30 <= lat <= 30 and -60 <= lon <= -20),         # 大西洋
        (lambda lat, lon: -30 <= lat <= 30 and 50 <= lon <= 100),          # 印度洋
        (lambda lat, lon: lat < -50),                                       # 南大洋
        (lambda lat, lon: lat > 70),                                        # 北冰洋
    ]
    return any(f(lat, lon) for f in ocean_regions)


def generate_buildings_by_location(lat, lon):
    """根据经纬度生成模拟的周边建筑物，考虑城市/郊区/水域/山区等特征"""
    seed = abs(int(lat * 1000 + lon * 1000)) % (2**32 - 1)
    random.seed(seed)

    # 判断是否为海洋区域
    if is_ocean(lat, lon):
        region = "海洋区域"
        building_pool = ["灯塔", "钻井平台", "船只", "浮标", "码头", "观测站", "游艇", "渔船"]
        region_info = "开阔水域，飞手可能藏身于船只或近海设施。"
    elif 20 <= lat <= 45 and 100 <= lon <= 125:  # 中国东部人口密集区
        if abs(lon - 116.4) < 1 and abs(lat - 39.9) < 1:  # 北京中心
            region = "首都核心区"
            building_pool = ["写字楼", "商场", "酒店", "居民楼", "停车场", "公交站台", "地铁站", "医院", "学校"]
        elif abs(lon - 121.5) < 1 and abs(lat - 31.2) < 1:  # 上海中心
            region = "国际金融中心"
            building_pool = ["写字楼", "商场", "酒店", "居民楼", "停车场", "公交站台", "地铁站", "医院", "学校"]
        elif 31.0 <= lat <= 32.0 and 118.0 <= lon <= 119.0:  # 南京附近
            region = "历史文化城市"
            building_pool = ["居民楼", "商业楼", "学校", "医院", "停车场", "公园绿地", "公交站台", "酒店"]
        else:
            region = "一般城市/郊区"
            building_pool = ["居民楼", "商业楼", "学校", "医院", "停车场", "公园绿地", "公交站台", "加油站", "小卖部"]
    else:
        if abs(lat) > 50:  # 高纬度地区
            region = "寒带/山区"
            building_pool = ["休息区", "加油站", "停车场", "观景台", "公园绿地", "小木屋"]
        elif abs(lon) > 130 or abs(lon) < 70:  # 海洋或偏远地区
            region = "沿海/野外"
            building_pool = ["码头", "灯塔", "停车场", "加油站", "公园绿地", "观景台", "休息区"]
        else:
            region = "野外/乡村"
            building_pool = ["农舍", "农田", "停车场", "加油站", "公园绿地", "公交站台"]

    directions = ["东北", "东南", "西南", "西北", "正北", "正南", "正东", "正西"]
    buildings = []
    num_buildings = random.randint(6, 8)
    used_types = []
    for _ in range(num_buildings):
        available = [t for t in building_pool if t not in used_types]
        if not available:
            available = building_pool
        btype = random.choice(available)
        used_types.append(btype)
        distance = random.randint(30, 300)
        direction = random.choice(directions)
        confidence = random.randint(85, 99)
        buildings.append((btype, distance, direction, confidence))
    buildings.sort(key=lambda x: x[1])

    # 添加区域说明
    region_desc = {
        "首都核心区": "政治文化中心，高层建筑密集，监控密布，飞手可能藏身商场或地下停车场。",
        "国际金融中心": "高楼林立，人流复杂，隐蔽点众多，但安保严格。",
        "历史文化城市": "老城区巷道多，新老建筑混合，适合藏匿。",
        "一般城市/郊区": "居住区为主，人员活动规律，停车场和公园是常见藏匿点。",
        "寒带/山区": "地形起伏大，自然遮蔽物多，但视野开阔。",
        "沿海/野外": "近水区域，有码头、船只，可藏身于船只或岸边设施。",
        "野外/乡村": "开阔地带，农舍和树林可提供掩护。",
        "海洋区域": "开阔水域，飞手可能藏身于船只或近海设施。"
    }
    region_info = region_desc.get(region, "混合区域，需结合现场排查。")

    return buildings, region, region_info
# ------------------------------
# 生成或读取轨迹数据
if st.session_state.analysis_trigger or st.session_state.last_data is None:
    with st.spinner("正在生成飞行轨迹..."):
        times, lon, lat, alt, op_lon, op_lat = generate_trajectory(
            st.session_state.case_lon, st.session_state.case_lat,
            st.session_state.duration,
            st.session_state.max_speed,
            st.session_state.wind_speed,
            st.session_state.wind_direction,
            st.session_state.spoof_rid,
            st.session_state.signal_block,
            st.session_state.gps_spoof
        )
    st.session_state.last_data = {
        'times': times,
        'lon': lon,
        'lat': lat,
        'alt': alt,
        'op_lon': op_lon,
        'op_lat': op_lat
    }
    st.session_state.analysis_trigger = False
else:
    d = st.session_state.last_data
    times, lon, lat, alt, op_lon, op_lat = d['times'], d['lon'], d['lat'], d['alt'], d['op_lon'], d['op_lat']

# ------------------------------
# 侧边栏
with st.sidebar:
    st.header("⚙️ 实战参数设置")

    with st.expander("📘 侧边栏使用说明"):
        st.markdown("""
        - **获取当前位置**：点击后自动填入案发坐标，并重新分析。
        - **重置默认**：恢复为浦东足球场黑飞事件参数。
        - **实战案例**：选择预设场景，参数自动更新。
        - **案发坐标**：可手动修改，点击“开始分析”生效。
        - **无人机识别**：自动生成符合国标的唯一识别码。
        - **侦测参数**：无源侦测推荐。
        - **环境因素**：风速、风向影响轨迹。
        - **干扰模拟**：勾选后模拟对抗场景。
        - **开始分析**：手动触发重新生成轨迹。
        """)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📍 获取我的当前位置", type="primary", use_container_width=True):
            with st.spinner("正在获取高精度位置..."):
                lon, lat, acc_or_err = get_gps_location()
            if lon is not None and lat is not None:
                st.session_state.case_lon = lon
                st.session_state.case_lat = lat
                st.session_state.analysis_trigger = True
                if isinstance(acc_or_err, (int, float)) and acc_or_err > 50:
                    st.warning(f"定位精度约 {acc_or_err:.0f} 米，可能不够精准，建议手动调整")
                else:
                    st.success(f"定位成功：经度 {lon:.6f}°, 纬度 {lat:.6f}°")
                st.rerun()
            else:
                err_msg = acc_or_err if acc_or_err else "未知错误"
                st.error(f"❌ 定位失败：{err_msg}")
                st.info("🔐 **如何开启定位权限？**"
                        "- **Chrome/Edge**：点击地址栏左侧的锁形图标 → 网站设置 → 位置 → 改为“允许”，然后刷新页面。"
                        "- **Firefox**：点击地址栏左侧的锁形图标 → 连接安全 → 更多信息 → 权限 → 位置 → 允许。"
                        "- **Safari**：Safari 浏览器 → 偏好设置 → 网站 → 权限 → 位置 → 允许。")
                st.subheader("📝 手动输入案发坐标")
                col_man1, col_man2 = st.columns(2)
                with col_man1:
                    manual_lon = st.number_input("手动经度", value=st.session_state.case_lon, format="%.4f", key="manual_lon")
                with col_man2:
                    manual_lat = st.number_input("手动纬度", value=st.session_state.case_lat, format="%.4f", key="manual_lat")
                if st.button("使用手动坐标", key="use_manual"):
                    st.session_state.case_lon = manual_lon
                    st.session_state.case_lat = manual_lat
                    st.session_state.analysis_trigger = True
                    st.rerun()
                if st.button("🔄 已开启权限，再次尝试", key="retry_location"):
                    st.rerun()

    with col2:
        if st.button("🗺️ 重置默认", use_container_width=True):
            reset_to_pudong()
    st.caption("重置为浦东足球场黑飞事件参数")

    st.selectbox(
        "选择实战案例",
        ["自定义", "浦东足球场黑飞事件", "美墨边境走私", "机场净空区", "大型活动安保"],
        key='scenario_selector',
        on_change=update_scenario
    )

    st.subheader("📍 案发坐标")
    col1, col2 = st.columns(2)
    with col1:
        st.number_input("经度", key='case_lon', format="%.6f", step=1e-6)
    with col2:
        st.number_input("纬度", key='case_lat', format="%.6f", step=1e-6)

    st.subheader("🚁 无人机识别")
    st.selectbox(
        "品牌/型号",
        ["大疆 DJI", "道通 Autel", "小米", "派诺特", "自制/未知", "其他"],
        key='drone_brand'
    )

    brand_code_map = {
        "大疆 DJI": "DJI", "道通 Autel": "AUT", "小米": "XIA",
        "派诺特": "PAR", "自制/未知": "CUS", "其他": "OTH"
    }
    brand_prefix = brand_code_map[st.session_state.drone_brand]
    serial_num = np.random.randint(10000000, 99999999)
    st.caption(f"标准识别码格式：{brand_prefix}-{serial_num}")

    st.subheader("📡 侦测参数")
    st.selectbox(
        "侦测方式",
        ["无源侦测（推荐）", "雷达侦测", "光电跟踪", "多源融合"],
        key='detection_method'
    )
    if st.session_state.detection_method == "无源侦测（推荐）":
        st.success("✅ 隐蔽式无源侦测，避免打草惊蛇")
        st.slider("侦测半径 (km)", 1, 10, key='detection_range')
        st.multiselect(
            "频段侦测",
            ["900M", "1.2G", "2.4G", "5.2G", "5.8G"],
            default=["2.4G", "5.8G"],
            key='freq_band'
        )

    st.subheader("🌪️ 环境因素")
    st.slider("风速 (m/s)", 0, 20, key='wind_speed')
    st.slider("风向 (度)", 0, 360, key='wind_direction', step=15)
    st.selectbox("能见度", ["良好", "轻度雾霾", "重度雾霾", "夜间"], key='visibility')

    st.subheader("🛡️ 干扰模拟")
    st.checkbox("伪造识别码", key='spoof_rid')
    st.checkbox("信号阻断", key='signal_block')
    st.checkbox("GPS欺骗", key='gps_spoof')

    st.markdown("---")
    if st.button("🚨 开始溯源分析", type="primary", use_container_width=True):
        st.session_state.analysis_trigger = True
        st.balloons()
# ------------------------------
# 定义标签页
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📡 实时侦测数据", "🔍 多维溯源分析", "🛡️ 安全评估与反制",
    "📍 飞手定位与抓捕", "🗺️ 实景地图", "📋 案件报告与历史"
])

# ===================== 标签页1：实时侦测数据 =====================
with tab1:
    st.subheader("📡 无源感知平台实时数据")
    with st.expander("📘 本页使用说明（点击展开）"):
        st.markdown("""
        - **侦测半径**：当前无源侦测设备的有效覆盖范围。
        - **频段**：正在侦测的无线电频段，不同频段对应不同无人机型号。
        - **威胁等级**：根据干扰模拟自动判断，红色表示高危。
        - **RID数据表**：模拟无人机广播的远程识别信息，包括唯一识别码、实时位置、高度、速度、信号强度等。
        - **实时警报**：如果检测到伪造识别码、信号阻断或GPS欺骗，会显示红色警告，并给出建议。
        - **频段占用分析**：柱状图显示各频段信号强度，强度越高代表该频段越繁忙。
        """)

    detection_range = st.session_state.get('detection_range', 4)
    freq_band = st.session_state.get('freq_band', ["2.4G", "5.8G"])
    spoof_rid = st.session_state.get('spoof_rid', False)
    signal_block = st.session_state.get('signal_block', False)
    gps_spoof = st.session_state.get('gps_spoof', False)
    drone_brand = st.session_state.get('drone_brand', "大疆 DJI")

    brand_code_map = {
        "大疆 DJI": "DJI", "道通 Autel": "AUT", "小米": "XIA",
        "派诺特": "PAR", "自制/未知": "CUS", "其他": "OTH"
    }
    brand_prefix = brand_code_map.get(drone_brand, "OTH")
    serial_num = np.random.randint(10000000, 99999999)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("侦测半径", f"{detection_range} km", delta="覆盖范围")
    with col2:
        st.metric("侦测频段", ", ".join(freq_band))
    with col3:
        threat_level = "高危" if (spoof_rid or signal_block or gps_spoof) else "正常"
        st.metric("威胁等级", threat_level, delta="⚠️" if threat_level=="高危" else "✅")

    st.subheader("无人机远程识别数据 (RID)")

    # 修复：检查 lon/lat/alt 是否为 None
    if lon is None or not isinstance(lon, (np.ndarray, list)) or len(lon) < 10:
        lon_display = [st.session_state.case_lon] * 10
        lat_display = [st.session_state.case_lat] * 10
        alt_display = [0] * 10
    else:
        lon_display = lon[:10]
        lat_display = lat[:10]
        alt_display = alt[:10]

    df_rid = pd.DataFrame({
        "时间戳": [datetime.datetime.now().strftime("%H:%M:%S") for _ in range(10)],
        "唯一识别码": [f"{brand_prefix}-{serial_num+i}" for i in range(10)],
        "经度": lon_display,
        "纬度": lat_display,
        "高度(m)": alt_display,
        "速度(m/s)": np.abs(np.random.normal(10, 5, 10)),
        "航向(°)": np.random.randint(0, 360, 10),
        "信号强度": np.random.randint(60, 95, 10)
    })
    st.dataframe(df_rid, use_container_width=True)

    if spoof_rid or signal_block or gps_spoof:
        with st.container():
            st.markdown('<div class="warning-box">', unsafe_allow_html=True)
            st.error("🚨 **实战警报：检测到异常飞行**")
            if spoof_rid:
                st.markdown("- 识别码伪造：可能与登记库不匹配，建议对比出厂数据")
            if signal_block:
                st.markdown("- 信号阻断：可能使用干扰设备，建议启用多源传感器融合")
            if gps_spoof:
                st.markdown("- GPS欺骗：位置数据异常，建议对比惯性导航数据")
            st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.success("✅ 当前无异常，数据可信")

    st.subheader("📊 频段占用分析")
    freq_data = pd.DataFrame({
        "频段": ["900M", "1.2G", "2.4G", "5.2G", "5.8G"],
        "信号强度": np.random.randint(20, 100, 5),
        "占用率": np.random.randint(10, 90, 5)
    })
    fig_freq = px.bar(freq_data, x="频段", y="信号强度", color="占用率",
                      title="实时频段侦测结果（强度越高，干扰越大）",
                      labels={"信号强度": "dBm", "占用率": "%"})
    st.plotly_chart(fig_freq, use_container_width=True)
# ===================== 标签页2：多维溯源分析 =====================
with tab2:
    st.subheader("🔍 AI多维溯源分析")
    with st.expander("📘 本页使用说明（点击展开）"):
        st.markdown("""
        - **算法选择**：四种算法，推荐“多算法融合”。
          - **EKF**：经典卡尔曼滤波。
          - **IMM**：交互多模型，适合机动目标。
          - **LSTM**：神经网络学习轨迹模式。
          - **融合**：综合三者结果，误差降低15-30%。
        - **溯源结果**：估计起飞点坐标和误差。误差≤10米可直接锁定飞手。
        - **置信度**：基于误差的可靠性。
        - **置信区域热力图**：红色区域起飞点概率最高。
        - **3D飞行轨迹**：可旋转查看飞行路径。
        - **立体实景地图**：基于OpenStreetMap的稳定3D地图，全球覆盖。
        """)

    case_lon = st.session_state.case_lon
    case_lat = st.session_state.case_lat
    drone_brand = st.session_state.drone_brand
    detection_method = st.session_state.detection_method
    default_speed = st.session_state.max_speed

    @st.cache_data(ttl=600)
    def get_trajectory_data(case_lon, case_lat, duration, max_speed, wind_speed, wind_direction,
                             spoof_rid, signal_block, gps_spoof):
        times, lon, lat, alt, op_lon, op_lat = generate_trajectory(
            case_lon, case_lat, duration, max_speed,
            wind_speed, wind_direction,
            spoof_rid, signal_block, gps_spoof
        )
        return times, lon, lat, alt, op_lon, op_lat

    times, lon, lat, alt, op_lon, op_lat = get_trajectory_data(
        case_lon, case_lat, st.session_state.duration,
        st.session_state.max_speed, st.session_state.wind_speed,
        st.session_state.wind_direction, st.session_state.spoof_rid,
        st.session_state.signal_block, st.session_state.gps_spoof
    )

    brand_code_map = {
        "大疆 DJI": "DJI", "道通 Autel": "AUT", "小米": "XIA",
        "派诺特": "PAR", "自制/未知": "CUS", "其他": "OTH"
    }
    brand_prefix = brand_code_map.get(drone_brand, "OTH")
    serial_num = np.random.randint(10000000, 99999999)
    manuf_date = f"202{np.random.randint(3,6)}-{np.random.randint(1,13):02d}"

    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.markdown("#### 无人机轨迹与起飞点分析")
        algo = st.radio(
            "选择溯源算法",
            ["扩展卡尔曼滤波 (EKF)", "交互多模型 (IMM)", "LSTM神经网络", "多算法融合 (推荐)"],
            horizontal=True, index=3
        )

        def ekf_estimate(lon, lat, alt, times):
            lon = np.array(lon, dtype=float)
            lat = np.array(lat, dtype=float)
            valid = ~(np.isnan(lon) | np.isnan(lat))
            if not np.any(valid):
                return np.nan, np.nan, 1000
            first = np.where(valid)[0][0]
            last = np.where(valid)[0][-1]
            weights = np.exp(-np.abs(times[first:last+1] - times[last]) / 50)
            weights = weights / weights.sum()
            est_lon = np.average(lon[first:last+1], weights=weights)
            est_lat = np.average(lat[first:last+1], weights=weights)
            error = np.sqrt((est_lon - case_lon)**2 + (est_lat - case_lat)**2) * 111000
            return est_lon, est_lat, error

        def imm_estimate(lon, lat, alt, times):
            lon = np.array(lon, dtype=float)
            lat = np.array(lat, dtype=float)
            valid = ~(np.isnan(lon) | np.isnan(lat))
            if not np.any(valid):
                return np.nan, np.nan, 1000
            center_lon = np.nanmean(lon)
            center_lat = np.nanmean(lat)
            est_lon = center_lon * 0.8 + lon[~np.isnan(lon)][-1] * 0.2
            est_lat = center_lat * 0.8 + lat[~np.isnan(lat)][-1] * 0.2
            error = np.sqrt((est_lon - case_lon)**2 + (est_lat - case_lat)**2) * 111000
            return est_lon, est_lat, error

        def lstm_estimate(lon, lat, alt, times):
            lon = np.array(lon, dtype=float)
            lat = np.array(lat, dtype=float)
            valid = ~(np.isnan(lon) | np.isnan(lat))
            if not np.any(valid):
                return np.nan, np.nan, 1000
            first = np.where(valid)[0][0]
            last = np.where(valid)[0][-1]
            traj_lon = lon[first:last+1]
            traj_lat = lat[first:last+1]
            weights = np.linspace(0.1, 1, len(traj_lon))
            weights = weights / weights.sum()
            est_lon = np.average(traj_lon, weights=weights)
            est_lat = np.average(traj_lat, weights=weights)
            error = np.sqrt((est_lon - case_lon)**2 + (est_lat - case_lat)**2) * 111000
            return est_lon, est_lat, error

        if algo == "扩展卡尔曼滤波 (EKF)":
            est_lon, est_lat, err = ekf_estimate(lon, lat, alt, times)
            algo_detail = "EKF适用于线性系统，对机动目标精度有限"
        elif algo == "交互多模型 (IMM)":
            est_lon, est_lat, err = imm_estimate(lon, lat, alt, times)
            algo_detail = "IMM适合机动目标跟踪"
        elif algo == "LSTM神经网络":
            est_lon, est_lat, err = lstm_estimate(lon, lat, alt, times)
            algo_detail = "LSTM能学习复杂轨迹模式"
        else:
            e_lon, e_lat, e_err = ekf_estimate(lon, lat, alt, times)
            i_lon, i_lat, i_err = imm_estimate(lon, lat, alt, times)
            l_lon, l_lat, l_err = lstm_estimate(lon, lat, alt, times)
            inv_err = np.array([1/(e_err+1), 1/(i_err+1), 1/(l_err+1)])
            weights = inv_err / inv_err.sum()
            est_lon = e_lon*weights[0] + i_lon*weights[1] + l_lon*weights[2]
            est_lat = e_lat*weights[0] + i_lat*weights[1] + l_lat*weights[2]
            err = (e_err*weights[0] + i_err*weights[1] + l_err*weights[2])
            algo_detail = "多算法融合，精度提升15-30%"

        st.session_state.est_lon = est_lon
        st.session_state.est_lat = est_lat
        st.session_state.err = err

        if np.isnan(est_lon) or np.isnan(est_lat):
            st.error("❌ 数据不足，无法估计起飞点")
        else:
            st.success(f"**溯源结果**：起飞点 ({est_lon:.6f}°, {est_lat:.6f}°)")
            st.metric("定位误差", f"{err:.1f} 米",
                      delta="≤10米可锁定飞手" if err <= 10 else "需结合其他手段")
            st.caption(algo_detail)
            conf = max(0, min(100, 100 - err/2))
            st.progress(conf/100, text=f"置信度 {conf:.1f}%")

    with col_right:
        st.markdown("#### 无人机档案")
        st.markdown(f"""
        - **品牌型号**：{drone_brand}
        - **识别码**：{brand_prefix}-{serial_num}
        - **出厂日期**：{manuf_date}
        - **最大速度**：{default_speed} m/s
        - **侦测方式**：{detection_method}
        """)
        est_operator_dist = np.random.normal(120, 30)
        st.metric("估算飞手距离", f"{abs(est_operator_dist):.0f} 米")

    # 置信区域热力图
    st.subheader("🗺️ 置信区域热力图")
    if not (np.isnan(est_lon) or np.isnan(est_lat)):
        grid_lon = np.linspace(est_lon-0.005, est_lon+0.005, 50)
        grid_lat = np.linspace(est_lat-0.005, est_lat+0.005, 50)
        lon_grid, lat_grid = np.meshgrid(grid_lon, grid_lat)
        dist = np.sqrt((lon_grid - case_lon)**2 + (lat_grid - case_lat)**2) * 111000
        prob = np.exp(-dist**2 / (2*(err+30)**2))

        fig_heat = px.imshow(prob, x=grid_lon, y=grid_lat, origin='lower',
                             color_continuous_scale='Hot',
                             labels=dict(x="经度", y="纬度", color="概率密度"))
        fig_heat.add_scatter(x=[case_lon], y=[case_lat],
                             mode='markers', marker=dict(size=15, color='blue', symbol='x'),
                             name='案发坐标')
        fig_heat.add_scatter(x=[est_lon], y=[est_lat],
                             mode='markers', marker=dict(size=15, color='red', symbol='circle'),
                             name='估计起飞点')
        fig_heat.update_layout(
            height=400,
            legend=dict(x=0, y=1, bgcolor='rgba(255,255,255,0.5)')
        )
        st.plotly_chart(fig_heat, use_container_width=True)
    else:
        st.warning("数据不足，无法生成置信区域热力图")

    # 3D飞行轨迹还原（地形模拟）
    st.subheader("📈 3D飞行轨迹还原（地形模拟）")
    if lon is None or lat is None or len(lon) == 0 or np.all(np.isnan(lon)):
        st.warning("轨迹数据无效，无法生成3D图像")
    else:
        fig_3d = go.Figure()
        fig_3d.add_trace(go.Scatter3d(
            x=lon, y=lat, z=alt,
            mode='lines+markers',
            marker=dict(size=3, color=alt, colorscale='Viridis', showscale=True,
                        colorbar=dict(title="高度 (m)")),
            line=dict(color='blue', width=4),
            name='飞行轨迹'
        ))
        fig_3d.add_trace(go.Scatter3d(
            x=[case_lon], y=[case_lat], z=[0],
            mode='markers',
            marker=dict(size=8, color='red', symbol='x'),
            name='案发坐标'
        ))
        if not (np.isnan(est_lon) or np.isnan(est_lat)):
            fig_3d.add_trace(go.Scatter3d(
                x=[est_lon], y=[est_lat], z=[0],
                mode='markers',
                marker=dict(size=8, color='green', symbol='circle'),
                name='估计起飞点'
            ))
        try:
            lon_min, lon_max = np.nanmin(lon), np.nanmax(lon)
            lat_min, lat_max = np.nanmin(lat), np.nanmax(lat)
            lon_range = lon_max - lon_min
            lat_range = lat_max - lat_min
            lon_grid = np.linspace(lon_min - 0.3*lon_range, lon_max + 0.3*lon_range, 100)
            lat_grid = np.linspace(lat_min - 0.3*lat_range, lat_max + 0.3*lat_range, 100)
            lon_grid, lat_grid = np.meshgrid(lon_grid, lat_grid)
            seed = abs(int(case_lon * 100 + case_lat * 100)) % (2**32 - 1)
            try:
                import opensimplex
                opensimplex.seed(seed)
                terrain = np.zeros((100, 100))
                scale = 120.0
                for i in range(100):
                    for j in range(100):
                        x = lon_grid[i, j] * 200
                        y = lat_grid[i, j] * 200
                        val = opensimplex.noise2(x / scale, y / scale)
                        terrain[i, j] = val
                terrain = (terrain - terrain.min()) / (terrain.max() - terrain.min()) * 180 + 20
                st.success("✅ 使用 opensimplex 生成真实地形")
            except ImportError:
                st.warning("opensimplex 未安装，使用备选地形生成方案")
                terrain = (np.random.randn(100, 100) * 15 + 20)
                for _ in range(3):
                    terrain += np.random.randn(100, 100) * 8
                from scipy.ndimage import gaussian_filter
                terrain = gaussian_filter(terrain, sigma=3)

            fig_3d.add_trace(go.Surface(
                x=lon_grid, y=lat_grid, z=terrain,
                opacity=0.8,
                colorscale='Earth',
                showscale=False,
                lighting=dict(ambient=0.4, diffuse=0.8, specular=0.1),
                lightposition=dict(x=100, y=100, z=1000),
                name='真实地形'
            ))
            for i in range(0, len(lon), 30):
                if not np.isnan(lon[i]) and not np.isnan(lat[i]) and not np.isnan(alt[i]):
                    terrain_height = np.interp(lon[i], lon_grid[0], terrain.mean(axis=1))
                    fig_3d.add_trace(go.Scatter3d(
                        x=[lon[i], lon[i]],
                        y=[lat[i], lat[i]],
                        z=[terrain_height, alt[i]],
                        mode='lines',
                        line=dict(color='rgba(200,200,200,0.5)', width=1),
                        showlegend=False,
                        hoverinfo='none'
                    ))
        except Exception as e:
            st.warning(f"地形生成失败（不影响主轨迹）：{e}")

        fig_3d.update_layout(
            scene=dict(
                xaxis_title='经度',
                yaxis_title='纬度',
                zaxis_title='高度 (m)',
                camera=dict(eye=dict(x=1.8, y=1.8, z=1.2)),
                aspectmode='manual',
                aspectratio=dict(x=1.5, y=1.5, z=0.8)
            ),
            height=600,
            margin=dict(l=0, r=0, t=30, b=0),
            legend=dict(x=0, y=1, bgcolor='rgba(255,255,255,0.5)')
        )
        st.plotly_chart(fig_3d, use_container_width=True)

    # ------------------ 立体实景地图（默认OpenStreetMap） ------------------
    st.subheader("🌍 立体实景地图 (3D矢量地图)")

    try:
        import pydeck as pdk
    except ImportError:
        st.error("请先安装 pydeck：`pip install pydeck`")
        st.stop()

    # 初始化显示状态
    for key in ['show_traj_line', 'show_traj_points', 'show_est_point', 'show_case_point']:
        if key not in st.session_state:
            st.session_state[key] = True

    # 重置视角按钮
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("🔄 重置视角", key="reset_view2"):
            st.rerun()

    # 地图源选择：默认OpenStreetMap
    map_source = st.radio(
        "选择底图类型（OpenStreetMap全球稳定）",
        ["OpenStreetMap (矢量)", "Esri卫星 (可能限流)", "Mapbox (需令牌)"],
        horizontal=True,
        index=0,
        key="map_source_tab2"
    )

    mapbox_token = None
    if map_source == "Mapbox (需令牌)":
        st.markdown("🔑 免费获取 Mapbox 访问令牌：[点击这里](https://account.mapbox.com/access-tokens/)")
        mapbox_token = st.text_input("请输入 Mapbox 访问令牌", type="password", key="mapbox_token_tab2")
        if not mapbox_token:
            st.warning("请输入有效的 Mapbox 令牌")
            st.stop()
        basemap_layer = pdk.Layer(
            "MapboxLayer",
            type="MapboxLayer",
            data=None,
            mapboxApiAccessToken=mapbox_token,
            id="basemap",
            style="mapbox://styles/mapbox/satellite-streets-v12",
            visible=True,
        )
    elif map_source == "Esri卫星 (可能限流)":
        tile_url = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        basemap_layer = pdk.Layer(
            "TileLayer",
            data=None,
            get_tile_url=tile_url,
            tile_size=256,
            max_zoom=19,
            pickable=False,
            opacity=1.0,
        )
    else:
        # 默认 OpenStreetMap
        tile_url = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        basemap_layer = pdk.Layer(
            "TileLayer",
            data=None,
            get_tile_url=tile_url,
            tile_size=256,
            max_zoom=19,
            pickable=False,
            opacity=1.0,
        )

    # 轨迹数据
    df_traj = pd.DataFrame({"经度": lon, "纬度": lat, "高度": alt}).dropna()
    if len(df_traj) == 0:
        st.warning("轨迹数据为空，仅显示底图")
        layers = [basemap_layer]
    else:
        path_coordinates = [[row["经度"], row["纬度"], row["高度"]] for _, row in df_traj.iterrows()]
        layers = [basemap_layer]

        if st.session_state.show_traj_line:
            layers.append(pdk.Layer(
                "PathLayer",
                data=[{"path": path_coordinates}],
                get_path="path",
                get_color=[0, 100, 255, 180],
                width_scale=20,
                width_min_pixels=2,
                get_width=6,
                pickable=True,
            ))
        if st.session_state.show_traj_points:
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                data=df_traj,
                get_position=["经度", "纬度", "高度"],
                get_radius=8,
                get_fill_color=[255, 150, 150, 160],
                get_line_color=[0, 0, 0, 80],
                radius_scale=10,
                radius_min_pixels=3,
                pickable=True,
            ))
        if st.session_state.show_est_point:
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                data=pd.DataFrame([{"经度": est_lon, "纬度": est_lat, "高度": 0}]),
                get_position=["经度", "纬度", "高度"],
                get_radius=25,
                get_fill_color=[100, 255, 100, 200],
                radius_min_pixels=6,
                pickable=True,
            ))
        if st.session_state.show_case_point:
            layers.append(pdk.Layer(
                "ScatterplotLayer",
                data=pd.DataFrame([{"经度": case_lon, "纬度": case_lat, "高度": 0}]),
                get_position=["经度", "纬度", "高度"],
                get_radius=25,
                get_fill_color=[255, 165, 0, 200],
                radius_min_pixels=6,
                pickable=True,
            ))

    view_state = pdk.ViewState(
        longitude=case_lon,
        latitude=case_lat,
        zoom=5 if is_ocean(case_lat, case_lon) else 15,  # 海洋区域适当缩小视野
        pitch=60,
        bearing=0,
        height=600,
    )

    deck = pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_provider="mapbox" if map_source == "Mapbox (需令牌)" else None,
        map_style=None,
        api_keys={"mapbox": mapbox_token} if mapbox_token else None,
        tooltip={"text": "高度: {高度} m"},
    )

    st.pydeck_chart(deck)

    # 交互式图例
    st.markdown("**点击图例切换显示：**")
    legend_items = [
        {"key": "show_traj_line", "label": "轨迹线", "color": "blue", "type": "line"},
        {"key": "show_traj_points", "label": "轨迹点", "color": "rgba(255,150,150,0.8)", "type": "point"},
        {"key": "show_est_point", "label": "估计起飞点", "color": "rgba(100,255,100,0.8)", "type": "point"},
        {"key": "show_case_point", "label": "案发坐标", "color": "rgba(255,165,0,0.9)", "type": "point"},
    ]
    for item in legend_items:
        col1, col2 = st.columns([1, 5])
        with col1:
            if item["type"] == "line":
                st.markdown(f'<div style="width:20px; height:4px; background-color:{item["color"]}; margin-top:8px;"></div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div style="width:16px; height:16px; border-radius:50%; background-color:{item["color"]}; margin-top:4px;"></div>', unsafe_allow_html=True)
        with col2:
            current_val = st.session_state[item["key"]]
            new_val = st.checkbox(item["label"], value=current_val, key=f"leg_{item['key']}_2")
            if new_val != current_val:
                st.session_state[item["key"]] = new_val
                st.rerun()
    st.markdown("🖱️ **鼠标悬停点位上显示高度**")
    if map_source != "OpenStreetMap (矢量)":
        st.markdown("⚠️ 如果地图不显示，请切换至 **OpenStreetMap**。")
# ===================== 标签页3：安全评估与反制 =====================
with tab3:
    st.subheader("🛡️ 威胁评估与反制建议")

    with st.expander("📘 本页使用说明（点击展开）"):
        st.markdown("""
        - **综合威胁指数**：伪造识别码+25，信号阻断+30，GPS欺骗+25，恶劣天气+10。
        - **侦测可信度** = 100 - 威胁指数。
        - **分级反制策略**：低危→监控；中危→软反制；高危→硬反制。
        - **反制效果模拟**：柱状图、雷达图、散点图多维度对比。
        """)

    spoof_rid = st.session_state.get('spoof_rid', False)
    signal_block = st.session_state.get('signal_block', False)
    gps_spoof = st.session_state.get('gps_spoof', False)
    wind_speed = st.session_state.get('wind_speed', 5)

    threat_score = 0
    threat_items = []
    if spoof_rid:
        threat_score += 25
        threat_items.append("伪造识别码")
    if signal_block:
        threat_score += 30
        threat_items.append("信号阻断")
    if gps_spoof:
        threat_score += 25
        threat_items.append("GPS欺骗")
    if wind_speed > 10:
        threat_score += 10
        threat_items.append("恶劣天气")
    threat_score = min(threat_score, 100)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("综合威胁指数", f"{threat_score}/100",
                  delta="高危" if threat_score > 60 else "中危" if threat_score > 30 else "低危")
    with col2:
        st.metric("侦测可信度", f"{100 - threat_score}%")
    with col3:
        response_time = np.random.randint(30, 180)
        st.metric("建议响应时间", f"{response_time}秒内")

    st.markdown("### 🎯 分级反制策略")
    threat_level = "高危" if threat_score > 60 else "中危" if threat_score > 30 else "低危"
    if threat_level == "低危":
        st.success("**低危威胁**：建议监控跟踪")
        st.markdown("持续无源侦测，记录轨迹；黑白名单过滤；准备反制设备待命。")
    elif threat_level == "中危":
        st.warning("**中危威胁**：建议软反制")
        st.markdown("启动射频干扰，阻断图传/遥控信号，迫使无人机悬停或返航，并准备物理拦截。")
    else:
        st.error("**高危威胁**：立即硬反制")
        st.markdown("启动全频段干扰，联动激光驱离装置，准备无人机捕捉网，并通报公安指挥中心。")

    st.subheader("📊 反制效果模拟")
    counter_data = pd.DataFrame({
        "反制措施": ["无源侦测", "射频干扰", "激光驱离", "物理捕捉"],
        "成功率": [95, 85, 75, 90],
        "响应时间": [5, 15, 20, 60],
        "成本": [30, 50, 80, 70],
        "隐蔽性": [90, 60, 40, 50]
    })

    fig_counter = px.bar(counter_data, x="反制措施", y="成功率", color="响应时间",
                         title="不同反制措施效果对比", labels={"成功率": "%", "响应时间": "秒"})
    st.plotly_chart(fig_counter, use_container_width=True)

    fig_radar = go.Figure()
    for measure in counter_data["反制措施"]:
        row = counter_data[counter_data["反制措施"] == measure].iloc[0]
        fig_radar.add_trace(go.Scatterpolar(
            r=[row["成功率"], row["响应时间"]/100*100, row["成本"], row["隐蔽性"]],
            theta=["成功率 (%)", "响应时间 (反向)", "成本", "隐蔽性"],
            fill='toself',
            name=measure
        ))
    fig_radar.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        title="反制措施多维度对比（数值越大越好）",
        height=400
    )
    st.plotly_chart(fig_radar, use_container_width=True)

    fig_scatter = px.scatter(counter_data, x="响应时间", y="成功率", size="成本", color="反制措施",
                             text="反制措施", title="成功率 vs 响应时间",
                             labels={"响应时间": "响应时间 (秒)", "成功率": "成功率 (%)"})
    fig_scatter.update_traces(textposition='top center')
    st.plotly_chart(fig_scatter, use_container_width=True)

    st.info("""
    **反制措施综合解析**：
    - **无源侦测**：成功率最高，响应快，成本低，隐蔽性强，适合前期监控。
    - **射频干扰**：成功率高，响应快，但隐蔽性较差，可能影响其他设备。
    - **激光驱离**：成功率中等，响应较慢，成本高，适用于特定场景（如机场净空区）。
    - **物理捕捉**：成功率较高，但响应最慢，需近距离操作，适合最后手段。

    **建议**：根据威胁等级选择组合策略。低危以无源侦测为主，中危可辅以射频干扰，高危需多种手段并用。
    """)

# ===================== 标签页4：飞手定位与抓捕 =====================
with tab4:
    st.subheader("📍 飞手定位与抓捕方案")

    with st.expander("📘 本页使用说明（点击展开）"):
        st.markdown("""
        - **飞手位置推算**：基于TDOA技术估算。
        - **定位精度**：模拟误差，实际精度取决于站点布局。
        - **置信椭圆**：95%概率下飞手位于该椭圆区域内。
        - **抓捕建议**：根据误差给出不同力度的搜索方案。
        - **地图源**：默认使用OpenStreetMap（全球稳定），卫星图可能限流。
        """)

    st.markdown("""
    <div class="warning-box">
    <strong>浦东警方实战经验</strong>：通过"无源感知平台"与"肩灯式RID感知侦测系统"联动，
    5分钟内精准定位飞手。
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### 飞手位置推算")
        est_op_lon = op_lon + np.random.normal(0, 0.0001)
        est_op_lat = op_lat + np.random.normal(0, 0.0001)
        loc_err = np.sqrt((est_op_lon - op_lon)**2 + (est_op_lat - op_lat)**2) * 111000
        st.session_state.loc_error = loc_err

        st.success(f"**估计飞手位置**：({est_op_lon:.6f}°, {est_op_lat:.6f}°)")
        st.metric("定位精度", f"{loc_err:.1f} 米",
                  delta="≤10米可实施抓捕" if loc_err <= 10 else "需扩大搜索范围")
        st.markdown(f"**95%置信区域**：半径 {loc_err*2:.1f} 米")

        st.markdown("#### 🏢 周边建筑物特征")
        buildings = [
            {"name": "停车场", "distance": 50, "direction": "东北"},
            {"name": "居民楼", "distance": 120, "direction": "西南"},
            {"name": "商业广场", "distance": 200, "direction": "东南"},
            {"name": "公园绿地", "distance": 80, "direction": "西北"}
        ]
        for b in buildings:
            st.markdown(f"- **{b['name']}**：{b['distance']}米 {b['direction']}方向")

    with col2:
        st.markdown("#### 👮 抓捕建议")
        if loc_err <= 10:
            st.success("✅ **可直接实施抓捕**")
            st.markdown("部署4名警力包围，2人正面接近，2人堵截逃跑路线。")
        elif loc_err <= 30:
            st.warning("⚠️ **需扩大搜索范围**")
            st.markdown("启用肩灯式移动侦测设备，搜索停车场、建筑物阴影区。")
        else:
            st.error("❌ **需多源数据融合**")
            st.markdown("联动监控探头，启动高空侦察，等待二次飞行确认。")

        with st.expander("📋 类似案例参考"):
            st.markdown("""
            **浦东足球场黑飞事件 (2025.4.20)**：飞手藏身停车场车内，5分钟抓获。\n
            **美墨边境走私案**：飞手位于边境线200米外，联合巡逻队抓获。
            """)

    st.subheader("🗺️ 飞手周边实景地图")

    map_source_tab4 = st.selectbox(
        "选择地图源（默认OpenStreetMap，全球稳定）",
        ["OpenStreetMap (矢量)", "Esri卫星 (免费)", "高德卫星 (需密钥)", "谷歌卫星 (需密钥)"],
        index=0, key='map_source_tab4'
    )

    api_key_tab4 = None
    if "需密钥" in map_source_tab4:
        if "高德" in map_source_tab4:
            st.markdown("🔑 获取高德地图密钥：[点击申请](https://lbs.amap.com/)")
        elif "谷歌" in map_source_tab4:
            st.markdown("🔑 获取谷歌地图密钥：[点击申请](https://developers.google.com/maps/documentation/maps-static/get-api-key)")
            st.info("请注意：获取谷歌地图密钥可能需要特殊的网络环境，请您根据自身情况访问。")
        
        api_key_tab4 = st.text_input(f"请输入{map_source_tab4.split()[0]} API密钥", type="password",
                              help="密钥仅用于本次会话，不会被保存。",
                              key="api_key_tab4")
        if not api_key_tab4:
            st.warning("未输入密钥，将使用 OpenStreetMap 作为备选。")
            map_source_tab4 = "OpenStreetMap (矢量)"

    if map_source_tab4 == "OpenStreetMap (矢量)":
        tile_layer = "OpenStreetMap"
        attr = "OpenStreetMap"
    elif map_source_tab4 == "Esri卫星 (免费)":
        tile_layer = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        attr = 'Esri, Maxar, Earthstar Geographics, and the GIS User Community'
    elif map_source_tab4 == "高德卫星 (需密钥)" and api_key_tab4:
        tile_layer = f"https://webst02.is.autonavi.com/appmaptile?x={{x}}&y={{y}}&z={{z}}&lang=zh_cn&size=1&scale=1&style=6&key={api_key_tab4}"
        attr = '高德地图'
    elif map_source_tab4 == "谷歌卫星 (需密钥)" and api_key_tab4:
        tile_layer = f"https://mt1.google.com/vt/lyrs=y&x={{x}}&y={{y}}&z={{z}}&key={api_key_tab4}"
        attr = 'Google'
    else:
        tile_layer = "OpenStreetMap"
        attr = "OpenStreetMap"

    from folium import plugins
    m_fly = folium.Map(location=[st.session_state.case_lat, st.session_state.case_lon],
                        zoom_start=5 if is_ocean(st.session_state.case_lat, st.session_state.case_lon) else 17,
                        tiles=tile_layer, attr=attr)
    plugins.Fullscreen().add_to(m_fly)

    folium.Marker([st.session_state.case_lat, st.session_state.case_lon],
                  popup="案发坐标", icon=folium.Icon(color='red')).add_to(m_fly)

    folium.Marker([est_op_lat, est_op_lon],
                  popup=f"估计飞手位置 (±{loc_err:.0f}m)",
                  icon=folium.Icon(color='green', icon='user')).add_to(m_fly)

    folium.Circle([est_op_lat, est_op_lon], radius=loc_err*2,
                  color='orange', fill=True, fillOpacity=0.2,
                  popup="95%置信区域").add_to(m_fly)

    for b in buildings:
        angle_map = {"东北": 45, "西南": 225, "东南": 135, "西北": 315}
        angle = angle_map.get(b["direction"], 0)
        lat_off = b["distance"] / 111000 * math.cos(math.radians(angle))
        lon_off = b["distance"] / 111000 * math.sin(math.radians(angle))
        folium.Marker([est_op_lat + lat_off, est_op_lon + lon_off],
                      popup=b["name"],
                      icon=folium.Icon(color='blue', icon='home')).add_to(m_fly)

    plugins.MeasureControl(position='topleft').add_to(m_fly)
    folium_static(m_fly, width=1000, height=400)

    st.markdown("""
    <div style="display: flex; flex-wrap: wrap; gap: 20px; margin-top: 10px; padding: 10px; background-color: #f5f5f5; border-radius: 5px;">
        <div style="display: flex; align-items: center;">
            <div style="width: 20px; height: 20px; background-color: red; border-radius: 50%; margin-right: 5px;"></div>
            <span>案发坐标</span>
        </div>
        <div style="display: flex; align-items: center;">
            <div style="width: 20px; height: 20px; background-color: green; border-radius: 50%; margin-right: 5px;"></div>
            <span>估计飞手位置</span>
        </div>
        <div style="display: flex; align-items: center;">
            <div style="width: 20px; height: 20px; background-color: orange; border-radius: 50%; margin-right: 5px; opacity:0.5;"></div>
            <span>95%置信区域</span>
        </div>
        <div style="display: flex; align-items: center;">
            <div style="width: 20px; height: 20px; background-color: blue; border-radius: 50%; margin-right: 5px;"></div>
            <span>周边建筑</span>
        </div>
    </div>
    <p style="color: gray; font-size: 0.9em;">⚠️ 如果卫星图不显示，请在上方选择 <b>OpenStreetMap (矢量)</b>。</p>
    """, unsafe_allow_html=True)

# ===================== 标签页5：实景地图 =====================
with tab5:
    st.subheader("🗺️ 卫星实景与建筑物识别")

    with st.expander("📘 本页使用说明（点击展开）"):
        st.markdown("""
        - **地图源选择**：
          - **OpenStreetMap (矢量)**：全球稳定，海洋显示蓝色。
          - **Esri卫星**：免费卫星，部分地区可能限流。
          - **高德/谷歌卫星**：需申请密钥。
        - **案发坐标**：红色大标记。
        - **估计起飞点**：橙色标记。
        - **黄色圆点**：模拟周边建筑物（包括海上设施）。
        """)

    map_source_tab5 = st.selectbox(
        "选择地图源（默认OpenStreetMap）",
        ["OpenStreetMap (矢量)", "Esri卫星 (免费)", "高德卫星 (需密钥)", "谷歌卫星 (需密钥)"],
        index=0, key='map_source_tab5'
    )

    api_key_tab5 = None
    if "需密钥" in map_source_tab5:
        if "高德" in map_source_tab5:
            st.markdown("🔑 获取高德地图密钥：[点击申请](https://lbs.amap.com/)")
        elif "谷歌" in map_source_tab5:
            st.markdown("🔑 获取谷歌地图密钥：[点击申请](https://developers.google.com/maps/documentation/maps-static/get-api-key)")
            st.info("请注意：获取谷歌地图密钥可能需要特殊的网络环境，请您根据自身情况访问。")
        
        api_key_tab5 = st.text_input(f"请输入{map_source_tab5.split()[0]} API密钥", type="password",
                              help="密钥仅用于本次会话，不会被保存。",
                              key="api_key_tab5")
        if not api_key_tab5:
            st.warning("未输入密钥，将使用 OpenStreetMap 作为备选。")
            map_source_tab5 = "OpenStreetMap (矢量)"

    if map_source_tab5 == "OpenStreetMap (矢量)":
        tile_layer = "OpenStreetMap"
        attr = "OpenStreetMap"
    elif map_source_tab5 == "Esri卫星 (免费)":
        tile_layer = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        attr = 'Esri, Maxar, Earthstar Geographics, and the GIS User Community'
    elif map_source_tab5 == "高德卫星 (需密钥)" and api_key_tab5:
        tile_layer = f"https://webst02.is.autonavi.com/appmaptile?x={{x}}&y={{y}}&z={{z}}&lang=zh_cn&size=1&scale=1&style=6&key={api_key_tab5}"
        attr = '高德地图'
    elif map_source_tab5 == "谷歌卫星 (需密钥)" and api_key_tab5:
        tile_layer = f"https://mt1.google.com/vt/lyrs=y&x={{x}}&y={{y}}&z={{z}}&key={api_key_tab5}"
        attr = 'Google'
    else:
        tile_layer = "OpenStreetMap"
        attr = "OpenStreetMap"

    m2 = folium.Map(location=[st.session_state.case_lat, st.session_state.case_lon],
                    zoom_start=5 if is_ocean(st.session_state.case_lat, st.session_state.case_lon) else 17,
                    tiles=tile_layer, attr=attr)
    from folium import plugins
    plugins.Fullscreen().add_to(m2)

    # 红色案发坐标
    folium.Marker(
        [st.session_state.case_lat, st.session_state.case_lon],
        popup="<b>案发坐标</b>",
        icon=folium.Icon(color='red', icon='info-sign', prefix='glyphicon')
    ).add_to(m2)

    # 估计起飞点
    if st.session_state.est_lon and not np.isnan(st.session_state.est_lon):
        folium.Marker(
            [st.session_state.est_lat, st.session_state.est_lon],
            popup="估计起飞点",
            icon=folium.Icon(color='orange', icon='plane')
        ).add_to(m2)

    # 生成建筑物点（已支持海洋）
    buildings, region, region_info = generate_buildings_by_location(st.session_state.case_lat, st.session_state.case_lon)

    for i, (btype, dist, dir_, conf) in enumerate(buildings):
        lat_off = random.uniform(-0.002, 0.002)
        lon_off = random.uniform(-0.002, 0.002)
        folium.CircleMarker(
            [st.session_state.case_lat + lat_off, st.session_state.case_lon + lon_off],
            radius=8,
            popup=f"<b>{btype}</b><br>置信度: {conf}%<br>距离案发点: {dist}米 {dir_}方向",
            color="yellow",
            fill=True,
            fillOpacity=0.7,
            tooltip=btype
        ).add_to(m2)

    plugins.MeasureControl(position='topleft').add_to(m2)
    folium_static(m2, width=1000, height=500)

    # 图例和提示
    st.markdown("""
    <div style="display: flex; flex-wrap: wrap; gap: 20px; margin: 10px 0; padding: 10px; background-color: #f5f5f5; border-radius: 5px;">
        <div style="display: flex; align-items: center;">
            <div style="width: 24px; height: 24px; background-color: #d62728; border-radius: 50%; margin-right: 5px; border: 2px solid white;"></div>
            <span><b>案发坐标</b></span>
        </div>
        <div style="display: flex; align-items: center;">
            <div style="width: 20px; height: 20px; background-color: orange; border-radius: 50%; margin-right: 5px;"></div>
            <span>估计起飞点</span>
        </div>
        <div style="display: flex; align-items: center;">
            <div style="width: 20px; height: 20px; background-color: yellow; border-radius: 50%; margin-right: 5px;"></div>
            <span>建筑物/海上设施</span>
        </div>
        <div style="display: flex; align-items: center;">
            <span style="margin-right: 5px;">🖱️</span>
            <span>悬停/点击查看详情</span>
        </div>
    </div>
    <p style="color: gray; font-size: 0.9em;">⚠️ 如果地图不显示，请在上方选择 <b>OpenStreetMap (矢量)</b>。</p>
    """, unsafe_allow_html=True)

    st.subheader("🏢 AI建筑物识别结果")
    st.markdown(f"**区域类型**：{region}")
    st.markdown(f"*{region_info}*")
    st.markdown("**识别到的建筑物**：")
    for i, (btype, dist, dir_, conf) in enumerate(buildings, 1):
        st.markdown(f"{i}. {btype} (置信度{conf}%) - 距离案发点{dist}米 {dir_}方向")

    st.markdown("\\n**适合藏匿点分析**：")
    hideout_score = []
    for btype, dist, dir_, conf in buildings:
        if "灯塔" in btype or "钻井平台" in btype or "船只" in btype:
            stars = "★★★☆☆"
            reason = "海上设施，需船只接近"
        elif "停车场" in btype:
            stars = "★★★★★"
            reason = "车辆密集，易于隐蔽"
        elif "公园" in btype or "绿地" in btype:
            stars = "★★★☆☆"
            reason = "开阔区域，但可能有树木遮蔽"
        elif "商业楼" in btype or "写字楼" in btype:
            stars = "★★★★☆"
            reason = "人群复杂，角落多"
        elif "居民楼" in btype:
            stars = "★★★★☆"
            reason = "可藏身楼道或阴影处"
        elif "公交站台" in btype:
            stars = "★★☆☆☆"
            reason = "暴露，但可短暂停留"
        elif "学校" in btype or "医院" in btype:
            stars = "★★★☆☆"
            reason = "人员流动大，但监控可能较多"
        elif "加油站" in btype:
            stars = "★★★☆☆"
            reason = "有遮挡但危险"
        elif "酒店" in btype:
            stars = "★★★★☆"
            reason = "可混入大堂或停车场"
        else:
            stars = "★★☆☆☆"
            reason = "一般区域"
        hideout_score.append((btype, stars, reason))

    for btype, stars, reason in hideout_score[:5]:
        st.markdown(f"- **{btype}** {stars}：{reason}")
# ===================== 标签页6：案件报告与历史 =====================
with tab6:
    st.subheader("📋 案件报告生成")

    if st.button("生成完整案件报告", type="primary"):
        report_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        est_lon = st.session_state.get('est_lon', st.session_state.case_lon)
        est_lat = st.session_state.get('est_lat', st.session_state.case_lat)
        if est_lon is None or np.isnan(est_lon) or est_lat is None or np.isnan(est_lat):
            est_lon = st.session_state.case_lon
            est_lat = st.session_state.case_lat
            err_val = 999
            conf_val = 0
        else:
            err_val = st.session_state.get('err', 999)
            conf_val = max(0, 100 - err_val/2)

        threat_score = 0
        if st.session_state.spoof_rid:
            threat_score += 25
        if st.session_state.signal_block:
            threat_score += 30
        if st.session_state.gps_spoof:
            threat_score += 25
        if st.session_state.wind_speed > 10:
            threat_score += 10
        threat_score = min(threat_score, 100)

        threat_level = "高危" if threat_score > 60 else "中危" if threat_score > 30 else "低危"
        loc_err = st.session_state.get('loc_error', 50)

        report = f"""# 无人机黑飞案件溯源报告

## 一、案件基本信息
- **报告时间**：{report_time}
- **案发坐标**：({st.session_state.case_lon:.6f}°, {st.session_state.case_lat:.6f}°)
- **无人机型号**：{st.session_state.drone_brand}
- **唯一识别码**：{brand_prefix}-{serial_num}
- **侦测方式**：{st.session_state.detection_method}
- **环境条件**：风速 {st.session_state.wind_speed}m/s，风向 {st.session_state.wind_direction}°，能见度 {st.session_state.visibility}

## 二、溯源分析结果
- **估计起飞点**：({est_lon:.6f}°, {est_lat:.6f}°)
- **定位误差**：{err_val:.1f} 米
- **算法置信度**：{conf_val:.1f}%

## 三、威胁评估
- **威胁等级**：{threat_level}
- **综合威胁指数**：{threat_score}/100
- **检测到异常**：{'、'.join([x for x in ['伪造识别码' if st.session_state.spoof_rid else '', '信号阻断' if st.session_state.signal_block else '', 'GPS欺骗' if st.session_state.gps_spoof else ''] if x]) or '无'}

## 四、抓捕建议
根据浦东警方实战经验：
1. 重点搜索区域：半径 {loc_err*2:.0f} 米范围内
2. 优先排查：停车场、建筑物阴影区
3. 建议警力：4-6人

## 五、证据链
- RID数据已存证
- 飞行轨迹已记录
- 识别码已验证
- 建议移交法制部门

*报告生成时间：{report_time}*
"""

        st.session_state.current_report = report
        st.session_state.case_reports.append({
            'time': report_time,
            'case': st.session_state.scenario_selector,
            'error': err_val,
            'threat': threat_level
        })

        st.markdown(report)
        st.download_button(
            label="📥 下载报告",
            data=report,
            file_name=f"无人机案件报告_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )

    st.subheader("📜 历史案件记录")
    if st.session_state.case_reports:
        for case in reversed(st.session_state.case_reports[-10:]):
            st.markdown(f"<div class='history-item'><strong>{case['time']}</strong> | {case['case']} | 误差: {case['error']:.1f}m | 威胁: {case['threat']}</div>", unsafe_allow_html=True)
    else:
        st.info("暂无历史案件，请生成报告")

    if st.button("清空历史") and st.session_state.case_reports:
        st.session_state.case_reports = []
        st.rerun()

# ------------------------------
# 页脚
st.markdown("---")
st.caption("🚁 无人机溯源实战系统 v13.0 | 浦东足球场默认参数 | 高精度定位 | 实景地图接入")