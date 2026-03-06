import React, { useEffect, useState } from 'react';
import { Upload, Camera, Play, Square, RotateCcw, Download } from 'lucide-react';

export default function App() {
  const [imgUrl, setImgUrl] = useState(null);
  const [isRunning, setIsRunning] = useState(false);
  const [detectionCount, setDetectionCount] = useState(0);
  const [uploadedImage, setUploadedImage] = useState(null);
  const [mode, setMode] = useState('video');
  const [uploading, setUploading] = useState(false);
  
  const API = 'http://localhost:5000';

  async function fetchHeatmap() {
    try {
      const timestamp = new Date().getTime();
      const res = await fetch(API + '/api/heatmap?t=' + timestamp);
      if (!res.ok) return;
      const blob = await res.blob();
      
      if (imgUrl) {
        URL.revokeObjectURL(imgUrl);
      }
      
      setImgUrl(URL.createObjectURL(blob));
    } catch (e) {
      console.log('Error fetching heatmap:', e);
    }
  }

  async function fetchStatus() {
    try {
      const res = await fetch(API + '/api/status');
      const data = await res.json();
      setIsRunning(data.running);
      setDetectionCount(data.num_detections || 0);
    } catch (e) {
      console.log('Error fetching status:', e);
    }
  }

  async function startVideo() {
    try {
      await fetch(API + '/api/start');
      setIsRunning(true);
    } catch (e) {
      console.log('Error starting video:', e);
    }
  }

  async function stopVideo() {
    try {
      await fetch(API + '/api/stop');
      setIsRunning(false);
    } catch (e) {
      console.log('Error stopping video:', e);
    }
  }

  async function resetHeatmap() {
    try {
      await fetch(API + '/api/heatmap/reset', { method: 'POST' });
      await fetchHeatmap();
    } catch (e) {
      console.log('Error resetting heatmap:', e);
    }
  }

  async function downloadHeatmap() {
    try {
      const res = await fetch(API + '/api/heatmap/download');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'kumbh_heatmap.png';
      a.click();
    } catch (e) {
      console.log('Error downloading heatmap:', e);
    }
  }

  async function handleImageUpload(e) {
    const file = e.target.files[0];
    if (!file) return;

    setUploading(true);
    const formData = new FormData();
    formData.append('image', file);

    try {
      const reader = new FileReader();
      reader.onload = (event) => setUploadedImage(event.target.result);
      reader.readAsDataURL(file);

      const res = await fetch(API + '/api/detect-image', {
        method: 'POST',
        body: formData
      });
      
      const data = await res.json();
      if (data.status === 'success') {
        setDetectionCount(data.detections.length);
        await new Promise(resolve => setTimeout(resolve, 1000));
        await fetchHeatmap();
      } else {
        console.log('Detection failed:', data.message);
      }
    } catch (e) {
      console.log('Error uploading image:', e);
    } finally {
      setUploading(false);
    }
  }

  async function handleBatchUpload(e) {
    const files = e.target.files;
    if (!files.length) return;

    setUploading(true);
    const formData = new FormData();
    
    for (let i = 0; i < files.length; i++) {
      formData.append('images', files[i]);
    }

    try {
      const res = await fetch(API + '/api/detect-image-batch', {
        method: 'POST',
        body: formData
      });
      
      const data = await res.json();
      if (data.status === 'success') {
        setDetectionCount(data.total_detections);
        await new Promise(resolve => setTimeout(resolve, 1000));
        await fetchHeatmap();
      } else {
        console.log('Batch detection failed:', data.message);
      }
    } catch (e) {
      console.log('Error uploading batch:', e);
    } finally {
      setUploading(false);
    }
  }

  useEffect(() => {
    fetchHeatmap();
    fetchStatus();
    
    const interval = setInterval(() => {
      if (mode === 'video') {
        fetchHeatmap();
        fetchStatus();
      }
    }, 3000);
    
    return () => clearInterval(interval);
  }, [mode]);

  const styles = {
    container: {
      minHeight: '100%',
      background: 'linear-gradient(to bottom right, #fff7ed, #fef2f2)',
      padding: '24px'
    },
    maxWidth: {
      maxWidth: '1280px',
      margin: '0 auto'
    },
    card: {
      background: 'white',
      borderRadius: '16px',
      boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)',
      padding: '24px',
      marginBottom: '24px'
    },
    header: {
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      flexWrap: 'wrap',
      gap: '16px'
    },
    title: {
      fontSize: '36px',
      fontWeight: 'bold',
      color: '#ea580c',
      margin: 0
    },
    subtitle: {
      color: '#4b5563',
      marginTop: '4px'
    },
    buttonGroup: {
      display: 'flex',
      gap: '8px',
      flexWrap: 'wrap'
    },
    button: {
      padding: '8px 16px',
      borderRadius: '8px',
      border: 'none',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      gap: '8px',
      fontSize: '14px',
      transition: 'all 0.2s'
    },
    buttonActive: {
      background: '#f97316',
      color: 'white'
    },
    buttonInactive: {
      background: '#f3f4f6',
      color: '#374151'
    },
    grid: {
      display: 'grid',
      gridTemplateColumns: '1fr',
      gap: '24px'
    },
    gridLg: {
      display: 'grid',
      gridTemplateColumns: '2fr 1fr',
      gap: '24px'
    },
    heatmapContainer: {
      background: '#f3f4f6',
      borderRadius: '12px',
      overflow: 'hidden',
      aspectRatio: '16/9',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center'
    },
    image: {
      width: '100%',
      height: '100%',
      objectFit: 'contain'
    },
    statCard: {
      padding: '12px',
      borderRadius: '8px',
      marginBottom: '12px'
    },
    statLabel: {
      fontSize: '14px',
      color: '#6b7280',
      marginBottom: '4px'
    },
    statValue: {
      fontSize: '24px',
      fontWeight: 'bold',
      margin: 0
    },
    infoCard: {
      background: 'linear-gradient(to bottom right, #f97316, #dc2626)',
      borderRadius: '16px',
      boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)',
      padding: '24px',
      color: 'white'
    },
    uploadButton: {
      width: '100%',
      padding: '12px 16px',
      borderRadius: '8px',
      border: 'none',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      gap: '8px',
      fontSize: '14px',
      fontWeight: '500',
      transition: 'all 0.2s'
    },
    spinner: {
      border: '3px solid #f3f4f6',
      borderTop: '3px solid #f97316',
      borderRadius: '50%',
      width: '48px',
      height: '48px',
      animation: 'spin 1s linear infinite',
      margin: '0 auto 12px'
    }
  };

  return (
    <div style={styles.container}>
      <style>{`
        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }
        button:hover {
          opacity: 0.9;
          transform: translateY(-1px);
        }
        button:disabled {
          opacity: 0.5;
          cursor: not-allowed;
        }
        @media (max-width: 1024px) {
          .grid-responsive {
            grid-template-columns: 1fr !important;
          }
        }
      `}</style>
      
      <div style={styles.maxWidth}>
        <div style={styles.card}>
          <div style={styles.header}>
            <div>
              <h1 style={styles.title}>Kumbh Suraksha</h1>
              <p style={styles.subtitle}>Real-Time Crowd Density Monitoring System</p>
            </div>
            <div style={styles.buttonGroup}>
              <button
                onClick={() => setMode('video')}
                style={{
                  ...styles.button,
                  ...(mode === 'video' ? styles.buttonActive : styles.buttonInactive)
                }}
              >
                <Camera size={20} />
                Video Mode
              </button>
              <button
                onClick={() => setMode('image')}
                style={{
                  ...styles.button,
                  ...(mode === 'image' ? styles.buttonActive : styles.buttonInactive)
                }}
              >
                <Upload size={20} />
                Image Mode
              </button>
            </div>
          </div>
        </div>

        <div style={window.innerWidth > 1024 ? styles.gridLg : styles.grid} className="grid-responsive">
          <div>
            <div style={styles.card}>
              <h2 style={{ fontSize: '24px', fontWeight: 'bold', marginBottom: '16px' }}>
                {mode === 'video' ? 'Live Heatmap' : 'Image Analysis Heatmap'}
              </h2>
              
              <div style={styles.heatmapContainer}>
                {uploading ? (
                  <div style={{ textAlign: 'center' }}>
                    <div style={styles.spinner}></div>
                    <p style={{ color: '#6b7280' }}>Processing image...</p>
                  </div>
                ) : imgUrl ? (
                  <img src={imgUrl} alt="heatmap" style={styles.image} />
                ) : (
                  <div style={{ textAlign: 'center', color: '#6b7280' }}>
                    <p style={{ fontSize: '18px' }}>No heatmap data yet</p>
                    <p style={{ fontSize: '14px', marginTop: '8px' }}>
                      {mode === 'video' 
                        ? 'Start the video pipeline to begin' 
                        : 'Upload an image to generate heatmap'}
                    </p>
                  </div>
                )}
              </div>

              {uploadedImage && mode === 'image' && (
                <div style={{ marginTop: '16px' }}>
                  <h3 style={{ fontSize: '18px', fontWeight: '600', marginBottom: '8px' }}>Uploaded Image:</h3>
                  <div style={{ ...styles.heatmapContainer, aspectRatio: 'auto', maxHeight: '256px' }}>
                    <img src={uploadedImage} alt="uploaded" style={styles.image} />
                  </div>
                </div>
              )}

              <div style={{ ...styles.buttonGroup, marginTop: '16px' }}>
                <button
                  onClick={fetchHeatmap}
                  style={{ ...styles.button, background: '#3b82f6', color: 'white' }}
                >
                  <RotateCcw size={18} />
                  Refresh
                </button>
                <button
                  onClick={resetHeatmap}
                  style={{ ...styles.button, background: '#6b7280', color: 'white' }}
                >
                  Reset Heatmap
                </button>
                <button
                  onClick={downloadHeatmap}
                  style={{ ...styles.button, background: '#10b981', color: 'white' }}
                >
                  <Download size={18} />
                  Download
                </button>
              </div>
            </div>
          </div>

          <div>
            <div style={styles.card}>
              <h3 style={{ fontSize: '20px', fontWeight: 'bold', marginBottom: '16px' }}>Statistics</h3>
              
              <div style={{ ...styles.statCard, background: '#fff7ed' }}>
                <p style={styles.statLabel}>Status</p>
                <p style={{ ...styles.statValue, color: '#ea580c' }}>
                  {mode === 'video' 
                    ? (isRunning ? 'Running' : 'Stopped')
                    : 'Image Mode'}
                </p>
              </div>
              
              <div style={{ ...styles.statCard, background: '#eff6ff' }}>
                <p style={styles.statLabel}>People Detected</p>
                <p style={{ ...styles.statValue, fontSize: '32px', color: '#2563eb' }}>
                  {detectionCount}
                </p>
              </div>
            </div>

            {mode === 'video' ? (
              <div style={styles.card}>
                <h3 style={{ fontSize: '20px', fontWeight: 'bold', marginBottom: '16px' }}>Video Controls</h3>
                
                <button
                  onClick={startVideo}
                  disabled={isRunning}
                  style={{ 
                    ...styles.uploadButton, 
                    background: '#10b981', 
                    color: 'white',
                    marginBottom: '12px'
                  }}
                >
                  <Play size={20} />
                  Start Detection
                </button>
                
                <button
                  onClick={stopVideo}
                  disabled={!isRunning}
                  style={{ 
                    ...styles.uploadButton, 
                    background: '#ef4444', 
                    color: 'white'
                  }}
                >
                  <Square size={20} />
                  Stop Detection
                </button>
              </div>
            ) : (
              <div style={styles.card}>
                <h3 style={{ fontSize: '20px', fontWeight: 'bold', marginBottom: '16px' }}>Image Upload</h3>
                
                <label style={{ display: 'block', marginBottom: '12px' }}>
                  <div style={{ 
                    ...styles.uploadButton, 
                    background: '#f97316', 
                    color: 'white'
                  }}>
                    <Upload size={20} />
                    {uploading ? 'Processing...' : 'Upload Single Image'}
                  </div>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handleImageUpload}
                    style={{ display: 'none' }}
                    disabled={uploading}
                  />
                </label>
                
                <label style={{ display: 'block' }}>
                  <div style={{ 
                    ...styles.uploadButton, 
                    background: '#a855f7', 
                    color: 'white'
                  }}>
                    <Upload size={20} />
                    {uploading ? 'Processing...' : 'Upload Multiple Images'}
                  </div>
                  <input
                    type="file"
                    accept="image/*"
                    multiple
                    onChange={handleBatchUpload}
                    style={{ display: 'none' }}
                    disabled={uploading}
                  />
                </label>
                
                <p style={{ fontSize: '12px', color: '#6b7280', textAlign: 'center', marginTop: '8px' }}>
                  Upload images of crowds to analyze density patterns
                </p>
              </div>
            )}

            <div style={styles.infoCard}>
              <h3 style={{ fontSize: '18px', fontWeight: 'bold', marginBottom: '8px' }}>About</h3>
              <p style={{ fontSize: '14px', opacity: 0.9 }}>
                This system uses AI to detect people in crowds and generates heat maps showing density patterns, helping manage safety at large gatherings.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}