"""
Big Elk Wildfire - Mapping
-------------------------
Creates maps and animation from analysis outputs.
"""

import os
import numpy as np
import matplotlib.pyplot as plt
import rasterio
from rasterio.plot import show
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.colors import Normalize

output_dir = "Outputs"

# Load rasters
with rasterio.open(os.path.join(output_dir,"recovery_coef.tif")) as src:
    coef = src.read(1)
    transform = src.transform

with rasterio.open(os.path.join(output_dir,"slope.tif")) as src:
    slope = src.read(1)

with rasterio.open(os.path.join(output_dir,"aspect.tif")) as src:
    aspect = src.read(1)

# Load NDVI stack
data = np.load(os.path.join(output_dir,"ndvi_timeseries.npz"))
ndvi_stack = data["ndvi"]
years = data["years"]

# ==========================================
# MAP 1: RECOVERY TREND
# ==========================================
fig, ax = plt.subplots(figsize=(10,10))

show(coef, transform=transform, cmap="YlGn", ax=ax)

plt.colorbar(ax.images[0], ax=ax, label="Recovery Trend")

scalebar = ScaleBar(30, location='lower left', units='m')
ax.add_artist(scalebar)

ax.set_title("Recovery Trend")

plt.savefig(os.path.join(output_dir,"map_recovery.png"), dpi=300)
plt.close()

# ==========================================
# MAP 2 & 3
# ==========================================
fig,(ax1,ax2)=plt.subplots(1,2,figsize=(16,8))

show(slope, transform=transform, cmap="copper", ax=ax1)
show(aspect, transform=transform, cmap="hsv", ax=ax2)

ax1.set_title("Slope")
ax2.set_title("Aspect")

plt.savefig(os.path.join(output_dir,"map_slope_aspect.png"), dpi=300)
plt.close()

# ==========================================
# MAP 4: NDVI ANIMATION
# ==========================================
fig, ax = plt.subplots()

norm = Normalize(vmin=-0.2, vmax=0.8)

show(ndvi_stack[0], transform=transform, cmap="RdYlGn", norm=norm, ax=ax)
im = ax.images[0]

def update(i):
    im.set_data(ndvi_stack[i])
    ax.set_title(f"NDVI {years[i]}")
    return [im]

anim = FuncAnimation(fig, update, frames=len(years), interval=500)

anim.save(os.path.join(output_dir,"ndvi.gif"), writer=PillowWriter(fps=2))

plt.close()

print("Maps created.")
