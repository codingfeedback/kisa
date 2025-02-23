/**************************************************************************
*
*       Copyright (c) 2015-2024 by FS Solution Co., Ltd.
*
*  This software is copyrighted by and is the property of FS Solution
*  Co., Ltd.. All rights are reserved by FS Solution Co., Ltd..
*  This software may only be used in accordance with the corresponding
*  license agreement. Any unauthorized use, duplication, distribution,
*  or disclosure of this software is expressly forbidden.
*
*  This Copyright notice MUST not be removed or modified without prior
*  written consent of FS Solution Co., Ltd..
*
*
*  FS Solution Co., Ltd.
*  Pangyo Innovation Lab Room 1409-1411, 11, Geumto-ro 80 beon-gil,
*  Sujeong-gu, Seongnam-si, Gyeonggi-do, Republic of Korea
*
**************************************************************************/
#include "fs_security.h"
// #include "internal/common/fs_memory_manager.h"
#include "internal/common/fs_types.h"

#if (FS_PROGRAM_ENV != ENV_WINDOWS) && (FS_PROGRAM_ENV != ENV_MACOS)
#include "openssl/evp.h"
#include "openssl/aes.h"

int aes_encrypt(unsigned char* plaintext, int plaintext_len, unsigned char* key, unsigned char* iv, unsigned char* ciphertext)
{
    EVP_CIPHER_CTX* ctx;
    int len;
    int ciphertext_len;

    // 암호화 컨텍스트 생성 및 초기화
    if (!(ctx = EVP_CIPHER_CTX_new())) return -1;

    // AES-128-ECB 암호화 초기화
    if (1 != EVP_EncryptInit_ex(ctx, EVP_aes_128_ecb(), NULL, key, NULL))
        return -1;

    // 데이터 암호화 업데이트
    if (1 != EVP_EncryptUpdate(ctx, ciphertext, &len, plaintext, plaintext_len))
        return -1;
    ciphertext_len = len;

    // 암호화 종료 처리
    if (1 != EVP_EncryptFinal_ex(ctx, ciphertext + len, &len)) return -1;
    ciphertext_len += len;

    // 컨텍스트 해제
    EVP_CIPHER_CTX_free(ctx);

    return ciphertext_len;
}

int aes_decrypt(unsigned char* ciphertext, int ciphertext_len, unsigned char* key, unsigned char* iv, unsigned char* plaintext)
{
    EVP_CIPHER_CTX* ctx;
    int len;
    int plaintext_len;

    // 복호화 컨텍스트 생성 및 초기화
    if (!(ctx = EVP_CIPHER_CTX_new())) return -1;

    // AES-128-ECB 복호화 초기화
    if (1 != EVP_DecryptInit_ex(ctx, EVP_aes_128_ecb(), NULL, key, NULL))
        return -1;

    // 데이터 복호화 업데이트
    if (1 != EVP_DecryptUpdate(ctx, plaintext, &len, ciphertext, ciphertext_len))
        return -1;
    plaintext_len = len;

    // 복호화 종료 처리
    if (1 != EVP_DecryptFinal_ex(ctx, plaintext + len, &len)) return -1;
    plaintext_len += len;

    // 컨텍스트 해제
    EVP_CIPHER_CTX_free(ctx);

    return plaintext_len;
}

#endif

static int SecureStringCompare(const char* str1, const char* str2)
{
    int i = 0, j = 0;
    // printf("%s str1: %s, str2: %s\n", __func__, str1, str2);
    while (str1[i] != '\0' || str2[i] != '\0')
        if (str1[i++] != str2[j++])
            return FS_FALSE;
    return FS_TRUE;
}

int CheckSecurityStrings(const char* certification_string, const char* model_string)
{
    char questString1[33] = STR_CERTIFICATION;
    char questString2[33] = STR_TARGET_SYSTEM;
    
    return (SecureStringCompare(questString1, certification_string) && SecureStringCompare(questString2, model_string));
}
