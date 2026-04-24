"""
Big Elk Wildfire Analysis - CORE ANALYSIS
----------------------------------------
Performs terrain + NDVI recovery analysis and exports results for mapping.

Outputs:
- Recovery coefficient raster
- Slope + aspect rasters
- NDVI time series (.npz for animation)
- CSV zonal statistics
"""

import os
import numpy as np
from math import pi
from scipy import ndimage
import rasterio
from rasterio.features import shapes
import geopandas as gpd
from shapely.geometry import shape
import pandas as pd
from rasterio import Affine

# ==========================================
# CREATE OUTPUTS FOLDER
# ==========================================
output_dir = "Outputs"
os.makedirs(output_dir, exist_ok=True)

# ==========================================
# FUNCTIONS (unchanged)
# ==========================================

def slopeAspect(dem, cs):
    kernel = np.array([[-1,0,1],[-2,0,2],[-1,0,1]])
    dzdx = ndimage.convolve(dem, kernel, mode='mirror')/(8*cs)
    dzdy = ndimage.convolve(dem, kernel.T, mode='mirror')/(8*cs)

    slope = np.arctan((dzdx**2 + dzdy**2)**0.5)*180/pi
    ang = np.arctan2(-dzdy, dzdx)*180/pi
    aspect = np.where(ang>90, 450-ang, 90-ang)

    return slope, aspect


def reclassAspect(arr):
    bins = np.array([0,22.5,67.5,112.5,157.5,202.5,247.5,292.5,337.5,360])
    classes = np.digitize(arr % 360, bins, right=True)
    classes[classes == 0] = 1
    return classes


def reclassByHisto(npArray, bins):
    array = np.where(np.isnan(npArray), 0, npArray)
    histo = np.histogram(array, bins)[1]
    rClss = np.zeros_like(npArray)

    for i in range(bins):
        rClss = np.where((npArray >= histo[i]) &
                         (npArray <= histo[i+1]),
                         i+1, rClss)
    return rClss


def read_raster(path):
    with rasterio.open(path) as src:
        arr = src.read(1).astype("float32")
        arr = np.where(arr == src.nodata, np.nan, arr)
        return arr, src.profile.copy()


def write_raster(path, array, profile, nodata_val=-99):
    p = profile.copy()
    p.update({'driver':'GTiff','count':1,'dtype':'float32','nodata':nodata_val})

    out = np.where(np.isnan(array), nodata_val, array)

    with rasterio.open(path,'w',**p) as dst:
        dst.write(out.astype('float32'),1)


def compute_ndvi(b4, b3):
    denom = b4 + b3
    ndvi = (b4 - b3) / denom
    return np.where(denom == 0, np.nan, ndvi)


def zonal_stats_as_table(zone_array, value_array):
    unique = np.unique(zone_array[~np.isnan(zone_array)])
    rows = []

    for z in np.sort(unique):
        mask = (zone_array == z) & (~np.isnan(value_array))
        if np.count_nonzero(mask) == 0:
            continue

        vals = value_array[mask]
        rows.append({
            'zone': int(z),
            'mean': float(np.nanmean(vals)),
            'count': int(vals.size)
        })

    return pd.DataFrame(rows)

# ==========================================
# MAIN ANALYSIS
# ==========================================

print("Starting analysis...")

data_dir = "data"
landsat_dir = os.path.join(data_dir, "L5_big_elk")

dem_path  = os.path.join(data_dir, "bigElk_dem.tif")
fire_path = os.path.join(data_dir, "fire_perimeter.tif")

years = list(range(2002, 2012))

# Load DEM
dem, profile = read_raster(dem_path)

transform = profile.get('transform')
if isinstance(transform,(list,tuple)):
    transform = Affine(*transform)

cs = abs(transform.a)

# Terrain
slope, aspect = slopeAspect(dem, cs)

# SAVE THESE FOR MAPPING 👇
write_raster(os.path.join(output_dir,"slope.tif"), slope, profile)
write_raster(os.path.join(output_dir,"aspect.tif"), aspect, profile)

slope_classes = reclassByHisto(slope,10)
aspect_classes = reclassAspect(aspect)

# Fire masks
fire, _ = read_raster(fire_path)
burned = (fire == 1)
healthy = (fire == 2)

# NDVI + Recovery Ratio
rr_stack = []
ndvi_stack = []

for yr in years:
    b3,_ = read_raster(os.path.join(landsat_dir,f"L5034032_{yr}_B3.tif"))
    b4,_ = read_raster(os.path.join(landsat_dir,f"L5034032_{yr}_B4.tif"))

    ndvi = compute_ndvi(b4,b3)
    ndvi_stack.append(ndvi)

    healthy_mean = np.nanmean(ndvi[healthy])
    rr = ndvi / healthy_mean if healthy_mean else np.nan

    rr_stack.append(rr)

rr_stack = np.array(rr_stack)
ndvi_stack = np.array(ndvi_stack)

# SAVE NDVI STACK FOR ANIMATION 👇
np.savez(os.path.join(output_dir,"ndvi_timeseries.npz"),
         ndvi=ndvi_stack,
         years=years)

# Recovery trend
x = np.array(years)
x_c = x - x.mean()

coef = np.nansum(x_c[:,None,None]*rr_stack,axis=0) / np.sum(x_c**2)
coef = np.where(burned, coef, np.nan)

write_raster(os.path.join(output_dir,"recovery_coef.tif"), coef, profile)

# Zonal stats
slope_classes[~burned] = np.nan
aspect_classes[~burned] = np.nan

zonal_stats_as_table(slope_classes, coef).to_csv(
    os.path.join(output_dir,"slope_stats.csv"), index=False)

zonal_stats_as_table(aspect_classes, coef).to_csv(
    os.path.join(output_dir,"aspect_stats.csv"), index=False)

print("Analysis complete.")
