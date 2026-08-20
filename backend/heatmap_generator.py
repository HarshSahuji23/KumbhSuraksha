# backend/heatmap_generator.py
import io
import numpy as np
from PIL import Image
import matplotlib
# Use a non-interactive backend so this works on servers without display
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

class HeatmapGenerator:
    def __init__(self, grid_size=(160, 90), alpha=0.65):
        """
        grid_size: (width, height) heatmap resolution in pixels
        alpha: decay factor applied each update (0 < alpha < 1). Smaller alpha decays faster.
        """
        self.grid_w, self.grid_h = grid_size
        self.heat = np.zeros((self.grid_h, self.grid_w), dtype=np.float32)
        self.alpha = float(alpha)
        self.latest_png = None
        
        # Initialize with blank heatmap so it's never None
        self._render_png()

    def add_detections(self, detections, frame_shape=None):
        """
        detections: list of dicts or lists/tuples.
            - dict form expected: {'bbox': [x1,y1,x2,y2], ...}
            - or directly: [x1,y1,x2,y2]
        frame_shape: (height, width, ...) of the source frame. If provided, mapping uses that size.
        """
        # 1) decay existing heatmap
        self.heat *= self.alpha

        # 2) frame mapping defaults
        if frame_shape is not None:
            fh, fw = frame_shape[:2]
            # guard against zeros
            fh = max(1, int(fh))
            fw = max(1, int(fw))
        else:
            # if unknown use grid size as proxy (prevents division-by-zero)
            fw, fh = float(self.grid_w), float(self.grid_h)

        # 3) accumulate detections
        for d in (detections or []):
            if isinstance(d, dict) and 'bbox' in d:
                x1, y1, x2, y2 = d['bbox']
            elif isinstance(d, (list, tuple)) and len(d) >= 4:
                x1, y1, x2, y2 = d[0], d[1], d[2], d[3]
            else:
                # unknown format -> skip
                continue

            # compute center and map to grid
            cx = (float(x1) + float(x2)) / 2.0
            cy = (float(y1) + float(y2)) / 2.0
            gx = int(np.clip((cx / float(fw)) * self.grid_w, 0, self.grid_w - 1))
            gy = int(np.clip((cy / float(fh)) * self.grid_h, 0, self.grid_h - 1))

            # increment heat (small increment, multiple updates build up)
            self.heat[gy, gx] += 1.0

        # 4) render to PNG for API consumption
        self._render_png()

    def _render_png(self):
        """Render current heat map to PNG bytes"""
        try:
            # apply small blur to smooth points for visualization only
            try:
                from scipy.ndimage import gaussian_filter
                vis_heat = gaussian_filter(self.heat, sigma=1.2)
            except Exception:
                vis_heat = self.heat.copy()

            # normalize to 0..1 for consistent color scaling
            maxv = float(vis_heat.max()) if vis_heat.size else 0.0
            norm = (vis_heat / maxv) if maxv > 0 else vis_heat.copy()

            # create figure sized roughly to grid (but keep small to reduce bytes)
            # figsize = (width_in_inches, height_in_inches)
            fig = plt.figure(frameon=False, figsize=(self.grid_w / 100.0, self.grid_h / 100.0), dpi=100)
            ax = plt.gca()
            ax.axis('off')
            
            # Create a custom colormap: Transparent -> Green -> Orange -> Red
            colors = [
                (0.00, (0, 0, 0, 0)),         # 0.0: Fully transparent (no density)
                (0.20, (0, 1, 0, 0.4)),       # 0.2: Green (low density, safe)
                (0.40, (1, 0.65, 0, 0.7)),    # 0.4: Orange (moderate density, monitor)
                (0.85, (1, 0.1, 0, 0.9)),     # 0.85: Deep Orange/Red transition
                (1.00, (1, 0, 0, 0.95))       # 1.0: Red (high density, overcrowded)
            ]
            custom_cmap = LinearSegmentedColormap.from_list('crowd_density', colors, N=256)
            
            # origin='upper' aligns the heatmap Y-axis with standard image coordinates (0 at top)
            plt.imshow(norm, interpolation='nearest', cmap=custom_cmap, origin='upper')
            
            buf = io.BytesIO()
            plt.savefig(buf, bbox_inches='tight', pad_inches=0, format='png')
            plt.close(fig)
            buf.seek(0)
            self.latest_png = buf.read()
        except Exception as e:
            print(f"Error rendering heatmap: {e}")
            # Keep previous PNG if rendering fails

    def get_latest_png(self):
        """Get the latest rendered PNG bytes"""
        return self.latest_png
    
    def reset(self):
        """Reset the heatmap to zero"""
        self.heat.fill(0)
        self._render_png()