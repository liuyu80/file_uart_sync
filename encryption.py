#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
加密模块
使用AES-256-GCM模式进行数据加密和解密
"""

import os
import secrets
from typing import Tuple, Optional
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import base64

class EncryptionManager:
    """加密管理器"""
    
    def __init__(self, key: Optional[bytes] = None):
        """
        初始化加密管理器
        
        Args:
            key: 加密密钥(32字节)，如果为None则自动生成
        """
        if key is None:
            # 生成32字节(256位)的随机密钥
            self.key = secrets.token_bytes(32)
        else:
            if len(key) != 32:
                raise ValueError("密钥长度必须为32字节(256位)")
            self.key = key
        
        # 固定长度的IV大小(12字节用于GCM模式)
        self.iv_size = 12
        # 认证标签大小(16字节)
        self.tag_size = 16
    
    def generate_iv(self) -> bytes:
        """
        生成随机的初始化向量(IV)
        
        Returns:
            bytes: 12字节的随机IV
        """
        return secrets.token_bytes(self.iv_size)
    
    def encrypt(self, plaintext: bytes, iv: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """
        使用AES-256-GCM加密数据
        
        Args:
            plaintext: 明文数据
            iv: 初始化向量，如果为None则自动生成
            
        Returns:
            Tuple[bytes, bytes]: (密文, IV)
        """
        if iv is None:
            iv = self.generate_iv()
        elif len(iv) != self.iv_size:
            raise ValueError(f"IV长度必须为{self.iv_size}字节")
        
        # 创建加密器
        encryptor = Cipher(
            algorithms.AES(self.key),
            modes.GCM(iv),
            backend=default_backend()
        ).encryptor()
        
        # 加密数据
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        
        # 获取认证标签
        tag = encryptor.tag
        
        # 返回密文和IV
        return ciphertext, iv
    
    def decrypt(self, ciphertext: bytes, iv: bytes, tag: bytes) -> bytes:
        """
        使用AES-256-GCM解密数据
        
        Args:
            ciphertext: 密文数据
            iv: 初始化向量
            tag: 认证标签
            
        Returns:
            bytes: 解密后的明文数据
        """
        if len(iv) != self.iv_size:
            raise ValueError(f"IV长度必须为{self.iv_size}字节")
        if len(tag) != self.tag_size:
            raise ValueError(f"认证标签长度必须为{self.tag_size}字节")
        
        # 创建解密器
        decryptor = Cipher(
            algorithms.AES(self.key),
            modes.GCM(iv, tag),
            backend=default_backend()
        ).decryptor()
        
        # 解密数据
        plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        return plaintext
    
    def encrypt_with_tag(self, plaintext: bytes, iv: Optional[bytes] = None) -> Tuple[bytes, bytes, bytes]:
        """
        加密数据并返回密文、IV和认证标签
        
        Args:
            plaintext: 明文数据
            iv: 初始化向量，如果为None则自动生成
            
        Returns:
            Tuple[bytes, bytes, bytes]: (密文, IV, 认证标签)
        """
        ciphertext, iv = self.encrypt(plaintext, iv)
        
        # 从加密器中获取认证标签
        encryptor = Cipher(
            algorithms.AES(self.key),
            modes.GCM(iv),
            backend=default_backend()
        ).encryptor()
        encryptor.update(plaintext)
        encryptor.finalize()
        tag = encryptor.tag
        
        return ciphertext, iv, tag
    
    def get_key(self) -> bytes:
        """
        获取加密密钥
        
        Returns:
            bytes: 加密密钥
        """
        return self.key
    
    def get_key_base64(self) -> str:
        """
        获取Base64编码的加密密钥
        
        Returns:
            str: Base64编码的密钥
        """
        return base64.b64encode(self.key).decode('utf-8')
    
    @staticmethod
    def create_from_base64_key(base64_key: str) -> 'EncryptionManager':
        """
        从Base64编码的密钥创建加密管理器
        
        Args:
            base64_key: Base64编码的密钥
            
        Returns:
            EncryptionManager: 加密管理器实例
        """
        key = base64.b64decode(base64_key)
        return EncryptionManager(key)
    
    @staticmethod
    def generate_random_key() -> bytes:
        """
        生成随机的加密密钥
        
        Returns:
            bytes: 32字节的随机密钥
        """
        return secrets.token_bytes(32)
    
    @staticmethod
    def generate_random_key_base64() -> str:
        """
        生成Base64编码的随机加密密钥
        
        Returns:
            str: Base64编码的随机密钥
        """
        key = EncryptionManager.generate_random_key()
        return base64.b64encode(key).decode('utf-8')

# 简化的函数接口
def encrypt_data(key: bytes, plaintext: bytes, iv: Optional[bytes] = None) -> Tuple[bytes, bytes]:
    """使用指定的密钥加密数据"""
    manager = EncryptionManager(key)
    return manager.encrypt(plaintext, iv)

def decrypt_data(key: bytes, ciphertext: bytes, iv: bytes, tag: bytes) -> bytes:
    """使用指定的密钥解密数据"""
    manager = EncryptionManager(key)
    return manager.decrypt(ciphertext, iv, tag)

def generate_random_key() -> bytes:
    """生成随机的加密密钥"""
    return EncryptionManager.generate_random_key()

# 测试代码
if __name__ == "__main__":
    # 测试加密解密功能
    print("测试加密解密功能...")
    
    # 创建加密管理器
    manager = EncryptionManager()
    
    # 测试数据
    test_data = b"Hello, World! This is a test message for encryption."
    print(f"原始数据: {test_data}")
    print(f"数据长度: {len(test_data)} 字节")
    
    # 加密数据
    ciphertext, iv = manager.encrypt(test_data)
    print(f"加密后长度: {len(ciphertext)} 字节")
    print(f"IV: {iv.hex()}")
    
    # 获取认证标签
    _, _, tag = manager.encrypt_with_tag(test_data, iv)
    print(f"认证标签: {tag.hex()}")
    
    # 解密数据
    decrypted_data = manager.decrypt(ciphertext, iv, tag)
    print(f"解密数据: {decrypted_data}")
    
    # 验证解密结果
    if decrypted_data == test_data:
        print("✓ 加密解密测试通过")
    else:
        print("✗ 加密解密测试失败")
    
    # 测试Base64密钥
    print("\n测试Base64密钥...")
    base64_key = manager.get_key_base64()
    print(f"Base64密钥: {base64_key}")
    
    # 从Base64密钥创建新管理器
    new_manager = EncryptionManager.create_from_base64_key(base64_key)
    new_decrypted = new_manager.decrypt(ciphertext, iv, tag)
    
    if new_decrypted == test_data:
        print("✓ Base64密钥测试通过")
    else:
        print("✗ Base64密钥测试失败")
