// ============================================================
// Nairobi PM2.5 Study
// Sentinel-5P / TROPOMI Daily Summary and QC Export
// Study period: July 2025 - September 2026
// End date exclusive: 1 October 2026
//
// NOTE:
// Earth Engine OFFL/L3 products have ingestion-level QA processing.
// This script applies an additional explicit QA mask to O3 TCL.
// Regional statistics are daily spatial means, not ground-level
// concentrations or independent satellite observations.
// ============================================================


// ------------------------------------------------------------
// 1. STUDY AREA AND PERIOD
// ------------------------------------------------------------

var roi = ee.Geometry.Rectangle([
  36.6481007, -1.4608472,
  37.1235715, -1.1394199
], null, false);

var start = ee.Date('2025-07-01');
var end = ee.Date('2026-10-01');

var totalDays = end.difference(start, 'day');

print('Study period start:', start);
print('Study period end (exclusive):', end);
print('Number of days:', totalDays);


// ------------------------------------------------------------
// 2. LOAD TROPOMI COLLECTIONS
// ------------------------------------------------------------

// Earth Engine OFFL/L3 products.
// Product-specific ingestion filtering is documented in the
// Earth Engine catalog. Avoid claiming these are unfiltered data.

var so2 = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_SO2')
  .filterBounds(roi)
  .filterDate(start, end);

var no2 = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_NO2')
  .filterBounds(roi)
  .filterDate(start, end);

var co = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_CO')
  .filterBounds(roi)
  .filterDate(start, end);

// O3 TCL: Earth Engine catalog indicates qa_value <= 70
// pixels are masked in this product. Explicit mask retained here
// for transparency and reproducibility.

var o3 = ee.ImageCollection('COPERNICUS/S5P/OFFL/L3_O3_TCL')
  .filterBounds(roi)
  .filterDate(start, end)
  .map(function(image) {
    return image.updateMask(
      image.select('qa_value').gt(70)
    );
  });

print('SO2 images:', so2.size());
print('NO2 images:', no2.size());
print('CO images:', co.size());
print('O3 TCL images:', o3.size());


// ------------------------------------------------------------
// 3. DAILY REGIONAL SUMMARY FUNCTION
// ------------------------------------------------------------

// Produces one record per day per pollutant.
//
// daily_mean_column_density:
//   Spatial mean of that day's available image mean within ROI.
//
// valid_pixel_count:
//   Number of valid pixels included in the regional reduction
//   at the specified reduction scale. This is NOT the number
//   of independent satellite observations or necessarily the
//   native satellite grid-cell count.
//
// image_count:
//   Number of images in the daily collection. This is not a
//   count of independent satellite observations.
//
// Days with no valid data are retained with null statistics.

function makeDailyTable(
  collection,
  band,
  pollutant,
  scale
) {

  var dayNumbers = ee.List.sequence(
    0,
    totalDays.subtract(1)
  );

  return ee.FeatureCollection(dayNumbers.map(function(n) {

    n = ee.Number(n);

    var date = start.advance(n, 'day');
    var nextDate = date.advance(1, 'day');

    var dayCollection = collection.filterDate(
      date,
      nextDate
    );

    var imageCount = dayCollection.size();

    // Mean of all available images within that day.
    var dailyMeanImage = dayCollection
      .select(band)
      .mean()
      .rename('value');

    // Fully masked image used when there are no images.
    var emptyImage = ee.Image.constant(0)
      .rename('value')
      .updateMask(ee.Image.constant(0));

    var imageForStats = ee.Image(
      ee.Algorithms.If(
        imageCount.gt(0),
        dailyMeanImage,
        emptyImage
      )
    );

    // Calculate regional mean and valid-pixel count.
    var reducer = ee.Reducer.mean().combine({
      reducer2: ee.Reducer.count(),
      sharedInputs: true
    });

    var stats = imageForStats.reduceRegion({
      reducer: reducer,
      geometry: roi,
      scale: scale,
      maxPixels: 1e8,
      tileScale: 4
    });

    return ee.Feature(null, {
      date: date.format('YYYY-MM-dd'),
      pollutant: pollutant,
      image_count: imageCount,
      daily_mean_column_density: stats.get('value_mean'),
      valid_pixel_count: stats.get('value_count'),
      aggregation_scale_m: scale
    });

  }));
}


// ------------------------------------------------------------
// 4. GENERATE DAILY TABLES
// ------------------------------------------------------------

// SO2, NO2, and CO Earth Engine L3 products use approximately
// 1.1 km grids in the catalog.
//
// O3 TCL has a much coarser grid (~111.32 km nominal pixel size).
// Therefore its pixel counts are not comparable with counts from
// the other products.

var so2Rows = makeDailyTable(
  so2,
  'SO2_column_number_density',
  'SO2',
  1113.2
);

var no2Rows = makeDailyTable(
  no2,
  'tropospheric_NO2_column_number_density',
  'NO2',
  1113.2
);

var coRows = makeDailyTable(
  co,
  'CO_column_number_density',
  'CO',
  1113.2
);

var o3Rows = makeDailyTable(
  o3,
  'ozone_tropospheric_vertical_column',
  'O3_TROPOSPHERIC',
  111320
);


// ------------------------------------------------------------
// 5. COMBINE DAILY TABLES
// ------------------------------------------------------------

var allRows = so2Rows
  .merge(no2Rows)
  .merge(coRows)
  .merge(o3Rows);

var expectedRows = totalDays.multiply(4);

print('Expected rows:', expectedRows);
print('Actual rows:', allRows.size());
print('Sample output:', allRows.limit(20));


// ------------------------------------------------------------
// 6. EXPORT CSV TO GOOGLE DRIVE
// ------------------------------------------------------------

Export.table.toDrive({
  collection: allRows,
  description: 'Nairobi_TROPOMI_Daily_QC_Jul2025_Sep2026',
  folder: 'Nairobi_PM25_Study',
  fileNamePrefix: 'Nairobi_TROPOMI_Daily_QC_Jul2025_Sep2026',
  fileFormat: 'CSV',
  selectors: [
    'date',
    'pollutant',
    'image_count',
    'daily_mean_column_density',
    'valid_pixel_count',
    'aggregation_scale_m'
  ]
});


// ------------------------------------------------------------
// 7. MAP
// ------------------------------------------------------------

Map.centerObject(roi, 11);

Map.addLayer(
  roi,
  {color: 'red'},
  'Nairobi study area'
);
