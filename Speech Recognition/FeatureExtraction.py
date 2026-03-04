import os
import librosa
import numpy as np


def extract_mfcc(audio_file, n_mfcc=13, hop_length=512, n_fft=2048):
    # Load audio file
    y, sr = librosa.load(audio_file)

    # Extract MFCCs
    mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=n_mfcc, hop_length=hop_length, n_fft=n_fft)

    # Normalize MFCCs
    mfccs = (mfccs - np.mean(mfccs)) / np.std(mfccs)

    return mfccs


def process_files_in_directory(directory, output_path):
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith(".flac"):  # Adjust the file extension as needed
                audio_file_path = os.path.join(root, file)
                mfccs = extract_mfcc(audio_file_path)
                # Do something with the extracted MFCCs, e.g., save to a file or perform further analysis

                # Specify the output path to store the processed files
                output_file_path = os.path.join(output_path, f"{os.path.splitext(file)[0]}_processed.npy")

                # Save the processed MFCCs to the specified output path
                np.save(output_file_path, mfccs)

    print("Processing complete.")


# Specify the root directory where your audio files are stored
root_directory = 'D:\Academics\Semester 6\TY PROJECT\LibriSpeech'

# Specify the output directory where you want to store the processed files
output_directory = 'D:\Academics\Semester 6\TY PROJECT\Processed Audio Files'

process_files_in_directory(root_directory, output_directory)
