import argparse
import os
import sys

import cv2

# 먼저 torch를 임포트하고, torch.load를 패치한다.
import torch

# 원래 torch.load를 백업
_orig_torch_load = torch.load

def _torch_load_compat(*args, **kwargs):
    """
    PyTorch 2.6+에서 weights_only=True가 기본이라
    ultralytics ckpt 로드가 깨지는 문제를 우회하기 위해
    weights_only=False를 강제로 넣어주는 래퍼.
    """
    # 우리가 학습한 ckpt는 신뢰한다고 가정하고 False로 강제
    kwargs.setdefault("weights_only", False)
    return _orig_torch_load(*args, **kwargs)

# 여기서 실제로 패치 적용
torch.load = _torch_load_compat

from ultralytics import YOLO


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "bestV5.pt")
CONF_THRESH = 0.4
IOU_THRESH = 0.3

def parse_args():
    p = argparse.ArgumentParser("CV assignment runner")

    # Sample argument usage
    p.add_argument("--input", required=True, type=str, help="path to input image")
    p.add_argument("--task", required=True, type=str, choices=["presence","bbox"], help="select task mode(presence/bbox)")
    p.add_argument("--output", action="store_true", help="show result on screen")

    return p.parse_args()

def detect_NSeoulTower(model, img_path):    
    results = model.predict(
        source=img_path,
        conf=CONF_THRESH,
        iou=IOU_THRESH,
        verbose=False
    )

    if len(results) == 0:
        return False, None, None
    
    r = results[0]

    if r.boxes is None or len(r.boxes) == 0:
        return False, None, None
    
    # confidence 가장 높은 박스 하나만 선택
    boxes = r.boxes
    confs = boxes.conf
    best_idx = int(confs.argmax())

    best_box = boxes[best_idx]
    score = float(confs[best_idx].cpu().item())

    target = best_box.xyxy[0].cpu().numpy().tolist()
    x1, y1, x2, y2 = target
    
    w = abs(x2 - x1)
    h = abs(y2 - y1)

    return True, (x1, y1, w, h), score


def load_model():
    model = YOLO(MODEL_PATH)
    return model 


def main():
    # Example code
    args = parse_args()
    img = cv2.imread(args.input)
    if img is None:
        print("이미지 읽기에 실패하였습니다")
        return 0
    
    model = load_model()
    has_tower, box, score = detect_NSeoulTower(model, args.input)

    if args.task == "presence":
        print("true" if has_tower else "false")

    elif args.task == "bbox":
        if not has_tower or box is None:
            print("none")
            return 0
        else:
            x,y,w,h = box

            # 정수로 반올림
            xi = int(round(float(x)))
            yi = int(round(float(y)))
            wi = int(round(float(w)))
            hi = int(round(float(h)))
            print(f"{xi},{yi},{wi},{hi}")
        
        if args.output and has_tower and box is not None:
            if img is not None:
                cv2.rectangle(img, (xi, yi), (xi + wi, yi + hi), (0, 0, 255), 2)

                # confidence 텍스트
                label = f"conf: {score:.2f}"
                text_x = xi
                text_y = yi - 10 if yi - 10 > 10 else yi + 20

                cv2.putText(
                    img,
                    label,
                    (text_x, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (0, 0, 255),
                    2
                )

                # 화면에 띄우기
                cv2.imshow("bbox result", img)
                cv2.waitKey(0)
                cv2.destroyAllWindows()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
