import sys, yaml
from pathlib import Path
here = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(here))
from wl.train import predict
run, size, outdir, dataroot, split, tag = sys.argv[2], int(sys.argv[3]), Path(sys.argv[4]), Path(sys.argv[5]).resolve(), sys.argv[6], sys.argv[7]
cfg = yaml.safe_load((here/"config.yaml").read_text())
base = here/"configs"/f"picodet_wl_{run}.yml"
tf = [{"Decode": {}}, {"Resize": {"interp": 2, "target_size": [size, size], "keep_ratio": True}},
      {"Pad": {"size": [size, size], "pad_mode": 0, "fill_value": [114., 114., 114.]}},
      {"NormalizeImage": {"is_scale": True, "mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]}}, {"Permute": {}}]
conf = outdir/f"{run}_{size}.yml"; outdir.mkdir(parents=True, exist_ok=True)
conf.write_text(yaml.safe_dump({"_BASE_": [str(base.resolve())], "PicoHeadV2": {"eval_size": [size, size]}, "EvalReader": {"sample_transforms": tf, "batch_size": 4, "shuffle": False}}))
w = Path(sys.argv[8]) if len(sys.argv) > 8 else here/f"runs/{run}/model/best_model.pdparams"
print(predict(cfg, here.parent/"PaddleDetection", conf, w, dataroot, outdir/f"{run}_{size}_{tag}", split, workers=2, use_gpu=False))
