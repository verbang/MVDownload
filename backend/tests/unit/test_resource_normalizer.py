# 资源归一化服务测试

import pytest

from app.services.resource_normalizer import (
    ResourceTags,
    extract_tags,
    normalize_resource,
    parse_seeders,
    parse_size,
)


class TestParseSize:
    """测试文件大小解析"""

    def test_parse_gb(self):
        """解析 GB"""
        assert parse_size("1.5 GB") == int(1.5 * 1024**3)
        assert parse_size("1.5GB") == int(1.5 * 1024**3)

    def test_parse_mb(self):
        """解析 MB"""
        assert parse_size("500 MB") == int(500 * 1024**2)
        assert parse_size("500MB") == int(500 * 1024**2)

    def test_parse_tb(self):
        """解析 TB"""
        assert parse_size("1 TB") == 1024**4

    def test_parse_kb(self):
        """解析 KB"""
        assert parse_size("1024 KB") == 1024**2

    def test_parse_bytes(self):
        """解析纯数字"""
        assert parse_size("1234567890") == 1234567890

    def test_parse_empty(self):
        """解析空字符串"""
        assert parse_size(None) is None
        assert parse_size("") is None

    def test_parse_invalid(self):
        """解析无效格式"""
        assert parse_size("abc") is None
        assert parse_size("1.5") is None


class TestParseSeeders:
    """测试做种数解析"""

    def test_parse_normal(self):
        """解析正常数字"""
        assert parse_seeders("123") == 123

    def test_parse_with_comma(self):
        """解析带逗号的数字"""
        assert parse_seeders("1,234") == 1234

    def test_parse_with_text(self):
        """解析带文本的数字"""
        assert parse_seeders("Seeds: 123") == 123

    def test_parse_empty(self):
        """解析空字符串"""
        assert parse_seeders(None) is None
        assert parse_seeders("") is None

    def test_parse_invalid(self):
        """解析无效格式"""
        assert parse_seeders("abc") is None


class TestExtractTags:
    """测试标签提取"""

    def test_4k_resolution(self):
        """测试 4K 分辨率"""
        tags = extract_tags("Movie.2020.2160p.BluRay.x265")
        assert tags.quality == "4k"

    def test_4k_keyword(self):
        """测试 4K 关键词"""
        tags = extract_tags("Movie.2020.4K.BluRay.x265")
        assert tags.quality == "4k"

    def test_1080p_resolution(self):
        """测试 1080p 分辨率"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264")
        assert tags.quality == "1080p"

    def test_720p_resolution(self):
        """测试 720p 分辨率"""
        tags = extract_tags("Movie.2020.720p.BluRay.x264")
        assert tags.quality == "720p"

    def test_480p_resolution(self):
        """测试 480p 分辨率"""
        tags = extract_tags("Movie.2020.480p.BluRay.x264")
        assert tags.quality == "480p"

    def test_bluray_source(self):
        """测试 BluRay 片源"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264")
        assert tags.source == "BluRay"

    def test_webdl_source(self):
        """测试 WEB-DL 片源"""
        tags = extract_tags("Movie.2020.1080p.WEB-DL.x264")
        assert tags.source == "WEB-DL"

    def test_webrip_source(self):
        """测试 WEBRip 片源"""
        tags = extract_tags("Movie.2020.1080p.WEBRip.x264")
        assert tags.source == "WEBRip"

    def test_remux_source(self):
        """测试 Remux 片源"""
        tags = extract_tags("Movie.2020.1080p.Remux.x264")
        assert tags.source == "Remux"

    def test_cam_source(self):
        """测试 CAM 片源"""
        tags = extract_tags("Movie.2020.CAM.x264")
        assert tags.source == "CAM"

    def test_h264_codec(self):
        """测试 H.264 编码"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264")
        assert tags.codec == "H.264"

    def test_h265_codec(self):
        """测试 H.265 编码"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x265")
        assert tags.codec == "H.265"

    def test_hevc_codec(self):
        """测试 HEVC 编码"""
        tags = extract_tags("Movie.2020.1080p.BluRay.HEVC")
        assert tags.codec == "H.265"

    def test_av1_codec(self):
        """测试 AV1 编码"""
        tags = extract_tags("Movie.2020.1080p.BluRay.AV1")
        assert tags.codec == "AV1"

    def test_dolby_vision_hdr(self):
        """测试 Dolby Vision HDR"""
        tags = extract_tags("Movie.2020.2160p.BluRay.Dolby Vision.x265")
        assert tags.hdr == "Dolby Vision"

    def test_hdr10(self):
        """测试 HDR10"""
        tags = extract_tags("Movie.2020.2160p.BluRay.HDR10.x265")
        assert tags.hdr == "HDR10"

    def test_hdr(self):
        """测试 HDR"""
        tags = extract_tags("Movie.2020.2160p.BluRay.HDR.x265")
        assert tags.hdr == "HDR"

    def test_chinese_subtitle(self):
        """测试中文字幕"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.中字")
        assert tags.subtitle == "chinese_simplified"

    def test_chs_subtitle(self):
        """测试 CHS 字幕"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.CHS")
        assert tags.subtitle == "chinese_simplified"

    def test_cht_subtitle(self):
        """测试 CHT 字幕"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.CHT")
        assert tags.subtitle == "chinese_traditional"

    def test_dual_subtitle(self):
        """测试双语字幕"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.中英字幕")
        assert tags.subtitle == "chinese_dual"

    def test_mandarin_audio(self):
        """测试国语音轨"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.国语")
        assert tags.audio == "mandarin"

    def test_cantonese_audio(self):
        """测试粤语音轨"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.粤语")
        assert tags.audio == "cantonese"

    def test_dual_audio(self):
        """测试双音轨"""
        tags = extract_tags("Movie.2020.1080p.BluRay.x264.双音轨")
        assert tags.audio == "dual_audio"

    def test_complex_title(self):
        """测试复杂标题"""
        tags = extract_tags(
            "Inception.2010.2160p.BluRay.Remux.DV.HDR.x265.中英字幕"
        )
        assert tags.quality == "4k"
        assert tags.source == "Remux"
        assert tags.codec == "H.265"
        assert tags.hdr == "Dolby Vision"
        assert tags.subtitle == "chinese_dual"

    def test_unknown_tags(self):
        """测试未知标签"""
        tags = extract_tags("Some Random Title")
        assert tags.quality == "unknown"
        assert tags.source == "unknown"
        assert tags.codec == "unknown"
        assert tags.hdr is None
        assert tags.subtitle == "unknown"
        assert tags.audio == "unknown"


class TestNormalizeResource:
    """测试资源归一化"""

    def test_normalize_valid_resource(self):
        """测试归一化有效资源"""
        raw_data = {
            "title": "Inception.2010.1080p.BluRay.x264",
            "magnet_uri": "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd&dn=Inception",
            "size_bytes": 2147483648,
            "seeders": 100,
        }
        result = normalize_resource(raw_data)
        assert result is not None
        assert result.title == "Inception.2010.1080p.BluRay.x264"
        assert result.info_hash == "abc123def456789012345678901234567890abcd"
        assert result.size_bytes == 2147483648
        assert result.seeders == 100
        assert result.tags.quality == "1080p"
        assert result.tags.source == "BluRay"
        assert result.tags.codec == "H.264"

    def test_normalize_with_size_string(self):
        """测试使用字符串大小"""
        raw_data = {
            "title": "Movie.2020.1080p.BluRay",
            "magnet_uri": "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
            "size": "1.5 GB",
        }
        result = normalize_resource(raw_data)
        assert result is not None
        assert result.size_bytes == int(1.5 * 1024**3)

    def test_normalize_invalid_magnet(self):
        """测试无效 magnet"""
        raw_data = {
            "title": "Movie.2020.1080p.BluRay",
            "magnet_uri": "invalid:magnet",
        }
        result = normalize_resource(raw_data)
        assert result is None

    def test_normalize_missing_title(self):
        """测试缺少标题"""
        raw_data = {
            "magnet_uri": "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
        }
        result = normalize_resource(raw_data)
        assert result is None

    def test_normalize_missing_magnet(self):
        """测试缺少 magnet"""
        raw_data = {
            "title": "Movie.2020.1080p.BluRay",
        }
        result = normalize_resource(raw_data)
        assert result is None

    def test_normalize_files_list(self):
        """测试文件列表"""
        raw_data = {
            "title": "Movie.2020.1080p.BluRay",
            "magnet_uri": "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
            "files": ["file1.mkv", "file2.srt"],
        }
        result = normalize_resource(raw_data)
        assert result is not None
        assert result.files == ["file1.mkv", "file2.srt"]

    def test_normalize_files_string(self):
        """测试文件列表字符串"""
        raw_data = {
            "title": "Movie.2020.1080p.BluRay",
            "magnet_uri": "magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
            "files": "file1.mkv, file2.srt",
        }
        result = normalize_resource(raw_data)
        assert result is not None
        assert result.files == ["file1.mkv", "file2.srt"]
