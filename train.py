"""Train or continue training a three-class model on a YOLO-format dataset."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("dataset.yaml"))
    parser.add_argument("--base-model", default="yolov8n.pt", help="Base model or local checkpoint")
    parser.add_argument("--epochs", type=int, default=200)
    parser.add_argument("--device", help="PyTorch device such as cpu or 0")
    args = parser.parse_args()

    if not args.data.is_file():
        parser.error(f"Dataset configuration not found: {args.data}")
    if args.epochs < 1:
        parser.error("--epochs must be positive")

    from ultralytics import YOLO

    YOLO(args.base_model).train(
        data=str(args.data.resolve()),
        epochs=args.epochs,
        imgsz=640,
        batch=16,
        workers=4,
        optimizer="Adam",
        device=args.device,
        project="runs/detect",
        name="train",
    )


if __name__ == "__main__":
    main()
