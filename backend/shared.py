# backend/shared.py
from heatmap_generator import HeatmapGenerator

# Create a single shared instance of the heatmap generator
heatmap_gen = HeatmapGenerator(grid_size=(160, 90), alpha=0.92)