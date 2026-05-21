#!/usr/bin/env python3
"""
Unit tests for idempotency and safety features.

Tests cover:
- Idempotency checks (Requirements 10.1, 10.2, 10.3, 10.4)
- Safety constraints (Requirements 3.7, 10.5)
"""

import pytest
import sys
import os
import tempfile
import subprocess
from pathlib import Path

# Add scripts directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../scripts'))

from analyze_java_code import validate_path_safety, check_idempotency
from pattern_detector import PatternDetectionResult, DetectedPattern
from pom_analyzer import POMAnalysisResult


class TestPathSafety:
    """Test path safety validation (Requirement 3.7, 10.5)"""
    
    def test_safe_path_within_repo(self):
        """Test that paths within repository are validated as safe"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a subdirectory
            subdir = os.path.join(tmpdir, "src", "main", "java")
            os.makedirs(subdir, exist_ok=True)
            
            # Validate path within repo
            is_safe, error_msg, resolved = validate_path_safety(subdir, tmpdir)
            
            assert is_safe is True
            assert error_msg == ""
            assert resolved is not None
    
    def test_path_escape_with_parent_references(self):
        """Test that paths with ../ are rejected"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Try to escape with ../
            dangerous_path = os.path.join(tmpdir, "src", "..", "..", "etc", "passwd")
            
            is_safe, error_msg, resolved = validate_path_safety(dangerous_path, tmpdir)
            
            assert is_safe is False
            assert "escapes repository root" in error_msg.lower()
    
    def test_absolute_path_outside_repo(self):
        """Test that absolute paths outside repo are rejected"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Try to use absolute path outside repo
            outside_path = "/etc/passwd"
            
            is_safe, error_msg, resolved = validate_path_safety(outside_path, tmpdir)
            
            assert is_safe is False
            assert "escapes repository root" in error_msg.lower()
    
    def test_relative_path_within_repo(self):
        """Test that relative paths within repo are safe"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create subdirectory
            subdir_name = "src/main/java"
            subdir = os.path.join(tmpdir, subdir_name)
            os.makedirs(subdir, exist_ok=True)
            
            # Validate relative path (using full path for validation)
            is_safe, error_msg, resolved = validate_path_safety(subdir, tmpdir)
            
            assert is_safe is True
            assert error_msg == ""


class TestIdempotency:
    """Test idempotency checks (Requirements 10.1, 10.2, 10.3, 10.4)"""
    
    def test_already_upgraded_no_patterns(self):
        """Test detection when code is already at target version"""
        # Mock args
        class Args:
            target_version = "17"
        
        args = Args()
        
        # POM already at Java 17
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="17",
            pom_path="pom.xml"
        )
        
        # No patterns detected
        detection_result = PatternDetectionResult(
            patterns=[],
            files_scanned=10,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        is_upgraded, reason = check_idempotency(args, pom_result, detection_result)
        
        assert is_upgraded is True
        assert "already at Java 17" in reason
        assert "no migration patterns" in reason.lower()
    
    def test_needs_upgrade_pom_old_version(self):
        """Test detection when POM has old Java version"""
        class Args:
            target_version = "17"
        
        args = Args()
        
        # POM at Java 8
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="8",
            pom_path="pom.xml"
        )
        
        # No patterns detected
        detection_result = PatternDetectionResult(
            patterns=[],
            files_scanned=10,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        is_upgraded, reason = check_idempotency(args, pom_result, detection_result)
        
        assert is_upgraded is False
        assert "upgrade needed" in reason.lower()
    
    def test_needs_upgrade_patterns_detected(self):
        """Test detection when migration patterns are found"""
        class Args:
            target_version = "17"
        
        args = Args()
        
        # POM at Java 17
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="17",
            pom_path="pom.xml"
        )
        
        # Patterns detected (code not fully migrated)
        detection_result = PatternDetectionResult(
            patterns=[
                DetectedPattern(
                    pattern_type="javax_to_jakarta",
                    file_path="Test.java",
                    line_number=1,
                    matched_text="import javax.xml.bind.JAXBContext;",
                    description="javax import"
                )
            ],
            files_scanned=10,
            files_with_patterns=1,
            pattern_types_found={"javax_to_jakarta"}
        )
        
        is_upgraded, reason = check_idempotency(args, pom_result, detection_result)
        
        assert is_upgraded is False
        assert "patterns detected" in reason.lower()
    
    def test_version_normalization(self):
        """Test that version strings like '1.8' are normalized to '8'"""
        class Args:
            target_version = "17"
        
        args = Args()
        
        # POM with old-style version "1.8"
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="1.8",
            pom_path="pom.xml"
        )
        
        detection_result = PatternDetectionResult(
            patterns=[],
            files_scanned=10,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        is_upgraded, reason = check_idempotency(args, pom_result, detection_result)
        
        assert is_upgraded is False
        assert "upgrade needed" in reason.lower()


class TestCLIIntegration:
    """Integration tests for CLI with idempotency and safety"""
    
    def test_cli_already_upgraded_project(self):
        """Test CLI with already-upgraded project (Requirement 10.4)"""
        # Get absolute paths
        script_path = os.path.abspath("scripts/analyze_java_code.py")
        source_dir = os.path.abspath("test/fixtures/already-java17/src/main/java")
        pom_file = os.path.abspath("test/fixtures/already-java17/pom.xml")
        output_recipe = os.path.abspath("test-recipe-idempotent.yml")
        
        result = subprocess.run(
            [
                sys.executable,
                script_path,
                "--target-version", "17",
                "--source-dir", source_dir,
                "--pom-file", pom_file,
                "--output-recipe", output_recipe
            ],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, f"Script failed: {result.stderr}"
        assert "no changes needed" in result.stderr.lower()
        
        # Verify no-op recipe was created
        assert os.path.exists(output_recipe)
        with open(output_recipe, "r") as f:
            content = f.read()
            assert "No changes needed" in content
        
        # Cleanup
        if os.path.exists(output_recipe):
            os.remove(output_recipe)
    
    def test_cli_path_escape_attempt(self):
        """Test CLI rejects paths that escape repository (Requirement 3.7, 10.5)"""
        script_path = os.path.abspath("scripts/analyze_java_code.py")
        pom_file = os.path.abspath("test/fixtures/java8-project/pom.xml")
        
        result = subprocess.run(
            [
                sys.executable,
                script_path,
                "--target-version", "17",
                "--source-dir", "../../../etc",
                "--pom-file", pom_file
            ],
            capture_output=True,
            text=True
        )
        
        assert result.returncode != 0
        assert "escapes repository root" in result.stderr.lower()
    
    def test_cli_needs_upgrade(self):
        """Test CLI with project needing upgrade"""
        script_path = os.path.abspath("scripts/analyze_java_code.py")
        source_dir = os.path.abspath("test/fixtures/java8-project/src/main/java")
        pom_file = os.path.abspath("test/fixtures/java8-project/pom.xml")
        output_recipe = os.path.abspath("test-recipe-upgrade.yml")
        
        result = subprocess.run(
            [
                sys.executable,
                script_path,
                "--target-version", "17",
                "--source-dir", source_dir,
                "--pom-file", pom_file,
                "--output-recipe", output_recipe
            ],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, f"Script failed: {result.stderr}"
        assert "no changes needed" not in result.stderr.lower()
        
        # Verify recipe was created with actual content
        assert os.path.exists(output_recipe)
        with open(output_recipe, "r") as f:
            content = f.read()
            assert "No changes needed" not in content
            # Should contain actual OpenRewrite recipes
            assert "type: specs.openrewrite.org" in content or "recipeList" in content
        
        # Cleanup
        if os.path.exists(output_recipe):
            os.remove(output_recipe)


class TestPatternDetectorSafety:
    """Test pattern detector safety constraints"""
    
    def test_pattern_detector_stays_in_source_dir(self):
        """Test that pattern detector only scans within source directory"""
        from pattern_detector import JavaPatternDetector
        
        detector = JavaPatternDetector()
        
        # Scan the test fixture using absolute path
        source_dir = os.path.abspath("test/fixtures/java8-project/src/main/java")
        result = detector.scan_directory(source_dir)
        
        # Verify files were scanned
        assert result.files_scanned > 0
        
        # Verify all detected patterns are within the source directory
        source_dir_normalized = os.path.normpath(source_dir)
        for pattern in result.patterns:
            pattern_path_normalized = os.path.normpath(pattern.file_path)
            assert source_dir_normalized in pattern_path_normalized
