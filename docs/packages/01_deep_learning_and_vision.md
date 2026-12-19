# Deep Learning & Computer Vision Packages

This guide covers the neural network training, inference, and computer vision libraries powering the digital twin extraction pipeline and multi-agent reinforcement learning simulation.

---

## 1. PyTorch (`torch` == 2.5.1+cu121)

### What is it?
PyTorch is an open-source deep learning framework providing tensor computation with strong GPU acceleration via CUDA, dynamic computation graphs (Autograd), and neural network primitives (`torch.nn`).

### Where is it currently used?
- [src/models/model.py](file:///e:/digital-twin-fyp/src/models/model.py): Defines the custom `DoubleConv`, `Down`, `Up`, and `UNet` architectures with bilinear upsampling and arbitrary tile dimension padding.
- [src/models/train_unet.py](file:///e:/digital-twin-fyp/src/models/train_unet.py): Training loop with `AdamW`, `CosineAnnealingLR`, combined BCE + Dice loss, and mixed-precision evaluation on NVIDIA GTX 1660 Super.
- [src/models/evaluate.py](file:///e:/digital-twin-fyp/src/models/evaluate.py): Model evaluation computing IoU, Precision, Recall, and F1-score across validation/test splits.
- [src/models/inference.py](file:///e:/digital-twin-fyp/src/models/inference.py): Loads checkpoint weights (`unet_resnet34_best.pth`) to predict probability masks from satellite tiles.
- [src/data_prep/dataset.py](file:///e:/digital-twin-fyp/src/data_prep/dataset.py): Subclasses `torch.utils.data.Dataset` and constructs `DataLoader` pipelines for batched multi-threaded tensor ingestion.

### How will it be used in our project?
1. **Building Footprint Segmentation (Stage 1):** PyTorch computes forward passes on 0.3m optical SpaceNet 2 satellite tiles to output building probability logits.
2. **Loss Function Optimization:** Evaluates compound loss:
   $$\mathcal{L} = \alpha \mathcal{L}_{\text{BCE}} + \beta \mathcal{L}_{\text{Dice}}$$
3. **Multi-Agent Reinforcement Learning (MAPPO) (Stage 4):** PyTorch will implement the Actor and Critic neural networks for UAV swarm decentralized execution and centralized value function training.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Core training engine for building footprint extraction.
* **Stage 4 (Multi-Agent Simulation):** Policy gradient networks (Actor-Critic) for autonomous UAV swarm navigation.

---

## 2. Torchvision (`torchvision` == 0.20.1+cu121)

### What is it?
Torchvision is the official computer vision utility library for PyTorch, containing standard datasets, pretrained model architectures, and computer vision transforms (geometric augmentations, normalization, tensor conversions).

### Where is it currently used?
- [src/models/train_unet.py](file:///e:/digital-twin-fyp/src/models/train_unet.py): Supplies image transforms and pretrained vision backbones.
- [requirements.txt](file:///e:/digital-twin-fyp/requirements.txt#L33): Pinned alongside `torch` for CUDA 12.1 compatibility.

### How will it be used in our project?
1. **Data Augmentation:** Real-time geometric transformations during training (random horizontal/vertical flips, affine rotations, color jitter) to prevent overfitting on the SpaceNet 2 Vegas dataset (~673 training tiles).
2. **Backbone Loading:** Ingesting pretrained ResNet / ConvNeXt feature extraction weights initialized on ImageNet.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Dataset preprocessing and augmentation pipelines.

---

## 3. Segmentation Models PyTorch (`segmentation-models-pytorch` == 0.5.0)

### What is it?
A high-level Python library dedicated to image segmentation based on PyTorch. It provides dozens of pre-assembled architectures (U-Net, U-Net++, DeepLabV3+, FPN, PAN) paired with hundreds of pretrained encoders.

### Where is it currently used?
- [src/models/train_unet.py](file:///e:/digital-twin-fyp/src/models/train_unet.py): Instantiates `smp.Unet(encoder_name="resnet34", encoder_weights="imagenet", in_channels=3, classes=1)`.
- [src/models/predict_pretrained.py](file:///e:/digital-twin-fyp/src/models/predict_pretrained.py): Evaluates baseline segmentation models without retraining.

### How will it be used in our project?
1. **Backbone Benchmarking:** Allows testing and benchmarking ResNet-34 against alternative encoders (e.g., EfficientNet-B4, ResNeSt-50, MiT-B2) to find the optimal speed/accuracy trade-off on satellite imagery.
2. **Stage-1 Primary Model:** Produced our baseline stage-1 model reaching **Test IoU: 0.8062** and **F1 Score: 0.8927** (a 40x improvement over off-the-shelf zero-shot WHU baselines).

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Primary segmentation architecture and encoder backbone.

---

## 4. PyTorch Image Models (`timm` == 1.0.29)

### What is it?
`timm` (by Ross Wightman) is the industry-standard deep learning library for modern computer vision architectures, self-supervised backbones, and vision transformers.

### Where is it currently used?
- Pulled as the encoder dependency by `segmentation_models_pytorch` to resolve cutting-edge feature extractors.
- [requirements.txt](file:///e:/digital-twin-fyp/requirements.txt#L38): Explicitly pinned to guarantee reproducible weights.

### How will it be used in our project?
1. **Vision Transformers (ViT) & Swin Encoders:** Enables swapping CNN encoders for hierarchical Vision Transformers (e.g., Swin Transformer) if multi-scale satellite feature extraction requires global receptive fields.
2. **Backbone Weight Management:** Ensures seamless model checkpoint downloading and offline caching.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** Backbone neural network architecture provider.

---

## 5. OpenCV (`opencv-python` == 5.0.0.93)

### What is it?
OpenCV (Open Source Computer Vision) is a library of programming functions for real-time computer vision, image processing, edge detection, morphological filtering, and contour extraction.

### Where is it currently used?
- Installed in `envs/digital-twin/`.
- [src/data_prep/vectorize.py](file:///e:/digital-twin-fyp/src/data_prep/vectorize.py): Morphological opening/closing (`cv2.morphologyEx`) to eliminate isolated noise pixels from raw segmentation prediction masks.
- Contour simplification (`cv2.approxPolyDP` / Douglas-Peucker) to turn jagged pixel contours into crisp building footprint boundaries.

### How will it be used in our project?
1. **Mask Post-Processing:** Morphological filtering to clean raw U-Net probability masks before polygonization (filling internal pinholes and disconnecting fused adjacent structures).
2. **Building Edge Snapping & Regularization:** Detecting building orientations (minimum area bounding rectangles via `cv2.minAreaRect`) and forcing 90-degree orthogonal corner constraints.
3. **Simulation Video Ingestion:** Frame-by-frame rendering and capture of UAV camera feeds from Unreal Engine 5.

### Where in the FYP Pipeline?
* **Stage 1 & Stage 2:** Mask cleanup, edge detection, and polygon boundary regularization.
* **Stage 4:** UAV onboard visual sensor simulation.

---

## 6. Transformers & Foundation Models (`transformers` == 5.17.0 & `accelerate` == 1.15.0)

### What is it?
Hugging Face `transformers` provides state-of-the-art foundation models and vision-language architectures. `accelerate` simplifies PyTorch distributed training and low-precision execution.

### Where is it currently used?
- Installed in `envs/digital-twin/` for Segment Anything (SAM / SAM 2) foundation model experimentation.

### How will it be used in our project?
1. **SAM 2 (Segment Anything 2) Boundary Refinement:** High-resolution boundary refinement where coarse U-Net predictions serve as bounding box / point prompts to SAM 2, yielding fine architectural roof contours.
2. **Multi-Modal Scene Understanding:** Zero-shot classification of building damages or infrastructure types.

### Where in the FYP Pipeline?
* **Stage 1 (Feature Extraction):** SAM 2 prompt-based boundary refinement for complex multi-tier roofs.

---

## 7. Ultralytics YOLO (`ultralytics` == 8.4.166)

### What is it?
Ultralytics is the framework for YOLO (You Only Look Once) real-time object detection, instance segmentation, and pose estimation.

### Where is it currently used?
- Installed in `envs/digital-twin/` for real-time bounding box and obstacle detection.

### How will it be used in our project?
1. **Target & Obstacle Detection for UAVs:** Detecting ground targets (victims, vehicles, landing zones) during the multi-UAV autonomous exploration phase in Unreal Engine 5.
2. **Benchmark Comparison:** Used as an instance segmentation benchmark against semantic segmentation U-Net models on SpaceNet 2.

### Where in the FYP Pipeline?
* **Stage 1:** Instance segmentation baseline.
* **Stage 4 (Multi-Agent UAV Simulation):** Onboard perception engine for simulated drones detecting search-and-rescue targets.
