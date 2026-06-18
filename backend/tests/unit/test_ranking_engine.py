# 评分引擎测试

import pytest

from app.ranking.health_score import calculate_health_score
from app.ranking.match_score import calculate_match_score
from app.ranking.quality_score import calculate_quality_score
from app.ranking.ranking_engine import (
    RankedResource,
    ScoreBreakdown,
    get_match_group,
    rank_resource,
    rank_resources,
    rank_to_dict,
)
from app.ranking.subtitle_audio_score import calculate_subtitle_audio_score
from app.services.resource_normalizer import NormalizedResource, ResourceTags


class TestGetMatchGroup:
    """测试分组规则"""

    def test_primary_group(self):
        """测试主列表分组"""
        assert get_match_group(70) == "primary"
        assert get_match_group(100) == "primary"
        assert get_match_group(85) == "primary"

    def test_possible_group(self):
        """测试可能相关分组"""
        assert get_match_group(40) == "possible"
        assert get_match_group(69) == "possible"
        assert get_match_group(55) == "possible"

    def test_rejected_group(self):
        """测试拒绝分组"""
        assert get_match_group(0) == "rejected"
        assert get_match_group(39) == "rejected"
        assert get_match_group(20) == "rejected"


class TestMatchScore:
    """测试匹配度评分"""

    def test_perfect_match(self):
        """测试完美匹配"""
        score, reasons = calculate_match_score(
            resource_title="Inception.2010.1080p.BluRay.x264",
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        assert score >= 70
        assert any("标题完全匹配" in r for r in reasons)
        assert any("年份匹配" in r for r in reasons)

    def test_chinese_title_match(self):
        """测试中文标题匹配"""
        score, reasons = calculate_match_score(
            resource_title="盗梦空间.2010.1080p.BluRay.x264",
            movie_title="Inception",
            localized_title="盗梦空间",
            year=2010,
        )
        assert score >= 70
        assert any("盗梦空间" in r for r in reasons)

    def test_no_year_match(self):
        """测试无年份匹配"""
        score, reasons = calculate_match_score(
            resource_title="Inception.1080p.BluRay.x264",
            movie_title="Inception",
            original_title="Inception",
        )
        # 无年份时给中性分
        assert score >= 40

    def test_wrong_year(self):
        """测试年份不匹配"""
        score, reasons = calculate_match_score(
            resource_title="Inception.2015.1080p.BluRay.x264",
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        # 年份不匹配应扣分
        assert score < 70
        assert any("年份" in r for r in reasons)

    def test_partial_title_match(self):
        """测试部分标题匹配"""
        score, reasons = calculate_match_score(
            resource_title="Inception.2010.1080p.BluRay.x264",
            movie_title="Inception",
        )
        # 部分匹配应有一定分数
        assert score >= 40

    def test_no_match(self):
        """测试完全不匹配"""
        score, reasons = calculate_match_score(
            resource_title="SomethingElse.2020.1080p.BluRay.x264",
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        # 完全不匹配应低分
        assert score < 40


class TestQualityScore:
    """测试画质评分"""

    def test_high_quality(self):
        """测试高质量"""
        tags = ResourceTags(
            quality="4k",
            source="Remux",
            codec="H.265",
            hdr="Dolby Vision",
        )
        score, reasons = calculate_quality_score(tags)
        assert score >= 80
        assert any("4k" in r for r in reasons)
        assert any("Remux" in r for r in reasons)

    def test_medium_quality(self):
        """测试中等质量"""
        tags = ResourceTags(
            quality="1080p",
            source="BluRay",
            codec="H.264",
        )
        score, reasons = calculate_quality_score(tags)
        assert 60 <= score < 80
        assert any("1080p" in r for r in reasons)
        assert any("BluRay" in r for r in reasons)

    def test_low_quality(self):
        """测试低质量"""
        tags = ResourceTags(
            quality="480p",
            source="CAM",
            codec="unknown",
        )
        score, reasons = calculate_quality_score(tags)
        assert score < 40

    def test_unknown_quality(self):
        """测试未知质量"""
        tags = ResourceTags(
            quality="unknown",
            source="unknown",
            codec="unknown",
        )
        score, reasons = calculate_quality_score(tags)
        # 未知给中性分
        assert 30 <= score <= 50


class TestSubtitleAudioScore:
    """测试字幕音轨评分"""

    def test_perfect_subtitle_audio(self):
        """测试完美字幕音轨"""
        tags = ResourceTags(
            subtitle="chinese_dual",
            audio="dual_audio",
        )
        score, reasons = calculate_subtitle_audio_score(tags)
        assert score >= 80
        assert any("中英双语字幕" in r for r in reasons)
        assert any("双音轨" in r for r in reasons)

    def test_chinese_subtitle_only(self):
        """测试只有中文字幕"""
        tags = ResourceTags(
            subtitle="chinese_simplified",
            audio="unknown",
        )
        score, reasons = calculate_subtitle_audio_score(tags)
        assert 50 <= score < 80
        assert any("简体中文字幕" in r for r in reasons)

    def test_no_subtitle(self):
        """测试无字幕"""
        tags = ResourceTags(
            subtitle="none",
            audio="mandarin",
        )
        score, reasons = calculate_subtitle_audio_score(tags)
        assert score < 50
        assert any("无字幕" in r for r in reasons)

    def test_unknown_subtitle_audio(self):
        """测试未知字幕音轨"""
        tags = ResourceTags(
            subtitle="unknown",
            audio="unknown",
        )
        score, reasons = calculate_subtitle_audio_score(tags)
        # 未知给中性分
        assert 30 <= score <= 50


class TestHealthScore:
    """测试健康度评分"""

    def test_high_seeders(self):
        """测试高做种数"""
        score, reasons = calculate_health_score(100)
        assert score >= 80
        assert any("充足" in r for r in reasons)

    def test_medium_seeders(self):
        """测试中等做种数"""
        score, reasons = calculate_health_score(20)
        assert 60 <= score < 80
        assert any("适中" in r for r in reasons)

    def test_low_seeders(self):
        """测试低做种数"""
        score, reasons = calculate_health_score(3)
        assert 30 <= score < 60
        assert any("很少" in r for r in reasons)

    def test_zero_seeders(self):
        """测试零做种数"""
        score, reasons = calculate_health_score(0)
        assert score < 30
        assert any("无做种者" in r for r in reasons)

    def test_unknown_seeders(self):
        """测试未知做种数"""
        score, reasons = calculate_health_score(None)
        # 未知给中性分
        assert score == 50


class TestRankResource:
    """测试单资源评分"""

    def setup_method(self):
        """测试前准备"""
        self.high_quality_resource = NormalizedResource(
            title="Inception.2010.2160p.BluRay.Remux.DV.x265.中英字幕",
            magnet_uri="magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
            info_hash="abc123def456789012345678901234567890abcd",
            size_bytes=20 * 1024**3,
            seeders=100,
            tags=ResourceTags(
                quality="4k",
                source="Remux",
                codec="H.265",
                hdr="Dolby Vision",
                subtitle="chinese_dual",
                audio="dual_audio",
            ),
        )

        self.low_quality_resource = NormalizedResource(
            title="Inception.CAM.x264",
            magnet_uri="magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
            info_hash="abc123def456789012345678901234567890abcd",
            size_bytes=700 * 1024**2,
            seeders=2,
            tags=ResourceTags(
                quality="unknown",
                source="CAM",
                codec="H.264",
                subtitle="unknown",
                audio="unknown",
            ),
        )

    def test_high_quality_ranking(self):
        """测试高质量资源评分"""
        ranked = rank_resource(
            self.high_quality_resource,
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        assert ranked.score_total >= 70
        assert ranked.match_group == "primary"
        assert ranked.score_breakdown.match >= 70
        assert ranked.score_breakdown.quality >= 80

    def test_low_quality_ranking(self):
        """测试低质量资源评分"""
        ranked = rank_resource(
            self.low_quality_resource,
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        # CAM 片源质量低
        assert ranked.score_breakdown.quality < 40

    def test_score_total_calculation(self):
        """测试综合分计算"""
        ranked = rank_resource(
            self.high_quality_resource,
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        # 验证综合分在合理范围
        assert 0 <= ranked.score_total <= 100


class TestRankResources:
    """测试批量资源评分"""

    def setup_method(self):
        """测试前准备"""
        self.resources = [
            NormalizedResource(
                title="Inception.2010.2160p.BluRay.Remux.x265",
                magnet_uri="magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
                info_hash="abc123def456789012345678901234567890abcd",
                tags=ResourceTags(
                    quality="4k",
                    source="Remux",
                    codec="H.265",
                    subtitle="chinese_dual",
                ),
            ),
            NormalizedResource(
                title="Inception.2010.1080p.BluRay.x264",
                magnet_uri="magnet:?xt=urn:btih:abc123def456789012345678901234567890abce",
                info_hash="abc123def456789012345678901234567890abce",
                tags=ResourceTags(
                    quality="1080p",
                    source="BluRay",
                    codec="H.264",
                    subtitle="chinese_simplified",
                ),
            ),
            NormalizedResource(
                title="OtherMovie.2020.720p.BluRay.x264",
                magnet_uri="magnet:?xt=urn:btih:abc123def456789012345678901234567890abcf",
                info_hash="abc123def456789012345678901234567890abcf",
                tags=ResourceTags(
                    quality="720p",
                    source="BluRay",
                    codec="H.264",
                ),
            ),
        ]

    def test_ranking_groups(self):
        """测试分组正确性"""
        primary, possible, rejected = rank_resources(
            self.resources,
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        # Inception 资源应进入 primary 或 possible
        all_resources = primary + possible
        inception_count = sum(
            1 for r in all_resources if "Inception" in r.resource.title
        )
        assert inception_count >= 2

    def test_ranking_order(self):
        """测试排序正确性"""
        primary, possible, rejected = rank_resources(
            self.resources,
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        # 主列表应按综合分降序
        for i in range(len(primary) - 1):
            assert primary[i].score_total >= primary[i + 1].score_total

    def test_empty_resources(self):
        """测试空资源列表"""
        primary, possible, rejected = rank_resources(
            [],
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        assert len(primary) == 0
        assert len(possible) == 0
        assert len(rejected) == 0


class TestRankToDict:
    """测试字典转换"""

    def test_rank_to_dict(self):
        """测试转换为字典"""
        resource = NormalizedResource(
            title="Inception.2010.1080p.BluRay.x264",
            magnet_uri="magnet:?xt=urn:btih:abc123def456789012345678901234567890abcd",
            info_hash="abc123def456789012345678901234567890abcd",
            tags=ResourceTags(
                quality="1080p",
                source="BluRay",
                codec="H.264",
            ),
        )
        ranked = rank_resource(
            resource,
            movie_title="Inception",
            original_title="Inception",
            year=2010,
        )
        result = rank_to_dict(ranked)

        assert "title" in result
        assert "score_total" in result
        assert "score_breakdown" in result
        assert "score_reasons" in result
        assert "match_group" in result
        assert result["title"] == "Inception.2010.1080p.BluRay.x264"
        assert 0 <= result["score_total"] <= 100
