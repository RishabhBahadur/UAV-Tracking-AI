import streamlit as st
import cv2
import tempfile
import os
import time
from datetime import datetime
import threading

# Project imports
from tracker import UAVTracker
from ui import HUDRenderer

# Telegram & Sound imports
try:
    from telegram_alert import send_telegram_alert
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False

try:
    import winsound
    SOUND_AVAILABLE = True
except ImportError:
    SOUND_AVAILABLE = False

def play_beep():
    if SOUND_AVAILABLE:
        try:
            threading.Thread(target=winsound.Beep, args=(1200, 500), daemon=True).start()
        except Exception:
            pass

# ═════════════════════════════════════════════════════════════════
#  SIMPLE CUSTOM CSS - Clean & Professional
# ═════════════════════════════════════════════════════════════════
st.markdown("""
<style>
    /* Main title styling */
    .main-title {
        color: #00d4ff;
        text-align: center;
        padding: 1rem 0;
    }
    
    /* Metric cards */
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 1rem;
        border-radius: 10px;
        border: 1px solid #00d4ff;
        text-align: center;
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #00d4ff;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #888;
    }
    
    /* Status badge */
    .status-live {
        background-color: #00c853;
        color: white;
        padding: 5px 15px;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
    }
    
    .status-standby {
        background-color: #666;
        color: white;
        padding: 5px 15px;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
    }
</style>
""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════
#  SESSION STATE
# ═════════════════════════════════════════════════════════════════
if 'is_tracking' not in st.session_state:
    st.session_state.is_tracking = False
if 'history_data' not in st.session_state:
    st.session_state.history_data = []
if 'detection_counter' not in st.session_state:
    st.session_state.detection_counter = 0
if 'alert_sent_count' not in st.session_state:
    st.session_state.alert_sent_count = 0

# ═════════════════════════════════════════════════════════════════
#  HEADER
# ═════════════════════════════════════════════════════════════════
st.markdown('<h1 class="main-title">🚁 UAV TRACKING SYSTEM</h1>', unsafe_allow_html=True)
st.markdown('<p style="text-align: center; color: #888;">Real-Time Object Detection & Tracking</p>', unsafe_allow_html=True)

st.markdown("---")

# ═════════════════════════════════════════════════════════════════
#  SIDEBAR
# ═════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ Settings")
    st.markdown("---")
    
    # Status
    if st.session_state.is_tracking:
        st.markdown('<span class="status-live">● LIVE</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-standby">● STANDBY</span>', unsafe_allow_html=True)
    
    st.markdown("")
    
    # Settings
    conf_threshold = st.slider("Confidence Threshold", 0.1, 1.0, 0.4, 0.05)
    enable_sound = st.checkbox("Sound Alert", value=True)
    enable_telegram = st.checkbox("Telegram Alert", value=True)
    
    st.markdown("---")
    st.markdown("**📹 Input Source**")
    source_type = st.radio("", ["Upload Video", "Live Webcam"])
    
    video_path = None
    if source_type == "Upload Video":
        uploaded_file = st.file_uploader("Upload video file", type=['mp4', 'avi', 'mov'])
        if uploaded_file:
            tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
            tfile.write(uploaded_file.read())
            video_path = tfile.name
            st.success("Video loaded!")
    else:
        video_path = 0
    
    st.markdown("---")
    
    # Buttons
    if st.button("▶️ START TRACKING", use_container_width=True, type="primary"):
        st.session_state.is_tracking = True
        st.rerun()
    
    if st.button("⏹️ STOP", use_container_width=True):
        st.session_state.is_tracking = False
        st.rerun()
    
    if st.button("🗑️ Reset Data", use_container_width=True):
        st.session_state.history_data = []
        st.session_state.detection_counter = 0
        st.session_state.alert_sent_count = 0
        st.rerun()

# ═════════════════════════════════════════════════════════════════
#  METRICS - Simple & Clean
# ═════════════════════════════════════════════════════════════════
col1, col2, col3 = st.columns(3)

fps_placeholder = col1.empty()
count_placeholder = col2.empty()
alert_placeholder = col3.empty()

# Initialize metrics
fps_placeholder.markdown('<div class="metric-card"><div class="metric-value">--</div><div class="metric-label">FPS</div></div>', unsafe_allow_html=True)
count_placeholder.markdown(f'<div class="metric-card"><div class="metric-value">{st.session_state.detection_counter}</div><div class="metric-label">Detections</div></div>', unsafe_allow_html=True)
alert_placeholder.markdown(f'<div class="metric-card"><div class="metric-value">{st.session_state.alert_sent_count}</div><div class="metric-label">Alerts Sent</div></div>', unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════
#  LIVE VIDEO
# ═════════════════════════════════════════════════════════════════
st.markdown("### 📡 Live Feed")
video_frame = st.empty()

# ═════════════════════════════════════════════════════════════════
#  HISTORY SECTION (Only shows after tracking stops or has data)
# ═════════════════════════════════════════════════════════════════
if len(st.session_state.history_data) > 0:
    st.markdown("---")
    st.markdown("### 📜 Detection History")
    st.caption(f"Total {len(st.session_state.history_data)} detections recorded")
    
    for idx, entry in enumerate(reversed(st.session_state.history_data)):
        with st.expander(f"🚨 Detection at {entry['time']} | Frame: {entry['frame']} | Confidence: {entry['conf']}%"):
            det_col1, det_col2 = st.columns([1, 1])
            
            with det_col1:
                if os.path.exists(entry['snapshot_path']):
                    st.image(entry['snapshot_path'], caption="Snapshot", use_container_width=True)
                else:
                    st.warning("Snapshot not found")
            
            with det_col2:
                st.write(f"**Time:** {entry['time']}")
                st.write(f"**Frame:** {entry['frame']}")
                st.write(f"**Confidence:** {entry['conf']}%")
                st.write(f"**Telegram:** {'✅ Sent' if entry.get('telegram_sent', False) else '❌ Not sent'}")

# ═════════════════════════════════════════════════════════════════
#  VIDEO PROCESSING LOGIC
# ═════════════════════════════════════════════════════════════════
if st.session_state.is_tracking and video_path is not None:
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        st.error("Unable to open video source!")
        st.session_state.is_tracking = False
    else:
        src_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        src_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        src_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        
        tracker = UAVTracker(conf=conf_threshold)
        renderer = HUDRenderer(src_w, src_h, src_fps)

        fidx = 0
        t_prev = time.time()
        fps_display = src_fps
        last_alert_time = 0
        
        while st.session_state.is_tracking:
            ret, frame = cap.read()
            if not ret:
                st.session_state.is_tracking = False
                st.success("✅ Video completed!")
                break

            tracks = tracker.update(frame.copy(), fidx)
            
            # FPS calculation
            now = time.time()
            fps_display = 0.85 * fps_display + 0.15 / max(now - t_prev, 1e-4)
            t_prev = now

            out_frame = renderer.render(frame.copy(), tracks, fidx, fps_display)

            # Detection Logic
            if len(tracks) > 0:
                t_now = datetime.now()
                timestamp_str = t_now.strftime("%H:%M:%S")
                
                if now - last_alert_time > 10:
                    conf_val = round(tracks[0].get('conf', 0) * 100, 1)
                    
                    # Save snapshot
                    os.makedirs("alerts_snapshots", exist_ok=True)
                    snap_filename = f"snap_{fidx}.jpg"
                    snap_path = os.path.join("alerts_snapshots", snap_filename)
                    cv2.imwrite(snap_path, out_frame)

                    # Telegram
                    telegram_status = False
                    if enable_telegram and TELEGRAM_AVAILABLE:
                        msg = f"🚨 UAV DETECTED!\nTime: {timestamp_str}\nConfidence: {conf_val}%"
                        if send_telegram_alert(message=msg, image_path=snap_path):
                            telegram_status = True
                            st.session_state.alert_sent_count += 1
                    
                    if enable_sound:
                        play_beep()

                    # Add to history
                    st.session_state.history_data.append({
                        "time": timestamp_str,
                        "frame": fidx,
                        "conf": conf_val,
                        "snapshot_path": snap_path,
                        "telegram_sent": telegram_status
                    })
                    
                    st.session_state.detection_counter += 1
                    last_alert_time = now

            # Update metrics
            fps_placeholder.markdown(f'<div class="metric-card"><div class="metric-value">{fps_display:.1f}</div><div class="metric-label">FPS</div></div>', unsafe_allow_html=True)
            count_placeholder.markdown(f'<div class="metric-card"><div class="metric-value">{st.session_state.detection_counter}</div><div class="metric-label">Detections</div></div>', unsafe_allow_html=True)
            alert_placeholder.markdown(f'<div class="metric-card"><div class="metric-value">{st.session_state.alert_sent_count}</div><div class="metric-label">Alerts Sent</div></div>', unsafe_allow_html=True)

            # Show frame
            out_frame_rgb = cv2.cvtColor(out_frame, cv2.COLOR_BGR2RGB)
            video_frame.image(out_frame_rgb, channels="RGB", use_container_width=True)

            fidx += 1

        cap.release()
        st.rerun()

elif st.session_state.is_tracking and video_path is None:
    st.error("Please select a video source first!")
    st.session_state.is_tracking = False