import os
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

try:
    # Specify the directory where your processed data files are stored
    data_directory = 'D:\Academics\Semester 6\TY PROJECT\Processed Audio Files'
    labels_directory = 'D:\Academics\Semester 6\TY PROJECT\Labeled Files'

    # Initialize lists to store data and labels
    all_data = []
    all_labels = []

    # Loop through all files in the data directory
    for file_name in os.listdir(data_directory):
        if file_name.endswith(".npy"):  # Check if the file is a NumPy file
            file_path = os.path.join(data_directory, file_name)

            # Load data from the current file
            current_data = np.load(file_path)

            # Append the current data to the list
            all_data.append(current_data)

            # Extract the label from the file name (assuming the label is part of the file name)
            label = file_name.split('_')[0]  # Adjust this based on your file naming convention
            all_labels.append(label)

    # Convert the lists to NumPy arrays
    X = np.array(all_data)

    # Loop through all files in the labels directory
    for file_name in os.listdir(labels_directory):
        if file_name.endswith(".npy"):  # Check if the file is a NumPy file
            label_file_path = os.path.join(labels_directory, file_name)

            # Load labels from the current file
            current_labels = np.load(label_file_path)

            # Append the current labels to the list
            all_labels.extend(current_labels)

    # Convert the labels list to a NumPy array
    y = np.array(all_labels)

    # Encode labels if necessary
    label_encoder = LabelEncoder()
    y_encoded = label_encoder.fit_transform(y)

    # Split the data into training and testing sets
    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42)

    # Define your model
    model = models.Sequential([
        layers.Conv2D(32, (3, 3), activation='relu', input_shape=(num_frames, num_features, 1)),
        layers.MaxPooling2D((2, 2)),
        layers.Flatten(),
        layers.Dense(128, activation='relu'),
        layers.Dense(num_speakers, activation='softmax')
    ])

    model.compile(optimizer='adam', loss='sparse_categorical_crossentropy', metrics=['accuracy'])

    # Train the model
    model.fit(X_train, y_train, validation_data=(X_test, y_test), epochs=num_epochs, batch_size=batch_size)

    # Notify upon successful completion
    print("Model training completed successfully. Saving the model...")

    # Specify the locations where output files will be saved
    model_save_path = 'D:\Academics\Semester 6\TY PROJECT\Trained Model'
    history_save_path = 'D:\Academics\Semester 6\TY PROJECT\training_history'

    # Save the trained model
    model.save(model_save_path)

    # Save training history
    np.save(history_save_path, model.history.history)

    print("Model and training history saved.")

except Exception as e:
    # Alert in case of an error
    print(f"Error during model training: {e}")
    # Add additional error handling or logging as needed
