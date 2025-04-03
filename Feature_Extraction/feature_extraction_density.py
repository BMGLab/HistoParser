"""
Feature Extraction Module for Histopathology Images

This module provides functionality to extract various quantitative features from histopathology images.
It uses HistomicsTK to perform color deconvolution, nuclei segmentation, and feature computation.
Features extracted include:
- Intensity features: statistics of pixel intensities
- Morphometry features: size and shape of nuclei
- Haralick features: texture information
- Gradient features: edge and boundary information
- Fourier shape descriptors: shape analysis

The module processes images from multiple folders, aggregates features across images,
and saves both individual and mean features for further analysis.
"""
import collections
import os
import pandas as pd
import skimage.io
import skimage.measure
import numpy as np

import histomicstk.features as htk_features
import histomicstk.preprocessing.color_deconvolution as htk_cdeconv
import histomicstk.preprocessing.color_normalization as htk_cnorm
import histomicstk.segmentation.nuclear as htk_nuclear

class Cfg:
    def __init__(self):
        self.fdata_nuclei = None
        self.im_nuclei_stain = None
        self.im_nuclei_seg_mask = None
        self.nuclei_rprops = None

cfg = Cfg()

class FeatureExtraction:
    def __init__(self):
        self.intensity_features = None
        self.morphometry_features = None
        self.halalick_features = None
        self.gradient_features = None
        self.fsd_features = None

    def setup_image(self, input_image_file, args):
        """
        Set up image for feature extraction by performing color normalization,
        stain deconvolution, and nuclei segmentation.
        
        Args:
            input_image_file: Path to the input image
            args: Configuration parameters for segmentation
        """
        im_input = skimage.io.imread(input_image_file)[:, :, :3]
        
        # Color normalization
        im_input_nmzd = htk_cnorm.reinhard(im_input, args.reference_mu_lab, args.reference_std_lab)

        # Perform color deconvolution
        w = htk_cdeconv.rgb_separate_stains_macenko_pca(im_input_nmzd, im_input_nmzd.max())
        im_stains = htk_cdeconv.color_deconvolution(im_input_nmzd, w).Stains

        # Nuclei stain
        nuclei_channel = htk_cdeconv.find_stain_index(htk_cdeconv.stain_color_map['hematoxylin'], w)
        im_nuclei_stain = im_stains[:, :, nuclei_channel].astype(float)

        # Cytoplasm stain
        cytoplasm_channel = htk_cdeconv.find_stain_index(htk_cdeconv.stain_color_map['eosin'], w)
        im_cytoplasm_stain = im_stains[:, :, cytoplasm_channel].astype(float)

        # Nuclei segmentation
        im_nuclei_seg_mask = htk_nuclear.detect_nuclei_kofahi(
            im_nuclei_stain,
            im_nuclei_stain < args.foreground_threshold,
            args.min_radius,
            args.max_radius,
            args.min_nucleus_area,
            args.local_max_search_radius,
        )

        # Connected component analysis
        nuclei_rprops = skimage.measure.regionprops(im_nuclei_seg_mask)

        # Compute nuclei features
        fdata_nuclei = htk_features.compute_nuclei_features(
            im_nuclei_seg_mask, im_nuclei_stain.astype(np.uint8),
            im_cytoplasm=im_cytoplasm_stain.astype(np.uint8)
        )

        # Save results in the global config
        cfg.im_nuclei_stain = im_nuclei_stain
        cfg.im_nuclei_seg_mask = im_nuclei_seg_mask
        cfg.nuclei_rprops = nuclei_rprops
        cfg.fdata_nuclei = fdata_nuclei

    def compute_features(self):
        """
        Compute various feature sets from the segmented nuclei and stain images
        """
        # Compute all features
        self.intensity_features = htk_features.compute_intensity_features(cfg.im_nuclei_seg_mask, cfg.im_nuclei_stain.astype(np.uint8))
        self.morphometry_features = htk_features.compute_morphometry_features(cfg.im_nuclei_seg_mask)
        self.halalick_features = htk_features.compute_haralick_features(cfg.im_nuclei_seg_mask, cfg.im_nuclei_stain.astype(np.uint8))
        self.gradient_features = htk_features.compute_gradient_features(cfg.im_nuclei_seg_mask, cfg.im_nuclei_stain)
        self.fsd_features = htk_features.compute_fsd_features(cfg.im_nuclei_seg_mask, Fs=6)

    def save_features_to_csv(self, output_dir, image_name, folder_name):
        """
        Save extracted features to CSV file
        
        Args:
            output_dir: Base output directory
            image_name: Name of the processed image
            folder_name: Name of the folder for organizing outputs
        """
        # Combine all features into one dataframe
        all_features = pd.concat([self.intensity_features, 
                                  self.morphometry_features, 
                                  self.halalick_features,
                                  self.gradient_features,
                                  self.fsd_features], 
                                 axis=1)
        
        # Define the output folder for this image
        folder_output_dir = os.path.join(output_dir, folder_name)
        if not os.path.exists(folder_output_dir):
            os.makedirs(folder_output_dir)
        
        # Save the dataframe as a CSV file in the corresponding folder
        output_csv_path = os.path.join(folder_output_dir, f"{image_name}_features.csv")
        all_features.to_csv(output_csv_path, index=True)


    def aggregate_features(self, all_feature_dfs, folder_name):
        """
        Aggregate features across multiple images
        
        Args:
            all_feature_dfs: List of feature dataframes to aggregate
            folder_name: Name of the folder for output organization
            
        Returns:
            DataFrame with mean features
        """
        # Find the minimum row count among all CSVs
        min_rows = min([df.shape[0] for df in all_feature_dfs])
        
        # Resample all dataframes to match the minimum row count
        sampled_dfs = []
        for idx, df in enumerate(all_feature_dfs):
            if df.shape[0] > min_rows:
                sampled_df = df.sample(n=min_rows, random_state=42)  # Random sampling
                print(f"CSV {idx+1} - Reduced from {df.shape[0]} to {min_rows} rows.")
            else:
                sampled_df = df  # Already at minimum size
                print(f"CSV {idx+1} - Already at minimum row count {min_rows}.")
            sampled_dfs.append(sampled_df)

        # Combine all sampled DataFrames
        combined_df = pd.concat(sampled_dfs, axis=0)
        
        # Calculate mean features
        mean_features = combined_df.mean(axis=0)
        
        # Convert to DataFrame and add folder name as 'ImageID'
        mean_features_df = pd.DataFrame(mean_features).T
        mean_features_df.insert(0, 'ImageID', folder_name)
        
        return mean_features_df



def process_all_images(input_dir, output_dir):
    """
    Process all images in the input directory structure
    
    Args:
        input_dir: Input directory containing folders of images
        output_dir: Output directory for saving results
    """
    all_feature_dfs = []
    
    # Define parameters
    args = {
        'reference_mu_lab': [8.63234435, -0.11501964, 0.03868433],
        'reference_std_lab': [0.57506023, 0.10403329, 0.01364062],
        'min_radius': 12,
        'max_radius': 30,
        'foreground_threshold': 60,
        'min_nucleus_area': 80,
        'local_max_search_radius': 10,
    }
    args = collections.namedtuple('Parameters', args.keys())(**args)

    # Loop through all subfolders (RadiologyIDs) in the input directory
    for folder_name in os.listdir(input_dir):
        folder_path = os.path.join(input_dir, folder_name)

        # Only process folders that contain PNG files
        if os.path.isdir(folder_path):
            print(f"Processing folder {folder_name}...")
            all_feature_dfs_for_folder = []
            
            # Loop through all PNG files in the subfolder
            for image_name in os.listdir(folder_path):
                if image_name.endswith(".png"):
                    print(f"Processing {image_name}...")
                    input_image_path = os.path.join(folder_path, image_name)
                    fe = FeatureExtraction()
                    
                    # Setup image and compute features
                    fe.setup_image(input_image_path, args)
                    fe.compute_features()

                    # Save individual image features to CSV in the corresponding folder
                    fe.save_features_to_csv(output_dir, image_name, folder_name)

                    # Add to feature list for aggregation
                    all_feature_dfs_for_folder.append(fe.intensity_features)
                    all_feature_dfs_for_folder.append(fe.morphometry_features)
                    all_feature_dfs_for_folder.append(fe.halalick_features)
                    all_feature_dfs_for_folder.append(fe.gradient_features)
                    all_feature_dfs_for_folder.append(fe.fsd_features)

            # Aggregate all features across images in the folder
            mean_features = fe.aggregate_features(all_feature_dfs_for_folder, folder_name)
            
            # Save mean features to CSV (with features as columns) inside the corresponding folder
            folder_output_dir = os.path.join(output_dir, folder_name)
            if not os.path.exists(folder_output_dir):
                os.makedirs(folder_output_dir)
            
            mean_features.to_csv(os.path.join(folder_output_dir, f"{folder_name}_mean_features.csv"), index=False)

if __name__ == '__main__':
    # Define the input and output directories
    input_dir = './slides'  # Directory containing folders with PNG files
    output_dir = './output_density'  # Output directory for results

    # Ensure the output directory exists
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Process all images in the input directory
    process_all_images(input_dir, output_dir)
