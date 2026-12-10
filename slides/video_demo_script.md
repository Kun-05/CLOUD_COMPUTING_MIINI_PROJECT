# Kịch Bản Quay Video Thuyết Trình & Live Demo (6–7 Phút)

**Đề tài:** Serverless E-Commerce Clickstream Analytics and Parallel Processing Using AWS Lambda  
**Nhóm:** `Cloud_NPC` — **Nguyễn Tấn Hùng (2352439)** & **Phan Trần Quốc Tuấn (2353273)**  
**Slide sử dụng:** `slides/Cloud_NPC_MiniProject_Slides.pptx` (13 slide, 16:9)  
**Công cụ quay gợi ý:** OBS Studio hoặc Microsoft Teams / Zoom (Record screen 1080p + mic rõ, tắt thông báo Windows).

---

## 0. Chuẩn bị trước khi bấm Record (2 phút)
Mở sẵn 4 tab trên trình duyệt (để chuyển mượt bằng `Alt+Tab` / `Ctrl+Tab`, không mất thời gian gõ mật khẩu):
1. **Slide PowerPoint** (`Cloud_NPC_MiniProject_Slides.pptx`) ở chế độ toàn màn hình.
2. **AWS S3 Console** (`ap-southeast-1`) mở sẵn bucket `retailrocket-cloud-npc` (thấy `input/` và `output/`).
3. **AWS Step Functions Console** mở sẵn State Machine `retailrocket-parallel-workflow` (thấy lịch sử các lượt `Succeeded` và sẵn sàng bấm xem hoặc chạy live).
4. **CloudWatch Logs** mở sẵn `/aws/lambda/retailrocket-clickstream-worker` + tab **Dashboard** (`dashboard/index.html` đã load sẵn `results/aws_full_summary.json` và `results/benchmark_results.json` để dự phòng).

---

## 1. Phân chia thời lượng & Lời thoại chi tiết (~6 phút 30 giây)

### PHẦN 1 — Bài toán, Dataset & Kiến trúc AWS *(Tuấn — 0:00 đến 2:15)*

#### [0:00 – 0:25] Slide 1: Trang bìa
> **[MÀN HÌNH: Slide 1]**  
> "Xin chào thầy và các bạn. Em là **Phan Trần Quốc Tuấn**, cùng với bạn **Nguyễn Tấn Hùng**, đại diện nhóm **Cloud_NPC** trình bày mini-project môn Cloud Computing với đề tài: **Serverless E-Commerce Clickstream Analytics and Parallel Processing Using AWS Lambda** — xây dựng và đánh giá hiệu năng hệ thống xử lý song song dữ liệu clickstream thương mại điện tử trên kiến trúc Serverless của AWS."

#### [0:25 – 1:00] Slide 2: Bài toán & 3 Câu hỏi nghiên cứu
> **[MÀN HÌNH: Slide 2]**  
> "Trong thương mại điện tử, log hành vi người dùng có thể lên tới hàng triệu sự kiện. Nếu xử lý tuần tự trên một máy chủ đơn lẻ thì vừa chậm, vừa lãng phí chi phí duy trì server nhàn rỗi giữa các đợt phân tích. Kiến trúc Serverless với AWS Lambda giải quyết bài toán này nhờ khả năng mở rộng song song tự động và tính phí theo mili-giây sử dụng.  
> Tuy nhiên, Serverless có những đánh đổi kỹ thuật rất thực tế. Vì vậy, nhóm đặt ra **3 câu hỏi nghiên cứu thực nghiệm** trên hạ tầng AWS thật:
> 1. Tăng mức song song (`Concurrency 1, 5, 10`) giúp tăng tốc và thay đổi chi phí ra sao?
> 2. Chia kích thước batch (`10k, 50k, 100k` dòng) ảnh hưởng thế nào đến overhead điều phối?
> 3. Tăng RAM Lambda (`512, 1024, 2048 MB`) tác động thế nào tới vCPU, thời gian chạy và chi phí?"

#### [1:00 – 1:35] Slide 3: Dataset & Thiết kế 4 bộ batch
> **[MÀN HÌNH: Slide 3]**  
> "Nhóm sử dụng tập dữ liệu mở **Retailrocket E-Commerce** từ Kaggle, cụ thể là file `events.csv` gồm **2.756.101 sự kiện hợp lệ** trong 139 ngày (gồm 96,67% lượt xem, 2,52% thêm giỏ hàng và 0,81% giao dịch).  
> Lý do nhóm chỉ dùng `events.csv` vì mỗi dòng sự kiện độc lập, rất chuẩn cho mô hình Map-Reduce song song trên Lambda, tránh overhead JOIN bảng lớn ngoài phạm vi môn học. Nhóm chia dữ liệu thành **4 bộ batch (tổng 93 file CSV)** trên S3: bộ 28 batch × 100k cho Exp 1 & Exp 3, và lát cắt 500k dòng chia theo 10k/50k/100k cho Exp 2, kèm file `_ground_truth.json` để kiểm chứng độ chính xác 100%."

#### [1:35 – 2:15] Slide 4 & Slide 5: Kiến trúc Serverless & Minh chứng hạ tầng
> **[MÀN HÌNH: Slide 4 → chuyển nhanh sang Slide 5]**  
> "Về kiến trúc trên vùng `ap-southeast-1` (Singapore): các batch CSV nằm trong private **Amazon S3 bucket**. **AWS Step Functions** sử dụng **Map State** với `MaxConcurrencyPath` động để kích hoạt song song các **AWS Lambda Worker** (Python 3.12 thuần, không dùng thư viện ngoài nên gói code dưới 4 KB). Mỗi Worker chỉ ghi file kết quả trung gian `partials/*.json` lên S3 và trả metadata gọn để tránh giới hạn 256 KB của Step Functions. Cuối cùng, **Lambda Aggregator** gộp thành `summary.json` hiển thị lên Dashboard tĩnh.  
> *(Slide 5)* Đây là ảnh chụp thực tế Step Functions Graph View hoàn thành đủ 28 batch (`Iteration #27`) và S3 bucket cô lập kết quả theo từng `run_id`. Tiếp theo, bạn Hùng sẽ demo trực tiếp hệ thống trên AWS và phân tích kết quả benchmark."

---

### PHẦN 2 — Live Demo trên AWS & CloudWatch *(Hùng — 2:15 đến 4:15)*

#### [2:15 – 2:35] Slide 12 (nhảy nhanh giới thiệu) → Chuyển sang AWS Console
> **[MÀN HÌNH: Tab AWS S3 Console]**  
> "Chào thầy, em là **Nguyễn Tấn Hùng**. Sau đây em xin demo trực tiếp hệ thống trên AWS Console.  
> Đầu tiên là private S3 bucket `retailrocket-cloud-npc`: trong `input/` có đủ 4 thư mục batch (`full_100k`, `exp2_10k/50k/100k`), còn trong `output/` mỗi lượt chạy được tách riêng theo `run_id` gồm `partials/` và `summary.json`."

#### [2:35 – 3:15] Demo AWS Step Functions (Live Run hoặc mở lượt chạy gần nhất)
> **[MÀN HÌNH: Tab AWS Step Functions Console]**  
> "Chuyển sang **AWS Step Functions** (`retailrocket-parallel-workflow`). Em mở một lượt chạy thực tế trên toàn bộ 2,75 triệu dòng *(hoặc bấm chạy 1 lệnh `run_benchmark.py` với `exp2_100k` 5 batch chỉ mất ~4,3 giây để thấy Graph View chạy xanh trực tiếp!)*.  
> Thầy có thể thấy trạng thái `ProcessBatchesInParallel` chạy song song các Lambda Worker, sau đó chuyển sang `AggregateResults` và hoàn thành xanh 100% không lỗi."

#### [3:15 – 3:45] Demo CloudWatch Logs (Điểm ăn tiền Cold Start & RAM thực)
> **[MÀN HÌNH: Tab CloudWatch Logs hoặc Slide 6]**  
> "Tiếp theo trong **CloudWatch Logs** của `retailrocket-clickstream-worker`, ở dòng `REPORT` có 2 con số rất quan trọng:
> - **`Init Duration: 80.81 ms`** — chứng minh Cold Start cực nhanh nhờ không cài thư viện ngoài.
> - **`Max Memory Used: 114 MB`** dù đang cấp **2048 MB RAM** — chi tiết này giải thích trực tiếp kết quả Exp 3 ở phần sau."

#### [3:45 – 4:15] Demo Interactive Dashboard (`dashboard/index.html`)
> **[MÀN HÌNH: Tab `dashboard/index.html` hoặc Slide 7]**  
> "Cuối cùng, em mở **Dashboard tĩnh** (`dashboard/index.html`) và nạp file `aws_full_summary.json` tải từ S3 cùng `benchmark_results.json`. Dashboard hiển thị đủ **2.756.101 sự kiện** (khớp 100% với Ground Truth local), giờ cao điểm mua sắm từ 16h–22h UTC, top 10 sản phẩm xem nhiều nhất dẫn đầu là `#187946`, và bảng đầy đủ **27 lượt chạy benchmark thật trên AWS**."

---

### PHẦN 3 — Phân tích 3 Thí nghiệm Benchmark, Chi phí & Kết luận *(Tuấn & Hùng — 4:15 đến 6:30)*

#### [4:15 – 4:50] Slide 8: Thí nghiệm 1 — Parallelism & Định luật Amdahl *(Hùng)*
> **[MÀN HÌNH: Slide 8]**  
> "Quay lại slide để phân tích 3 thí nghiệm (mỗi cấu hình lặp 3 lần lấy trung vị):  
> Ở **Exp 1**, khi tăng mức song song từ **1 → 5 → 10 worker**, thời gian tổng giảm mạnh từ **101,77 giây xuống còn 16,12 giây** — đạt **speedup 6,31×** (throughput 171 nghìn sự kiện/giây), trong khi **chi phí ước tính gần như giữ nguyên ở \$0.0030/run**.  
> Lý do speedup đạt 6,31× thay vì 10× tuân thủ đúng **Định luật Amdahl**: bước Aggregator chạy tuần tự tốn cố định ~5,1 giây (chiếm tới 32% tổng thời gian ở `c=10`), cộng với chia 28 batch cho 10 worker cần 3 sóng thực thi."

#### [4:50 – 5:20] Slide 9: Thí nghiệm 2 — Batch Size & Overhead *(Tuấn)*
> **[MÀN HÌNH: Slide 9]**  
> "Ở **Exp 2** trên cùng lát cắt 500 nghìn dòng, kết quả chỉ ra một bài học Cloud rất rõ: chia quá nhỏ thành 50 batch × 10k dòng vừa **chậm hơn 1,69×** (7,33 s vs 4,33 s) vừa **đắt hơn tới 6,5 lần** (`$0.00401` vs `$0.00061`) so với chia 5 batch × 100k dòng. Nguyên nhân do Step Functions tính phí theo từng state transition và Aggregator phải tải tuần tự 50 file JSON nhỏ từ S3."

#### [5:20 – 5:55] Slide 10: Thí nghiệm 3 — AWS Lambda Memory Power Tuning *(Hùng)*
> **[MÀN HÌNH: Slide 10]**  
> "Ở **Exp 3**, khi tăng RAM từ **512 MB lên 1024 MB**, thời gian mỗi Worker giảm đúng một nửa (**3,11 s → 1,57 s**, nhanh hơn 1,98×), giúp toàn workflow nhanh hơn 38% nhưng **chi phí gần như bằng nhau (\$0.00297 vs \$0.00298)**. Như đã thấy ở CloudWatch, Worker chỉ dùng thực tế ~114 MB RAM — tốc độ tăng là do **AWS cấp vCPU tỷ lệ thuận theo RAM**. Lên 2048 MB đạt đỉnh **238,9 nghìn sự kiện/giây** (11,54 s) chỉ đắt thêm 3,7%, nhưng bắt đầu chạm ngưỡng Python đơn luồng và I/O S3 cố định."

#### [5:55 – 6:30] Slide 11 & Slide 13: Chi phí, Hạn chế & Kết luận *(Tuấn)*
> **[MÀN HÌNH: Slide 11 → Slide 13]**  
> "Toàn bộ 27 lượt chạy benchmark với hơn 54 triệu lượt dòng xử lý có chi phí on-demand dưới **\$0.08 USD** (miễn phí trong AWS Free Tier), có đặt cảnh báo ngân sách \$5 và kế hoạch dọn sạch tài nguyên sau khi nộp bài. Cấu hình tối ưu nhóm khuyến nghị là **Batch 100k – RAM 1024 MB – Concurrency 10**.  
> *(Slide 13)* Về hướng cải tiến, nhóm đề xuất dùng `ThreadPoolExecutor` tải song song S3 trong Aggregator và tăng RAM Aggregator lên 1024 MB để giảm >60% nút thắt tuần tự, hoặc nâng cấp lên Step Functions Distributed Map ở quy mô hàng chục nghìn file.  
> Em xin cảm ơn thầy đã lắng nghe phần trình bày của nhóm **Cloud_NPC**!"

---

## 2. Gợi ý trả lời nhanh các câu hỏi khó (nếu cần bổ sung Q&A)
- **Hỏi: Tại sao chỉ dùng `events.csv` mà không dùng 3 file kia?**  
  *Đáp:* `events.csv` (2,75M dòng) đủ cho bài toán clickstream analytics và có tính độc lập từng dòng chuẩn Map-Reduce; 3 file kia phục vụ bài toán AI Recommender System đòi hỏi JOIN bảng lớn xuyên batch ngoài trọng tâm benchmark Serverless.
- **Hỏi: Sao không chạy `Concurrency = 28` cho nhanh nhất?**  
  *Đáp:* Ở `c=10` bước Aggregator tuần tự đã chiếm 32% tổng thời gian (5,1 s / 16,1 s). Theo Định luật Amdahl, tăng tiếp lên `c=28` chỉ giúp giảm phần Map về ~1 sóng (~3,3 s) nhưng tổng thời gian vẫn bị chặn dưới ở ~8,5–9 s (hiệu suất song song giảm mạnh xuống ~40%).
- **Hỏi: Nếu lúc quay video mạng chậm hoặc AWS lag thì sao?**  
  *Đáp:* Mở sẵn 1 lượt chạy `Succeeded` trên Step Functions + `results/aws_full_summary.json` và `results/benchmark_results.json` đã tải sẵn ở local để demo Dashboard mượt 100%.
