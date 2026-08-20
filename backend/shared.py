# backend/shared.py
from heatmap_generator import HeatmapGenerator

# Create a single shared instance of the heatmap generator with fast decay (alpha=0.80) for dynamic updates
heatmap_gen = HeatmapGenerator(grid_size=(320, 180), alpha=0.80)