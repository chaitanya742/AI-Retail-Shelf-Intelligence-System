# Training a Custom YOLO11 Model for Retail Shelf Intelligence

To train a custom model tailored to your retail products (e.g., Coca Cola, Pepsi, Lays, Maggi), follow these instructions.

## 1. Dataset Structure

Organize your dataset in the standard YOLO format:

```text
dataset/
├── data.yaml
├── train/
│   ├── images/
│   └── labels/
└── val/
    ├── images/
    └── labels/
```

### Sample `data.yaml`

```yaml
path: ../dataset # path relative to training script or absolute path
train: train/images
val: val/images

names:
  0: coca_cola
  1: pepsi
  2: lays
  3: maggi
```

## 2. Training command

Using the Ultralytics CLI:

```bash
yolo task=detect mode=train model=yolo11n.pt data=dataset/data.yaml epochs=100 imgsz=640 device=0
```

Using Python API:

```python
from ultralytics import YOLO

# Load a pretrained model
model = YOLO('yolo11n.pt')

# Train the model
results = model.train(
    data='dataset/data.yaml',
    epochs=100,
    imgsz=640,
    device=0
)
```

## 3. Validation command

```bash
yolo task=detect mode=val model=path/to/best.pt data=dataset/data.yaml
```

## 4. Inference command

```bash
yolo task=detect mode=predict model=path/to/best.pt source=path/to/images
```

Once training is complete, copy the `best.pt` file from `runs/detect/train/weights/best.pt` into the `models/` directory of this project.
