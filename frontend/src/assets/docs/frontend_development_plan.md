# Frontend Architecture and Implementation

## Dashboard

React and Vite provide reusable navigation, metrics, risk charts, analytics, model classification, raster inspection, historical comparison and theme controls. GIS and analysis panels are loaded on demand.

## Data and GIS

MapLibre GL provides street/satellite basemaps, overhead/tilted cameras and optional Terrarium-based elevation. Deck.gl displays risk and raster polygons on the flat map; native MapLibre layers drape the same boundaries on the terrain mesh. Upload and history views use validated EPSG:4326 metadata and estimated bounding-box coverage.

## API and scientific scope

RGB disease classification and Salinas crop/land-cover classification use separate FastAPI inference endpoints. GeoTIFF inspection provides sampled statistics; PCA of MATLAB cubes provides explained variance and reduction summaries. Historical comparisons use stored inspection profiles and dates.

Risk and chemical-stress summaries are explicitly illustrative. Validated hyperspectral disease labels, georeferenced disease inference and dated acquisitions are required for live disease-risk maps and forecasting.

## Verification

Run `npm test`, `npm run lint`, and `npm run build`. See [the frontend README](../../../README.md) for browser and live-data checks.
