"""
Histopathology Image Clustering Module

This module performs hierarchical clustering analysis on selected features from histopathology images.
It visualizes the clustering results using multiple methods:
1. Hierarchical clustering with dendrogram visualization
2. Principal Component Analysis (PCA) for dimensionality reduction and visualization
3. Uniform Manifold Approximation and Projection (UMAP) for non-linear dimensionality reduction
4. Heatmap visualization of feature values across samples

The module includes functionality to:
- Normalize feature data 
- Perform hierarchical clustering
- Analyze PCA component contributions
- Track patient IDs in visualizations
- Identify cluster-specific features using statistical analysis
- Save results to various output files for further analysis

This is the final analytical step after feature selection has been performed.
"""
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from scipy.cluster.hierarchy import dendrogram, linkage, fcluster
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
import seaborn as sns
import umap
from scipy.stats import f_oneway

# Read the data with selected features
df = pd.read_csv('histopathology_selected_features.csv')

# Read radiology mapping file
mapping_df = pd.read_csv('thesis_codes_deneme/radiology_mapping.csv')

# Map ImageIDs to PatientIDs
id_to_patient = dict(zip(mapping_df['ImageID'], mapping_df['PatientID']))

# Separate ImageID and select features
features = df.drop('ImageID', axis=1)
image_ids = df['ImageID'].values

# Find PatientID for each ImageID
patient_ids = [id_to_patient.get(img_id, 'Unknown') for img_id in image_ids]

# Different marker styles for unique PatientIDs
unique_patients = list(set(patient_ids))
markers = ['o', 's', '^', 'D', 'v', '<', '>', 'p', 'h', '8', 'P', '*', 'H', '+', 'x', 'X', 'd', '|', '_', 
           '1', '2', '3', '4',   '$\u2660$', '$\u2661$', '$\u2662$', '$\u2663$',
           '$\u25A0$', '$\u25A1$', '$\u25A2$', '$\u25A3$', '$\u25A4$', '$\u25A5$', '$\u25A6$', '$\u25A7$',
           '$\u25B2$', '$\u25B3$', '$\u25B6$', '$\u25B7$', '$\u25BC$', '$\u25BD$', '$\u25C0$', '$\u25C1$',
           '$\u25C6$', '$\u25C7$', '$\u25C8$', '$\u25C9$', '$\u25CA$', '$\u25CB$', '$\u25CC$', '$\u25CD$',
           '$\u25CE$', '$\u25CF$', '$\u25D0$', '$\u25D1$', '$\u25D2$', '$\u25D3$', '$\u25D4$', '$\u25D5$',
           '$\u25D6$', '$\u25D7$', '$\u25D8$', '$\u25D9$', '$\u25DA$', '$\u25DB$', '$\u25DC$', '$\u25DD$',
           '$\u25DE$', '$\u25DF$', '$\u25E0$', '$\u25E1$', '$\u25E2$', '$\u25E3$', '$\u25E4$', '$\u25E5$']
# If number of patients exceeds marker list, replicate markers
if len(unique_patients) > len(markers):
    markers = markers * (len(unique_patients) // len(markers) + 1)
patient_markers = {pid: marker for pid, marker in zip(unique_patients, markers)}

# Normalize the data
scaler = StandardScaler()
normalized_features = scaler.fit_transform(features)

# Apply Hierarchical Clustering
linkage_matrix = linkage(normalized_features, method='ward')

# Create 2x2 subplot
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(20, 16))

# 1. Draw dendrogram
dendrogram(linkage_matrix, ax=ax1, labels=image_ids, leaf_rotation=90)
ax1.set_title('Hierarchical Clustering Dendrogram\n(Selected Features)', fontsize=14)
ax1.set_xlabel('Sample ID', fontsize=12)
ax1.set_ylabel('Distance', fontsize=12)

# Determine automatic cutting threshold
threshold = 0.39 * np.max(linkage_matrix[:, 2])
ax1.axhline(y=threshold, color='r', linestyle='--', label='Cutting Line')
ax1.legend()

# Distance-based clustering
cluster_labels = fcluster(linkage_matrix, threshold, criterion='distance')

# Automatically generate colors based on number of clusters
n_clusters = len(np.unique(cluster_labels))
cluster_colors = plt.cm.tab10(np.linspace(0, 1, n_clusters))

# Reduce to 2 dimensions with PCA
pca = PCA(n_components=2)
features_2d_pca = pca.fit_transform(normalized_features)

# Analyze PCA component loadings
pca_components = pd.DataFrame(
    pca.components_.T,
    columns=['PC1', 'PC2'],
    index=features.columns
)

# Calculate contribution of each feature
loadings = pd.DataFrame(
    pca.components_.T * np.sqrt(pca.explained_variance_),
    columns=['PC1', 'PC2'],
    index=features.columns
)

# Show features contributing most to components
print("\nPCA Component Analysis:")
print("\nFeatures contributing most to PC1 ({}% variance):".format(
    round(pca.explained_variance_ratio_[0] * 100, 1)))
print(loadings.sort_values('PC1', key=abs, ascending=False)['PC1'].head())

print("\nFeatures contributing most to PC2 ({}% variance):".format(
    round(pca.explained_variance_ratio_[1] * 100, 1)))
print(loadings.sort_values('PC2', key=abs, ascending=False)['PC2'].head())

# 2. PCA visualization - separate scatter plot for each patient
for pid in unique_patients:
    mask = [p == pid for p in patient_ids]
    if any(mask):
        ax2.scatter(features_2d_pca[mask, 0], features_2d_pca[mask, 1],
                   c=[cluster_colors[i-1] for i in cluster_labels[mask]],
                   marker=patient_markers[pid], s=100, label=f'Patient {pid}')

ax2.set_title('PCA Visualization of Clusters\n(Total Explained Variance: {}%)'.format(
    round((pca.explained_variance_ratio_[0] + pca.explained_variance_ratio_[1]) * 100, 1)), 
    fontsize=14)
ax2.set_xlabel(f'PC1 (Explained Variance: {pca.explained_variance_ratio_[0]:.2%})', fontsize=12)
ax2.set_ylabel(f'PC2 (Explained Variance: {pca.explained_variance_ratio_[1]:.2%})', fontsize=12)

# Add ImageID to each point (PCA)
for i, txt in enumerate(image_ids):
    ax2.annotate(txt, (features_2d_pca[i, 0], features_2d_pca[i, 1]), 
                fontsize=8, xytext=(5, 5), textcoords='offset points')

# Set up UMAP parameters
reducer = umap.UMAP(
    n_neighbors=15,
    min_dist=0.1,
    metric='euclidean',
    random_state=42
)
embedding = reducer.fit_transform(normalized_features)

# 3. UMAP visualization - separate scatter plot for each patient
for pid in unique_patients:
    mask = [p == pid for p in patient_ids]
    if any(mask):
        ax3.scatter(embedding[mask, 0], embedding[mask, 1],
                   c=[cluster_colors[i-1] for i in cluster_labels[mask]],
                   marker=patient_markers[pid], s=100, label=f'Patient {pid}')

ax3.set_title('UMAP Visualization of Clusters\n(Selected Features)', fontsize=14)
ax3.set_xlabel('UMAP1', fontsize=12)
ax3.set_ylabel('UMAP2', fontsize=12)

# Add ImageID to each point (UMAP)
for i, txt in enumerate(image_ids):
    ax3.annotate(txt, (embedding[i, 0], embedding[i, 1]), 
                fontsize=8, xytext=(5, 5), textcoords='offset points')

# 4. Heatmap visualization
sorted_indices = np.argsort(cluster_labels)
sorted_features = normalized_features[sorted_indices]
sorted_ids = image_ids[sorted_indices]
sorted_clusters = cluster_labels[sorted_indices]

# Draw heatmap
fig_heatmap = plt.figure(figsize=(15, 20))
ax_heatmap = fig_heatmap.add_subplot(111)
sns.heatmap(sorted_features, ax=ax_heatmap, cmap='viridis', 
            xticklabels=features.columns, yticklabels=sorted_ids,
            cbar_kws={'label': 'Standardized Value'})

# Assign different colors for each cluster (using tab10 palette for darker colors)
cluster_colors_text = plt.cm.tab10(np.linspace(0, 1, len(np.unique(cluster_labels))))

# Color y-axis labels by cluster
ax_heatmap.set_yticklabels(ax_heatmap.get_yticklabels(), fontsize=8)
[label.set_color(cluster_colors_text[cluster-1]) for label, cluster in zip(ax_heatmap.get_yticklabels(), sorted_clusters)]

ax_heatmap.set_title('Feature Heatmap\n(Selected Features, Sorted by Clusters)', fontsize=14, pad=20)
ax_heatmap.set_xlabel('Features', fontsize=12)
ax_heatmap.set_ylabel('Samples', fontsize=12)

# Rotate and adjust x-axis labels
plt.xticks(rotation=90, ha='right')
# Adjust y-axis labels
plt.yticks(rotation=0)

# Increase left and bottom margins
plt.subplots_adjust(left=0.2, bottom=0.2)
plt.tight_layout()
plt.savefig('heatmap.pdf', format='pdf', dpi=300, bbox_inches='tight')
plt.close()

# Add legend
# Cluster legend
legend_elements = [plt.Line2D([0], [0], marker='o', color='w', 
                            markerfacecolor=cluster_colors[i], label=f'Cluster {i+1}', 
                            markersize=10)
                  for i in range(n_clusters)]

# Patient legend
patient_legend = [plt.Line2D([0], [0], marker=marker, color='gray', 
                           label=f'Patient {pid}', markersize=10)
                 for pid, marker in patient_markers.items()]

# Combine legends
ax2.legend(handles=legend_elements + patient_legend, title='Clusters & Patients', 
          bbox_to_anchor=(1.05, 1), loc='upper left')
ax3.legend(handles=legend_elements + patient_legend, title='Clusters & Patients',
          bbox_to_anchor=(1.05, 1), loc='upper left')

# Cluster-based feature analysis
print("\nCluster-Based Feature Analysis:")
cluster_features = []
for cluster in sorted(np.unique(cluster_labels)):
    cluster_data = normalized_features[cluster_labels == cluster]
    mean_features = np.mean(cluster_data, axis=0)
    cluster_features.append(mean_features)

# Find top 5 discriminative features
feature_importance = np.std(cluster_features, axis=0)
top5_idx = np.argsort(feature_importance)[-5:][::-1]
top5_features = features.columns[top5_idx]
print(f"\nTop 5 Discriminative Features: {', '.join(top5_features)}")

# Save cluster centers
centers_df = pd.DataFrame(cluster_features, 
                         columns=features.columns,
                         index=[f'Cluster {i+1}' for i in range(n_clusters)])
centers_df.to_csv('histo_cluster_centers.csv')

# Feature significance with ANOVA
anova_results = []
for feature in features.columns:
    groups = [normalized_features[cluster_labels == cl, idx] 
             for cl, idx in zip(sorted(np.unique(cluster_labels)), 
                             [features.columns.get_loc(feature)]*n_clusters)]
    f_val, p_val = f_oneway(*groups)
    anova_results.append({'Feature': feature, 
                         'F-value': f_val, 
                         'p-value': p_val})

anova_df = pd.DataFrame(anova_results)
significant_features = anova_df[anova_df['p-value'] < 0.05].sort_values('F-value', ascending=False)
print(f"\nSignificant Features (ANOVA, p<0.05):\n{significant_features[['Feature', 'F-value']].to_string(index=False)}")

# Save main figure
plt.tight_layout()
plt.savefig('histopathology_clustering_selected_features.png', dpi=300, bbox_inches='tight')

# Create separate PDF for each subplot
# Dendrogram
fig_dendrogram = plt.figure(figsize=(10, 8))
ax_dendrogram = fig_dendrogram.add_subplot(111)
dendrogram(linkage_matrix, ax=ax_dendrogram, labels=image_ids, leaf_rotation=90)
ax_dendrogram.set_title('Hierarchical Clustering Dendrogram\n(Selected Features)', fontsize=14)
ax_dendrogram.set_xlabel('Sample ID', fontsize=12)
ax_dendrogram.set_ylabel('Distance', fontsize=12)
ax_dendrogram.axhline(y=threshold, color='r', linestyle='--', label='Cutting Line')
ax_dendrogram.legend()
plt.tight_layout()
plt.savefig('dendrogram.pdf', format='pdf', dpi=300, bbox_inches='tight')
plt.close()

# PCA visualization
fig_pca = plt.figure(figsize=(10, 8))
ax_pca = fig_pca.add_subplot(111)
for pid in unique_patients:
    mask = [p == pid for p in patient_ids]
    if any(mask):
        ax_pca.scatter(features_2d_pca[mask, 0], features_2d_pca[mask, 1],
                     c=[cluster_colors[i-1] for i in cluster_labels[mask]],
                     marker=patient_markers[pid], s=100, label=f'Patient {pid}')

ax_pca.set_title('PCA Visualization of Clusters\n(Total Explained Variance: {}%)'.format(
    round((pca.explained_variance_ratio_[0] + pca.explained_variance_ratio_[1]) * 100, 1)), 
    fontsize=14)
ax_pca.set_xlabel(f'PC1 (Explained Variance: {pca.explained_variance_ratio_[0]:.2%})', fontsize=12)
ax_pca.set_ylabel(f'PC2 (Explained Variance: {pca.explained_variance_ratio_[1]:.2%})', fontsize=12)

# Add ImageID to each point
for i, txt in enumerate(image_ids):
    ax_pca.annotate(txt, (features_2d_pca[i, 0], features_2d_pca[i, 1]), 
                  fontsize=8, xytext=(5, 5), textcoords='offset points')

# Combined legend
ax_pca.legend(handles=legend_elements + patient_legend, title='Clusters & Patients', 
            loc='upper center', bbox_to_anchor=(0.5, -0.15), ncol=3)

plt.tight_layout()
plt.savefig('pca.pdf', format='pdf', dpi=300, bbox_inches='tight')
plt.close()

# UMAP visualization
fig_umap = plt.figure(figsize=(10, 8))
ax_umap = fig_umap.add_subplot(111)
for pid in unique_patients:
    mask = [p == pid for p in patient_ids]
    if any(mask):
        ax_umap.scatter(embedding[mask, 0], embedding[mask, 1],
                       c=[cluster_colors[i-1] for i in cluster_labels[mask]],
                       marker=patient_markers[pid], s=100, label=f'Patient {pid}')

ax_umap.set_title('UMAP Visualization of Clusters\n(Selected Features)', fontsize=14)
ax_umap.set_xlabel('UMAP1', fontsize=12)
ax_umap.set_ylabel('UMAP2', fontsize=12)

# Add ImageID to each point
for i, txt in enumerate(image_ids):
    ax_umap.annotate(txt, (embedding[i, 0], embedding[i, 1]), 
                    fontsize=8, xytext=(5, 5), textcoords='offset points')

# Combined legend
ax_umap.legend(handles=legend_elements + patient_legend, title='Clusters & Patients', 
            loc='upper center', bbox_to_anchor=(0.5, -0.15), ncol=3)

plt.tight_layout()
plt.savefig('umap.pdf', format='pdf', dpi=300, bbox_inches='tight')
plt.close()

print("\nGörselleştirmeler aşağıdaki dosyalara kaydedildi:")
print("1. dendrogram.pdf")
print("2. pca.pdf")
print("3. umap.pdf")
print("4. heatmap.pdf")

# Cluster bilgilerini kaydet ve hasta bilgisini ekle
results_df = pd.DataFrame({
    'ImageID': image_ids,
    'PatientID': patient_ids,
    'Cluster': cluster_labels
})
results_df = results_df.sort_values(['Cluster', 'PatientID'])
results_df.to_csv('histopathology_cluster_results_selected_features.csv', index=False)

# Cluster istatistiklerini yazdır
unique_clusters = np.unique(cluster_labels)
print(f"\nToplam {len(unique_clusters)} cluster bulundu:")
for cluster in sorted(unique_clusters):
    cluster_size = np.sum(cluster_labels == cluster)
    print(f"\nCluster {cluster}: {cluster_size} örnek")
    cluster_samples = results_df[results_df['Cluster'] == cluster]
    print("Örnekler:")
    for pid in cluster_samples['PatientID'].unique():
        patient_samples = cluster_samples[cluster_samples['PatientID'] == pid]
        print(f"Patient {pid}: {', '.join(patient_samples['ImageID'])}")

print("\nClustering tamamlandı. Sonuçlar 'histopathology_clustering_selected_features.png' ve 'cluster_results_selected_features.csv' dosyalarına kaydedildi.") 