#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
协议处理模块
负责按照PROTOCOL.md中定义的协议格式进行数据包的封装和解析
"""

import struct
import time
from typing import Optional, Tuple
from serial_comm import SerialCommunicator
from encryption import EncryptionManager
import crc32

class ProtocolHandler:
    """协议处理器"""
    
    # 包类型定义
    PACKET_TYPE_HANDSHAKE = 0x01    # 握手包
    PACKET_TYPE_FILE_INFO = 0x02    # 文件信息包
    PACKET_TYPE_DATA = 0x03         # 数据包
    PACKET_TYPE_ACK = 0x04          # 确认包
    PACKET_TYPE_END = 0x05          # 结束包
    
    # 状态码定义
    STATUS_SUCCESS = 0x00           # 成功
    STATUS_CRC_ERROR = 0x01          # CRC校验错误
    
    # 协议参数
    MAX_DATA_SIZE = 1000            # 最大数据包大小
    TIMEOUT = 5.0                   # 超时时间(秒)
    MAX_RETRIES = 3                 # 最大重试次数
    
    def __init__(self):
        """初始化协议处理器"""
        self.protocol_version = 0x01
    
    def create_handshake_packet(self, encrypt: bool = False) -> bytes:
        """
        创建握手包
        
        Args:
            encrypt: 是否启用加密
            
        Returns:
            bytes: 握手包数据
        """
        # 包格式: 包类型(1) + 协议版本(1) + 加密标识(1) + 预留字段(5)
        packet = struct.pack(
            '<BBB5s',
            self.PACKET_TYPE_HANDSHAKE,
            self.protocol_version,
            0x01 if encrypt else 0x00,
            b'\x00' * 5  # 5字节预留字段
        )
        return packet
    
    def parse_handshake_packet(self, data: bytes) -> Tuple[bool, bool]:
        """
        解析握手包
        
        Args:
            data: 握手包数据
            
        Returns:
            Tuple[bool, bool]: (是否启用加密, 解析是否成功)
        """
        if len(data) != 8:
            return False, False
        
        try:
            packet_type, version, encrypt_flag, _ = struct.unpack('<BBB5s', data)
            
            if packet_type != self.PACKET_TYPE_HANDSHAKE:
                return False, False
            
            if version != self.protocol_version:
                print(f"警告: 协议版本不匹配 (本地: {self.protocol_version}, 远程: {version})")
            
            return encrypt_flag == 0x01, True
            
        except struct.error:
            return False, False
    
    def create_file_info_packet(self, file_name: str, file_size: int, 
                               encryption_params: Optional[bytes] = None) -> bytes:
        """
        创建文件信息包
        
        Args:
            file_name: 文件名
            file_size: 文件大小
            encryption_params: 加密参数(IV等)
            
        Returns:
            bytes: 文件信息包数据
        """
        # 编码文件名
        file_name_bytes = file_name.encode('utf-8')
        file_name_len = len(file_name_bytes)
        
        # 加密参数处理
        if encryption_params is None:
            encryption_params = b''
        encryption_params_len = len(encryption_params)
        
        # 包格式: 包类型(1) + 文件名长度(2) + 文件名(变长) + 文件大小(8) + 加密参数长度(2) + 加密参数(变长)
        packet = struct.pack(
            f'<BH{file_name_len}sQH{encryption_params_len}s',
            self.PACKET_TYPE_FILE_INFO,
            file_name_len,
            file_name_bytes,
            file_size,
            encryption_params_len,
            encryption_params
        )
        
        return packet
    
    def parse_file_info_packet(self, data: bytes) -> Tuple[Optional[str], Optional[int], Optional[bytes]]:
        """
        解析文件信息包
        
        Args:
            data: 文件信息包数据
            
        Returns:
            Tuple[Optional[str], Optional[int], Optional[bytes]]: (文件名, 文件大小, 加密参数)
        """
        try:
            # 读取固定头部
            if len(data) < 13:  # 最小长度: 类型(1) + 文件名长度(2) + 文件大小(8) + 加密参数长度(2)
                return None, None, None
            
            packet_type = data[0]
            if packet_type != self.PACKET_TYPE_FILE_INFO:
                return None, None, None
            
            # 解析文件名长度
            file_name_len = struct.unpack_from('<H', data, 1)[0]
            
            # 解析文件名
            file_name_start = 3
            file_name_end = file_name_start + file_name_len
            if len(data) < file_name_end + 10:  # + 文件大小(8) + 加密参数长度(2)
                return None, None, None
            
            file_name_bytes = data[file_name_start:file_name_end]
            file_name = file_name_bytes.decode('utf-8')
            
            # 解析文件大小
            file_size = struct.unpack_from('<Q', data, file_name_end)[0]
            
            # 解析加密参数长度
            encryption_params_len = struct.unpack_from('<H', data, file_name_end + 8)[0]
            
            # 解析加密参数
            encryption_params_start = file_name_end + 10
            encryption_params_end = encryption_params_start + encryption_params_len
            
            if len(data) < encryption_params_end:
                return None, None, None
            
            encryption_params = data[encryption_params_start:encryption_params_end]
            
            return file_name, file_size, encryption_params
            
        except (struct.error, UnicodeDecodeError):
            return None, None, None
    
    def create_data_packet(self, block_number: int, data: bytes) -> bytes:
        """
        创建数据包
        
        Args:
            block_number: 块序号
            data: 数据内容
            
        Returns:
            bytes: 数据包
        """
        data_len = len(data)
        checksum = crc32.calculate_crc32(data)
        
        # 包格式: 包类型(1) + 块序号(4) + 数据长度(2) + 数据(变长) + 校验和(4)
        packet = struct.pack(
            f'<BIH{data_len}sI',
            self.PACKET_TYPE_DATA,
            block_number,
            data_len,
            data,
            checksum
        )
        
        return packet
    
    def parse_data_packet(self, data: bytes) -> Tuple[Optional[int], Optional[bytes], Optional[int]]:
        """
        解析数据包
        
        Args:
            data: 数据包
            
        Returns:
            Tuple[Optional[int], Optional[bytes], Optional[int]]: (块序号, 数据, 校验和)
        """
        try:
            # 最小长度: 类型(1) + 块序号(4) + 数据长度(2) + 校验和(4) = 11字节
            if len(data) < 11:
                return None, None, None
            
            packet_type = data[0]
            if packet_type != self.PACKET_TYPE_DATA:
                return None, None, None
            
            # 解析块序号和数据长度
            block_number, data_len = struct.unpack_from('<IH', data, 1)
            
            # 检查数据长度是否合理
            if data_len > self.MAX_DATA_SIZE or len(data) < 7 + data_len + 4:
                return None, None, None
            
            # 解析数据
            data_start = 7
            data_end = data_start + data_len
            block_data = data[data_start:data_end]
            
            # 解析校验和
            checksum = struct.unpack_from('<I', data, data_end)[0]
            
            return block_number, block_data, checksum
            
        except struct.error:
            return None, None, None
    
    def create_ack_packet(self, block_number: int, status: int = STATUS_SUCCESS) -> bytes:
        """
        创建确认包
        
        Args:
            block_number: 块序号
            status: 状态码
            
        Returns:
            bytes: 确认包
        """
        # 包格式: 包类型(1) + 块序号(4) + 状态(1)
        packet = struct.pack(
            '<BIB',
            self.PACKET_TYPE_ACK,
            block_number,
            status
        )
        return packet
    
    def parse_ack_packet(self, data: bytes) -> Tuple[Optional[int], Optional[int]]:
        """
        解析确认包
        
        Args:
            data: 确认包数据
            
        Returns:
            Tuple[Optional[int], Optional[int]]: (块序号, 状态)
        """
        try:
            if len(data) != 6:
                return None, None
            
            packet_type, block_number, status = struct.unpack('<BIB', data)
            
            if packet_type != self.PACKET_TYPE_ACK:
                return None, None
            
            return block_number, status
            
        except struct.error:
            return None, None
    
    def create_end_packet(self, final_checksum: int) -> bytes:
        """
        创建结束包
        
        Args:
            final_checksum: 最终校验和
            
        Returns:
            bytes: 结束包
        """
        # 包格式: 包类型(1) + 最终校验和(4)
        packet = struct.pack(
            '<BI',
            self.PACKET_TYPE_END,
            final_checksum
        )
        return packet
    
    def parse_end_packet(self, data: bytes) -> Optional[int]:
        """
        解析结束包
        
        Args:
            data: 结束包数据
            
        Returns:
            Optional[int]: 最终校验和
        """
        try:
            if len(data) != 5:
                return None
            
            packet_type, final_checksum = struct.unpack('<BI', data)
            
            if packet_type != self.PACKET_TYPE_END:
                return None
            
            return final_checksum
            
        except struct.error:
            return None
    
    def handshake(self, serial_comm: SerialCommunicator, encrypt: bool = False) -> bool:
        """
        执行握手协议(发送方)
        
        Args:
            serial_comm: 串口通信器
            encrypt: 是否启用加密
            
        Returns:
            bool: 握手是否成功
        """
        print("发起握手请求...")
        
        # 发送SYN
        syn_packet = self.create_handshake_packet(encrypt)
        if not serial_comm.write(syn_packet):
            print("发送SYN失败")
            return False
        
        # 等待ACK
        ack_data = serial_comm.read(8)
        if not ack_data:
            print("等待ACK超时")
            return False
        
        encrypt_flag, success = self.parse_handshake_packet(ack_data)
        if not success:
            print("ACK包解析失败")
            return False
        
        # 检查加密标志是否匹配
        if encrypt != encrypt_flag:
            print("加密标志不匹配")
            return False
        
        # 发送SYN-ACK
        syn_ack_packet = self.create_handshake_packet(encrypt)
        if not serial_comm.write(syn_ack_packet):
            print("发送SYN-ACK失败")
            return False
        
        print("握手成功")
        return True
    
    def wait_for_handshake(self, serial_comm: SerialCommunicator, encrypt: bool = False) -> bool:
        """
        等待握手协议(接收方)
        
        Args:
            serial_comm: 串口通信器
            encrypt: 是否启用加密
            
        Returns:
            bool: 握手是否成功
        """
        print("等待握手请求...")
        
        # 等待SYN
        syn_data = serial_comm.read(8)
        if not syn_data:
            print("等待SYN超时")
            return False
        
        encrypt_flag, success = self.parse_handshake_packet(syn_data)
        if not success:
            print("SYN包解析失败")
            return False
        
        # 检查加密标志是否匹配
        if encrypt != encrypt_flag:
            print("加密标志不匹配")
            return False
        
        # 发送ACK
        ack_packet = self.create_handshake_packet(encrypt)
        if not serial_comm.write(ack_packet):
            print("发送ACK失败")
            return False
        
        # 等待SYN-ACK
        syn_ack_data = serial_comm.read(8)
        if not syn_ack_data:
            print("等待SYN-ACK超时")
            return False
        
        encrypt_flag_final, success = self.parse_handshake_packet(syn_ack_data)
        if not success or encrypt_flag != encrypt_flag_final:
            print("SYN-ACK包验证失败")
            return False
        
        print("握手成功")
        return True
    
    def send_file(self, serial_comm: SerialCommunicator, file_path: str, 
                 file_name: str, file_size: int, encryption: Optional[EncryptionManager] = None) -> bool:
        """
        发送文件
        
        Args:
            serial_comm: 串口通信器
            file_path: 文件路径
            file_name: 文件名
            file_size: 文件大小
            encryption: 加密管理器
            
        Returns:
            bool: 发送是否成功
        """
        print(f"开始发送文件: {file_name} ({file_size} 字节)")
        
        # 准备加密参数
        encryption_params = b''
        if encryption:
            # 生成IV作为加密参数
            iv = encryption.generate_iv()
            encryption_params = iv
            print(f"使用加密传输，IV: {iv.hex()}")
        
        # 发送文件信息包
        file_info_packet = self.create_file_info_packet(file_name, file_size, encryption_params)
        if not serial_comm.write(file_info_packet):
            print("发送文件信息包失败")
            return False
        
        # 等待文件信息确认
        ack_data = serial_comm.read(6)
        if not ack_data:
            print("等待文件信息确认超时")
            return False
        
        block_num, status = self.parse_ack_packet(ack_data)
        if block_num is None or status != self.STATUS_SUCCESS:
            print("文件信息确认失败")
            return False
        
        # 开始传输文件数据
        block_number = 0
        total_blocks = (file_size + self.MAX_DATA_SIZE - 1) // self.MAX_DATA_SIZE
        transmitted_bytes = 0
        
        try:
            with open(file_path, 'rb') as f:
                while True:
                    block_number += 1
                    # 读取数据块
                    data = f.read(self.MAX_DATA_SIZE)
                    if not data:
                        break
                    
                    # 加密数据（如果启用加密）
                    if encryption and encryption_params:
                        encrypted_data, _, tag = encryption.encrypt_with_tag(data, encryption_params)
                        # 将认证标签附加到数据末尾
                        data = encrypted_data + tag
                    
                    # 创建并发送数据包
                    data_packet = self.create_data_packet(block_number, data)
                    
                    # 重试机制
                    for retry in range(self.MAX_RETRIES):
                        if not serial_comm.write(data_packet):
                            print(f"发送数据包 {block_number} 失败 (尝试 {retry + 1})")
                            continue
                        
                        # 等待确认
                        ack_data = serial_comm.read(6)
                        if ack_data:
                            ack_block, ack_status = self.parse_ack_packet(ack_data)
                            if ack_block == block_number:
                                if ack_status == self.STATUS_SUCCESS:
                                    transmitted_bytes += len(data)
                                    progress = (transmitted_bytes / file_size) * 100
                                    print(f"\r进度: {progress:.1f}% ({transmitted_bytes}/{file_size} 字节)", end='')
                                    break
                                elif ack_status == self.STATUS_CRC_ERROR:
                                    print(f"数据包 {block_number} CRC校验错误，重试...")
                                    continue
                        
                        print(f"数据包 {block_number} 确认超时或错误 (尝试 {retry + 1})")
                    
                    else:  # 所有重试都失败
                        print(f"数据包 {block_number} 传输失败，达到最大重试次数")
                        return False
                
                print()  # 换行
        
        except Exception as e:
            print(f"文件读取错误: {e}")
            return False
        
        # 计算最终校验和并发送结束包
        final_checksum = crc32.calculate_crc32_file(file_path)
        end_packet = self.create_end_packet(final_checksum)
        
        if not serial_comm.write(end_packet):
            print("发送结束包失败")
            return False
        
        print(f"文件传输完成，最终校验和: 0x{final_checksum:08X}")
        return True
    
    def receive_file(self, serial_comm: SerialCommunicator, 
                    encryption: Optional[EncryptionManager] = None) -> bool:
        """
        接收文件
        
        Args:
            serial_comm: 串口通信器
            encryption: 加密管理器
            
        Returns:
            bool: 接收是否成功
        """
        print("等待接收文件信息...")
        
        # 接收文件信息包
        file_info_data = serial_comm.read(1024)  # 足够大的缓冲区来接收文件信息包
        if not file_info_data:
            print("等待文件信息包超时")
            return False
        
        file_name, file_size, encryption_params = self.parse_file_info_packet(file_info_data)
        if file_name is None or file_size is None:
            print("文件信息包解析失败")
            return False
        
        print(f"接收文件: {file_name} ({file_size} 字节)")
        
        # 发送文件信息确认
        ack_packet = self.create_ack_packet(0, self.STATUS_SUCCESS)  # 块号0表示文件信息确认
        if not serial_comm.write(ack_packet):
            print("发送文件信息确认失败")
            return False
        
        # 准备接收文件数据
        received_bytes = 0
        block_number = 0
        output_file = file_name
        
        # 处理文件名冲突
        counter = 1
        while os.path.exists(output_file):
            name, ext = os.path.splitext(file_name)
            output_file = f"{name}_{counter}{ext}"
            counter += 1
        
        try:
            with open(output_file, 'wb') as f:
                while received_bytes < file_size:
                    # 接收数据包
                    data_packet = serial_comm.read(1024)  # 足够大的缓冲区
                    if not data_packet:
                        print("等待数据包超时")
                        return False
                    
                    # 解析数据包
                    block_num, data, checksum = self.parse_data_packet(data_packet)
                    if block_num is None or data is None:
                        print("数据包解析失败")
                        return False
                    
                    # 验证CRC校验和
                    actual_checksum = crc32.calculate_crc32(data)
                    if actual_checksum != checksum:
                        print(f"数据包 {block_num} CRC校验错误")
                        # 发送NACK要求重传
                        nack_packet = self.create_ack_packet(block_num, self.STATUS_CRC_ERROR)
                        serial_comm.write(nack_packet)
                        continue
                    
                    # 解密数据（如果启用加密）
                    if encryption and encryption_params:
                        if len(data) < encryption.tag_size:
                            print(f"数据包 {block_num} 长度不足，无法解密")
                            return False
                        
                        # 分离密文和认证标签
                        ciphertext = data[:-encryption.tag_size]
                        tag = data[-encryption.tag_size:]
                        
                        try:
                            data = encryption.decrypt(ciphertext, encryption_params, tag)
                        except Exception as e:
                            print(f"数据包 {block_num} 解密失败: {e}")
                            return False
                    
                    # 写入文件
                    f.write(data)
                    received_bytes += len(data)
                    
                    # 发送ACK确认
                    ack_packet = self.create_ack_packet(block_num, self.STATUS_SUCCESS)
                    if not serial_comm.write(ack_packet):
                        print(f"发送数据包 {block_num} 确认失败")
                        return False
                    
                    # 显示进度
                    progress = (received_bytes / file_size) * 100
                    print(f"\r进度: {progress:.1f}% ({received_bytes}/{file_size} 字节)", end='')
                
                print()  # 换行
        
        except Exception as e:
            print(f"文件写入错误: {e}")
            return False
        
        # 验证最终校验和
        final_checksum_received = serial_comm.read(5)
        if not final_checksum_received:
            print("等待最终校验和超时")
            return False
        
        final_checksum = self.parse_end_packet(final_checksum_received)
        if final_checksum is None:
            print("最终校验和包解析失败")
            return False
        
        # 计算实际文件的校验和
        actual_final_checksum = crc32.calculate_crc32_file(output_file)
        
        if actual_final_checksum == final_checksum:
            print(f"文件接收完成，校验和验证通过: 0x{final_checksum:08X}")
            print(f"文件已保存为: {output_file}")
            return True
        else:
            print(f"校验和验证失败: 期望=0x{final_checksum:08X}, 实际=0x{actual_final_checksum:08X}")
            # 删除损坏的文件
            try:
                os.remove(output_file)
                print("已删除损坏的文件")
            except:
                pass
            return False

# 测试代码
if __name__ == "__main__":
    # 测试协议包创建和解析
    handler = ProtocolHandler()
    
    # 测试握手包
    print("测试握手包...")
    handshake_packet = handler.create_handshake_packet(True)
    encrypt_flag, success = handler.parse_handshake_packet(handshake_packet)
    print(f"握手包测试: 加密={encrypt_flag}, 成功={success}")
    
    # 测试文件信息包
    print("\n测试文件信息包...")
    file_info_packet = handler.create_file_info_packet("test.txt", 1024, b"encryption_params")
    file_name, file_size, enc_params = handler.parse_file_info_packet(file_info_packet)
    print(f"文件信息包测试: 文件名={file_name}, 大小={file_size}, 加密参数长度={len(enc_params)}")
    
    # 测试数据包
    print("\n测试数据包...")
    test_data = b"Hello, World!"
    data_packet = handler.create_data_packet(1, test_data)
    block_num, data, checksum = handler.parse_data_packet(data_packet)
    print(f"数据包测试: 块号={block_num}, 数据={data}, 校验和=0x{checksum:08X}")
    
    # 测试确认包
    print("\n测试确认包...")
    ack_packet = handler.create_ack_packet(1, ProtocolHandler.STATUS_SUCCESS)
    ack_block, ack_status = handler.parse_ack_packet(ack_packet)
    print(f"确认包测试: 块号={ack_block}, 状态={ack_status}")
    
    # 测试结束包
    print("\n测试结束包...")
    end_packet = handler.create_end_packet(0x12345678)
    final_checksum = handler.parse_end_packet(end_packet)
    print(f"结束包测试: 最终校验和=0x{final_checksum:08X}")
