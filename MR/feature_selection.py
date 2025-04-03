"""
MRI Feature Selection Module

This module performs feature selection on MRI radiomic features using multiple methods:
1. ANOVA F-test: Identifies features with significant differences between groups
2. Mutual Information: Measures feature relevance based on mutual information with labels
3. Random Forest Importance: Uses Random Forest classifier to determine feature importance

The script generates visualizations of the selected features from each method and
saves the union of all selected features to a new CSV file for further analysis.
It also analyzes the overlap between features selected by different methods.
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif, mutual_info_classif
from sklearn.ensemble import RandomForestClassifier
from sklearn.cluster import KMeans
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Read the cleaned MRI data
df = pd.read_csv('cleaned_subjects_data.csv')

# Separate SubjectID and select features
subject_ids = df.iloc[:, 0].values
features = df.iloc[:, 1:]

# Normalize the data
scaler = StandardScaler()
normalized_features = scaler.fit_transform(features)

# Create labels with K-means (for feature selection)
kmeans = KMeans(n_clusters=3, random_state=42)
labels = kmeans.fit_predict(normalized_features)

# 1. Feature selection with ANOVA F-value
k_best_features = 20
selector_f = SelectKBest(score_func=f_classif, k=k_best_features)
selector_f.fit(normalized_features, labels)
f_scores = pd.DataFrame({
    'Feature': features.columns,
    'F_Score': selector_f.scores_
})
f_scores = f_scores.sort_values('F_Score', ascending=False)

# 2. Feature selection with Mutual Information
selector_mi = SelectKBest(score_func=mutual_info_classif, k=k_best_features)
selector_mi.fit(normalized_features, labels)
mi_scores = pd.DataFrame({
    'Feature': features.columns,
    'MI_Score': selector_mi.scores_
})
mi_scores = mi_scores.sort_values('MI_Score', ascending=False)

# 3. Feature importance scores with Random Forest
rf = RandomForestClassifier(n_estimators=100, random_state=42)
rf.fit(normalized_features, labels)
importance_scores = pd.DataFrame({
    'Feature': features.columns,
    'Importance': rf.feature_importances_
})
importance_scores = importance_scores.sort_values('Importance', ascending=False)

# Create output directory if it doesn't exist
if not os.path.exists('feature_selection_results'):
    os.makedirs('feature_selection_results')

# Visualization
plt.figure(figsize=(15, 15))

# 1. F-scores
plt.subplot(3, 1, 1)
sns.barplot(x='F_Score', y='Feature', data=f_scores.head(20))
plt.title('Top 20 MRI Features (ANOVA F-score)', fontsize=12)

# 2. Mutual Information scores
plt.subplot(3, 1, 2)
sns.barplot(x='MI_Score', y='Feature', data=mi_scores.head(20))
plt.title('Top 20 MRI Features (Mutual Information)', fontsize=12)

# 3. Random Forest importance
plt.subplot(3, 1, 3)
sns.barplot(x='Importance', y='Feature', data=importance_scores.head(20))
plt.title('Top 20 MRI Features (Random Forest Importance)', fontsize=12)

plt.tight_layout()
plt.savefig('feature_selection_results/mri_feature_importance.png', dpi=300, bbox_inches='tight')

# Select the most important features (top 20 from each method)
top_features_f = set(f_scores.head(20)['Feature'])
top_features_mi = set(mi_scores.head(20)['Feature'])
top_features_rf = set(importance_scores.head(20)['Feature'])

# Combine and remove duplicates
selected_features = list(top_features_f.union(top_features_mi, top_features_rf))

# Create a new DataFrame with selected features
selected_df = pd.DataFrame({df.columns[0]: subject_ids})
for feature in selected_features:
    selected_df[feature] = df[feature]

# Save selected features to CSV
selected_df.to_csv('feature_selection_results/mri_selected_features.csv', index=False)

# Print results
print("\nNumber of MRI features selected by each method:")
print(f"ANOVA F-test: {len(top_features_f)} features")
print(f"Mutual Information: {len(top_features_mi)} features")
print(f"Random Forest: {len(top_features_rf)} features")

# Calculate feature overlaps
f_mi_overlap = len(top_features_f.intersection(top_features_mi))
f_rf_overlap = len(top_features_f.intersection(top_features_rf))
mi_rf_overlap = len(top_features_mi.intersection(top_features_rf))
all_overlap = len(top_features_f.intersection(top_features_mi, top_features_rf))

print("\nFeature overlaps:")
print(f"Between ANOVA and MI: {f_mi_overlap} features")
print(f"Between ANOVA and RF: {f_rf_overlap} features")
print(f"Between MI and RF: {mi_rf_overlap} features")
print(f"Among all three methods: {all_overlap} features")

print(f"\nTotal unique MRI features selected: {len(selected_features)}")
print("\nSelected features saved to 'feature_selection_results/mri_selected_features.csv'")
print("Feature importance plots saved to 'feature_selection_results/mri_feature_importance.png'")
