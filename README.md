# 文件UART同步传输程序

一个基于Python的串口文件传输工具，支持在两台Windows电脑之间通过串口转USB工具传输文件。

## 功能特性

- ✅ 纯CLI命令行界面
- ✅ 支持help和version命令
- ✅ 支持最大200MB文件传输
- ✅ 支持AES-256-GCM加密传输
- ✅ 支持多种波特率选择（默认115200）
- ✅ 支持传输源文件的文件名称
- ✅ 完整的错误处理和重传机制
- ✅ CRC32校验保证数据完整性

## 安装依赖

```bash
pip install -r requirements.txt
```

## 使用方法

### 查看帮助
```bash
python main.py help
```

### 查看版本
```bash
python main.py version
```

### 发送文件
```bash
# 基本用法
python main.py send 文件路径 -p 端口 -b 波特率

# 启用加密传输
python main.py send 文件路径 -p 端口 -b 波特率 -e

# 示例：发送test.txt文件到COM3端口，波特率115200，启用加密
python main.py send test.txt -p COM3 -b 115200 -e
```

### 接收文件
```bash
# 基本用法
python main.py receive -p 端口 -b 波特率

# 启用加密接收
python main.py receive -p 端口 -b 波特率 -e

# 示例：从COM4端口接收文件，波特率115200，启用加密
python main.py receive -p COM4 -b 115200 -e
```

## 支持的波特率

- 9600
- 19200
- 38400
- 57600
- 115200 (默认)
- 230400
- 460800
- 921600

## 传输协议

详细协议说明请参考 [PROTOCOL.md](PROTOCOL.md)

### 协议流程
1. **握手阶段** - 建立连接并协商加密参数
2. **文件信息传输** - 发送文件名和文件大小
3. **数据分块传输** - 分块传输文件数据，每块都有CRC32校验
4. **确认机制** - 接收方确认每个数据包
5. **结束验证** - 传输完成后验证整个文件的CRC32校验和

### 加密机制
- 使用AES-256-GCM加密模式
- 每个会话使用不同的IV（初始化向量）
- 包含认证标签防止数据篡改
- 加密参数在文件信息包中传输

## 文件结构

```
文件UART同步传输程序/
├── main.py              # 主程序入口
├── serial_comm.py       # 串口通信模块
├── protocol.py          # 协议处理模块
├── encryption.py        # 加密模块
├── crc32.py            # CRC32校验模块
├── requirements.txt    # 依赖包列表
├── PROTOCOL.md         # 协议详细说明
├── TODO.md             # 开发进度清单
└── README.md           # 项目说明文档
```

## 硬件要求

- 两台Windows电脑
- 串口转USB工具（两条）
- 串口交叉线（或使用串口直连线配合null modem适配器）

## 使用示例

### 发送方（电脑A）
```bash
# 查看可用串口
python -c "import serial.tools.list_ports; print([port.device for port in serial.tools.list_ports.comports()])"

# 发送文件（假设串口为COM3）
python main.py send large_file.zip -p COM3 -b 115200 -e
```

### 接收方（电脑B）
```bash
# 查看可用串口
python -c "import serial.tools.list_ports; print([port.device for port in serial.tools.list_ports.comports()])"

# 接收文件（假设串口为COM4）
python main.py receive -p COM4 -b 115200 -e
```

## 注意事项

1. **波特率匹配**：发送方和接收方必须使用相同的波特率
2. **加密一致性**：发送方和接收方必须同时启用或禁用加密
3. **文件大小**：支持最大200MB文件传输
4. **串口连接**：确保串口线正确连接，两台电脑的串口配置一致
5. **权限问题**：在Windows上可能需要管理员权限访问串口

## 故障排除

### 常见问题
1. **串口无法打开**：检查端口名称是否正确，是否有其他程序占用
2. **传输速度慢**：尝试使用更高的波特率（如921600）
3. **数据校验错误**：检查串口线质量，尝试降低波特率
4. **加密失败**：确保双方使用相同的加密设置

### 调试模式
如需更详细的调试信息，可以修改代码中的打印语句或添加日志功能。

## 开发进度

详细开发进度请参考 [TODO.md](TODO.md)

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request来改进这个项目。
