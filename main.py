# main.py
from seka import generate_bead_design

result = generate_bead_design(
    image_path="image/test.jpg",
    out_dir="output/out_project_001",
    grid_w=80,
    grid_h=80,
    crop_square=True,
    dithering=False,
    edge_merge_threshold=14.0,
gaussian_radius=0.3
)

print(result["preview_path"])
print(result["symbol_path"])
print(result["materials"])
