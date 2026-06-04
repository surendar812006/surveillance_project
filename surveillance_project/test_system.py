"""
test_system.py  -  Quick sanity-check script

Run BEFORE main.py to verify GPU, camera, and imports all work.
"""

import sys
import os

# Make sure project root is in path
sys.path.insert(0, os.path.dirname(__file__))


def check_python():
    v = sys.version_info
    ok = v.major == 3 and v.minor >= 10
    status = "✅" if ok else "❌"
    print(f"{status} Python {v.major}.{v.minor}.{v.micro}  (need 3.10+)")
    return ok


def check_torch():
    try:
        import torch
        gpu = torch.cuda.is_available()
        name = torch.cuda.get_device_name(0) if gpu else "None"
        print(f"{'✅' if gpu else '⚠️ '} PyTorch {torch.__version__}  "
              f"| CUDA: {gpu}  | GPU: {name}")
        return True
    except ImportError:
        print("❌ PyTorch not installed")
        return False


def check_opencv():
    try:
        import cv2
        cuda_ok = hasattr(cv2, 'cuda') and cv2.cuda.getCudaEnabledDeviceCount() > 0
        print(f"{'✅' if True else '❌'} OpenCV {cv2.__version__}  "
              f"| CUDA-OpenCV: {'yes' if cuda_ok else 'no (CPU fallback)'}")
        return True
    except ImportError:
        print("❌ OpenCV not installed  →  pip install opencv-python")
        return False


def check_ultralytics():
    try:
        from ultralytics import YOLO
        print("✅ Ultralytics (YOLOv8) available")
        return True
    except ImportError:
        print("❌ Ultralytics not installed  →  pip install ultralytics")
        return False


def check_deepsort():
    try:
        from deep_sort_realtime.deepsort_tracker import DeepSort
        print("✅ DeepSORT available")
        return True
    except ImportError:
        print("❌ deep-sort-realtime not installed  →  pip install deep-sort-realtime")
        return False


def check_fastapi():
    try:
        import fastapi, uvicorn
        print(f"✅ FastAPI {fastapi.__version__}  Uvicorn {uvicorn.__version__}")
        return True
    except ImportError:
        print("❌ FastAPI/Uvicorn not installed")
        return False


def check_camera(index=0):
    import cv2
    cap = cv2.VideoCapture(index)
    ok = cap.isOpened()
    if ok:
        ret, frame = cap.read()
        ok = ret and frame is not None
    cap.release()
    status = "✅" if ok else "⚠️ "
    msg    = "readable" if ok else "not found / not accessible"
    print(f"{status} Camera index {index}: {msg}")
    return ok


def check_yolo_download():
    """Try to load YOLOv8n (downloads ~6 MB on first run)."""
    try:
        from ultralytics import YOLO
        import torch
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = YOLO("yolov8n.pt")
        model.to(device)
        import numpy as np
        dummy = np.zeros((480, 640, 3), dtype=np.uint8)
        results = model(dummy, verbose=False)
        print(f"✅ YOLOv8n inference test passed  (device={device})")
        return True
    except Exception as e:
        print(f"❌ YOLOv8 inference failed: {e}")
        return False


if __name__ == "__main__":
    print("\n" + "="*55)
    print("  Smart Surveillance System — Dependency Check")
    print("="*55 + "\n")

    results = [
        check_python(),
        check_torch(),
        check_opencv(),
        check_ultralytics(),
        check_deepsort(),
        check_fastapi(),
        check_camera(0),
        check_yolo_download(),
    ]

    print("\n" + "="*55)
    passed = sum(results)
    total  = len(results)
    print(f"  {passed}/{total} checks passed")
    if passed == total:
        print("  ✅ All good! Run:  python main.py")
    else:
        print("  ⚠️  Fix the issues above, then run:  python main.py")
    print("="*55 + "\n")
