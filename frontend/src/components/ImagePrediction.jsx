
import { useState, useRef } from 'react'
import './ImagePrediction.css'
function ImagePrediction() {
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const fileInputRef = useRef(null)
  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0]

    if (!selectedFile) return

    if (!['image/jpeg', 'image/png'].includes(selectedFile.type)) {
      setError('Please select a JPG, JPEG or PNG image.')
      return
    }

    setFile(selectedFile)
    setPreview(URL.createObjectURL(selectedFile))
    setResult(null)
    setError('')
  }
const handleRemoveImage = () => {
  if (preview) {
    URL.revokeObjectURL(preview)
  }

  setFile(null)
  setPreview('')
  setResult(null)
  setError('')

  if (fileInputRef.current) {
    fileInputRef.current.value = ''
  }
}
  const handlePredict = async () => {
    if (!file) {
      setError('Please upload an image first.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('http://localhost:8000/predict', {
        method: 'POST',
        body: formData,
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.detail || 'Prediction failed.')
      }

      setResult(data)
    } catch (err) {
      setError(err.message || 'Unable to connect to the prediction API.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="prediction-container">
      <div className="prediction-upload-card">
        <h2>Upload Crop Image</h2>
        <p>Select an RGB crop image to detect possible diseases.</p>

       <input
  ref={fileInputRef}
  type="file"
  accept=".jpg,.jpeg,.png,image/jpeg,image/png"
  onChange={handleFileChange}
/>

       {preview && (
           <div className="prediction-preview">
             <img src={preview} alt="Selected crop" />
         
             <button type="button" onClick={handleRemoveImage}>
               Remove ImageS
             </button>
           </div>
        )}

       
<button
  type="button"
  onClick={handlePredict}
  disabled={!file || loading}
>
  {loading ? (
    <>
      <span className="prediction-spinner"></span>
      Analyzing Image...
    </>
  ) : (
    'Predict Disease'
  )}
</button>


        {error && <p className="prediction-error">{error}</p>}
      </div>

      {result && (
        <div className="prediction-result-card">
          <h2>Prediction Result</h2>

          <h3>{result.predicted_disease}</h3>

          <p>
            Confidence: {(result.confidence * 100).toFixed(2)}%
          </p>

          <h3>Class Probabilities</h3>

         
{Object.entries(result.probabilities).map(([name, score]) => (
  <div className="probability-item" key={name}>
    <div className="probability-row">
      <span>{name}</span>
      <strong>{(score * 100).toFixed(2)}%</strong>
    </div>

    <div className="probability-track">
      <div
        className="probability-fill"
        style={{ width: `${Math.max(0, Math.min(score * 100, 100))}%` }}
      />
    </div>
  </div>
))}


          <p className="prediction-model">
            Model: {result.model_name}
          </p>
        </div>
      )}
    </section>
  )
}

export default ImagePrediction
