"""
Real-Time UAV Tracking System
==============================
Fixed for Python 3.11 / 3.12 / 3.13 / 3.14 virtual environments.

Usage:
    python main.py --source video.mp4
    python main.py --source video.mp4 --output outputs/output.mp4
"""

# ══════════════════════════════════════════════════════════════════
#  AUTO-INSTALL + SELF-RESTART
# ══════════════════════════════════════════════════════════════════
import subprocess, sys, os

_FLAG = "__UAV_READY__"

def _pip(*pkgs, **kw):
    """pip install with visible output so errors are clear."""
    cmd = [sys.executable, "-m", "pip", "install",
           "--no-warn-script-location", *pkgs]
    result = subprocess.run(cmd, capture_output=False)
    if result.returncode != 0 and not kw.get("optional"):
        print(f"[WARN] pip returned non-zero for: {pkgs} — continuing anyway")

if _FLAG not in os.environ:
    print("╔══════════════════════════════════════════════════════╗")
    print("║   UAV TRACKER — Installing packages, please wait...  ║")
    print("╚══════════════════════════════════════════════════════╝")

    py = sys.version_info
    print(f"[INFO] Python {py.major}.{py.minor}.{py.micro}  →  {sys.executable}\n")

    # 1. opencv (always safe)
    print("[1/4] Installing opencv-python + scipy...")
    _pip("opencv-python", "scipy", "-q")

    # 2. ultralytics pulls in torch automatically at the right version
    print("[2/4] Installing ultralytics (auto-installs compatible torch)...")
    _pip("ultralytics", "-q")

    # 3. requests for telegram
    print("[3/4] Installing requests for Telegram alerts...")
    _pip("requests", "-q")

    # 4. verify torch imports cleanly; if not, try upgrading
    print("[4/4] Verifying torch + numpy compatibility...")
    check = subprocess.run(
        [sys.executable, "-c", "import torch, numpy; print('OK', torch.__version__, numpy.__version__)"],
        capture_output=True, text=True
    )
    if "OK" in check.stdout:
        print(f"      torch + numpy: {check.stdout.strip()}")
    else:
        print(f"      [WARN] {check.stderr.strip()[:200]}")
        print("      Trying: pip install --upgrade torch numpy ultralytics...")
        _pip("--upgrade", "torch", "numpy", "ultralytics", "-q", optional=True)

    print("\n[OK] Setup complete — restarting with clean environment...\n")
    env = os.environ.copy()
    env[_FLAG] = "1"
    sys.exit(subprocess.run([sys.executable] + sys.argv, env=env).returncode)

# ══════════════════════════════════════════════════════════════════
#  REAL IMPORTS
# ══════════════════════════════════════════════════════════════════
import warnings
warnings.filterwarnings("ignore")

import cv2
import argparse
import time
from datetime import datetime
import threading

try:
    import winsound
    SOUND_ENABLED = True
except ImportError:
    SOUND_ENABLED = False

from tracker import UAVTracker
from ui      import HUDRenderer
from utils   import ensure_dir, build_writer, resize_frame

# ══════════════════════════════════════════════════════════════════
#  TELEGRAM ALERT IMPORT
# ══════════════════════════════════════════════════════════════════
try:
    from telegram_alert import send_telegram_alert
    TELEGRAM_ENABLED = True
except ImportError:
    TELEGRAM_ENABLED = False
    print("[WARN] telegram_alert.py not found, alerts disabled")


def play_beep():
    """
    Drone detect hone par beep sound bajayega.
    Windows ke liye winsound use ho raha hai.
    """
    if not SOUND_ENABLED:
        return

    try:
        # frequency=1200 Hz, duration=500 ms
        threading.Thread(
            target=winsound.Beep,
            args=(1200, 500),
            daemon=True
        ).start()
    except Exception as e:
        print(f"[Sound Error] {e}")


def main():
    ap = argparse.ArgumentParser(description="Real-Time UAV Tracking System")
    ap.add_argument("--source",  required=True,  help="Input video (e.g. video.mp4)")
    ap.add_argument("--output",  default="outputs/output.mp4")
    ap.add_argument("--conf",    type=float, default=0.20)
    ap.add_argument("--width",   type=int,   default=1280)
    ap.add_argument("--classes", nargs="+",  type=int, default=None)
    args = ap.parse_args()

    # ── resolve video path ────────────────────────────────────────
    src = args.source
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        src,
        os.path.join(script_dir, src),
        os.path.join(os.getcwd(), src),
    ]
    resolved = None
    for c in candidates:
        if os.path.exists(c):
            resolved = os.path.abspath(c)
            break

    if resolved is None:
        print(f"\n[ERROR] Video not found: '{src}'")
        print(f"  Script folder: {script_dir}")
        print(f"  Files there  : {os.listdir(script_dir)}")
        print(f"\n  Make sure your video file is in the same folder as main.py")
        print(f"  Then run:  python main.py --source video.mp4\n")
        sys.exit(1)

    ensure_dir(os.path.dirname(args.output) or "outputs")

    cap = cv2.VideoCapture(resolved)
    if not cap.isOpened():
        print(f"[ERROR] Cannot open: {resolved}")
        sys.exit(1)

    src_w   = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    src_h   = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total   = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    writer = build_writer(args.output, src_fps, src_w, src_h)

    print("╔══════════════════════════════════════════════════════════╗")
    print("║          REAL-TIME UAV TRACKING SYSTEM v1.0              ║")
    print("╠══════════════════════════════════════════════════════════╣")
    print(f"║  Source  : {os.path.basename(resolved):<46}║")
    print(f"║  Output  : {args.output:<46}║")
    print(f"║  Size    : {src_w}x{src_h} @ {src_fps:.1f} fps{'':<27}║")
    print(f"║  Frames  : {str(total):<46}║")
    print(f"║  Telegram: {'Enabled' if TELEGRAM_ENABLED else 'Disabled':<46}║")
    print(f"║  Sound   : {'Enabled' if SOUND_ENABLED else 'Disabled':<46}║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    tracker  = UAVTracker(conf=args.conf, class_filter=args.classes)
    renderer = HUDRenderer(src_w, src_h, src_fps)

    fidx        = 0
    t_prev      = time.time()
    fps_display = src_fps
    
    # ═════════════════════════════════════════════════════════════
    #  TELEGRAM ALERT VARIABLES
    # ═════════════════════════════════════════════════════════════
    last_alert_time = 0
    ALERT_COOLDOWN = 30  # seconds between alerts
    
    # ═════════════════════════════════════════════════════════════
    #  BEEP SOUND VARIABLES
    # ═════════════════════════════════════════════════════════════
    last_beep_time = 0
    BEEP_COOLDOWN = 5  # har 5 second me ek baar beep

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        proc    = resize_frame(frame, args.width) if src_w > args.width else frame.copy()
        scale_x = src_w / proc.shape[1]
        scale_y = src_h / proc.shape[0]

        tracks = tracker.update(proc, fidx)

        for t in tracks:
            x1,y1,x2,y2 = t["bbox"]
            t["bbox"]   = (int(x1*scale_x), int(y1*scale_y),
                           int(x2*scale_x), int(y2*scale_y))
            t["center"] = (int(t["center"][0]*scale_x),
                           int(t["center"][1]*scale_y))

        now         = time.time()
        fps_display = 0.85*fps_display + 0.15/max(now-t_prev, 1e-4)
        t_prev      = now

        out_frame = renderer.render(frame.copy(), tracks, fidx, fps_display)
        
        # ═════════════════════════════════════════════════════════
        #  TELEGRAM ALERT LOGIC - Only when drone detected
        # ═════════════════════════════════════════════════════════
        if TELEGRAM_ENABLED and len(tracks) > 0:
            current_time = time.time()
            if current_time - last_alert_time > ALERT_COOLDOWN:
                try:
                    # Snapshot save karo with bounding boxes
                    timestamp_str = datetime.now().strftime('%Y%m%d_%H%M%S')
                    snapshot_path = os.path.join("outputs", f"alert_{timestamp_str}.jpg")
                    cv2.imwrite(snapshot_path, out_frame)
                    
                    # Prepare message
                    conf_val = tracks[0].get('conf', 0) * 100 if tracks else 0
                    msg = (
                        f"🚨 <b>UAV DETECTED!</b>\n"
                        f"⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                        f"🎞️ Frame: {fidx}\n"
                        f"🎯 Objects: {len(tracks)}\n"
                        f"📊 Confidence: {conf_val:.1f}%"
                    )
                    
                    # Send alert
                    if send_telegram_alert(message=msg, image_path=snapshot_path):
                        last_alert_time = current_time
                        
                except Exception as e:
                    print(f"\n[Telegram Error: {e}]")
        
        # ═════════════════════════════════════════════════════════
        #  BEEP SOUND ALERT - Only when UAV/object detected
        # ═════════════════════════════════════════════════════════
        if len(tracks) > 0:
            current_time = time.time()
            if current_time - last_beep_time > BEEP_COOLDOWN:
                play_beep()
                last_beep_time = current_time
        
        writer.write(out_frame)
        fidx += 1

        if fidx % 15 == 0:
            pct = fidx / max(total, 1) * 100
            bar = "█"*int(pct/5) + "░"*(20-int(pct/5))
            print(f"\r  [{bar}] {pct:5.1f}%  frame {fidx:>5}/{total}"
                  f"  FPS:{fps_display:4.1f}  targets:{len(tracks)}",
                  end="", flush=True)

    cap.release()
    writer.release()
    print(f"\n\n[DONE] → {os.path.abspath(args.output)}\n")
    if TELEGRAM_ENABLED:
        print("📱 Check your Telegram for alerts (if any UAV was detected)\n")


if __name__ == "__main__":
    main()