<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/banner-dark.svg">
  <img src="../assets/banner-light.svg" alt="" width="100%">
</picture>

# Anti-Slop Index

> [!NOTE]
> Trang này do Claude, một mô hình AI, dịch từ [README tiếng Anh](../README.md) và chưa được người bản ngữ kiểm tra. Bản tiếng Anh là bản chuẩn. Nếu bạn đọc được tiếng Việt, bạn có thể [sửa bản dịch](https://github.com/Davmunrey/anti-slop-index/issues/new?template=translation.yml).

[Rà soát pull request](../examples/pr-review/) · [Dùng thử bản demo tương tác](https://davmunrey.github.io/anti-slop-index/#playground) · [Chạy lại ví dụ hoặc đóng góp ví dụ mới](../examples/maintenance/#replay-a-business-rule)

Một danh mục chọn lọc các kho mã giúp bạn tránh đầu ra AI rập khuôn, một bộ kỹ năng ngắn chắt lọc từ các kho mã đó, và một công cụ chấm điểm cho bạn biết liệu chúng có tác dụng hay không.

Danh mục bao quát việc viết, tài liệu, mã nguồn, thiết kế giao diện, các bộ UI mà agent dùng để dựng giao diện, phát hành ứng dụng, biểu đồ, slide, hình ảnh, video, phong cách trả lời của agent, cùng các công cụ đo lường hoặc ngăn chặn nội dung rác do AI sản xuất hàng loạt.

## Danh mục

Mỗi lĩnh vực có một trang riêng bằng tiếng Anh, liệt kê mọi mục, công dụng của từng mục và nhận định của chúng tôi về nó. Nhận định có thể mang tính phê bình, và các dự án nổi tiếng vẫn được đưa vào ngay cả khi như vậy.

- [Viết](../index/writing.md)
- [Tài liệu](../index/docs.md)
- [Mã nguồn](../index/code.md)
- [Thiết kế giao diện](../index/design.md)
- [Bộ UI và hệ thống thiết kế](../index/ui-kits.md)
- [Phát hành và ra mắt](../index/shipping.md)
- [Biểu đồ và sơ đồ](../index/dataviz.md)
- [Slide](../index/slides.md)
- [Hình ảnh](../index/images.md)
- [Video và chuyển động](../index/video.md)
- [Phong cách trả lời của agent](../index/chat-style.md)
- [Đo lường](../index/measurement.md)
- [Phòng vệ](../index/defences.md)

[Tổng quan danh mục](../index/README.md) giải thích cách đọc một mục và cách các mục được chọn.

## Dùng các kỹ năng

Các kỹ năng được viết bằng tiếng Anh. Agent có thể làm theo chúng khi viết bằng bất kỳ ngôn ngữ nào.

| Kỹ năng | Dùng khi bạn đang |
|---|---|
| [`anti-slop-writing`](../skills/anti-slop-writing/SKILL.md) | viết hoặc chỉnh sửa văn bản mà con người sẽ đọc |
| [`anti-slop-code`](../skills/anti-slop-code/SKILL.md) | viết, chỉnh sửa hoặc rà soát mã |
| [`anti-slop-docs`](../skills/anti-slop-docs/SKILL.md) | viết hoặc rà soát tài liệu dành cho lập trình viên |
| [`anti-slop-design`](../skills/anti-slop-design/SKILL.md) | thiết kế hoặc xây dựng trang web, màn hình ứng dụng hoặc thành phần giao diện |
| [`anti-slop-shipping`](../skills/anti-slop-shipping/SKILL.md) | xây dựng một ứng dụng sẽ đến tay người dùng thật, hoặc quyết định xem nó đã sẵn sàng chưa |
| [`anti-slop-dataviz`](../skills/anti-slop-dataviz/SKILL.md) | tạo hoặc rà soát biểu đồ hay sơ đồ |
| [`anti-slop-slides`](../skills/anti-slop-slides/SKILL.md) | viết hoặc dựng một bộ slide |
| [`anti-slop-chat-style`](../skills/anti-slop-chat-style/SKILL.md) | trả lời trong một cuộc trò chuyện hoặc một phiên làm việc với agent |
| [`anti-slop-images`](../skills/anti-slop-images/SKILL.md) | viết prompt cho mô hình tạo ảnh, vẽ hình bằng mã hoặc rà soát ảnh do mô hình tạo ra |
| [`anti-slop-video`](../skills/anti-slop-video/SKILL.md) | làm video hoặc phim hoạt hình, dù dựng bằng mã hay tạo từ prompt cho mô hình tạo video |

Mỗi kỹ năng là một tệp Markdown dưới 800 từ, có ghi nguồn ngay bên cạnh. Các kỹ năng đặt quy trình trước lệnh cấm: khi chỉ có một danh sách mẫu bị cấm, mô hình chỉ chuyển sang thói quen mặc định tiếp theo của nó, nên mỗi kỹ năng mở đầu bằng việc cần làm và kết thúc bằng các chốt chặn để tránh sửa quá tay.

Trong Claude Code, cài tất cả dưới dạng một plugin:

```
/plugin install anti-slop --marketplace Davmunrey/anti-slop-index
```

Với agent khác, dán phần thân của một tệp `SKILL.md` vào tệp quy tắc mà agent của bạn đọc, và giữ lại dòng ghi công ở cuối.

Kỹ năng là văn bản mà agent sẽ làm theo, vì vậy hãy đọc trước khi cài, kể cả kỹ năng của chúng tôi. Các kỹ năng của chúng tôi không chứa lệnh nào và không có liên kết nào ra ngoài kho mã này.

## Chấm điểm sản phẩm của bạn

```bash
python3 scorer/slop_score.py draft.md
```

Công cụ chấm điểm chỉ cần Python 3.9 trở lên, ngoài ra không cần gì khác. Nó chỉ đếm các mẫu hình bề mặt: điểm thấp không có nghĩa là sản phẩm tốt, và không điểm số nào cho biết ai đã viết một văn bản. Nó có quy tắc về cách dùng từ và diễn đạt cho tiếng Anh, tiếng Tây Ban Nha và 31 ngôn ngữ khác. Văn bản bằng ngôn ngữ khác chỉ được áp dụng những kiểm tra đúng với mọi ngôn ngữ, chẳng hạn emoji dùng làm tiêu đề. Quy tắc cho một ngôn ngữ mới cần hai nguồn viết bằng chính ngôn ngữ đó, và bạn có thể giúp tại [issue này](https://github.com/Davmunrey/anti-slop-index/issues/11).

## Có hiệu quả không

Chúng tôi chạy từng kỹ năng trên Claude Sonnet, có và không có kỹ năng đó, mỗi prompt ba lần, rồi công bố mọi câu trả lời. Điểm thấp hơn cho thấy mô hình đã làm theo kỹ năng. Nó không cho thấy người đọc thích kết quả hơn, và cũng chưa có phép so sánh mù nào do con người thực hiện. Việc đọc các câu trả lời cho chúng tôi nhiều bài học hơn điểm số: không có kỹ năng viết, mô hình bịa ra dữ kiện mỗi khi prompt không đưa ra dữ kiện nào; có kỹ năng, nó để lại những chỗ trống dễ thấy cần điền. [Trang đánh giá](../evals/README.md), bằng tiếng Anh, trình bày kết quả và giới hạn của chúng.

## Vì sao là một danh mục chứ không phải một bản gộp lớn

Bộ quy tắc càng dài thì càng ít được tuân theo sát sao và càng tốn kém. Các nguồn mâu thuẫn với nhau, nhiều nội dung là bản sao, và giấy phép khác nhau. Vì vậy dự án dẫn liên kết tới các nguồn kèm nhận định về từng nguồn, chắt lọc cho mỗi lĩnh vực một kỹ năng ngắn từ những quy tắc mà nhiều nguồn độc lập cùng đồng thuận, và đo xem các kỹ năng thay đổi điều gì.

Các agent Claude đảm nhận việc đọc dưới sự chỉ đạo của người duy trì dự án, và không clone hay chạy bất cứ thứ gì. [Ghi chép đọc nguồn](../research/) được công bố, và một nhận định sai là lỗi bạn có thể báo cáo.

## Đóng góp

Chúng tôi hoan nghênh đóng góp bằng tiếng Anh, và [CONTRIBUTING.md](../CONTRIBUTING.md) hướng dẫn cách làm. Bạn có thể gửi chỉnh sửa cho bản dịch này bằng tiếng Việt.

## Giấy phép và ghi công

Nội dung được cấp phép theo [CC BY 4.0](../LICENSE), còn mã nguồn theo [Apache 2.0](../LICENSE-CODE). Cả hai đều yêu cầu ghi công. Nếu bạn sao chép, dịch hoặc chuyển thể bất cứ thứ gì ở đây, hãy hiển thị dòng ghi công này ở nơi người đọc của bạn nhìn thấy, bằng tiếng Anh, giữ nguyên văn:

> Based on Anti-Slop Index by Davmunrey and contributors (https://github.com/Davmunrey/anti-slop-index), licensed CC BY 4.0.

Các kho mã trong danh mục thuộc về tác giả của chúng và giữ nguyên giấy phép riêng.
