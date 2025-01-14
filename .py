import os
import numpy as np
from PIL import Image, ImageEnhance
import cv2
import hashlib

# Convert fingerprint image to grayscale data
def process_fingerprint_image(image_path, bit_size=8):
    image = Image.open(image_path).convert("I" if bit_size == 16 else "L")
    image_data = np.array(image).flatten()
    return image_data, image.size

# Generate a random 16-bit salt
def generate_salt():
    return os.urandom(16)

# Generate SHA-256 hash from salt or use 16-bit salt directly
def generate_encryption_key(salt, use_sha256=True):
    if use_sha256:
        return hashlib.sha256(salt).digest()
    else:
        return salt * (256 // len(salt))

# Encryption using XOR and selected key method based on bit size
def apply_encryption_techniques(fingerprint_data, salt, bit_size=8, use_sha256=True):
    # Adjust data type based on bit size
    if bit_size == 16:
        fingerprint_lattice = fingerprint_data.astype(np.uint16)
    else:
        fingerprint_lattice = fingerprint_data.astype(np.uint8)

    # Generate encryption key based on SHA-256 or 16-bit salt
    encryption_key = generate_encryption_key(salt, use_sha256)
    key_expanded = np.resize(np.frombuffer(encryption_key, dtype=np.uint8), fingerprint_lattice.shape)

    # XOR with the expanded key for encryption
    encrypted_data = np.bitwise_xor(fingerprint_lattice, key_expanded)

    return encrypted_data

# Decryption transformation (reverse of encryption)
def apply_decryption_techniques(encrypted_data, salt, bit_size=8, use_sha256=True):
    if bit_size == 16:
        decrypted_data = encrypted_data.astype(np.uint16)
    else:
        decrypted_data = encrypted_data.astype(np.uint8)

    # Generate decryption key based on SHA-256 or 16-bit salt
    decryption_key = generate_encryption_key(salt, use_sha256)
    key_expanded = np.resize(np.frombuffer(decryption_key, dtype=np.uint8), decrypted_data.shape)

    # XOR with the expanded key to reverse the encryption
    decrypted_data = np.bitwise_xor(decrypted_data, key_expanded)

    return decrypted_data

# Save image with enhanced clarity using CLAHE, adapted for bit depth
def save_image_with_clahe(data, original_size, output_path, bit_size=8):
    reshaped_array = data.reshape(original_size)
    mode = "I;16" if bit_size == 16 else "L"
    image = Image.fromarray(reshaped_array, mode=mode)

    # Convert to OpenCV format for CLAHE processing
    image_cv = np.array(image, dtype=np.uint16 if bit_size == 16 else np.uint8)

    # Apply CLAHE for 8-bit images only, as CLAHE is typically for 8-bit images
    if bit_size == 8:
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced_image_cv = clahe.apply(image_cv)
    else:
        enhanced_image_cv = image_cv

    # Convert back to PIL format
    enhanced_image = Image.fromarray(enhanced_image_cv, mode=mode)

    # Optional: Further enhance with slight contrast and sharpen
    enhancer = ImageEnhance.Contrast(enhanced_image)
    enhanced_image = enhancer.enhance(1.2)

    sharpener = ImageEnhance.Sharpness(enhanced_image)
    enhanced_image = sharpener.enhance(1.5)

    enhanced_image.save(output_path)

# Main function for encryption and saving images
def encrypt_and_save_image(image_path, output_path, salt_output_path, bit_size=8, use_sha256=True):
    fingerprint_data, original_size = process_fingerprint_image(image_path, bit_size)
    salt = generate_salt()
    encrypted_data = apply_encryption_techniques(fingerprint_data, salt, bit_size, use_sha256)

    # Save encrypted fingerprint data as an image
    save_image_with_clahe(encrypted_data, original_size, output_path, bit_size)

    with open(salt_output_path, 'wb') as f:
        f.write(salt)  # Save salt for decryption
    print("Encrypted image saved to:", output_path)
    print("Salt (16-bit) saved to:", salt_output_path)

    return encrypted_data

# Main function for decryption and saving
def decrypt_and_save_image(encrypted_image_path, salt_path, output_path, bit_size=8, use_sha256=True):
    encrypted_data, original_size = process_fingerprint_image(encrypted_image_path, bit_size)

    # Load the salt
    with open(salt_path, 'rb') as f:
        salt = f.read()

    # Apply decryption
    decrypted_data = apply_decryption_techniques(encrypted_data, salt, bit_size, use_sha256)

    # Save the decrypted image with enhanced clarity using CLAHE
    save_image_with_clahe(decrypted_data, original_size, output_path, bit_size)
    print("Decrypted image saved to:", output_path)

# Example usage with 8-bit or 16-bit depth
fingerprint_image_path = "/content/drive/MyDrive/Colab Notebooks/Image (5).png"
encrypted_image_path = "/content/drive/MyDrive/Colab Notebooks/encrypted_image.png"
decrypted_image_path = "/content/drive/MyDrive/Colab Notebooks/decrypted_image.png"
salt_path = "/content/drive/MyDrive/Colab Notebooks/salt.bin"

# Encrypt and save for an 8-bit image
encrypt_and_save_image(fingerprint_image_path, encrypted_image_path, salt_path, bit_size=8, use_sha256=True)

# Decrypt and save for an 8-bit image
decrypt_and_save_image(encrypted_image_path, salt_path, decrypted_image_path, bit_size=8, use_sha256=True)
