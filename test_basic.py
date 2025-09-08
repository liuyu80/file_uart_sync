#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
基本功能测试脚本
用于验证程序的核心功能是否正常工作
"""

import os
import tempfile
from protocol import ProtocolHandler
from encryption import EncryptionManager
import crc32

def test_crc32():
    """测试CRC32功能"""
    print("测试CRC32功能...")
    
    # 测试数据
    test_data = b"Hello, World!"
    checksum = crc32.calculate_crc32(test_data)
    
    # 验证
    is_valid = crc32.verify_data(test_data, checksum)
    print(f"CRC32测试: 数据='{test_data}', 校验和=0x{checksum:08X}, 验证={is_valid}")
    
    return is_valid

def test_encryption():
    """测试加密功能"""
    print("测试加密功能...")
    
    # 创建加密管理器
    manager = EncryptionManager()
    
    # 测试数据
    test_data = b"Secret message for encryption test"
    
    # 加密
    ciphertext, iv, tag = manager.encrypt_with_tag(test_data)
    
    # 解密
    try:
        decrypted = manager.decrypt(ciphertext, iv, tag)
        success = decrypted == test_data
        print(f"加密测试: 原始数据长度={len(test_data)}, 解密成功={success}")
        return success
    except Exception as e:
        print(f"加密测试失败: {e}")
        return False

def test_protocol_packets():
    """测试协议包创建和解析"""
    print("测试协议包功能...")
    
    handler = ProtocolHandler()
    
    # 测试握手包
    handshake_packet = handler.create_handshake_packet(True)
    encrypt_flag, success = handler.parse_handshake_packet(handshake_packet)
    handshake_ok = success and encrypt_flag
    print(f"握手包测试: 成功={handshake_ok}")
    
    # 测试文件信息包
    file_info_packet = handler.create_file_info_packet("test.txt", 1024, b"encryption_params")
    file_name, file_size, enc_params = handler.parse_file_info_packet(file_info_packet)
    file_info_ok = file_name == "test.txt" and file_size == 1024 and len(enc_params) == len(b"encryption_params")
    print(f"文件信息包测试: 成功={file_info_ok}")
    
    # 测试数据包
    test_data = b"Hello, World!"
    data_packet = handler.create_data_packet(1, test_data)
    block_num, data, checksum = handler.parse_data_packet(data_packet)
    data_packet_ok = block_num == 1 and data == test_data and checksum == crc32.calculate_crc32(test_data)
    print(f"数据包测试: 成功={data_packet_ok}")
    
    # 测试确认包
    ack_packet = handler.create_ack_packet(1, ProtocolHandler.STATUS_SUCCESS)
    ack_block, ack_status = handler.parse_ack_packet(ack_packet)
    ack_ok = ack_block == 1 and ack_status == ProtocolHandler.STATUS_SUCCESS
    print(f"确认包测试: 成功={ack_ok}")
    
    return handshake_ok and file_info_ok and data_packet_ok and ack_ok

def create_test_file():
    """创建测试文件"""
    test_content = b"This is a test file content for UART file transfer testing."
    with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
        f.write(test_content)
        return f.name, len(test_content)

def main():
    """运行所有测试"""
    print("开始运行基本功能测试...\n")
    
    results = []
    
    # 运行测试
    results.append(("CRC32功能", test_crc32()))
    results.append(("加密功能", test_encryption()))
    results.append(("协议包功能", test_protocol_packets()))
    
    # 创建测试文件
    test_file, file_size = create_test_file()
    print(f"\n创建测试文件: {test_file}, 大小: {file_size} 字节")
    
    # 显示测试结果
    print("\n" + "="*50)
    print("测试结果汇总:")
    print("="*50)
    
    all_passed = True
    for test_name, result in results:
        status = "通过" if result else "失败"
        print(f"{test_name}: {status}")
        if not result:
            all_passed = False
    
    # 清理测试文件
    try:
        os.unlink(test_file)
        print(f"\n已清理测试文件: {test_file}")
    except:
        pass
    
    print("\n" + "="*50)
    if all_passed:
        print("所有基本功能测试通过! ✓")
        print("程序核心功能正常，可以进行实际串口测试。")
    else:
        print("部分测试失败! ✗")
        print("请检查相关模块的实现。")
    
    return all_passed

if __name__ == "__main__":
    main()
