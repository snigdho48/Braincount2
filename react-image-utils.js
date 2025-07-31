/**
 * React.js Image Utilities for Compressed Base64 Images
 * 
 * This utility provides functions to handle compressed base64 images
 * from the Django backend Billboard API.
 */

/**
 * Decompress base64 image data using pako (gzip decompression)
 * @param {string} compressedBase64 - Compressed base64 string
 * @returns {string} - Decompressed base64 string
 */
export const decompressImageBase64 = async (compressedBase64) => {
  try {
    // Import pako dynamically to avoid SSR issues
    const pako = await import('pako');
    
    // Decode base64 to Uint8Array
    const compressedBytes = Uint8Array.from(atob(compressedBase64), c => c.charCodeAt(0));
    
    // Decompress using pako
    const decompressedBytes = pako.inflate(compressedBytes);
    
    // Convert back to base64
    const decompressedBase64 = btoa(String.fromCharCode(...decompressedBytes));
    
    return decompressedBase64;
  } catch (error) {
    console.warn('Decompression failed, returning original:', error);
    // Return original if decompression fails
    return compressedBase64;
  }
};

/**
 * Get image data URL for display
 * @param {Object} imageData - Image object from API
 * @param {boolean} decompress - Whether to decompress the image
 * @returns {Promise<string>} - Data URL for image display
 */
export const getImageDataUrl = async (imageData, decompress = true) => {
  try {
    let base64Data = imageData.data;
    
    // Decompress if needed
    if (decompress && imageData.compressed) {
      base64Data = await decompressImageBase64(base64Data);
    }
    
    // Return data URL
    return `data:image/${imageData.type || 'jpeg'};base64,${base64Data}`;
  } catch (error) {
    console.error('Error creating data URL:', error);
    return null;
  }
};

/**
 * React Hook for handling compressed images
 * @param {Object} imageData - Image object from API
 * @param {boolean} decompress - Whether to decompress the image
 * @returns {Object} - { dataUrl, loading, error }
 */
export const useCompressedImage = (imageData, decompress = true) => {
  const [dataUrl, setDataUrl] = React.useState(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState(null);

  React.useEffect(() => {
    if (!imageData) {
      setLoading(false);
      return;
    }

    const loadImage = async () => {
      try {
        setLoading(true);
        setError(null);
        
        const url = await getImageDataUrl(imageData, decompress);
        setDataUrl(url);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };

    loadImage();
  }, [imageData, decompress]);

  return { dataUrl, loading, error };
};

/**
 * React Component for displaying compressed images
 * @param {Object} props - Component props
 * @param {Object} props.imageData - Image object from API
 * @param {boolean} props.decompress - Whether to decompress the image
 * @param {string} props.alt - Alt text for image
 * @param {string} props.className - CSS class name
 * @param {Object} props.style - Inline styles
 * @param {Function} props.onLoad - On load callback
 * @param {Function} props.onError - On error callback
 */
export const CompressedImage = React.memo(({
  imageData,
  decompress = true,
  alt = '',
  className = '',
  style = {},
  onLoad = null,
  onError = null,
  ...props
}) => {
  const { dataUrl, loading, error } = useCompressedImage(imageData, decompress);

  if (loading) {
    return <div className={`image-loading ${className}`} style={style}>Loading...</div>;
  }

  if (error || !dataUrl) {
    return (
      <div className={`image-error ${className}`} style={style}>
        {error || 'Failed to load image'}
      </div>
    );
  }

  return (
    <img
      src={dataUrl}
      alt={alt}
      className={className}
      style={style}
      onLoad={onLoad}
      onError={onError}
      {...props}
    />
  );
});

/**
 * Utility function to get image size in bytes
 * @param {string} base64Data - Base64 encoded image data
 * @returns {number} - Size in bytes
 */
export const getImageSize = (base64Data) => {
  try {
    // Remove data URL prefix if present
    if (base64Data.startsWith('data:image/')) {
      base64Data = base64Data.split(',')[1];
    }
    
    // Calculate size from base64
    const padding = base64Data.endsWith('==') ? 2 : base64Data.endsWith('=') ? 1 : 0;
    return (base64Data.length * 3) / 4 - padding;
  } catch (error) {
    console.error('Error calculating image size:', error);
    return 0;
  }
};

/**
 * Utility function to format file size
 * @param {number} bytes - Size in bytes
 * @returns {string} - Formatted size string
 */
export const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

/**
 * Utility function to compress image on client side before upload
 * @param {File} file - Image file
 * @param {number} quality - JPEG quality (0-1)
 * @param {number} maxWidth - Maximum width
 * @param {number} maxHeight - Maximum height
 * @returns {Promise<string>} - Compressed base64 string
 */
export const compressImageFile = (file, quality = 0.8, maxWidth = 1920, maxHeight = 1080) => {
  return new Promise((resolve, reject) => {
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d');
    const img = new Image();
    
    img.onload = () => {
      try {
        // Calculate new dimensions
        let { width, height } = img;
        
        if (width > maxWidth || height > maxHeight) {
          const ratio = Math.min(maxWidth / width, maxHeight / height);
          width *= ratio;
          height *= ratio;
        }
        
        // Set canvas dimensions
        canvas.width = width;
        canvas.height = height;
        
        // Draw and compress
        ctx.drawImage(img, 0, 0, width, height);
        const compressedDataUrl = canvas.toDataURL('image/jpeg', quality);
        
        // Convert to base64
        const base64Data = compressedDataUrl.split(',')[1];
        resolve(base64Data);
      } catch (error) {
        reject(error);
      }
    };
    
    img.onerror = reject;
    img.src = URL.createObjectURL(file);
  });
};

/**
 * Example usage in React component:
 * 
 * import React from 'react';
 * import { useCompressedImage, CompressedImage, compressImageFile } from './react-image-utils';
 * 
 * const BillboardImage = ({ billboard }) => {
 *   const [uploading, setUploading] = React.useState(false);
 * 
 *   const handleImageUpload = async (file) => {
 *     try {
 *       setUploading(true);
 *       
 *       // Compress on client side
 *       const compressedBase64 = await compressImageFile(file, 0.8, 1920, 1080);
 *       
 *       // Send to API
 *       const response = await fetch(`/api/monitoring/billboards/${billboard.id}/add_image/`, {
 *         method: 'POST',
 *         headers: { 'Content-Type': 'application/json' },
 *         body: JSON.stringify({
 *           image_data: compressedBase64,
 *           caption: 'Uploaded image',
 *           compress: true,
 *           quality: 85,
 *           max_width: 1920,
 *           max_height: 1080
 *         })
 *       });
 *       
 *       if (response.ok) {
 *         // Refresh billboard data
 *         console.log('Image uploaded successfully');
 *       }
 *     } catch (error) {
 *       console.error('Upload failed:', error);
 *     } finally {
 *       setUploading(false);
 *     }
 *   };
 * 
 *   return (
 *     <div>
 *       {billboard.primary_image && (
 *         <CompressedImage
 *           imageData={billboard.primary_image}
 *           alt={billboard.name}
 *           className="billboard-image"
 *           style={{ maxWidth: '100%', height: 'auto' }}
 *         />
 *       )}
 *       
 *       <input
 *         type="file"
 *         accept="image/*"
 *         onChange={(e) => e.target.files[0] && handleImageUpload(e.target.files[0])}
 *         disabled={uploading}
 *       />
 *       {uploading && <span>Uploading...</span>}
 *     </div>
 *   );
 * };
 */

export default {
  decompressImageBase64,
  getImageDataUrl,
  useCompressedImage,
  CompressedImage,
  getImageSize,
  formatFileSize,
  compressImageFile
}; 