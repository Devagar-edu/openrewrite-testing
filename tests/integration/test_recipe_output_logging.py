"""
Integration tests for Task 5.3: Recipe output and logging.

This test verifies:
- Output generated recipe file path to stdout on success
- Log recipe generation progress to stderr
- Log detected patterns and selected recipes
- Handle file write errors gracefully
"""

import pytest
import subprocess
import os
import tempfile
from pathlib import Path


class TestRecipeOutputAndLogging:
    """Integration tests for recipe output and logging (Task 5.3)."""
    
    def test_recipe_path_output_to_stdout(self):
        """Test that recipe file path is output to stdout on success."""
        # Run analyzer and capture stdout/stderr separately
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml',
                '--output-recipe', 'test-output-recipe.yml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            # Verify success
            assert result.returncode == 0, f"Analyzer failed: {result.stderr}"
            
            # Verify stdout contains only the recipe path
            stdout_lines = [line.strip() for line in result.stdout.strip().split('\n') if line.strip()]
            assert len(stdout_lines) == 1, f"Expected 1 line in stdout, got {len(stdout_lines)}: {stdout_lines}"
            assert stdout_lines[0] == 'test-output-recipe.yml', f"Expected recipe path in stdout, got: {stdout_lines[0]}"
            
            # Verify recipe file was created
            assert os.path.exists('test-output-recipe.yml'), "Recipe file was not created"
        
        finally:
            # Clean up
            if os.path.exists('test-output-recipe.yml'):
                os.unlink('test-output-recipe.yml')
    
    def test_recipe_generation_progress_logged_to_stderr(self):
        """Test that recipe generation progress is logged to stderr."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            assert result.returncode == 0
            
            # Verify stderr contains recipe generation progress
            stderr = result.stderr
            assert 'Starting recipe generation' in stderr
            assert 'Recipe generation complete' in stderr
            assert 'Recipe output path:' in stderr
            assert 'Building recipe structure' in stderr
            assert 'Writing recipe to file' in stderr
        
        finally:
            # Clean up
            if os.path.exists('generated-recipe.yml'):
                os.unlink('generated-recipe.yml')
    
    def test_detected_patterns_logged(self):
        """Test that detected patterns are logged to stderr."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            assert result.returncode == 0
            
            stderr = result.stderr
            
            # Verify detected patterns summary is logged
            assert 'Detected patterns summary:' in stderr
            assert 'Total patterns detected:' in stderr
            assert 'Files scanned:' in stderr
            assert 'Files with patterns:' in stderr
            assert 'Pattern types found:' in stderr
            
            # Verify individual pattern types are logged
            assert 'javax_to_jakarta' in stderr or 'date_to_time_api' in stderr
            
            # Verify pattern counts are logged
            assert 'occurrences' in stderr
        
        finally:
            if os.path.exists('generated-recipe.yml'):
                os.unlink('generated-recipe.yml')
    
    def test_selected_recipes_logged(self):
        """Test that selected recipes are logged to stderr."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            assert result.returncode == 0
            
            stderr = result.stderr
            
            # Verify selected recipes are logged
            assert 'Selected recipes for migration:' in stderr
            assert 'org.openrewrite.java.migrate.UpgradeToJava17' in stderr
            assert 'Added base migration recipe' in stderr
            assert 'Added Java version recipe' in stderr
            
            # Verify pattern-specific recipes are logged
            assert 'Processing pattern-specific recipes' in stderr
        
        finally:
            if os.path.exists('generated-recipe.yml'):
                os.unlink('generated-recipe.yml')
    
    def test_file_write_success_logged(self):
        """Test that successful file write is logged with file size."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml',
                '--output-recipe', 'test-write-success.yml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            assert result.returncode == 0
            
            stderr = result.stderr
            
            # Verify file write success is logged
            assert 'Recipe file written successfully' in stderr
            assert 'bytes' in stderr
            assert 'test-write-success.yml' in stderr
        
        finally:
            if os.path.exists('test-write-success.yml'):
                os.unlink('test-write-success.yml')
    
    def test_dependency_updates_logged(self):
        """Test that dependency updates are logged with reasons."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            assert result.returncode == 0
            
            stderr = result.stderr
            
            # Verify dependency updates are logged
            assert 'Processing' in stderr and 'dependency update' in stderr
            assert 'Added dependency update:' in stderr
            assert 'Reason:' in stderr
        
        finally:
            if os.path.exists('generated-recipe.yml'):
                os.unlink('generated-recipe.yml')
    
    def test_empty_source_directory_handling(self):
        """Test handling of empty source directory with appropriate logging."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/empty-dir',
                '--pom-file', 'test/fixtures/java8-project/pom.xml',
                '--output-recipe', 'test-empty-recipe.yml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            # Should succeed even with empty directory
            assert result.returncode == 0
            
            stderr = result.stderr
            
            # Verify appropriate logging for empty directory
            assert 'Pattern detection complete' in stderr
            assert 'Recipe generation complete' in stderr
            
            # Verify recipe file was still created
            assert os.path.exists('test-empty-recipe.yml')
        
        finally:
            if os.path.exists('test-empty-recipe.yml'):
                os.unlink('test-empty-recipe.yml')
    
    def test_pom_property_updates_logged(self):
        """Test that POM property updates are logged."""
        result = subprocess.run(
            [
                'python', 'scripts/analyze_java_code.py',
                '--target-version', '17',
                '--source-dir', 'test/fixtures/java8-project/src',
                '--pom-file', 'test/fixtures/java8-project/pom.xml'
            ],
            capture_output=True,
            text=True
        )
        
        try:
            assert result.returncode == 0
            
            stderr = result.stderr
            
            # Verify POM property updates are logged
            assert 'Adding POM property update recipes' in stderr
            assert 'Added POM property update: maven.compiler.source' in stderr
            assert 'Added POM property update: maven.compiler.target' in stderr
            assert 'Added POM property update: java.version' in stderr
        
        finally:
            if os.path.exists('generated-recipe.yml'):
                os.unlink('generated-recipe.yml')
