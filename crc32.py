#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
CRC32校验模块
提供CRC32校验计算功能
"""

import zlib
from typing import Union

class CRC32Calculator:
    """CRC32校验计算器"""
    
    @staticmethod
    def calculate_crc32(data: Union[bytes, bytearray]) -> int:
        """
        计算数据的CRC32校验值
        
        Args:
            data: 要计算校验的数据
            
        Returns:
            int: CRC32校验值
        """
        if not data:
            return 0
        
        crc_value = zlib.crc32(data)
        # 确保返回无符号32位整数
        return crc_value & 0xFFFFFFFF
    
    @staticmethod
    def calculate_crc32_file(file_path: str, chunk_size: int = 8192) -> int:
        """
        计算文件的CRC32校验值（支持大文件）
        
        Args:
            file_path: 文件路径
            chunk_size: 每次读取的块大小
            
        Returns:
            int: 文件的CRC32校验值
        """
        crc_value = 0
        
        try:
            with open(file_path, 'rb') as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    crc_value = zlib.crc32(chunk, crc_value)
            
            # 确保返回无符号32位整数
            return crc_value & 0xFFFFFFFF
        except Exception as e:
            print(f"计算文件CRC32错误: {e}")
            return 0
    
    @staticmethod
    def int_to_bytes(value: int, byteorder: str = 'little') -> bytes:
        """
        将整数转换为字节
        
        Args:
            value: 要转换的整数
            byteorder: 字节序 ('little' 或 'big')
            
        Returns:
            bytes: 转换后的字节
        """
        return value.to_bytes(4, byteorder)
    
    @staticmethod
    def bytes_to_int(data: bytes, byteorder: str = 'little') -> int:
        """
        将字节转换为整数
        
        Args:
            data: 要转换的字节数据
            byteorder: 字节序 ('little' 或 'big')
            
        Returns:
            int: 转换后的整数
        """
        if len(data) != 4:
            raise ValueError("数据长度必须为4字节")
        return int.from_bytes(data, byteorder)
    
    @staticmethod
    def verify_data(data: Union[bytes, bytearray], expected_crc: int) -> bool:
        """
        验证数据的CRC32校验值
        
        Args:
            data: 要验证的数据
            expected_crc: 期望的CRC32值
            
        Returns:
            bool: 校验是否通过
        """
        actual_crc = CRC32Calculator.calculate_crc32(data)
        return actual_crc == expected_crc
    
    @staticmethod
    def verify_file(file_path: str, expected_crc: int, chunk_size: int = 8192) -> bool:
        """
        验证文件的CRC32校验值
        
        Args:
            file_path: 文件路径
            expected_crc: 期望的CRC32值
            chunk_size: 每次读取的块大小
            
        Returns:
            bool: 校验是否通过
        """
        actual_crc = CRC32Calculator.calculate_crc32_file(file_path, chunk_size)
        return actual_crc == expected_crc

# 提供简化的函数接口
def calculate_crc32(data: Union[bytes, bytearray]) -> int:
    """计算数据的CRC32校验值"""
    return CRC32Calculator.calculate_crc32(data)

def calculate_crc32_file(file_path: str, chunk_size: int = 8192) -> int:
    """计算文件的CRC32校验值"""
    return CRC32Calculator.calculate_crc32_file(file_path, chunk_size)

def verify_data(data: Union[bytes, bytearray], expected_crc: int) -> bool:
    """验证数据的CRC32校验值"""
    return CRC32Calculator.verify_data(data, expected_crc)

def verify_file(file_path: str, expected_crc: int, chunk_size: int = 8192) -> bool:
    """验证文件的CRC32校验值"""
    return CRC32Calculator.verify_file(file_path, expected_crc, chunk_size)

def int_to_bytes(value: int, byteorder: str = 'little') -> bytes:
    """将整数转换为字节"""
    return CRC32Calculator.int_to_bytes(value, byteorder)

def bytes_to_int(data: bytes, byteorder: str = 'little') -> int:
    """将字节转换为整数"""
    return CRC32Calculator.bytes_to_int(data, byteorder)

# 测试代码
if __name__ == "__main__":
    # 测试CRC32计算
    test_data = b"Hello, World!"
    crc_value = calculate_crc32(test_data)
    print(f"测试数据: {test_data}")
    print(f"CRC32值: 0x{crc_value:08X}")
    
    # 测试验证功能
    is_valid = verify_data(test_data, crc_value)
    print(f"验证结果: {'通过' if is_valid else '失败'}")
    
    # 测试错误验证
    is_valid = verify_data(test_data, 0x12345678)
    print(f"错误验证: {'通过' if is_valid else '失败'}")
