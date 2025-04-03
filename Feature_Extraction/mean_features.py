"""
Mean Features Aggregation Module

This module aggregates feature CSV files from multiple subdirectories into a single CSV file.
It processes the output_density directory structure, finds all mean_features.csv files,
and combines them into a single output file (all_density_features_histopathology.csv).
The script also performs validation by checking which folders are missing mean feature files.
"""
import pandas as pd
import os
import glob

# Specify the path to the output_density folder
base_dir = 'output_density'

# Create an empty list to combine all CSV files
all_data = []
found_files = False
total_folders = 0
mean_features_count = 0

# Dictionary to track which folders have mean_features.csv files
folders_with_mean_features = {}

# Use os.walk to find all {id}_mean_features.csv files in subdirectories
for root, dirs, files in os.walk(base_dir):
    if root != base_dir:  # Skip counting the main directory
        total_folders += 1
    has_mean_features = False
    
    for file in files:
        if file.endswith('_mean_features.csv'):
            found_files = True
            mean_features_count += 1
            has_mean_features = True
            file_path = os.path.join(root, file)
            # Read the CSV file and add to the all_data list
            df = pd.read_csv(file_path)
            all_data.append(df)
    
    # Save result for each folder
    if root != base_dir:  # Exclude main directory
        folders_with_mean_features[root] = has_mean_features

print(f"The output_density folder contains {total_folders} subdirectories.")
print(f"Of these, {mean_features_count} have '_mean_features.csv' files.")

print("\nFolders missing '_mean_features.csv' files:")
for folder, has_features in folders_with_mean_features.items():
    if not has_features:
        print(f"- {folder}")

if not found_files:
    print("\nWarning: No '_mean_features.csv' files found in subdirectories!")
else:
    # Combine all data into a single DataFrame
    combined_data = pd.concat(all_data, ignore_index=True)

    # Write results to a single CSV file
    combined_data.to_csv('all_density_features_histopathology.csv', index=False)
    print("\nAll files successfully combined into all_density_features_histopathology.csv.")
