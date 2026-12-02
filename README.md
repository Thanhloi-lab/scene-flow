# scene-flow: làm video có lời đọc cùng AI Agent

[![CI](https://github.com/Thanhloi-lab/scene-flow/actions/workflows/ci.yml/badge.svg)](https://github.com/Thanhloi-lab/scene-flow/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

[English](README.EN.md) · Fork từ [sitien173/scene-flow](https://github.com/sitien173/scene-flow), cá nhân hóa cho Antigravity IDE, `AGENTS.md` chuẩn chung, VieNeu-TTS local, trạng thái hợp nhất `series.json` (`scripts/series.py`) cho đa định dạng (`9x16`/`16x9`) và phân vai model linh hoạt.

scene-flow biến một kịch bản và một file giọng đọc thành video 9:16 cho TikTok, Reels và YouTube Shorts, hoặc video 16:9 cho YouTube. Hình ảnh, phụ đề và hiệu ứng âm thanh chạy khớp theo từng từ trong giọng đọc. Bạn mô tả video bằng lời bình thường, xem thử trên trình duyệt, rồi yêu cầu sửa cho tới khi ưng ý. Agent chỉ xuất file MP4 khi bạn yêu cầu.

## Nên chuẩn bị trước cho kênh

Chuẩn bị những thứ sau một lần, mọi video của kênh sẽ có cùng một dấu ấn. Thiếu thứ nào thì scene-flow dùng mặc định có sẵn, nên bạn vẫn làm được video đầu tiên ngay.

### 1. Logo kênh

Tạo logo bằng một công cụ tạo ảnh hoặc tự thiết kế. Nên có file SVG, hoặc PNG nền trong suốt, hình vuông. Logo hiện ở màn hình cuối mỗi video, cạnh tên kênh và câu slogan.

Claude không tự vẽ logo. Logo luôn lấy từ file bạn đưa. Chưa có logo thì màn hình cuối dùng tạm logo của template.

### 2. Giọng đọc

Chọn một giọng và giữ cố định cho mọi video của kênh. scene-flow hỗ trợ bốn nguồn giọng:

| Nguồn giọng | Cần chuẩn bị | Giọng mặc định |
|---|---|---|
| Tự thu giọng | Micro và một chỗ yên tĩnh. Đây là cách tạo dấu ấn rõ nhất. | Không có |
| Vibi, giọng ElevenLabs | Dòng `VIBI_API_KEY` trong `~/.config/scene-flow/.env`. Vibi tính credit theo số ký tự của kịch bản. | Quang Toan |
| ElevenLabs API | Dòng `ELEVENLABS_API_KEY` trong `~/.config/scene-flow/.env`. ElevenLabs tính credit theo số ký tự của kịch bản. | Quang Toan |
| VieNeu-TTS (Local hoặc Google Colab) | Chạy thẳng trên máy với `python scripts/tts.py --provider local` (hoặc qua `.venv` riêng của `VieNeu-TTS` như `VIENEU_PYTHON` trong `~/.config/scene-flow/.env`, chạy được cả trên CPU via ONNX), hoặc qua `colab` khi dùng GPU Colab. Không tính phí theo ký tự. | Hải Đăng |

Chưa biết chọn giọng nào thì chỉ cần chọn nguồn giọng, scene-flow dùng giọng mặc định của nguồn đó. Muốn giọng AI giống giọng thật của bạn thì nhờ Claude nhái giọng từ một đoạn thu mẫu. Chỉ nhái giọng của chính bạn hoặc của người đã đồng ý. Cách chọn giọng chi tiết ở [Chọn giọng đọc](#3-chọn-giọng-đọc).

### 3. Âm thanh

Chọn một bài nhạc nền và mức hiệu ứng âm thanh riêng cho kênh. Nhạc nền đổi được sang bất kỳ bài nào, Claude tự đo và cân âm lượng dưới giọng đọc. Chỉ dùng nhạc bạn có quyền sử dụng. Nói rõ bạn muốn nhiều hay ít hiệu ứng.

Chưa có thì scene-flow dùng bộ âm thanh có sẵn:

- **Nhạc nền:** "chill background music" của ZHRØ trên Freesound, giấy phép CC BY 4.0, cho mọi phong cách. Mỗi video dùng bài này phải ghi nguồn trong mô tả bài đăng; agent `caption-writer` tự thêm dòng ghi nguồn.
- **Hiệu ứng:** tiếng "whoosh" ở mỗi lần chuyển cảnh, một tiếng "thud" mở đầu video, tiếng "pop" khi biểu tượng quan trọng hiện ra, tiếng click cho con số quan trọng. `cleanui`, `stickman` và `clips` chỉ có "whoosh" ở cắt cảnh dứt khoát và ở đầu mỗi chương.

### 4. Phong cách hình ảnh

Claude hỏi bạn chọn phong cách cho mỗi video. Một kênh nên giữ một hoặc hai phong cách để người xem nhận ra kênh ngay từ khung hình đầu. Chọn theo chủ đề:

| Phong cách | Trông như thế nào | Hợp với chủ đề |
|---|---|---|
| `neon3d` | Các cảnh 3D ngắn trên sân khấu neon tối, ánh sáng phát quang | Công nghệ, công cụ AI, phần mềm, sản phẩm số |
| `toon3d` | Một thế giới 3D hoạt hình viền mực, máy quay bay liền mạch giữa các góc, nhãn chú thích có đường dẫn | Giải thích khoa học, cách mọi thứ vận hành |
| `cleanui` | Nền sáng 2D, thẻ và ô biểu tượng bo góc, chữ phụ đề tô sáng từng từ, nhân vật mascot gốc. Hiển thị các bước dùng công cụ AI và phần mềm | Công cụ AI, ứng dụng, phần mềm, hướng dẫn từng bước |
| `stickman` | Người que, chú chó và đồ vật quen thuộc vẽ tay trên nền giấy trơn, tất cả vẽ bằng code | Câu chuyện, bài học cuộc sống, giải thích nhẹ nhàng |
| `clips` | Mỗi cảnh là một clip video do AI tạo, phụ đề và âm thanh do scene-flow lo. Có sẵn bộ prompt cho phong cách người que | Câu chuyện cần chuyển động thật hoặc nét hoạt hình |

### 5. Hình ảnh và video thật

Dùng hình và video thật thay cho chữ. Tự quay màn hình khi thao tác công cụ. Claude cắt đoạn, chỉnh tốc độ và làm mờ dữ liệu riêng tư trong clip. Gửi link trang web để Claude chụp ảnh trang. Logo sản phẩm luôn lấy từ file chính thức. Với hình minh họa ý tưởng, Claude ưu tiên ảnh stock có giấy phép, và chỉ tạo ảnh bằng AI khi không có ảnh stock phù hợp, qua server Colab hoặc công cụ tạo ảnh có sẵn trong phiên agent.

### 6. Thương hiệu và cách nói

Chọn tên kênh, câu slogan ở màn hình cuối, cách xưng hô với người xem, câu mở đầu hoặc câu kết cố định, và bộ hashtag cố định.

Lệnh `/scene-flow:channel` hỏi bạn các lựa chọn trên rồi ghi vào `AGENTS.md` của kênh, để Claude áp dụng cho mọi video sau. Xem [Dựng kênh TikTok nhiều video](#dựng-kênh-tiktok-nhiều-video) và [Phong cách của bạn](#phong-cách-của-bạn).

## Cài đặt

Mở cửa sổ dòng lệnh và dán một dòng. Trình cài đặt kiểm tra từng công cụ trước và bỏ qua những gì máy đã có. Trước khi cài bất cứ thứ gì, nó hỏi bạn xác nhận.

Bạn cần cài sẵn ít nhất một coding agent: Claude Code, Codex, Pi, agy hoặc Antigravity IDE. Trình cài đặt không cài agent. Nếu không tìm thấy agent nào, nó dừng ngay từ đầu.

**Windows:** mở PowerShell và chạy:

```powershell
irm https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/install.ps1 | iex
```

**macOS và Linux:** mở Terminal và chạy:

```bash
curl -fsSL https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/install.sh | bash
```

Trình cài đặt chuẩn bị:

| Công cụ | Phiên bản |
|---|---|
| Git, trên Windows có kèm Git Bash | bất kỳ |
| Python, kèm gói numpy và Pillow | 3.10 trở lên |
| Node.js | 22 trở lên |
| FFmpeg | bất kỳ |
| Blender, không bắt buộc, để dựng nhân vật và mô hình 3D chi tiết | 4.2 trở lên |
| Plugin scene-flow, cho từng agent trên máy mà bạn đồng ý cài | mới nhất |

Sau khi cài, kiểm tra môi trường HyperFrames và tải Chromium headless dùng để vẽ/render bằng lệnh `npx`:

```powershell
npx --yes hyperframes@0.9.84 doctor
```

Khi dựng video và xem thử / xuất MP4 (lệnh `npx` chuẩn theo flow mới):

```powershell
npx --yes hyperframes@0.9.84 preview --background
npx --yes hyperframes@0.9.84 render --browser-gpu --player-ready-timeout 180000 -o renders/<name>.mp4
```

Để xem thử nhiều project mà không cần gõ tay lệnh `preview` từng thư mục, chạy **SceneFlow Preview Studio** (`Start-Preview-Studio.bat` trên Windows hoặc `node preview-studio/server.mjs` tại `http://127.0.0.1:4173`): chọn thư mục gốc, tự scan danh sách video và chuyển dự án trên port `3002` bằng một cú click.

Nhận dạng giọng nói và giọng AI có thể chạy local (VieNeu-TTS `--provider local`) hoặc trên Google Colab ([hướng dẫn sử dụng](USER-GUIDE.md#voiceover)).

### Cập nhật

Trình cập nhật đưa scene-flow lên bản mới nhất cho từng agent đã cài nó. Agent nào chưa có scene-flow thì được bỏ qua. Mỗi agent in ra một dòng kết quả. Sau đó, khởi động lại các agent vừa được cập nhật. *(Trên Windows, nếu dùng Antigravity IDE, hãy đóng hoàn toàn cửa sổ Antigravity trước khi chạy cập nhật để tránh lỗi khóa file.)*

**Windows:** mở PowerShell và chạy:

```powershell
irm https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/update.ps1 | iex
```

**macOS và Linux:** mở Terminal và chạy:

```bash
curl -fsSL https://raw.githubusercontent.com/Thanhloi-lab/scene-flow/main/update.sh | bash
```

### Cài plugin bằng tay

Trình cài đặt tự thêm plugin cho các agent nó tìm thấy. Muốn tự thêm plugin thì cài các công cụ ở trên trước, rồi chạy:

| Agent | Lệnh |
|---|---|
| Agent Skills CLI (`npx`) | `npx skills add Thanhloi-lab/scene-flow` |
| Claude Code | `claude plugin marketplace add Thanhloi-lab/scene-flow` rồi `claude plugin install scene-flow@scene-flow` |
| Codex | `codex plugin marketplace add Thanhloi-lab/scene-flow` rồi `codex plugin add scene-flow@scene-flow` |
| Pi | `pi install https://github.com/Thanhloi-lab/scene-flow` |
| agy | `git clone https://github.com/Thanhloi-lab/scene-flow` rồi `agy plugin install scene-flow` |
| Antigravity IDE | `git clone https://github.com/Thanhloi-lab/scene-flow` → đóng Antigravity IDE trên Windows → chạy `python install-agy-ide.py` trong thư mục vừa tải. Xem [README.EN.md](README.EN.md#antigravity-ide) |

Các lệnh ở phần dưới chỉ chạy trong Claude Code. Các agent hỗ trợ cũng chạy trong agy, Antigravity IDE và Codex.

## Dựng kênh TikTok nhiều video

Khi làm đều đặn cho một kênh, gom mọi video vào một thư mục kênh để Claude nhớ thương hiệu và phong cách giữa các video. Gõ `/scene-flow:channel`, hoặc nói:

```text
Tạo kênh TikTok mới cho tôi.
```

Nếu bạn chưa có ý tưởng, Claude hỏi bạn thích chủ đề gì, muốn nói với ai, dùng giọng nào, rồi gợi ý ba hướng kênh. Mỗi hướng gồm lĩnh vực, người xem, phong cách hợp, gợi ý tên và ba chủ đề cho video đầu. Sau đó Claude hỏi tên kênh, slogan, logo và thư mục muốn tạo kênh, cho bạn xem đường dẫn đầy đủ, và chỉ tạo khi bạn đồng ý:

```text
<tên-kênh>/
├── AGENTS.md              # quy tắc chung của kênh: giọng văn, thương hiệu, phân vai model, luật series.json
├── series.json            # nguồn chân lý duy nhất: lộ trình, từng tập (nhiều phần 9x16 và/hoặc 16x9), status & summary
├── SERIES.md              # (tùy chọn) bảng Markdown chỉ-đọc xuất ra bằng `python scripts/series.py render-md`
├── CLAUDE.md              # tùy chọn (chỉ tạo khi dùng Claude Code): @AGENTS.md
├── brand/
│   ├── brand.json         # tên kênh, file logo, slogan
│   └── logos/             # logo chính thức của kênh
├── new-video.sh           # tạo một video mới và gắn thương hiệu; trên Windows là new-video.ps1
├── videos/
│   └── <yyyy-mm>-<slug>/  # mỗi video là một project scene-flow riêng (gồm AGENTS.md)
└── publish/
    └── <yyyy-mm>-<slug>.mp4
```

Tạo video mới cho kênh (từ `series.json` hoặc trực tiếp):

```bash
python scripts/series.py spawn <video-id>
# hoặc trực tiếp:
./new-video.sh <slug> "Tên video" <neon3d|toon3d|cleanui|stickman|clips> [file giọng đọc]
```

Trên Windows:

```powershell
python scripts\series.py spawn <video-id>
# hoặc trực tiếp:
powershell -ExecutionPolicy Bypass -File .\new-video.ps1 <slug> "Tên video" <neon3d|toon3d|cleanui|stickman|clips> [file giọng đọc]
```

Ghi vào `AGENTS.md` những điều áp dụng cho mọi video của kênh, ví dụ màu thương hiệu, cách xưng hô, phân vai **Creative / Planning** vs **Execution / Production** model, câu kết cố định, hoặc "tối đa 5 hashtag, luôn có #xuhuong". Khi làm series nhiều tập trong Antigravity, agent chính hoạt động theo mô hình **Thin Orchestrator**: truy vấn lát cắt gọn bằng `python scripts/series.py context <video-id>` thay vì đọc lại từng folder cũ trong `videos/` hay toàn bộ `series.json`, giao bước nặng cho các sub-agent (trong đó có `episode-runner` chạy ở tier `inherit` cho TTS/ASR/align/dựng cảnh 2D/build/snapshot) và cập nhật tiến độ qua `scripts/series.py set` (`planned` → `scripted` → `voiced` → `built` → `rendered` → `published` → `done`, tự động tính `overall_status` của từng tập). Để biên tập hàng loạt **3–5 bài** (hoặc trọn 1 tập, tối đa 10 bài) sang `scripted` + `STORYBOARD.md` rồi bàn giao sang máy chạy model local, dùng skill `scene-flow-batch` (máy nhận chạy `python scripts/series.py relink-skills` để cập nhật lại `.skills-dir`). Nếu dùng Git, bỏ qua `publish/` và các thư mục `renders/`, `snapshots/`, `assets/audio/src/` của từng video vì chúng nặng.

## Làm video bằng prompt

Bạn không cần nhớ lệnh. Mỗi bước dưới đây có một prompt mẫu để gõ vào Claude Code, và một lệnh tắt nếu bạn muốn gọi thẳng. Claude chỉ làm một bước mỗi lần rồi chờ bạn duyệt.

### 1. Tìm chủ đề

Nói rõ lĩnh vực và người xem. Càng cụ thể, chủ đề càng sát.

```text
Tìm 5 chủ đề đang nổi về công cụ AI cho dân văn phòng, người xem 22 đến 35 tuổi.
```

Lệnh tắt: `/scene-flow:topic <lĩnh vực và người xem>`. Claude trả về danh sách chủ đề có xếp hạng và hỏi bạn chọn một.

### 2. Viết và kiểm chứng kịch bản

Đưa Claude chủ đề, link nguồn hoặc ghi chú của bạn. Kịch bản nằm trong `SCRIPT.md`, mỗi câu một dòng.

```text
Viết kịch bản khoảng 60 giây về chủ đề số 2. Nguồn: <link>.
Mở đầu bằng một câu hỏi, giọng nói chuyện, kết bằng một câu trả lời cho câu hỏi đó.
```

Nếu đã có kịch bản, dán thẳng vào tin nhắn. Sau đó nhờ Claude kiểm tra:

```text
Kiểm chứng thông tin trong kịch bản và chỉ ra câu nào khó đọc thành tiếng.
```

Lệnh tắt: `/scene-flow:script` để viết hoặc sửa, `/scene-flow:review` để kiểm chứng và nhận xét.

### 3. Chọn giọng đọc

Nếu bạn chưa có file giọng, Claude đưa ra bốn lựa chọn theo thứ tự sau:

| Lựa chọn | Cách nói với Claude | Cần chuẩn bị |
|---|---|---|
| Tự thu giọng | `File giọng đọc: recordings/voice.wav` | Thu theo đúng `SCRIPT.md`. Claude có thể đưa từng câu để bạn đọc. |
| Vibi, giọng ElevenLabs | `Dùng giọng Vibi` | Dòng `VIBI_API_KEY` trong `~/.config/scene-flow/.env`. Vibi tính credit theo số ký tự của kịch bản. |
| ElevenLabs API | `Dùng giọng ElevenLabs` | Dòng `ELEVENLABS_API_KEY` trong `~/.config/scene-flow/.env`. ElevenLabs tính credit theo số ký tự của kịch bản. Giọng lấy từ Voice Library phải được thêm vào tài khoản trước. |
| VieNeu-TTS (Local hoặc Google Colab) | `Dùng giọng AI miễn phí` | Lệnh `colab` đã đăng nhập tài khoản Google của bạn, hoặc `VieNeu-TTS` local (`VIENEU_PYTHON` trỏ tới `.venv` của `VieNeu-TTS` trong `~/.config/scene-flow/.env`, chạy được trên CPU/GPU). Không tính phí theo ký tự. |

Muốn để mặc định thì không cần nêu tên giọng. Giọng mặc định của VieNeu-TTS là Hải Đăng, của Vibi và ElevenLabs là Quang Toan. Muốn chọn giọng khác:

```text
Liệt kê các giọng VieNeu có sẵn.
Dùng giọng "<tên giọng>".
Nhái giọng theo file mau-giong.wav.
Dùng Vibi với voice id <id ElevenLabs>.
Liệt kê các giọng trong tài khoản ElevenLabs.
Dùng ElevenLabs với voice id <id ElevenLabs>.
```

Tự thêm `VIBI_API_KEY=<key>` hoặc `ELEVENLABS_API_KEY=<key>` vào `~/.config/scene-flow/.env` rồi chạy `chmod 600 ~/.config/scene-flow/.env`. scene-flow chỉ đọc key và cấu hình từ file này, không đọc biến môi trường. Đừng dán key vào khung chat. Lệnh tắt cho VieNeu-TTS: `/scene-flow:voice`.

### 4. Chọn phong cách và dựng video

```text
Tạo video từ kịch bản này. Phải có logo của các công cụ được nhắc tới. Hạn chế chữ trên hình.
```

Claude hỏi bạn chọn `neon3d`, `toon3d`, `cleanui`, `stickman` hay `clips`, căn hình theo giọng đọc, rồi gửi link xem thử. Nhắc tên phong cách ngay trong prompt nếu bạn đã biết mình muốn gì.

Phong cách chỉ quyết định màu, ánh sáng, góc máy và chuyển động. Nhân vật và vật thể 3D đến từ kịch bản: Claude dựng mới theo đúng phong cách, rồi hỏi "Lưu vào thư viện kênh?". Nếu bạn đồng ý, model được lưu vào `library/<phong cách>/` của kênh, và các video sau của kênh dùng lại thay vì dựng lại.

### 5. Góp ý, xuất file và đăng

- Mở link xem thử và bấm phát. Góp ý bằng lời thường, ví dụ "chữ nhỏ quá" hoặc "cảnh 3 đổi sang logo GitHub".
- Nói **"render video"** để nhận file MP4.
- Nói "viết caption và hashtag" để có tiêu đề, mô tả và hashtag.
- Nói "gửi lên Postiz" để tạo bản nháp. Claude chỉ đăng ngay hoặc hẹn giờ khi bạn yêu cầu rõ.

[Hướng dẫn sử dụng](USER-GUIDE.md) giải thích chi tiết từng bước: các cách có giọng đọc, góp ý, đăng bài và xử lý sự cố. Hướng dẫn hiện chỉ có bản tiếng Anh.

### Prompt mẫu trọn gói

Muốn Claude làm cả quy trình trong một lần thì ghi đủ yêu cầu ngay từ đầu. Claude vẫn dừng ở từng bước để bạn duyệt, và hỏi lại những gì prompt còn thiếu, ví dụ phong cách hoặc giọng đọc.

**Video TikTok từ kịch bản có sẵn, khung 9:16**

```text
Tạo video tiktok dựa theo kịch bản sau:
<dán kịch bản ở bất kỳ dạng nào: transcript, mỗi câu một dòng, hoặc một đoạn liền>
Yêu cầu:
1. Phải có logo của các công cụ xuất hiện trong video nếu có.
2. Sử dụng hình ảnh thực tế tham khảo trên internet. Dùng công cụ tạo hình ảnh hoặc video nếu cần thiết.
3. Hạn chế chữ, dùng video và hình ảnh để giải thích.
4. Định dạng video 9:16.
```

Khi dùng hình ảnh lấy từ internet, ghi credit tác giả ngay trên hình, hoặc đưa ảnh vào dưới dạng snapshot của trang nguồn để người xem thấy nguồn. Ưu tiên ảnh có giấy phép cho phép dùng lại, vì ghi credit không thay cho quyền sử dụng.

**Video YouTube dài, khung 16:9**

```text
Làm video YouTube khoảng 10 phút về <chủ đề>, định dạng 16:9, phong cách cleanui.
Chia kịch bản thành 4 đến 5 chương, mỗi chương mở bằng một tiêu đề.
Nguồn: <link>. Dùng giọng AI miễn phí.
```

**Video với giọng tự thu**

```text
Tạo video stickman 9:16 từ kịch bản sau:
<dán kịch bản>
File giọng đọc: recordings/voice.wav
Giữ hình đơn giản, mỗi câu một hành động của nhân vật.
```

**Bắt đầu từ một ý tưởng**

```text
Tôi muốn làm video 60 giây về <ý tưởng>, người xem là <đối tượng>.
Tìm góc kể hay nhất, viết kịch bản, kiểm chứng thông tin, rồi dựng video neon3d 9:16 với giọng Vibi.
```

## Lệnh

Trong Claude Code, gõ các lệnh sau để chạy từng bước:

| Lệnh | Việc làm |
|---|---|
| `/scene-flow:channel` | Dựng thư mục kênh hoặc gợi ý ý tưởng kênh |
| `/scene-flow:topic` | Tìm chủ đề đang nổi trong lĩnh vực của bạn |
| `/scene-flow:script` | Viết hoặc sửa kịch bản |
| `/scene-flow:review` | Kiểm chứng thông tin và nhận xét kịch bản |
| `/scene-flow:new` | Tạo project video |
| `/scene-flow:voice` | Tạo giọng AI trên Colab |
| `/scene-flow:align` | Căn kịch bản khớp với giọng đọc |
| `/scene-flow:storyboard` | Chia cảnh và chọn hình cho từng câu |
| `/scene-flow:build` | Dựng video và mở bản xem thử |
| `/scene-flow:review-video` | Soát chuyển động, tính nhất quán và độ khớp hình với lời trong video đã dựng |
| `/scene-flow:render` | Xuất file MP4 |
| `/scene-flow:caption` | Viết tiêu đề, mô tả và hashtag |
| `/scene-flow:publish` | Gửi video lên Postiz dưới dạng bản nháp |
| `/scene-flow:share` | Chia sẻ dự án đã render lên trang showcase cộng đồng qua pull request |
| `/scene-flow:theme` | Clone một video mẫu thành theme mới |

Bạn cũng có thể chỉ cần mô tả điều mình muốn. Claude tự chọn bước phù hợp.

## Phong cách của bạn

Agent lưu lại góp ý của bạn để không lặp lại lỗi cũ. Sở thích chung cho mọi video (bao gồm phân vai model và luật quản lý `series.json`) nằm trong `AGENTS.md` ở thư mục chứa các video. Góp ý chỉ cho một video nằm trong `AGENTS.md` của video đó (`CLAUDE.md` chỉ tạo thêm khi truyền `--claude-shim` cho Claude Code). Xem [Keeping feedback for later videos](USER-GUIDE.md#keeping-feedback-for-later-videos).

## Giấy phép

Mã nguồn và tài liệu dùng giấy phép [Apache-2.0](LICENSE), xem thêm [NOTICE](NOTICE). Font dùng SIL Open Font License, icon lấy từ [Lucide](https://lucide.dev), logo thuộc về chủ sở hữu. Kiểm tra giấy phép của âm thanh và video nền trong [SOURCES.md](skills/scene-flow/assets/SOURCES.md) trước khi dùng cho mục đích thương mại. Âm thanh tải từ Freesound là CC0 hoặc CC BY; với CC BY, hãy ghi nguồn trong bài đăng.

## Đóng góp

Xem [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) và [Code of Conduct](CODE_OF_CONDUCT.md).
