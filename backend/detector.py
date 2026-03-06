# backend/detector.py
import cv2
import threading
import time
import numpy as np

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None

try:
    from deep_sort_realtime.deepsort_tracker import DeepSort
except Exception:
    DeepSort = None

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
            # Run YOLO detection
            results = self.yolo(image)[0]
            
            for box, conf, cls in zip(results.boxes.xyxy, results.boxes.conf, results.boxes.cls):
                # Filter for person class (class 0 in COCO dataset)
                if int(cls) != 0:
                    continue
                    
                x1, y1, x2, y2 = map(int, box.cpu().numpy())
                detections.append({
                    'bbox': [x1, y1, x2, y2],
                    'conf': float(conf.cpu().numpy())
                })
        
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
        self.tracker = DeepSort(max_age=30) if DeepSort is not None else None
        self.heatmap_gen = heatmap_generator
        self.running = False
        self.thread = None
        self.latest_results = {'timestamp': None, 'detections': []}
        self.frame_shape = None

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

    def _run(self):
        cap = cv2.VideoCapture(self.source)
        
        while self.running:
            ret, frame = cap.read()
            if not ret:
                time.sleep(0.1)
                continue
                
            self.frame_shape = frame.shape[:2]
            detections = []
            
            # Run YOLO detection
            if self.yolo is not None:
                results = self.yolo(frame)[0]
                for box, conf, cls in zip(results.boxes.xyxy, results.boxes.conf, results.boxes.cls):
                    if int(cls) != 0:  # person class in COCO
                        continue
                    x1, y1, x2, y2 = map(int, box.cpu().numpy())
                    detections.append({
                        'bbox': [x1, y1, x2, y2],
                        'conf': float(conf.cpu().numpy())
                    })
            
            # Apply tracking if available
            tracked = []
            if self.tracker is not None and len(detections) > 0:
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
            else:
                # No tracker available, assign simple IDs
                for i, d in enumerate(detections):
                    tracked.append({
                        'id': i,
                        'bbox': d['bbox']
                    })
            
            # Update heatmap
            if self.heatmap_gen is not None:
                self.heatmap_gen.add_detections(tracked, frame_shape=self.frame_shape)
            
            self.latest_results = {
                'timestamp': time.time(),
                'detections': tracked,
                'frame_shape': self.frame_shape
            }
        
        cap.release()