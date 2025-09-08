#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
文件UART同步传输程序
支持通过串口在两台Windows电脑之间传输文件
"""

import argparse
import sys
import os
from serial_comm import SerialCommunicator
from protocol import ProtocolHandler
from encryption import EncryptionManager
import crc32

class FileUARTSync:
    def __init__(self):
        self.version = "1.0.0"
        self.description = "文件UART同步传输程序"
        self.supported_baudrates = [9600, 19200, 38400, 57600, 115200, 230400, 460800, 921600]
        self.default_baudrate = 115200
        
    def print_help(self):
        """显示帮助信息"""
        help_text = f"""
{self.description} v{self.version}

使用方法:
  python main.py [命令] [选项]

命令:
  send <文件路径>    发送文件
  receive           接收文件
  list              列出所有可用串口
  help              显示帮助信息
  version           显示版本信息

选项:
  -p, --port <端口>      串口端口 (例如: COM3)
  -b, --baudrate <波特率> 波特率 (默认: {self.default_baudrate})
  -e, --encrypt          启用加密传输
  -h, --help             显示帮助信息

支持的波特率: {', '.join(map(str, self.supported_baudrates))}

示例:
  发送文件: python main.py send test.txt -p COM3 -b 115200 -e
  接收文件: python main.py receive -p COM4 -b 115200
  列出串口: python main.py list
"""
        print(help_text)
    
    def print_version(self):
        """显示版本信息"""
        print(f"{self.description} v{self.version}")
    
    def validate_baudrate(self, baudrate):
        """验证波特率是否支持"""
        if baudrate not in self.supported_baudrates:
            print(f"错误: 不支持的波特率 {baudrate}")
            print(f"支持的波特率: {', '.join(map(str, self.supported_baudrates))}")
            return False
        return True
    
    def validate_file(self, file_path):
        """验证文件是否存在且可读"""
        if not os.path.exists(file_path):
            print(f"错误: 文件 '{file_path}' 不存在")
            return False
        
        if not os.path.isfile(file_path):
            print(f"错误: '{file_path}' 不是一个文件")
            return False
        
        if not os.access(file_path, os.R_OK):
            print(f"错误: 无法读取文件 '{file_path}'")
            return False
        
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            print(f"警告: 文件 '{file_path}' 为空")
        
        return True
    
    def send_file(self, file_path, port, baudrate, encrypt=False):
        """发送文件"""
        print(f"准备发送文件: {file_path}")
        print(f"目标端口: {port}, 波特率: {baudrate}, 加密: {'是' if encrypt else '否'}")
        
        if not self.validate_file(file_path):
            return False
        
        try:
            # 初始化串口通信
            serial_comm = SerialCommunicator(port, baudrate)
            if not serial_comm.open():
                return False
            
            # 初始化协议处理器和加密管理器
            protocol = ProtocolHandler()
            encryption = EncryptionManager() if encrypt else None
            
            print("正在建立连接...")
            # 握手协议
            if not protocol.handshake(serial_comm, encrypt):
                print("握手失败")
                serial_comm.close()
                return False
            
            print("连接建立成功，开始传输文件...")
            # 传输文件
            file_name = os.path.basename(file_path)
            file_size = os.path.getsize(file_path)
            
            success = protocol.send_file(serial_comm, file_path, file_name, file_size, encryption)
            
            serial_comm.close()
            
            if success:
                print("文件传输完成!")
                return True
            else:
                print("文件传输失败")
                return False
                
        except Exception as e:
            print(f"发送文件时发生错误: {e}")
            return False
    
    def receive_file(self, port, baudrate, encrypt=False):
        """接收文件"""
        print(f"准备接收文件")
        print(f"监听端口: {port}, 波特率: {baudrate}, 加密: {'是' if encrypt else '否'}")
        
        try:
            # 初始化串口通信
            serial_comm = SerialCommunicator(port, baudrate)
            if not serial_comm.open():
                return False
            
            # 初始化协议处理器和加密管理器
            protocol = ProtocolHandler()
            encryption = EncryptionManager() if encrypt else None
            
            print("等待连接...")
            # 等待握手
            if not protocol.wait_for_handshake(serial_comm, encrypt):
                print("握手失败或超时")
                serial_comm.close()
                return False
            
            print("连接建立成功，等待接收文件...")
            # 接收文件
            success = protocol.receive_file(serial_comm, encryption)
            
            serial_comm.close()
            
            if success:
                print("文件接收完成!")
                return True
            else:
                print("文件接收失败")
                return False
                
        except Exception as e:
            print(f"接收文件时发生错误: {e}")
            return False
    
    def list_ports(self):
        """列出所有可用串口"""
        print("正在扫描可用串口...")
        try:
            ports = SerialCommunicator.list_available_ports()
            if ports:
                print("可用串口列表:")
                for i, port in enumerate(ports, 1):
                    print(f"  {i}. {port}")
                print(f"\n找到 {len(ports)} 个可用串口")
            else:
                print("未找到可用串口")
            return True
        except Exception as e:
            print(f"扫描串口时发生错误: {e}")
            return False
    
    def run(self):
        """运行主程序"""
        parser = argparse.ArgumentParser(description=self.description, add_help=False)
        
        # 添加命令参数
        subparsers = parser.add_subparsers(dest='command', help='命令')
        
        # send命令
        send_parser = subparsers.add_parser('send', help='发送文件')
        send_parser.add_argument('file_path', help='要发送的文件路径')
        send_parser.add_argument('-p', '--port', required=True, help='串口端口')
        send_parser.add_argument('-b', '--baudrate', type=int, default=self.default_baudrate, 
                                help=f'波特率 (默认: {self.default_baudrate})')
        send_parser.add_argument('-e', '--encrypt', action='store_true', help='启用加密传输')
        
        # receive命令
        receive_parser = subparsers.add_parser('receive', help='接收文件')
        receive_parser.add_argument('-p', '--port', required=True, help='串口端口')
        receive_parser.add_argument('-b', '--baudrate', type=int, default=self.default_baudrate,
                                   help=f'波特率 (默认: {self.default_baudrate})')
        receive_parser.add_argument('-e', '--encrypt', action='store_true', help='启用加密传输')
        
        # help命令
        subparsers.add_parser('help', help='显示帮助信息')
        
        # list命令
        subparsers.add_parser('list', help='列出所有可用串口')
        
        # version命令
        subparsers.add_parser('version', help='显示版本信息')
        
        # 解析参数
        if len(sys.argv) == 1:
            self.print_help()
            return
        
        try:
            args = parser.parse_args()
        except SystemExit:
            return
        
        if args.command == 'help':
            self.print_help()
        elif args.command == 'version':
            self.print_version()
        elif args.command == 'send':
            if not self.validate_baudrate(args.baudrate):
                return
            self.send_file(args.file_path, args.port, args.baudrate, args.encrypt)
        elif args.command == 'receive':
            if not self.validate_baudrate(args.baudrate):
                return
            self.receive_file(args.port, args.baudrate, args.encrypt)
        elif args.command == 'list':
            self.list_ports()
        else:
            self.print_help()

def main():
    """程序入口点"""
    app = FileUARTSync()
    app.run()

if __name__ == "__main__":
    main()
