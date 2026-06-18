# 搜索关键词生成服务测试

import pytest

from app.services.search_query_service import (
    MovieCandidate,
    generate_keywords,
)


class TestGenerateKeywords:
    """测试关键词生成"""

    def test_basic_english_title(self):
        """测试基本英文标题"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        assert "Inception 2010" in keywords
        assert "Inception" in keywords
        assert len(keywords) <= 6

    def test_chinese_title(self):
        """测试中文标题"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            localized_title="盗梦空间",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        assert "Inception 2010" in keywords
        assert "Inception" in keywords
        assert "盗梦空间 2010" in keywords
        assert "盗梦空间" in keywords

    def test_chinese_only_title(self):
        """测试纯中文标题"""
        candidate = MovieCandidate(
            tmdb_id=12345,
            title="英雄",
            original_title="英雄",
            year=2002,
        )
        keywords = generate_keywords(candidate)
        assert "英雄 2002" in keywords
        assert "英雄" in keywords

    def test_no_year(self):
        """测试无年份"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
        )
        keywords = generate_keywords(candidate)
        assert "Inception" in keywords
        assert "2010" not in " ".join(keywords)

    def test_with_alternative_titles(self):
        """测试带别名"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            year=2010,
            alternative_titles=["盗梦空间", "全面启动"],
        )
        keywords = generate_keywords(candidate)
        assert "Inception 2010" in keywords
        assert "盗梦空间 2010" in keywords
        assert "全面启动 2010" in keywords

    def test_deduplication(self):
        """测试去重"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            localized_title="Inception",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        # 标准化后应该去重
        assert keywords.count("Inception 2010") == 1

    def test_max_keywords_limit(self):
        """测试最大关键词数量限制"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            year=2010,
            alternative_titles=["Title1", "Title2", "Title3", "Title4", "Title5"],
        )
        keywords = generate_keywords(candidate, max_keywords=4)
        assert len(keywords) <= 4

    def test_special_characters_in_title(self):
        """测试标题中的特殊字符"""
        candidate = MovieCandidate(
            tmdb_id=12345,
            title="Mission: Impossible - Fallout",
            original_title="Mission: Impossible - Fallout",
            year=2018,
        )
        keywords = generate_keywords(candidate)
        # 特殊字符应被清理
        assert any("Mission" in k for k in keywords)

    def test_empty_title(self):
        """测试空标题"""
        candidate = MovieCandidate(
            tmdb_id=12345,
            title="",
            original_title="",
        )
        keywords = generate_keywords(candidate)
        assert len(keywords) == 0

    def test_whitespace_in_title(self):
        """测试标题中的多余空格"""
        candidate = MovieCandidate(
            tmdb_id=12345,
            title="  Inception  ",
            original_title="  Inception  ",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        assert "Inception 2010" in keywords

    def test_same_title_and_original(self):
        """测试 title 和 original_title 相同"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        # 不应有重复的标题
        assert keywords.count("Inception 2010") == 1
        assert keywords.count("Inception") == 1

    def test_dune_example(self):
        """测试《沙丘》示例"""
        candidate = MovieCandidate(
            tmdb_id=438631,
            title="Dune",
            original_title="Dune",
            localized_title="沙丘",
            year=2021,
            alternative_titles=["沙丘 Part One"],
        )
        keywords = generate_keywords(candidate)
        assert "Dune 2021" in keywords
        assert "Dune" in keywords
        assert "沙丘 2021" in keywords

    def test_spirited_away_example(self):
        """测试《千与千寻》示例"""
        candidate = MovieCandidate(
            tmdb_id=129,
            title="Spirited Away",
            original_title="千と千尋の神隠し",
            localized_title="千与千寻",
            year=2001,
            alternative_titles=["千と千尋の神隠し"],
        )
        keywords = generate_keywords(candidate)
        assert "千と千尋の神隠し 2001" in keywords
        assert "千与千寻 2001" in keywords
        assert "Spirited Away 2001" in keywords

    def test_hero_example(self):
        """测试《英雄》示例（短标题，容易混淆）"""
        candidate = MovieCandidate(
            tmdb_id=10865,
            title="Hero",
            original_title="英雄",
            year=2002,
        )
        keywords = generate_keywords(candidate)
        assert "英雄 2002" in keywords
        assert "英雄" in keywords
        assert "Hero 2002" in keywords

    def test_priority_order(self):
        """测试关键词优先级顺序"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            localized_title="盗梦空间",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        # original_title 应该排在前面
        assert keywords[0] == "Inception 2010"
        assert keywords[1] == "Inception"

    def test_year_only_in_first_keyword(self):
        """测试年份只在第一个关键词中出现"""
        candidate = MovieCandidate(
            tmdb_id=27205,
            title="Inception",
            original_title="Inception",
            localized_title="盗梦空间",
            year=2010,
        )
        keywords = generate_keywords(candidate)
        # 检查带年份的关键词在不带年份的之前
        inception_2010_idx = keywords.index("Inception 2010")
        inception_idx = keywords.index("Inception")
        assert inception_2010_idx < inception_idx
