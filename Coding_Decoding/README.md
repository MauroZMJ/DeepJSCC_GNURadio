# DeepJSCC Python 图像发送与接收

本目录仅保留三个发送入口、两个接收入口及其必要的 `resnet_vit_dc` 推理代码。使用 PyTorch 将图像编码成复数符号，通过 ZeroMQ 与外部传输链路交换数据。无需在此 Python 环境中安装 GNU Radio 或 UHD。

## 目录

```text
Coding_Decoding/
├── JSCC_Transmitter_Gradio.py             # 手动选择多用户图像并发送
├── JSCC_Transmitter_Multiple.py           # 命令行多用户发送
├── JSCC_Transmitter_Traverse_Gradio.py    # 遍历图库，分批发送
├── JSCC_Receiver_Gradio.py                # 多端口分别解码
├── JSCC_Receiver_Iterative_Gradio.py      # 单端口多用户迭代解码
├── common.py                             # 路径、预处理、置换、组帧和收发逻辑
├── model_definition.py                   # 权重加载
├── models/
│   ├── __init__.py
│   ├── model.py                          # 编码、逆置换和解码封装
│   └── resnet_vit.py                     # 编码器、解码器和必要网络组件
├── kodak/                                # 24 张示例图像
├── requirements.txt
└── README.md
```

`cache/`、`received_images/` 和 `received_images_iterative/` 按需生成，不随源码保存。相对图库路径、输出路径、缓存路径及 `--checkpoint` 相对路径均以本目录为基准，与命令行的工作目录无关。

## 环境和权重

建议使用 Python 3.10 或更新版本，在独立虚拟环境中安装：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

如需 GPU，请按 PyTorch 官方安装方式安装与显卡驱动匹配的 PyTorch。程序自动选择 CUDA，未检测到 CUDA 时使用 CPU。Gradio 使用 5.x。精简版无需 torchvision、timm 或 CompressAI。

默认权重位置为当前用户目录下的：

```text
/home/zhangmaojun/Desktop/JSCC_Radio/transmission/Final/model_ckpt/resnet_vit_dc.pt
```

该文件完整复制自原配置使用的训练 checkpoint，原文件未修改。五个入口都支持 `--checkpoint PATH`，例如：

```powershell
python JSCC_Transmitter_Gradio.py --checkpoint "D:\models\resnet_vit_dc.pt"
```

加载器读取 `model_state_dict`，仅排除当前流程不使用的 `channel_encoder.linear1/linear2`、`channel_decoder.linear1/linear2/linear3` 的 weight 和 bias，共 10 项。剩余 658 项编码器、解码器状态严格匹配；缺失参数、多余参数或尺寸不符均报错，不会静默使用随机权重。程序只支持 `resnet_vit_dc`。

## 启动程序

以下命令在本目录运行；也可以用脚本的绝对路径从其他目录启动。先启动外部链路，再启动所需接收端和一个发送端。

| 程序 | 命令 | 默认网页端口 |
| --- | --- | --- |
| 手动选图发送 | `python JSCC_Transmitter_Gradio.py` | 7860 |
| 命令行多图发送 | `python JSCC_Transmitter_Multiple.py` | 无 |
| 遍历图库发送 | `python JSCC_Transmitter_Traverse_Gradio.py` | 7863 |
| 多端口接收 | `python JSCC_Receiver_Gradio.py` | 7861 |
| 迭代接收 | `python JSCC_Receiver_Iterative_Gradio.py` | 7862 |

在浏览器打开对应的 `http://127.0.0.1:端口`。网页入口支持 `--web-port`，三个发送入口支持 `--image-dir` 和 `--addr`：

```powershell
python JSCC_Transmitter_Gradio.py --image-dir "D:\images" --web-port 7870
python JSCC_Transmitter_Multiple.py --image-dir "D:\images" --cr 24 -N 126
python JSCC_Transmitter_Traverse_Gradio.py --addr tcp://127.0.0.1:5555
python JSCC_Receiver_Gradio.py --ports tcp://127.0.0.1:5556 tcp://127.0.0.1:5557
python JSCC_Receiver_Iterative_Gradio.py --addr tcp://127.0.0.1:5556
```

手动发送网页先选择用户数量，再点击对应的 `Set Tx_N` 按钮，从图库为该槽位选图；所有活动槽位填满后点击 `Send Composition`。命令行版本先输入用户数量，再依次输入文件名或完整路径，输入 `q` 退出。

遍历发送将按文件名排序的图库按每批 1–8 张分组，每批产生一个叠加帧。`Stop` 在当前帧完成后停止，`Start / Resume` 从下一批继续，`Reset` 停止并将下次起点设为第一批。最后一批不足设定人数时，按实际图片数量发送；接收端用户数需要相应调整。更换图库或每批人数后，应先 Reset。

## 发送机逻辑

1. 读取图像并转换为 RGB；竖图或方图按原有规则旋转 90 度，统一缩放到宽 768、高 512，再转为 `[1, 3, 512, 768]`、像素范围 `[0, 1]` 的 Tensor。
2. 通过编码器得到 256 通道的特征，空间尺寸为原图的 1/16。保留前 `4 × CR` 个通道，展平、归一化，再按原算法限幅。
3. 第 N 个用户使用第 N 张随机置换表打乱实数特征。置换后的前半部分作为实部、后半部分作为虚部，组成复数符号，并归一化每个用户的平均符号功率。
4. 多用户符号按元素取平均：`发送载荷 = (用户1符号 + … + 用户N符号) / N`。增加用户数不会增加载荷长度。
5. 为平均符号添加帧头、帧尾、对齐补零和尾部间隔，以 `complex64` 的原始字节发送一条 ZMQ 消息。

三个发送入口使用完全相同的公共编码和组帧流程，只在选图方式、批次控制上不同。未连接外部 PULL 时，发送等待约 3 秒后提示超时。

`CR` 默认 24，范围 1–64，实际控制发送特征通道数；数值越大，载荷越长。置换随机种子固定为 42，统一生成 10 张置换表和逆表，最多使用前 8 张。缓存位于 `cache/permute_book_len长度_g10_s42.pt`，不存在时生成。

## 接收机逻辑

### 多端口接收

`JSCC_Receiver_Gradio.py` 默认连接四个 ZMQ PULL 地址：5556、5557、5558、5559。可用 `--ports` 指定 1–8 个地址；端口列表顺序对应用户顺序，第一个端口使用第 0 张逆置换表，以此类推。默认地址池后四个端口为 5561、5562、5563、5564。

收到纯符号载荷后，先检查字节对齐和长度，将实部、虚部拼接，按用户索引逆置换并归一化，重塑成 `[1, 4×CR, H/16, W/16]`，将未传输的通道补零到 256，再通过解码器还原图像。网页可调整尺寸、CR、解码端口数量和保存位置，以及重置保存索引、删除保存目录中的图像。

如果多个用户来自同一个叠加帧，外部链路需要把同一载荷复制到对应的多个端口。ZMQ PUSH 的多个 PULL 消费者会分配消息，不会广播。不同接收程序共用一个上游 PUSH 时也不会各自获得每条消息。

### 迭代接收

`JSCC_Receiver_Iterative_Gradio.py` 默认从 5556 接收同一个叠加载荷，在 Python 内恢复多个用户。网页默认 2 个用户、2 次迭代：

1. 为每个用户初始化全零的符号估计。
2. 解码某个用户前，从原始接收信号中减去其他用户的当前符号估计除以用户数。
3. 使用该用户的逆置换表解码图像，再用对应置换表重新编码，更新该用户的符号估计。
4. 按用户顺序重复上述过程，达到设定轮数后显示和保存最终图像。

迭代次数设为 0 时，对同一载荷分别使用各用户逆置换直接解码。保留原来的干扰消除与重编码算法，不额外改变其幅度处理。

两个接收入口均使用 SNR 条件值 10 dB；该值是模型输入，不代表实时测得的信道 SNR。保存时保留原程序的图像归一化显示方式。普通接收结果默认保存在 `received_images/`；迭代结果保存在 `received_images_iterative/Iter_轮数_Users_人数/`。

## 外部链路接口

```text
Python 发送端 PUSH bind :5555
    → 外部 PULL：接收完整帧，完成传输、同步与载荷提取
    → 外部 PUSH bind :5556（或其他用户端口）
    → Python 接收端 PULL connect：接收一帧完整的纯载荷
```

本目录不再提供 GRC 或中间链路实现。发送端与接收端不能直接连线：发送端发送带同步字段的帧，接收端每条消息需要恰好一帧的纯载荷，不包含帧头、帧尾或补零，也不能拆成多个消息。

帧结构保持原格式：

```text
128 点同步帧头 | 复数载荷 | 1600 点 Barker 扩展帧尾 | 对齐补零 | 15×N 点零间隔
```

所有点均为 `complex64`，每点 8 字节，按 NumPy 原始字节存储，不带 JSON、尺寸或用户数量元数据。`N` 默认 126，帧尾后补到 N 的整数倍，再附加 `15×N` 个零。帧头使用原来的二次相位序列，帧尾使用原来的 13 位 Barker 序列重复截取。

载荷长度为：

```text
实数特征数 = (H/16) × (W/16) × (4×CR)
复数符号数 = 实数特征数 / 2
```

默认宽 768、高 512、CR=24 时，每帧包含 73728 个复数载荷符号，即 589824 字节；含同步字段、对齐和间隔的发送帧为 77364 点。发送端、外部链路和接收端必须对齐尺寸、CR、用户顺序和置换种子；迭代接收端还需对齐实际用户数。

模型支持的接收尺寸需为 128 的整数倍，最小 128。三个发送入口固定输出 768×512；接收侧其他尺寸只用于匹配采用相同模型的外部发送源。收到字节未对齐或长度不匹配的消息时，接收端提示原因并跳过该消息，继续接收。

## 验证

精简时使用原始代码和同一权重，对 CR=1、24、64 的编码与直接解码，以及双用户 0/1/2 轮解码进行逐元素对照，结果一致；另验证单用户 0/2 轮解码。组帧、预处理和保存像素也与对应原实现一致。

另外验证置换缓存生成与加载、错误 checkpoint、无效参数和载荷长度、ZMQ 帧发送与纯载荷接收，以及四个 Gradio 网页。验证环境使用 CPU、PyTorch 2.9.1、Gradio 5.50.0；实际无线链路需在外部工程中验证。
