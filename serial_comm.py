#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
串口通信模块
负责串口的打开、关闭、读写操作
"""

import serial
import serial.tools.list_ports
import time
from typing import Optional

class SerialCommunicator:
    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 1.0):
        """
        初始化串口通信器
        
        Args:
            port: 串口端口名称 (如: COM3)
            baudrate: 波特率
            timeout: 读写超时时间(秒)
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.serial_port: Optional[serial.Serial] = None
    
    def open(self) -> bool:
        """
        打开串口连接
        
        Returns:
            bool: 是否成功打开
        """
        try:
            # 检查端口是否存在
            available_ports = self.list_available_ports()
            if self.port not in available_ports:
                print(f"错误: 端口 {self.port} 不存在")
                print(f"可用端口: {', '.join(available_ports)}")
                return False
            
            # 打开串口
            self.serial_port = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=self.timeout,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False
            )
            
            if self.serial_port.is_open:
                print(f"串口 {self.port} 已打开，波特率: {self.baudrate}")
                # 清空缓冲区
                self.serial_port.reset_input_buffer()
                self.serial_port.reset_output_buffer()
                return True
            else:
                print(f"错误: 无法打开串口 {self.port}")
                return False
                
        except serial.SerialException as e:
            print(f"串口打开错误: {e}")
            return False
        except Exception as e:
            print(f"未知错误: {e}")
            return False
    
    def close(self) -> None:
        """关闭串口连接"""
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            print(f"串口 {self.port} 已关闭")
    
    def write(self, data: bytes) -> bool:
        """
        向串口写入数据
        
        Args:
            data: 要写入的数据
            
        Returns:
            bool: 是否写入成功
        """
        if not self.serial_port or not self.serial_port.is_open:
            print("错误: 串口未打开")
            return False
        
        try:
            bytes_written = self.serial_port.write(data)
            self.serial_port.flush()  # 确保数据发送完成
            return bytes_written == len(data)
        except serial.SerialException as e:
            print(f"串口写入错误: {e}")
            return False
    
    def read(self, size: int = 1) -> Optional[bytes]:
        """
        从串口读取指定大小的数据
        
        Args:
            size: 要读取的字节数
            
        Returns:
            Optional[bytes]: 读取到的数据，如果出错返回None
        """
        if not self.serial_port or not self.serial_port.is_open:
            print("错误: 串口未打开")
            return None
        
        try:
            return self.serial_port.read(size)
        except serial.SerialException as e:
            print(f"串口读取错误: {e}")
            return None
    
    def read_until(self, expected: bytes, timeout: float = None) -> Optional[bytes]:
        """
        读取数据直到遇到指定的字节序列
        
        Args:
            expected: 期望的字节序列
            timeout: 超时时间(秒)，None表示使用默认超时
            
        Returns:
            Optional[bytes]: 读取到的数据，如果超时返回None
        """
        if not self.serial_port or not self.serial_port.is_open:
            print("错误: 串口未打开")
            return None
        
        try:
            original_timeout = self.serial_port.timeout
            if timeout is not None:
                self.serial_port.timeout = timeout
            
            data = self.serial_port.read_until(expected)
            
            if timeout is not None:
                self.serial_port.timeout = original_timeout
            
            return data if data else None
        except serial.SerialException as e:
            print(f"串口读取错误: {e}")
            return None
    
    def read_line(self) -> Optional[bytes]:
        """
        读取一行数据(以换行符结尾)
        
        Returns:
            Optional[bytes]: 读取到的行数据
        """
        return self.read_until(b'\n')
    
    def bytes_available(self) -> int:
        """
        获取串口缓冲区中可读的字节数
        
        Returns:
            int: 可读字节数
        """
        if not self.serial_port or not self.serial_port.is_open:
            return 0
        return self.serial_port.in_waiting
    
    def wait_for_data(self, timeout: float = 5.0) -> bool:
        """
        等待数据到达
        
        Args:
            timeout: 超时时间(秒)
            
        Returns:
            bool: 是否在超时前收到数据
        """
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.bytes_available() > 0:
                return True
            time.sleep(0.1)
        return False
    
    @staticmethod
    def list_available_ports() -> list:
        """
        列出所有可用的串口
        
        Returns:
            list: 可用串口名称列表
        """
        ports = serial.tools.list_ports.comports()
        return [port.device for port in ports]
    
    def __enter__(self):
        """上下文管理器入口"""
        self.open()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
    
    def __del__(self):
        """析构函数"""
        self.close()
