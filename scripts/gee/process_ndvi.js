// ============================================================
// Nairobi PM2.5 Study
// Sentinel-2 NDVI Processing
//
// Study period: July 2025 - September 2026
// Product: Period-level median NDVI composite
// Resolution: 10 m
// ============================================================

// ------------------------------------------------------------
// 1. STUDY AREA
// ------------------------------------------------------------

var studyArea = ee.Geometry.Rectangle([
  36.6481006567, -1.4608472002,
  37.1235715361, -1.1394199219
]);

// ------------------------------------------------------------
// 2. STUDY PERIOD
// End date is exclusive; October 1 includes September 30.
// ------------------------------------------------------------

var startDate = '2025-07-01';
var endDate = '2026-10-01';

// ------------------------------------------------------------
// 3. SENTINEL-2 IMAGE COLLECTION
// ------------------------------------------------------------

var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(studyArea)
  .filterDate(startDate, endDate)
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 70));

print('Sentinel-2 scenes found:', s2.size());
print('Example image:', s2.first());

// ------------------------------------------------------------
// 4. NDVI CALCULATION AND PIXEL MASKING
// ------------------------------------------------------------

function calculateNDVI(image) {

  var scl = image.select('SCL');

  // Exclude the following Scene Classification Layer classes:
  // 0  = No data
  // 1  = Saturated / defective pixels
  // 3  = Cloud shadows
  // 7  = Low-probability cloud / unclassified
  // 8  = Medium-probability clouds
  // 9  = High-probability clouds
  // 10 = Thin cirrus
  // 11 = Snow / ice

  var mask = scl.neq(0)
    .and(scl.neq(1))
    .and(scl.neq(3))
    .and(scl.neq(7))
    .and(scl.neq(8))
    .and(scl.neq(9))
    .and(scl.neq(10))
    .and(scl.neq(11));

  return image.normalizedDifference(['B8', 'B4'])
    .rename('NDVI')
    .updateMask(mask)
    .copyProperties(image, ['system:time_start']);
}

// ------------------------------------------------------------
// 5. PROCESS NDVI
// ------------------------------------------------------------

var ndviCollection = s2.map(calculateNDVI);

var ndviMedian = ndviCollection
  .median()
  .clip(studyArea);

print('Scenes used:', ndviCollection.size());
print('Median NDVI image:', ndviMedian);

// ------------------------------------------------------------
// 6. VISUALIZATION
// ------------------------------------------------------------

Map.centerObject(studyArea, 11);

Map.addLayer(
  studyArea,
  {color: 'red'},
  'Nairobi study area'
);

Map.addLayer(
  ndviMedian,
  {
    min: -0.2,
    max: 0.8,
    palette: ['brown', 'yellow', 'green']
  },
  'Median NDVI'
);

// ------------------------------------------------------------
// 7. EXPORT TO GOOGLE DRIVE
// ------------------------------------------------------------

Export.image.toDrive({
  image: ndviMedian,
  description: 'Nairobi_NDVI_Jul2025_Sep2026',
  folder: 'GEE_Nairobi',
  fileNamePrefix: 'Nairobi_NDVI_Jul2025_Sep2026',
  region: studyArea,
  scale: 10,
  maxPixels: 1e13,
  fileFormat: 'GeoTIFF'
});
