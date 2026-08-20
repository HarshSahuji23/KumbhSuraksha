# backend/app.py
from flask import Flask, jsonify, Response, send_file, request
from flask_cors import CORS
import io
import cv2
import numpy as np
import sys
import os

# Add backend directory to Python path
backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)

from detector import VideoDetector, ImageDetector
from shared import heatmap_gen

app = Flask(__name__)
CORS(app)

detector = None
image_detector = None

def get_detector():
    global detector
    if detector is None:
        detector = VideoDetector(
            source=0,
            yolo_weights='yolov8n.pt',
            heatmap_generator=heatmap_gen
        )
    return detector

def get_image_detector():
    global image_detector
    if image_detector is None:
        image_detector = ImageDetector(
            yolo_weights='yolov8n.pt',
            heatmap_generator=heatmap_gen
        )
    return image_detector

# ============= Video Detection Endpoints =============

@app.route('/api/start', methods=['GET', 'POST'])
def start_detection():
    try:
        det = get_detector()
        if det.is_running():
            return jsonify({
                'status': 'already_running',
                'message': 'Detection is already running'
            }), 200
        det.start()
        return jsonify({
            'status': 'success',
            'message': 'Detection started successfully'
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/stop', methods=['GET', 'POST'])
def stop_detection():
    try:
        det = get_detector()
        if not det.is_running():
            return jsonify({
                'status': 'already_stopped',
                'message': 'Detection is not running'
            }), 200
        det.stop()
        return jsonify({
            'status': 'success',
            'message': 'Detection stopped successfully'
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ============= Image Detection Endpoints =============

@app.route('/api/detect-image', methods=['POST'])
def detect_image():
    """Process uploaded image and generate heatmap"""
    try:
        if 'image' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No image file provided'
            }), 400
        
        file = request.files['image']
        
        # Read image from upload
        img_bytes = file.read()
        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            return jsonify({
                'status': 'error',
                'message': 'Invalid image file'
            }), 400
        
        # Process image
        heatmap_gen.reset()
        img_det = get_image_detector()
        detections = img_det.process_image(img)
        
        return jsonify({
            'status': 'success',
            'message': f'Detected {len(detections)} people',
            'detections': detections,
            'image_shape': list(img.shape)
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/detect-image-batch', methods=['POST'])
def detect_image_batch():
    """Process multiple images and accumulate heatmap"""
    try:
        if 'images' not in request.files:
            return jsonify({
                'status': 'error',
                'message': 'No image files provided'
            }), 400
        
        files = request.files.getlist('images')
        heatmap_gen.reset()
        img_det = get_image_detector()
        
        total_detections = 0
        results = []
        
        for file in files:
            img_bytes = file.read()
            nparr = np.frombuffer(img_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if img is not None:
                detections = img_det.process_image(img)
                total_detections += len(detections)
                results.append({
                    'filename': file.filename,
                    'num_detections': len(detections)
                })
        
        return jsonify({
            'status': 'success',
            'message': f'Processed {len(files)} images',
            'total_detections': total_detections,
            'results': results
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# ============= Heatmap Endpoints =============

@app.route('/api/status', methods=['GET'])
def get_status():
    try:
        det = get_detector()
        latest = det.get_latest_results()
        return jsonify({
            'running': det.is_running(),
            'timestamp': latest.get('timestamp'),
            'num_detections': len(latest.get('detections', [])),
            'frame_shape': latest.get('frame_shape'),
            'detections': latest.get('detections', []),
            'last_minute_count': latest.get('last_minute_count', 0),
            'current_minute_count': latest.get('current_minute_count', 0)
        }), 200
    except Exception as e:
        return jsonify({'running': False, 'error': str(e)}), 200

@app.route('/api/heatmap', methods=['GET'])
def get_heatmap():
    try:
        png_data = heatmap_gen.get_latest_png()
        if png_data is None:
            heatmap_gen._render_png()
            png_data = heatmap_gen.get_latest_png()
        if png_data is None:
            return jsonify({
                'status': 'error',
                'message': 'Unable to generate heatmap'
            }), 500
        return Response(
            png_data,
            mimetype='image/png',
            headers={
                'Content-Type': 'image/png',
                'Cache-Control': 'no-cache, no-store, must-revalidate',
                'Pragma': 'no-cache',
                'Expires': '0'
            }
        )
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/heatmap/download', methods=['GET'])
def download_heatmap():
    try:
        png_data = heatmap_gen.get_latest_png()
        if png_data is None:
            return jsonify({
                'status': 'error',
                'message': 'No heatmap available yet'
            }), 404
        return send_file(
            io.BytesIO(png_data),
            mimetype='image/png',
            as_attachment=True,
            download_name='kumbh_heatmap.png'
        )
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/heatmap/reset', methods=['GET', 'POST'])
def reset_heatmap():
    try:
        heatmap_gen.heat.fill(0)
        heatmap_gen._render_png()
        
        if detector is not None:
            detector.reset()
            
        return jsonify({
            'status': 'success',
            'message': 'Heatmap reset successfully'
        }), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/detections', methods=['GET'])
def get_detections():
    try:
        det = get_detector()
        results = det.get_latest_results()
        return jsonify(results), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'Kumbh Suraksha Backend'
    }), 200

@app.route('/', methods=['GET'])
def index():
    return jsonify({
        'service': 'Kumbh Suraksha API',
        'version': '1.0',
        'endpoints': {
            'video_start': '/api/start',
            'video_stop': '/api/stop',
            'image_detect': '/api/detect-image',
            'image_batch': '/api/detect-image-batch',
            'status': '/api/status',
            'heatmap': '/api/heatmap',
            'heatmap_download': '/api/heatmap/download',
            'heatmap_reset': '/api/heatmap/reset',
            'detections': '/api/detections',
            'health': '/api/health'
        }
    }), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000, threaded=True)