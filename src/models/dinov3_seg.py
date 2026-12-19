"""DINOv3 satellite encoder + full-resolution CNN branch + U-Net-style decoder, for footprints.

Why this design (PROJECT_PLAN decisions log 2026-12-18, point 6):
  * DINOv3 ViT-L/16 pretrained by Meta on 493 M satellite images (`sat493m`) sees the whole
    crop at once (self-attention), which is what a big plain roof needs: the middle of a
    resort roof looks like a parking lot locally, but not in context. It is FROZEN, as in the
    HOTOSM fAIr building model and DINO-EdgeQuery (ISPRS 2026): the 300 M encoder parameters
    stay as pretrained, only the decoder learns, and it fits a 6 GB GTX 1660 Super.
  * Its features are 1/16 resolution (16 px = 4.8 m at 0.3 m), too coarse for walls, so a
    trainable ResNet34 stem (ImageNet, layers to 1/8) supplies sharp edges at 1/2, 1/4, 1/8.
  * Output: 2 channels (building, edge), same as the U-Net, so the trainer, metrics and
    inference are unchanged.

Input: (B, 3, H, W) in [0, 1] from the dataset's FIXED norm_max (guardrail 1). The ViT and CNN
mean/std below are fixed constants of the pretrained weights, never computed per image.
H, W need not be multiples of 16 (padded inside, cropped back).
"""
import torch
import torch.nn as nn
import torch.nn.functional as F
from pathlib import Path

SAT_MEAN, SAT_STD = (0.430, 0.411, 0.296), (0.213, 0.156, 0.143)   # DINOv3 sat493m
IMNET_MEAN, IMNET_STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
DINO_NAME = "vit_large_patch16_dinov3.sat493m"
DINO_LAYERS = (5, 11, 17, 23)
# Weights live on E: (C: is nearly full): downloaded once from Hugging Face timm/<DINO_NAME>,
# Meta DINOv3 licence (models/pretrained/dinov3_vitl16_sat493m/README.md).
DINO_FILE = Path(__file__).resolve().parents[2] / "models/pretrained/dinov3_vitl16_sat493m/model.safetensors"


def block(cin, cout):
    return nn.Sequential(nn.Conv2d(cin, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True),
                         nn.Conv2d(cout, cout, 3, padding=1, bias=False), nn.BatchNorm2d(cout), nn.ReLU(inplace=True))


class DinoV3Seg(nn.Module):
    def __init__(self, classes=2, pretrained=True, dino_name=DINO_NAME, layers=DINO_LAYERS, width=256):
        super().__init__()
        import timm
        import segmentation_models_pytorch as smp
        kw = {}
        if pretrained:
            if not DINO_FILE.exists():
                raise SystemExit(f"DINOv3 weights missing: {DINO_FILE}")
            kw["pretrained_cfg_overlay"] = dict(file=str(DINO_FILE))
        self.vit = timm.create_model(dino_name, pretrained=pretrained, num_classes=0, **kw)
        for p in self.vit.parameters():
            p.requires_grad = False
        self.vit.eval()
        self.vit.to(torch.bfloat16)  # frozen: bf16 halves its memory; bf16 is clean here (fp16 is not used)
        self.layers = list(layers)
        d = self.vit.embed_dim
        self.cnn = smp.encoders.get_encoder("resnet34", in_channels=3, depth=3,
                                            weights="imagenet" if pretrained else None)
        ch = self.cnn.out_channels  # (3, 64, 64, 128) for depth 3
        self.proj = nn.ModuleList([nn.Sequential(nn.Conv2d(d, width, 1, bias=False), nn.BatchNorm2d(width),
                                                 nn.ReLU(inplace=True)) for _ in self.layers])
        self.fuse = block(width * len(self.layers), width)            # 1/16
        self.up8 = block(width + ch[3], 128)                           # 1/8
        self.up4 = block(128 + ch[2], 64)                              # 1/4
        self.up2 = block(64 + ch[1], 48)                               # 1/2
        self.full = nn.Sequential(nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(inplace=True))
        self.up1 = block(48 + 16, 32)                                  # 1/1
        self.head = nn.Conv2d(32, classes, 1)
        for name, v in (("sat_mean", SAT_MEAN), ("sat_std", SAT_STD), ("im_mean", IMNET_MEAN), ("im_std", IMNET_STD)):
            self.register_buffer(name, torch.tensor(v).view(1, 3, 1, 1), persistent=False)

    def train(self, mode=True):
        super().train(mode)
        self.vit.eval()  # frozen encoder: no dropout / drop-path, ever
        return self

    def forward(self, x):
        h, w = x.shape[-2:]
        ph, pw = (-h) % 16, (-w) % 16
        if ph or pw:
            x = F.pad(x, (0, pw, 0, ph), mode="reflect")
        with torch.no_grad():
            v = ((x - self.sat_mean) / self.sat_std).to(torch.bfloat16)
            feats = self.vit.forward_intermediates(v, indices=self.layers, output_fmt="NCHW",
                                                   intermediates_only=True)
        f = self.fuse(torch.cat([p(t.to(x.dtype)) for p, t in zip(self.proj, feats)], 1))
        c = self.cnn((x - self.im_mean) / self.im_std)  # [x, 1/2, 1/4, 1/8]

        def up(t, skip, blk):
            t = F.interpolate(t, size=skip.shape[-2:], mode="bilinear", align_corners=False)
            return blk(torch.cat([t, skip], 1))

        y = up(f, c[3], self.up8)
        y = up(y, c[2], self.up4)
        y = up(y, c[1], self.up2)
        y = up(y, self.full(x), self.up1)
        y = self.head(y)
        return y[..., :h, :w]
