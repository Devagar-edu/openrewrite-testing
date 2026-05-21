#!/usr/bin/env python3
"""
Unit tests for the migration report generator.
"""

import pytest
import sys
from pathlib import Path

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / 'scripts'))

from generate_report import (
    parse_recipe_file,
    extract_target_version,
    parse_openrewrite_log,
    parse_build_log,
    generate_markdown_report
)


class TestParseRecipeFile:
    """Tests for recipe file parsing."""
    
    def test_parse_valid_recipe(self):
        """Test parsing a valid recipe file."""
        recipe_path = 'test/fixtures/test-recipe.yml'
        recipe_info = parse_recipe_file(recipe_path)
        
        assert recipe_info['name'] == 'com.pipeline.JavaUpgradeRecipe'
        assert recipe_info['display_name'] == 'Java 8 to 17 Upgrade'
        assert recipe_info['recipe_count'] == 5
        assert len(recipe_info['recipe_list']) == 5


class TestExtractTargetVersion:
    """Tests for target version extraction."""
    
    def test_extract_from_display_name(self):
        """Test extracting target version from recipe display name."""
        recipe_info = {
            'display_name': 'Java 8 to 17 Upgrade',
            'recipe_list': []
        }
        
        class Args:
            target_version = None
        
        version = extract_target_version(recipe_info, Args())
        assert version == '17'
    
    def test_extract_from_recipe_list(self):
        """Test extracting target version from recipe list."""
        recipe_info = {
            'display_name': 'Unknown',
            'recipe_list': [
                'org.openrewrite.java.migrate.UpgradeToJava17',
                {'recipe': 'org.openrewrite.java.migrate.JavaVersion17'}
            ]
        }
        
        class Args:
            target_version = None
        
        version = extract_target_version(recipe_info, Args())
        assert version == '17'
    
    def test_explicit_argument_takes_precedence(self):
        """Test that explicit argument overrides extraction."""
        recipe_info = {
            'display_name': 'Java 8 to 17 Upgrade',
            'recipe_list': []
        }
        
        class Args:
            target_version = '21'
        
        version = extract_target_version(recipe_info, Args())
        assert version == '21'


class TestParseBuildLog:
    """Tests for build log parsing."""
    
    def test_parse_successful_build(self):
        """Test parsing a successful build log."""
        log_path = 'test/fixtures/test-build-success.log'
        build_info = parse_build_log(log_path, 'success')
        
        assert build_info['status'] == 'success'
        assert build_info['duration'] == '3.456 s'
        assert build_info['error_count'] == 0
        assert len(build_info['errors']) == 0
    
    def test_parse_failed_build(self):
        """Test parsing a failed build log."""
        log_path = 'test/fixtures/test-build-failed.log'
        build_info = parse_build_log(log_path, 'failed')
        
        assert build_info['status'] == 'failed'
        assert build_info['duration'] == '2.123 s'
        assert build_info['error_count'] == 2
        assert len(build_info['errors']) > 0


class TestGenerateMarkdownReport:
    """Tests for Markdown report generation."""
    
    def test_generate_success_report(self):
        """Test generating a report for successful migration."""
        recipe_info = {
            'name': 'com.pipeline.JavaUpgradeRecipe',
            'display_name': 'Java 8 to 17 Upgrade',
            'description': 'Test recipe',
            'recipe_list': ['org.openrewrite.java.migrate.UpgradeToJava17'],
            'recipe_count': 1
        }
        
        openrewrite_stats = {
            'files_modified': 5,
            'transformations': [
                {'recipe': 'UpgradeToJava17', 'count': 10}
            ],
            'errors': []
        }
        
        build_info = {
            'status': 'success',
            'duration': '3.456 s',
            'errors': [],
            'error_count': 0
        }
        
        class Args:
            recipe = 'test-recipe.yml'
            build_log = 'build.log'
            openrewrite_log = 'openrewrite.log'
            output = 'report.md'
        
        report = generate_markdown_report(
            recipe_info,
            openrewrite_stats,
            build_info,
            '8',
            '17',
            Args()
        )
        
        # Verify report structure
        assert '# Java Upgrade Migration Report' in report
        assert '## Summary' in report
        assert 'Java 8' in report
        assert 'Java 17' in report
        assert '✓ Success' in report
        assert '## Files Modified' in report
        assert '## Transformations Applied' in report
        assert '## Build Validation' in report
        assert '## Artifacts' in report
    
    def test_generate_failed_report(self):
        """Test generating a report for failed migration."""
        recipe_info = {
            'name': 'com.pipeline.JavaUpgradeRecipe',
            'display_name': 'Java 8 to 17 Upgrade',
            'description': 'Test recipe',
            'recipe_list': ['org.openrewrite.java.migrate.UpgradeToJava17'],
            'recipe_count': 1
        }
        
        openrewrite_stats = {
            'files_modified': 5,
            'transformations': [],
            'errors': []
        }
        
        build_info = {
            'status': 'failed',
            'duration': '2.123 s',
            'errors': [
                'File.java:[10,5] cannot find symbol',
                'File.java:[20,10] incompatible types'
            ],
            'error_count': 2
        }
        
        class Args:
            recipe = 'test-recipe.yml'
            build_log = 'build.log'
            openrewrite_log = 'openrewrite.log'
            output = 'report.md'
        
        report = generate_markdown_report(
            recipe_info,
            openrewrite_stats,
            build_info,
            '8',
            '17',
            Args()
        )
        
        # Verify report structure
        assert '# Java Upgrade Migration Report' in report
        assert '✗ Failed' in report
        assert 'FAILED' in report
        assert '**Compilation Errors**: 2' in report
        assert '### Error Details' in report
        assert 'cannot find symbol' in report


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
