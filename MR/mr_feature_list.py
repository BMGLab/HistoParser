"""
MR Feature Processing Module

This module processes MRI radiomic features extracted using the CaPTk toolbox.
It filters multiple radiomic feature CSV files based on specified subject IDs,
merges the filtered data, and performs cleaning operations to handle missing values.

The workflow includes:
1. Loading radiomic feature files from the CaPTk output folder
2. Filtering data for specific subjects of interest
3. Merging filtered data from multiple files
4. Analyzing and handling missing values
5. Creating a cleaned dataset with complete features

This module is part of the MRI data processing pipeline for histopathology-MRI correlation analysis.
"""
import pandas as pd
import os

# Define the path to the folder with the CSV files
folder_path = './radiomic_features_CaPTk'

# List of SubjectIDs to filter (these have "_11" appended)
subject_ids = ["UPENN-GBM-00528_11", "UPENN-GBM-00145_11", "UPENN-GBM-00150_11", 
               "UPENN-GBM-00151_11", "UPENN-GBM-00127_11", "UPENN-GBM-00148_11", 
               "UPENN-GBM-00314_11", "UPENN-GBM-00133_11", "UPENN-GBM-00131_11",
               "UPENN-GBM-00140_11", "UPENN-GBM-00142_11", "UPENN-GBM-00134_11",
               "UPENN-GBM-00499_11", "UPENN-GBM-00128_11", "UPENN-GBM-00505_11",
               "UPENN-GBM-00493_11", "UPENN-GBM-00459_11", "UPENN-GBM-00460_11"]

# List to hold filtered dataframes
dfs = []

# Initialize counters
processed_files_count = 0
skipped_files_count = 0

# List to keep track of files that didn't have matching rows
files_with_no_matching_rows = []

# Loop through all CSV files in the directory
for csv_file in os.listdir(folder_path):
    if csv_file.endswith('.csv'):
        processed_files_count += 1
        file_path = os.path.join(folder_path, csv_file)
        
        # Load the CSV file
        print(f"Processing file: {csv_file}")
        df = pd.read_csv(file_path)
        
        # Assuming the first column contains 'SubjectID', filter based on subject_ids
        filtered_df = df[df.iloc[:, 0].isin(subject_ids)]
        
        if filtered_df.empty:
            # Log files that had no matching rows
            files_with_no_matching_rows.append(csv_file)
            print(f"No matching SubjectIDs found in file: {csv_file}")
            skipped_files_count += 1
        else:
            # Set 'SubjectID' as the index for merging
            filtered_df.set_index(filtered_df.columns[0], inplace=True)
            
            # Add the filtered dataframe to the list
            dfs.append(filtered_df)

# After looping through all the files, check if any were skipped
print(f"\nTotal files processed: {processed_files_count}")
print(f"Files with no matching SubjectIDs: {skipped_files_count}")
print(f"Files without matching rows: {files_with_no_matching_rows}")

# If we have any data to merge
if len(dfs) > 0:
    # Merge all dataframes side by side on the 'SubjectID'
    merged_df = pd.concat(dfs, axis=1)

    # Reset the index (optional, based on how you want the final dataframe to look)
    merged_df.reset_index(inplace=True)

    # Save the merged dataframe to a new CSV file
    merged_df.to_csv('merged_subjects_data.csv', index=False)

    print("Merged data saved to 'merged_subjects_data.csv'")
else:
    print("No data was merged as no matching SubjectIDs were found in any file.")


# Count missing values in merged DataFrame
missing_values_count = merged_df.isnull().sum()

# Total missing values in the DataFrame
total_missing_values = merged_df.isnull().sum().sum()

# Save missing values count to a CSV file
missing_values_count.to_csv('missing_values_count.csv', index=True)

# Drop columns with missing values
cleaned_df = merged_df.dropna(axis=1)

# Save the cleaned dataframe to a new CSV file
cleaned_df.to_csv('cleaned_subjects_data.csv', index=False)

print("Cleaned data saved to 'cleaned_subjects_data.csv'")
