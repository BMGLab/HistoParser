"""
This module implements a grid-based tissue patch sampling approach for histopathological slides.
It extracts a specified number of valid tissue patches from a whole slide image by analyzing the tissue content
and saving only patches that contain sufficient tissue based on a threshold.
"""
import openslide
import numpy as np
from PIL import Image
import os
import random

def create_and_save_valid_patches_grid(slide_path, patch_size=1024, num_patches=10, tissue_threshold=0.05, output_dir="slides"):
    """
    Create and save tissue patches using a grid-based approach from whole slide images.
    
    Args:
        slide_path: Path to the whole slide image file
        patch_size: Size of the square patches to extract
        num_patches: Number of patches to extract
        tissue_threshold: Minimum percentage of tissue required in a patch
        output_dir: Directory to save the extracted patches
    """
    slide_name = os.path.splitext(os.path.basename(slide_path))[0]
    output_dir = os.path.join(output_dir, slide_name)
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    slide = openslide.OpenSlide(slide_path)
    slide_width, slide_height = slide.dimensions

    # Create grid coordinates for patches
    grid_x = list(range(0, slide_width - patch_size + 1, patch_size))
    grid_y = list(range(0, slide_height - patch_size + 1, patch_size))
    grid_positions = [(x, y) for x in grid_x for y in grid_y]
    
    random.shuffle(grid_positions)  # Shuffle positions for random selection

    patches_saved = 0
    used_positions = set()  # Set to track saved coordinates

    for (random_x, random_y) in grid_positions:
        if patches_saved >= num_patches:
            break

        # Skip if position already used
        if (random_x, random_y) in used_positions:
            continue

        patch = slide.read_region((random_x, random_y), 0, (patch_size, patch_size))
        patch = patch.convert("RGB")
        patch_np = np.array(patch)
        tissue_percentage = calculate_tissue_percentage(patch_np)

        # Save patches with sufficient tissue percentage
        if tissue_percentage > tissue_threshold:
            patch_path = os.path.join(output_dir, f"patch_{random_y}_{random_x}.png")
            Image.fromarray(patch_np).save(patch_path)
            print(f"Saved patch: {patch_path}")
            patches_saved += 1
            used_positions.add((random_x, random_y))  # Mark position as used

    if patches_saved < num_patches:
        print(f"Only {patches_saved} valid patches were found in grid-based approach.")

def calculate_tissue_percentage(patch_np, threshold=200):
    """
    Calculate the percentage of tissue in a patch
    
    Args:
        patch_np: Numpy array of the patch image
        threshold: RGB threshold below which a pixel is considered tissue
                  Values above threshold represent light/white areas (non-tissue)
                  For example, RGB(255,255,255) is white background
    
    Returns:
        Float representing the proportion of tissue pixels in the patch
    """
    tissue_pixels = np.sum(np.all(patch_np < threshold, axis=-1))
    total_pixels = patch_np.shape[0] * patch_np.shape[1]
    tissue_percentage = tissue_pixels / total_pixels
    return tissue_percentage

# Usage example
slide_path = '/Users/gozdesimsek/Desktop/thesis/Thesiscode/HistomicsTK/tests/7316UP-1206.ndpi'
create_and_save_valid_patches_grid(slide_path, patch_size=1024, num_patches=10, tissue_threshold=0.05)
