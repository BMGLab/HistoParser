"""
Histopathology and MRI Data Integration Module

This module integrates histopathology features with MRI radiomic features by mapping
patient identifiers across different datasets. It creates a combined dataset that
links histopathology tissue characteristics with MRI imaging features.

The workflow includes:
1. Loading histopathology feature data and cleaned MRI radiomic data
2. Using a mapping table to link PatientID, ImageID, and SubjectID identifiers
3. Filtering and merging datasets based on these identifiers
4. Creating a final integrated dataset with features from both modalities

This combined dataset enables multimodal analysis of tumor characteristics
using both histopathology and MRI data.
"""
import pandas as pd

# Load required CSV files
combined_features = pd.read_csv('HistomicsTK/all_density_mean_features.csv')
cleaned_subject_data = pd.read_csv('MR/cleaned_subjects_data.csv')
mapping_data = pd.DataFrame({
    'PatientID': ['C1245129', 'C204057', 'C207624', 'C208854', 'C219555', 'C224106', 'C229764',
                  'C231855', 'C234192', 'C287328', 'C289419', 'C298152', 'C317832', 'C330255',
                  'C760878', 'C761370', 'C827913', 'C846363'],
    'ImageID': ['7316UP-3639', '7316UP-662', '7316UP-961', '7316UP-979', '7316UP-334', '7316UP-895', '7316UP-2110',
                '7316UP-421', '7316UP-1206', '7316UP-1135', '7316UP-587', '7316UP-574', '7316UP-1110', '7316UP-498',
                '7316UP-2726', '7316UP-2310', '7316UP-2527', '7316UP-2843'],
    'SubjectID': ["UPENN-GBM-00528_11", "UPENN-GBM-00145_11", "UPENN-GBM-00150_11", 
               "UPENN-GBM-00151_11", "UPENN-GBM-00127_11", "UPENN-GBM-00148_11", 
               "UPENN-GBM-00314_11", "UPENN-GBM-00133_11", "UPENN-GBM-00131_11",
               "UPENN-GBM-00140_11", "UPENN-GBM-00142_11", "UPENN-GBM-00134_11",
               "UPENN-GBM-00499_11", "UPENN-GBM-00128_11", "UPENN-GBM-00505_11",
               "UPENN-GBM-00493_11", "UPENN-GBM-00459_11", "UPENN-GBM-00460_11"]
})

# Print original number of samples
print(f"Original number of samples in combined_features: {len(combined_features)}")

# Filter combined_features to only include ImageIDs from mapping_data
combined_features_filtered = combined_features[combined_features['ImageID'].isin(mapping_data['ImageID'])]

print(f"Number of samples after filtering: {len(combined_features_filtered)}")

# First merge mapping_data with cleaned_subject_data on SubjectID
merged_data = pd.merge(mapping_data, cleaned_subject_data, on='SubjectID', how='inner')

# Then merge merged_data with filtered combined_features on ImageID
final_data = pd.merge(merged_data, combined_features_filtered, on='ImageID', how='inner')

# Save results to a new CSV file
final_data.to_csv('mr_and_histo.csv', index=False)

print("Matched data successfully saved to mr_and_histo.csv")
print(f"Number of samples in final dataset: {len(final_data)}")
