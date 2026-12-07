"""Run the shape detector on an image, a video file, or a camera."""

import argparse
from pathlib import Path

from motor_control import SHAPE_CLASSES, JetsonController, output_for


def confidence(value):
    score = float(value)
    if not 0 <= score <= 1:
        raise argparse.ArgumentTypeError("confidence must be between 0 and 1")
    return score


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, required=True, help="Local YOLO checkpoint")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--image", type=Path, help="Image file")
    source.add_argument("--video", type=Path, help="Video file")
    source.add_argument("--camera", type=int, help="OpenCV camera index, usually 0")
    parser.add_argument("--conf", type=confidence, default=0.25)
    parser.add_argument("--device", help="PyTorch device such as cpu or 0")
    parser.add_argument("--output", type=Path, help="Write the annotated image to this path")
    parser.add_argument("--headless", action="store_true", help="Run without the OpenCV window")
    parser.add_argument("--hardware", action="store_true", help="Enable GPIO on a Jetson camera")
    parser.add_argument("--lcd", action="store_true", help="Enable the optional I²C LCD")
    args = parser.parse_args()

    if not args.weights.is_file():
        parser.error(f"Checkpoint not found: {args.weights}")
    for path in (args.image, args.video):
        if path is not None and not path.is_file():
            parser.error(f"Source file not found: {path}")
    if args.output is not None and args.image is None:
        parser.error("--output requires --image")
    if args.output is not None and args.image.resolve() == args.output.resolve():
        parser.error("--output must be different from the input image")
    if args.hardware and args.camera is None:
        parser.error("--hardware requires --camera")
    if args.lcd and not args.hardware:
        parser.error("--lcd requires --hardware")
    return args


def detect(model, frame, args):
    result = model.predict(
        frame, imgsz=640, conf=args.conf, device=args.device, verbose=False
    )[0]
    labels = {result.names[int(index)] for index in result.boxes.cls.tolist()}
    return result, labels


def run_image(cv2, model, args):
    frame = cv2.imread(str(args.image))
    if frame is None:
        raise RuntimeError(f"Could not read image: {args.image}")

    result, labels = detect(model, frame, args)
    print("Detected:", ", ".join(sorted(labels)) or "none")
    if args.output is not None or not args.headless:
        annotated = result.plot()
        if args.output is not None:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            if not cv2.imwrite(str(args.output), annotated):
                raise RuntimeError(f"Could not write image: {args.output}")
        if not args.headless:
            cv2.imshow("Shape detection", annotated)
            cv2.waitKey(0)


def run_stream(cv2, model, args):
    source = args.camera if args.camera is not None else str(args.video)
    capture = cv2.VideoCapture(source)
    controller = None
    previous_labels = None
    try:
        if not capture.isOpened():
            raise RuntimeError(f"Could not open video source: {source}")
        if args.camera is not None:
            capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        if args.hardware:
            controller = JetsonController(use_lcd=args.lcd)

        while True:
            success, frame = capture.read()
            if not success:
                if args.camera is not None:
                    raise RuntimeError("Could not read camera frame")
                break

            result, labels = detect(model, frame, args)
            if labels != previous_labels:
                print("Detected:", ", ".join(sorted(labels)) or "none")
                previous_labels = labels
            if controller is not None:
                controller.apply(output_for(labels))
            if not args.headless:
                cv2.imshow("Shape detection", result.plot())
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        capture.release()
        if controller is not None:
            controller.close()


def main():
    args = parse_args()
    import cv2
    from ultralytics import YOLO

    model = YOLO(str(args.weights), task="detect")
    if not SHAPE_CLASSES.issubset(model.names.values()):
        raise SystemExit("Checkpoint must contain hinh_vuong, hinh_tru, and hinh_tron.")

    try:
        if args.image is not None:
            run_image(cv2, model, args)
        else:
            run_stream(cv2, model, args)
    except KeyboardInterrupt:
        pass
    except RuntimeError as error:
        raise SystemExit(str(error)) from error
    finally:
        if not args.headless:
            cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
