# Thử đồ trên video từ Mac

**Mac · 1.3B** là chế độ mặc định. Mac xử lý toàn bộ video bằng GPU Apple (MPS) và CPU. **GPU Linux · 14B** gửi tệp và mô tả qua SSH đến máy Linux khi bạn bấm **Tạo video**. Cả hai chế độ đều trả MP4 về trình duyệt.

## 1. Thử áo ngay trên Mac

Dùng Python 3.12 cho Apple Silicon. Chạy tại thư mục gốc Magic-TryOn. Các lệnh cài thư viện và tải model chỉ cần chạy khi thiết lập. Biên dịch Detectron2 cần Xcode Command Line Tools (`xcode-select --install`). Nếu cổng 7860 đang phục vụ Studio, mở trang hiện tại thay vì khởi động thêm tiến trình.

```bash
python3.12 -m venv .venv-mac
.venv-mac/bin/python -m pip install -r studio/requirements-local.txt
.venv-mac/bin/python -m pip install --no-build-isolation -c studio/requirements-local.txt ./inference/customize/detectron2
.venv-mac/bin/python studio/download_mac.py
.venv-mac/bin/python -m uvicorn studio.mac:app --host 127.0.0.1 --port 7860
```

Trình tải kiểm tra SHA-256 của từng tệp và lưu khoảng 19,8 GB vào `weights/MagicTryOn_1.3B`, cùng 0,74 GB checkpoint tạo mask vào `inference/customize/gen_mask/ckpt`. Chạy lại lệnh tải để tiếp tục nếu mạng bị ngắt. Lần đầu dùng video riêng cần mạng để tải thêm trọng số DensePose (256 MB). Sau đó chế độ Mac chạy ngoại tuyến.

Mở [Studio](http://127.0.0.1:7860), chọn **Mac · 1.3B → Tạo video → Tải MP4**. Bấm **Chọn video** để dùng video MP4 của bạn: một người, đủ sáng, thấy rõ thân trên và hai tay ngay từ đầu. Bạn có thể bấm **Chọn ảnh** để thử một áo khác, tốt nhất là ảnh chính diện trên nền trơn. Mô tả tiếng Anh là tùy chọn. Ảnh tự chọn dùng Canny để lấy đường nét nên có thể mất chi tiết so với ảnh mẫu có sẵn AniLines.

Bản thử dùng 1 giây đầu của video, cạnh dài tối đa 256 px, 8 fps, 10 bước, không âm thanh. Video mẫu có sẵn vùng áo và tư thế. Với video riêng, Mac tự tạo hai phần này trên CPU, thêm khoảng 30 giây. Model xử lý 9 khung hình và bỏ khung đệm khi xuất. Mỗi lượt nạp lại model và giải phóng bộ nhớ khi xong. Giữ trang mở đến khi nhận kết quả.

## 2. Khi đã có máy GPU

Nếu chỉ dùng GPU Linux, trên Mac có thể cài riêng `studio/requirements-mac.txt` và bỏ qua bước tải model 1.3B. Chọn **GPU Linux · 14B** để hiện nút **Kiểm tra GPU**.

Ví dụ cho Ubuntu 24.04 x86-64, RTX 3090 Ti, driver NVIDIA tương thích CUDA 12.1, khoảng 100 GB trống. Đây là cấu hình đề xuất cho bản thử. Cần kiểm tra VRAM thực tế sau khi chạy. Máy chủ phải cho phép chạy lệnh qua SSH và dùng khóa SSH.

Trên Mac, thêm một mục vào `~/.ssh/config` với thông tin nhà cung cấp cấp cho bạn. Đổi tên người dùng, địa chỉ, cổng và đường dẫn khóa cho đúng. Chỉ đưa khóa công khai `.pub` cho nhà cung cấp.

```sshconfig
Host magic-gpu
    HostName YOUR_SERVER_IP
    User ubuntu
    Port 22
    IdentityFile ~/.ssh/magictryon_gpu
    IdentitiesOnly yes
    ServerAliveInterval 30
```

Kết nối lần đầu bằng `ssh magic-gpu`. Đối chiếu dấu vân tay máy chủ với thông tin nhà cung cấp. Nếu khóa có mật khẩu, nạp bằng `ssh-add ~/.ssh/magictryon_gpu` trên Mac. Ứng dụng dùng SSH không tương tác. Có thể thay tên đích bằng biến môi trường `MAGIC_GPU` khi chạy Uvicorn.

**Trên Linux**, kiểm tra GPU và chuẩn bị thư mục. Nếu đăng nhập bằng root, bỏ `sudo`. Trường hợp không có quyền tạo thư mục dưới `/workspace`, cần đổi thư mục đích trong lệnh đồng bộ và hằng `WORKER` ở `studio/mac.py` cho khớp.

```bash
nvidia-smi
sudo apt-get update
sudo apt-get install -y python3.12-venv python3.12-dev rsync build-essential
sudo install -d -o "$(id -un)" -g "$(id -gn)" /workspace/Magic-TryOn
df -h /workspace
```

**Trên Mac**, mở Terminal thứ hai từ thư mục repo. Đồng bộ mã nguồn và dữ liệu mẫu cần thiết. Chạy lại sau khi cập nhật code. Lệnh này bỏ qua môi trường Python và checkpoint.

```bash
ssh -o BatchMode=yes magic-gpu nvidia-smi
rsync -azR --exclude='__pycache__' --exclude='weights/' --exclude='ckpt/' \
  config magic_tryon inference studio \
  datasets/person/ViViD/upper_body datasets/garment/upper_body \
  magic-gpu:/workspace/Magic-TryOn/
```

**Trên Linux**, tạo môi trường riêng và tải [checkpoint 14B](https://huggingface.co/LuckyLiGY/MagicTryOn/tree/main) khoảng 49,6 GB trực tiếp về máy GPU.

```bash
cd /workspace/Magic-TryOn
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.2.0 torchvision==0.17.0 --index-url https://download.pytorch.org/whl/cu121
python -m pip install -r studio/requirements-gpu.txt
huggingface-cli download LuckyLiGY/MagicTryOn --local-dir weights/MagicTryOn_14B_V1
python studio/worker.py --check
```

Trên Mac, chọn **Dùng lại mẫu → Kiểm tra GPU → 1 giây → Tạo video**. Mẫu có sẵn mask, DensePose và ảnh nét áo. Nếu thiếu bộ nhớ, kiểm tra tiến trình khác bằng `nvidia-smi`. Mỗi lần tạo đều nạp lại model. Giữ trang mở cho đến khi có kết quả, rồi chọn **Tải MP4**.

## 3. Dùng video và ảnh riêng trên GPU Linux

**Ảnh riêng** cần [checkpoint AniLines chi tiết](https://drive.google.com/file/d/1oazs4_X1Hppj-k9uqPD0HXWHEQLb9tNR/view?usp=sharing). Giải nén và đặt tệp `detail.pth` tại `inference/customize/AniLines/weights/detail.pth` trên Linux. Nên chọn ảnh chụp chính diện, nền đơn giản. Có thể nhập mô tả ngắn bằng tiếng Anh. Nếu để trống, ứng dụng dùng mô tả theo loại trang phục và ảnh tham chiếu.

**Video riêng** hoặc chọn Quần/Đầm cần thêm Detectron2, OpenPose và bộ phân vùng cơ thể. Trên Linux, trong thư mục repo với môi trường `.venv` đã kích hoạt, chạy các lệnh sau. Nếu có CUDA Toolkit để biên dịch Detectron2, dùng bản khớp với PyTorch. DensePose dùng mã đi kèm repo và tự tải trọng số khi chạy lần đầu.

```bash
python -m pip install 'setuptools<81' wheel ninja onnxruntime==1.22.0 av==12.0.0 matplotlib==3.10.1 scikit-image==0.25.2
python -m pip install --no-build-isolation ./inference/customize/detectron2
python inference/customize/detectron2/projects/DensePose/apply_net.py show --help
```

Giải nén [bộ checkpoint tạo mask từ README gốc](https://drive.google.com/file/d/1E2JC_650g69AYrN2ZCwc8oz8qYRo5t5s/view?usp=sharing) trên Linux để có các tệp sau. Chỉ dùng checkpoint từ nguồn bạn tin cậy.

```text
inference/customize/gen_mask/ckpt/
├── humanparsing/parsing_atr.onnx
├── humanparsing/parsing_lip.onnx
└── openpose/ckpts/body_pose_model.pth
```

Nếu tải các tệp trên Mac, có thể chuyển hai thư mục đã giải nén từ gốc repo bằng `rsync -azR inference/customize/AniLines/weights inference/customize/gen_mask/ckpt magic-gpu:/workspace/Magic-TryOn/`.

## Giới hạn khi dùng GPU Linux

- Dùng video một người, đủ sáng, thấy rõ vùng quần áo từ đầu. Giới hạn 64 MB cho MP4, 8 MB cho ảnh. Cả tệp được gửi qua SSH. Hãy cắt trước nếu chỉ muốn chia sẻ đoạn ngắn.
- Xử lý tối đa 1, 2 hoặc 4 giây đầu. Riêng mẫu bỏ qua 0,8 giây chuyển cảnh. Đầu ra MP4 không âm thanh, 16 fps, cạnh dài tối đa 512 px. Các khung đệm để khớp VAE được cắt trước khi xuất.
- Model tạo lại vùng có mask và ghép với video gốc. Khi người bị che, xoay nhanh hoặc có nhiều người, mask có thể sai. Không đảm bảo giữ tuyệt đối họa tiết hoặc chuyển động.
- Mỗi lần chỉ chạy một yêu cầu từ ứng dụng. Thư mục tạm được dọn khi tiến trình kết thúc bình thường. Sau 60 phút, phía Mac ngừng chờ. Nếu mất kết nối, kiểm tra tiến trình trên máy chủ trước khi chạy lại.
- Lưu kết quả về Mac trước khi xóa máy. Thoát SSH không dừng tính phí. Repo dùng [CC BY-NC-SA 4.0](../LICENSE.txt).
