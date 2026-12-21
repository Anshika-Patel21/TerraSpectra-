"""Measure actual trained hybrid API latency on a small dense synthetic TIFF."""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from fastapi.testclient import TestClient
from rasterio.io import MemoryFile
from rasterio.transform import from_origin

from app import main


def benchmark(size):
    data=np.random.default_rng(42).uniform(1,100,(204,size,size)).astype("float32")
    with MemoryFile() as mem:
        with mem.open(driver="GTiff",count=204,width=size,height=size,dtype="float32",
                      crs="EPSG:4326",transform=from_origin(79.95,23.19,.0001,.0001)) as dst:
            dst.write(data)
        content=mem.read()
    runs=[]
    with TestClient(main.app) as client:
        for stage in ("cold","warm"):
            started=time.perf_counter()
            response=client.post("/predict-raster?tile_size=32&batch_size=8",
                                 files={"file":("dense.tif",content,"image/tiff")})
            seconds=time.perf_counter()-started
            if response.status_code!=200:
                raise RuntimeError(f"API {response.status_code}: {response.text[:300]}")
            with MemoryFile(response.content) as mem, mem.open() as src:
                assert src.shape==(size,size) and src.crs.to_epsg()==4326
                assert np.all((src.read(1)>=1)&(src.read(1)<=16))
            runs.append({"stage":stage,"end_to_end_seconds":round(seconds,3),
                         "pixels_per_second":round(size**2/seconds,2),
                         "server_timing":response.headers["server-timing"]})
    return {"fixture":"Dense synthetic input; real trained hybrid API (not accuracy evaluation)",
            "size":size,"valid_pixels":size**2,"device":str(main.hybrid_adapter.device),
            "input_bytes":len(content),"runs":runs}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--size",type=int,default=16)
    p.add_argument("--report",type=Path)
    a=p.parse_args()
    if not 5<=a.size<=64:
        p.error("Size must be 5–64 for this small latency benchmark")
    torch.set_num_threads(3)
    report=json.dumps(benchmark(a.size),indent=2)
    print(report)
    if a.report:
        a.report.write_text(report+"\n")
