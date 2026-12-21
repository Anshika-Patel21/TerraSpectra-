import { downloadClassification } from '../utils/rasterClassification'
import './RasterClassification.css'

export function ClassificationLegend({ result }) {
  return (
    <div className="crop-class-legend" aria-label="Predicted crop classes">
      {result.classes.map(item => (
        <div className="crop-class-item" key={item.id}>
          <i style={{ background: item.color }} />
          <span>{item.name}</span>
          <strong>{item.count.toLocaleString()} · {item.percentage.toFixed(1)}%</strong>
        </div>
      ))}
      {result.unclassified > 0 && <p>No classification: {result.unclassified.toLocaleString()} pixels</p>}
    </div>
  )
}

export default function RasterClassificationResult({ result, onViewMap }) {
  return (
    <div className="prediction-result-card crop-class-result">
      <h2>Raster Crop Classification</h2>
      <p>{result.filename}</p>
      <p className="prediction-model">Hybrid 3D-CNN + DeiT · Salinas crop/land-cover classes</p>
      <div className="crop-class-preview">
        <img src={result.preview} alt="Categorical crop classification raster output" />
      </div>
      <p>{result.width} × {result.height} pixels · {result.classified.toLocaleString()} classified · {result.classes.length} classes</p>
      <ClassificationLegend result={result} />
      <div className="crop-class-actions">
        <button type="button" onClick={() => downloadClassification(result)}>Download classification GeoTIFF</button>
        {!result.mapError && (
          <button type="button" onClick={() => onViewMap(result)}>View classification on GIS Map</button>
        )}
      </div>
      {result.mapError && <p role="status">{result.mapError}</p>}
      <p className="forecast-note">Model-predicted crop and land-cover categories, not verified crop health, disease risk or forecasting. Pixel percentages are not acreage estimates.</p>
    </div>
  )
}
