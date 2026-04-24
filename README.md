# NDVI-Recovery-of-Big-Elk-Wildfire

Big Elk Wildfire Analysis - Complete Workflow
Analyzes terrain controls on vegetation recovery and generates visualizations.

Workflow:
1. Derive slope and aspect from DEM
2. Compute yearly NDVI from Landsat bands
3. Calculate Recovery Ratio relative to healthy vegetation
4. Estimate per-pixel recovery trend
5. Summarize recovery by slope and aspect classes
6. Generate 4 visualization maps and save to Outputs folder

Outputs:
- Recovery coefficient raster (GeoTIFF)
- CSV tables of zonal statistics
- 4 visualization maps (PNG and GIF)
