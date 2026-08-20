# backend/detector.py

import cv2
import threading
import time
import numpy as np
import os

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None

try:
    from deep_sort_realtime.deepsort_tracker import DeepSort
except Exception:
    DeepSort = None

def detect_with_slicing(yolo_model, image, conf_thresh=0.08, iou_thresh=0.45, imgsz=1024, grid_size=(4, 4), overlap=0.25):
    """
    Slices the image into a grid with overlap, runs YOLO on the full image and all slices,
    and merges the results using NMS. This drastically improves detection of tiny objects in dense crowds.
    """
    img_h, img_w = image.shape[:2]
    
    slices = [(0, 0, img_w, img_h)] # Always include full image
    
    # Calculate step size based on grid and overlap
    if grid_size[0] > 1 and grid_size[1] > 1:
        step_x = img_w / (grid_size[0] - overlap * (grid_size[0] - 1))
        step_y = img_h / (grid_size[1] - overlap * (grid_size[1] - 1))
        
        slice_w = int(step_x)
        slice_h = int(step_y)
        
        stride_x = int(step_x * (1 - overlap))
        stride_y = int(step_y * (1 - overlap))
        
        for y in range(0, img_h - slice_h + 1, stride_y if stride_y > 0 else 1):
            for x in range(0, img_w - slice_w + 1, stride_x if stride_x > 0 else 1):
                x1, y1 = x, y
                x2, y2 = min(x + slice_w, img_w), min(y + slice_h, img_h)
                if x2 - x1 >= 20 and y2 - y1 >= 20:
                    slices.append((x1, y1, x2, y2))
                    
        # Add right and bottom edge slices to ensure full coverage
        for x in range(0, img_w - slice_w + 1, stride_x if stride_x > 0 else 1):
            slices.append((x, img_h - slice_h, min(x + slice_w, img_w), img_h))
        for y in range(0, img_h - slice_h + 1, stride_y if stride_y > 0 else 1):
            slices.append((img_w - slice_w, y, img_w, min(y + slice_h, img_h)))
        slices.append((img_w - slice_w, img_h - slice_h, img_w, img_h))
        
    # Remove obvious duplicates
    seen = set()
    unique_slices = []
    for s in slices:
        if s not in seen and s[2] > s[0] and s[3] > s[1]:
            seen.add(s)
            unique_slices.append(s)
            
    all_boxes = []
    all_scores = []
    
    for sx1, sy1, sx2, sy2 in unique_slices:
        patch = image[sy1:sy2, sx1:sx2]
        if patch.shape[0] < 10 or patch.shape[1] < 10:
            continue
            
        results = yolo_model(patch, conf=conf_thresh, iou=iou_thresh, classes=[0], imgsz=imgsz, verbose=False)[0]
        for box, conf, cls in zip(results.boxes.xyxy, results.boxes.conf, results.boxes.cls):
            if int(cls) != 0: continue
            bx1, by1, bx2, by2 = map(float, box.cpu().numpy())
            bx1 += sx1
            by1 += sy1
            bx2 += sx1
            by2 += sy1
            
            bw = bx2 - bx1
            bh = by2 - by1
            
            # Discard ridiculously large boxes that might be artifacts
            if bw > img_w * 0.9 and bh > img_h * 0.9 and (sx1 != 0 or sy1 != 0):
                continue
                
            all_boxes.append([int(bx1), int(by1), int(bw), int(bh)])
            all_scores.append(float(conf.cpu().numpy()))
            
    final_detections = []
    if len(all_boxes) > 0:
        indices = cv2.dnn.NMSBoxes(all_boxes, all_scores, score_threshold=conf_thresh, nms_threshold=iou_thresh)
        if len(indices) > 0:
            selected_boxes = [all_boxes[i] for i in indices.flatten()]
            selected_scores = [all_scores[i] for i in indices.flatten()]
            
            keep = []
            
            # Additional containment filter to prevent double-counting of body parts (torso/head) vs full body in sparse crowds
            # where large bounding boxes are common and get sliced into multiple detections.
            for i, box in enumerate(selected_boxes):
                is_contained = False
                bx1, by1, bw, bh = box
                ba1 = bw * bh
                conf1 = selected_scores[i]
                if ba1 <= 0: continue
                
                for j in keep:
                    ox1, oy1, ow, oh = selected_boxes[j]
                    oa2 = ow * oh
                    conf2 = selected_scores[j]
                    
                    x_left = max(bx1, ox1)
                    y_top = max(by1, oy1)
                    x_right = min(bx1 + bw, ox1 + ow)
                    y_bottom = min(by1 + bh, oy1 + oh)
                    
                    if x_right > x_left and y_bottom > y_top:
                        inter_area = (x_right - x_left) * (y_bottom - y_top)
                        
                        min_area = min(ba1, oa2)
                        max_area = max(ba1, oa2)
                        
                        # If a box is > 50% contained within another (this happens a lot in simple small crowds where one bounding box captures a body and the other captures the same person's face/shirt)
                        if inter_area / float(min_area) > 0.50:
                            # If the smaller box is relatively large compared to the big box (> 25%)
                            # This is almost certainly a duplicate part of the same person (like upper body vs full body)
                            # Or if the confidence is lower.
                            if (min_area / max_area) > 0.25 or (min_area == ba1 and conf1 < conf2 - 0.05):
                                # If we are the smaller one, or the much lower confidence one
                                if ba1 == min_area or conf1 < conf2:
                                    is_contained = True
                                    break
                            
                if not is_contained:
                    keep.append(i)
                    
            for i in keep:
                bx, by, bw, bh = selected_boxes[i]
                final_detections.append({
                    'bbox': [bx, by, bx + bw, by + bh],
                    'conf': selected_scores[i]
                })
                
    return final_detections


class ImageDetector:
    """Detector for processing individual images"""
    def __init__(self, yolo_weights='yolov8n.pt', heatmap_generator=None):
        self.yolo_weights = yolo_weights
        self.yolo = YOLO(yolo_weights) if YOLO is not None else None
        self.heatmap_gen = heatmap_generator
        
    def process_image(self, image):
        """
        Process a single image and return detections.
        Also updates the heatmap if heatmap_generator is provided.
        
        Args:
            image: numpy array (BGR format from cv2)
            
        Returns:
            list of detections: [{'bbox': [x1,y1,x2,y2], 'conf': float}, ...]
        """
        detections = []
        
        if self.yolo is not None and image is not None:
            # Run sliced YOLO detection for dense crowds. Use maximum 4x4 grid to ensure highest counting accuracy.
            detections = detect_with_slicing(self.yolo, image, conf_thresh=0.05, iou_thresh=0.45, imgsz=1024, grid_size=(4, 4), overlap=0.25)
        
        # Update heatmap if generator is provided
        if self.heatmap_gen is not None and len(detections) > 0:
            frame_shape = image.shape[:2]
            self.heatmap_gen.add_detections(detections, frame_shape=frame_shape)
        
        return detections


class VideoDetector:
    """Detector for processing video streams"""
    def __init__(self, source=0, yolo_weights='yolov8n.pt', heatmap_generator=None):
        self.source = source
        self.yolo_weights = yolo_weights
        self.yolo = YOLO(yolo_weights) if YOLO is not None else None
        self.tracker = DeepSort(max_age=3, n_init=2) if DeepSort is not None else None
        self.heatmap_gen = heatmap_generator
        self.running = False
        self.thread = None
        self.latest_results = {'timestamp': None, 'detections': [], 'last_minute_count': 0, 'current_minute_count': 0}
        self.frame_shape = None
        self.minute_start_time = time.time()
        self.current_minute_ids = set()
        self.last_minute_count = 0
        self.max_det_current_minute = 0

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)

    def is_running(self):
        return self.running

    def get_latest_results(self):
        return self.latest_results

    def reset(self):
        """Reset the tracker and clear latest results"""
        if self.tracker is not None:
            self.tracker = DeepSort(max_age=3, n_init=2)
        self.minute_start_time = time.time()
        self.current_minute_ids = set()
        self.last_minute_count = 0
        self.max_det_current_minute = 0
        self.latest_results = {'timestamp': time.time(), 'detections': [], 'frame_shape': self.frame_shape, 'last_minute_count': 0, 'current_minute_count': 0}

    def _run(self):
        # Use CAP_DSHOW on Windows to drastically reduce camera startup delay
        if os.name == 'nt' and isinstance(self.source, int):
            cap = cv2.VideoCapture(self.source, cv2.CAP_DSHOW)
        else:
            cap = cv2.VideoCapture(self.source)
            
        # Reduce buffer size to 1 to process only the most recent frame, minimizing delay
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.1)
                continue
                
            self.frame_shape = frame.shape[:2]
            detections = []
            
            # For real-time video, use direct YOLO inference using lower imgsz 480 for 50%+ faster speeds than 640
            if self.yolo is not None:
                results = self.yolo(frame, conf=0.10, iou=0.45, classes=[0], imgsz=480, verbose=False)[0]
                for box, conf, cls in zip(results.boxes.xyxy, results.boxes.conf, results.boxes.cls):
                    if int(cls) == 0:
                        detections.append({
                            'bbox': list(map(float, box.cpu().numpy())),
                            'conf': float(conf.cpu().numpy())
                        })
            
            # Apply tracking if available (always call update_tracks even if empty to age-out properly)
            tracked = []
            if self.tracker is not None:
                ds_inputs = []
                for d in detections:
                    x1, y1, x2, y2 = d['bbox']
                    ds_inputs.append(([x1, y1, x2-x1, y2-y1], d['conf'], 'person'))
                
                tracks = self.tracker.update_tracks(ds_inputs, frame=frame)
                for t in tracks:
                    if not t.is_confirmed():
                        continue
                    l, t_, r, b = t.to_ltrb()
                    tracked.append({
                        'id': t.track_id,
                        'bbox': [int(l), int(t_), int(r), int(b)]
                    })
                    self.current_minute_ids.add(t.track_id)
            else:
                # No tracker available, assign simple IDs
                self.max_det_current_minute = max(self.max_det_current_minute, len(detections))
                for i, d in enumerate(detections):
                    tracked.append({
                        'id': i,
                        'bbox': d['bbox']
                    })
            
            # Update heatmap
            if self.heatmap_gen is not None:
                self.heatmap_gen.add_detections(tracked, frame_shape=self.frame_shape)
            
            current_time = time.time()
            if current_time - self.minute_start_time >= 60.0:
                if self.tracker is not None:
                    self.last_minute_count = len(self.current_minute_ids)
                    self.current_minute_ids = set()
                else:
                    self.last_minute_count = self.max_det_current_minute
                    self.max_det_current_minute = 0
                self.minute_start_time = current_time

            current_count = len(self.current_minute_ids) if self.tracker is not None else self.max_det_current_minute

            self.latest_results = {
                'timestamp': current_time,
                'detections': tracked,
                'frame_shape': self.frame_shape,
                'last_minute_count': self.last_minute_count,
                'current_minute_count': current_count
            }
            
            # Additional logic to limit processing to 15 fps max, avoiding loop backlog
            time.sleep(1/15)
        
        cap.release()