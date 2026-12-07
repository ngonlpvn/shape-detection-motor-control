# Nhận dạng hình khối và điều khiển động cơ

Đồ án Nhóm 5 dùng **Ultralytics YOLO và OpenCV** để nhận dạng ba lớp: hình vuông (`hinh_vuong`), hình trụ (`hinh_tru`) và hình tròn (`hinh_tron`). Bộ điều khiển trên NVIDIA Jetson chuyển tổ hợp các lớp phát hiện trong mỗi khung hình thành trạng thái của hai động cơ, năm đèn LED và màn hình LCD I²C tùy chọn.

```mermaid
flowchart LR
    A["Ảnh, video hoặc camera"] --> B["YOLO nhận dạng 3 lớp"]
    B --> C["Hiển thị vùng phát hiện"]
    B --> D["Quy tắc theo tổ hợp hình"]
    D --> E["Jetson GPIO · động cơ và LED"]
    D --> F["LCD I²C tùy chọn"]
```

![Kết quả nhận dạng hình vuông, hình trụ và hình tròn trên ảnh thực nghiệm](docs/example-prediction.jpg)

## Chạy nhận dạng

Cài các thư viện bằng Python 3.11 trong môi trường ảo rồi chạy lệnh từ thư mục gốc của repo. Ví dụ PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe detect.py --weights models/best.pt --image docs/example-input.jpg --output outputs/prediction.jpg --headless
```

Repo có một ảnh thực nghiệm để chạy thử. Đặt checkpoint YOLO có ba lớp nói trên ở `models/best.pt` hoặc đổi đường dẫn trong lệnh. Dữ liệu huấn luyện đầy đủ và checkpoint lưu riêng. Có thể tạo checkpoint bằng quy trình bên dưới.

Dùng `--camera 0` hoặc `--video scene.mp4` thay cho `--image docs/example-input.jpg` khi chạy luồng hình. Bỏ `--headless` để xem cửa sổ kết quả. Nhấn `q` để thoát luồng khi mở cửa sổ. Mặc định chương trình chỉ nhận dạng và hiển thị.

### Dùng phần cứng

Cấu hình GPIO/I²C trên Jetson theo đúng model board và driver điều khiển động cơ của bộ thí nghiệm. (Một số chân BCM có thể không khả dụng trên từng board.) Cài [Jetson.GPIO](https://github.com/NVIDIA/jetson-gpio) và bản PyTorch phù hợp với JetPack trên board. Nếu dùng LCD, cài driver tương thích cung cấp `RPi_GPIO_i2c_LCD.lcd.HD44780`, bật I²C và kiểm tra địa chỉ `0x27`.

```bash
python detect.py --weights models/best.pt --camera 0 --hardware
```

Gắn driver động cơ phù hợp giữa GPIO và động cơ. Thêm `--lcd` nếu đã kết nối LCD. Mã gốc dùng đánh số BCM và LED tác động mức thấp. Các chân được khai báo ở đầu [`motor_control.py`](motor_control.py).

| Ngõ ra | Chân BCM theo đồ án |
| --- | --- |
| LED 1–5 | 16, 18, 25, 24, 26 |
| Động cơ 1, tiến / lùi | 17 / 4 |
| Động cơ 2, tiến / lùi | 6 / 5 |

| Hình xuất hiện | Động cơ 1 | Động cơ 2 | LED bật |
| --- | --- | --- | --- |
| Không có hình | Dừng | Dừng | Không |
| Vuông | Tiến | Dừng | 2 |
| Trụ | Lùi | Dừng | 3, 4 |
| Tròn | Tiến | Lùi | 1 |
| Vuông + trụ | Dừng | Tiến | 1, 2 |
| Vuông + tròn | Tiến | Tiến | 3, 4, 5 |
| Trụ + tròn | Lùi | Tiến | 1, 5 |
| Cả ba | Dừng | Dừng | 1–5 |

## Huấn luyện

Chuẩn bị tập train và val theo định dạng YOLO. Đặt ảnh trong `datasets/shapes/images/{train,val}` và nhãn tương ứng trong `datasets/shapes/labels/{train,val}`. [`dataset.yaml`](dataset.yaml) giữ thứ tự ID lớp của đồ án. Dùng phiên bản PyTorch phù hợp CPU/GPU trên máy huấn luyện.

```bash
python train.py --data dataset.yaml --base-model yolov8n.pt --epochs 200
```

Trọng số tốt nhất nằm trong `runs/detect/train/weights/best.pt` ở lần chạy đầu tiên. Có thể tạo tập dữ liệu riêng với quy trình gán nhãn trong [hướng dẫn tập dữ liệu YOLO](https://docs.ultralytics.com/datasets/detect/).

## Kết quả của đồ án

Nhật ký gốc sau 200 epoch ghi **97,76% mAP@0.50** và **78,18% mAP@0.50–0.95** trên tập validation của đồ án. Các số liệu đo khả năng nhận dạng trên tập validation. Phần điều khiển Jetson, LCD và động cơ cần kiểm tra lại trên bộ thí nghiệm.

![Đồ thị loss và chỉ số validation qua 200 epoch của lần huấn luyện gốc](docs/training-curves.png)

[Xem nhật ký huấn luyện theo từng epoch](docs/training-metrics.csv).

Mã và thông số điều khiển dựa trên đồ án Nhóm 5. Điều khoản cho thư viện và mô hình YOLO do Ultralytics công bố. [Giấy phép Ultralytics](https://www.ultralytics.com/license).
