import os
import numpy as np
from sklearn.cluster import KMeans

try:
    # Specify the directory where your processed data files are stored
    directory_path = 'D:\Academics\Semester 6\TY PROJECT\Processed Audio Files'

    # Specify the directory where you want to store the labeled files
    labeled_directory_path = 'D:\Academics\Semester 6\TY PROJECT\Labeled Files'

    # Create the labeled directory if it doesn't exist
    os.makedirs(labeled_directory_path, exist_ok=True)

    # Initialize an empty list to store data from all files
    all_data = []

    # Find the maximum number of columns across all files
    max_columns = 0

    # Loop through all files in the directory
    for file_name in os.listdir(directory_path):
        if file_name.endswith(".npy"):  # Check if the file is a NumPy file
            file_path = os.path.join(directory_path, file_name)

            # Load data from the current file
            current_data = np.load(file_path)

            # Find the maximum number of columns
            max_columns = max(max_columns, current_data.shape[1])

            # Append the current data to the list
            all_data.append(current_data)

    # Pad or truncate each array to the maximum number of columns
    padded_data = [np.pad(data, ((0, 0), (0, max_columns - data.shape[1])), mode='constant') for data in all_data]

    # Concatenate all padded data into a single NumPy array
    X = np.concatenate(padded_data, axis=0)

    # Apply k-means clustering (adjust the number of clusters based on your needs)
    num_clusters = 5
    kmeans = KMeans(n_clusters=num_clusters, random_state=42)
    cluster_labels = kmeans.fit_predict(X)

    # Save each cluster separately
    for cluster_id in range(num_clusters):
        cluster_mask = (cluster_labels == cluster_id)
        cluster_data = X[cluster_mask]

        # Save the cluster data to a labeled file
        labeled_file_path = os.path.join(labeled_directory_path, f'cluster_{cluster_id}_data.npy')
        np.save(labeled_file_path, cluster_data)

    print("Clustering process completed successfully. Labeled files saved.")

except Exception as e:
    print(f"Error during clustering process: {e}")
    # Add additional error handling or logging as needed
