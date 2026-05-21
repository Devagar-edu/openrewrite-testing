"""
Unit tests for the recipe generator module.
"""

import pytest
import tempfile
import os
import sys
from pathlib import Path
from unittest.mock import Mock

# Add scripts directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'scripts'))

from recipe_generator import RecipeGenerator, generate_recipe
from pattern_detector import PatternDetectionResult, DetectedPattern
from pom_analyzer import POMAnalysisResult, DependencyUpdate


class TestRecipeGenerator:
    """Test cases for RecipeGenerator class."""
    
    def test_recipe_generator_initialization_java17(self):
        """Test recipe generator initializes correctly for Java 17."""
        generator = RecipeGenerator(target_version=17)
        assert generator.target_version == 17
    
    def test_recipe_generator_initialization_java21(self):
        """Test recipe generator initializes correctly for Java 21."""
        generator = RecipeGenerator(target_version=21)
        assert generator.target_version == 21
    
    def test_recipe_generator_invalid_version(self):
        """Test recipe generator rejects invalid target version."""
        with pytest.raises(ValueError, match="Unsupported target version"):
            RecipeGenerator(target_version=11)
    
    def test_generate_recipe_creates_file(self):
        """Test that generate_recipe creates a recipe file."""
        # Create test data
        pattern_result = PatternDetectionResult(
            patterns=[],
            files_scanned=5,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="8",
            pom_path="test/pom.xml"
        )
        
        # Generate recipe to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            temp_path = f.name
        
        try:
            generator = RecipeGenerator(target_version=17)
            result = generator.generate_recipe(pattern_result, pom_result, temp_path)
            
            # Verify result
            assert result.recipe_path == temp_path
            assert result.recipe_count > 0
            assert len(result.recipes_included) == result.recipe_count
            
            # Verify file exists
            assert os.path.exists(temp_path)
            
            # Verify file content
            with open(temp_path, 'r') as f:
                content = f.read()
                assert 'type: specs.openrewrite.org/v1beta/recipe' in content
                assert 'name: com.pipeline.JavaUpgradeRecipe' in content
                assert 'org.openrewrite.java.migrate.UpgradeToJava17' in content
        
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_generate_recipe_with_patterns(self):
        """Test recipe generation includes pattern-specific recipes."""
        # Create test data with javax pattern
        pattern_result = PatternDetectionResult(
            patterns=[
                DetectedPattern(
                    pattern_type="javax_to_jakarta",
                    file_path="test.java",
                    line_number=1,
                    matched_text="import javax.xml.bind.JAXBContext;",
                    description="Test pattern"
                )
            ],
            files_scanned=1,
            files_with_patterns=1,
            pattern_types_found={"javax_to_jakarta"}
        )
        
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="8",
            pom_path="test/pom.xml"
        )
        
        # Generate recipe to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            temp_path = f.name
        
        try:
            generator = RecipeGenerator(target_version=17)
            result = generator.generate_recipe(pattern_result, pom_result, temp_path)
            
            # Verify javax-specific recipes are included
            assert 'org.openrewrite.java.migrate.javax.AddJaxbDependencies' in result.recipes_included
            assert 'org.openrewrite.java.migrate.javax.AddJaxwsDependencies' in result.recipes_included
        
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_generate_recipe_with_dependency_updates(self):
        """Test recipe generation includes dependency update recipes."""
        # Create test data with dependency updates
        pattern_result = PatternDetectionResult(
            patterns=[],
            files_scanned=1,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        pom_result = POMAnalysisResult(
            dependencies=[
                DependencyUpdate(
                    group_id="javax.xml.bind",
                    artifact_id="jaxb-api",
                    current_version="2.2.11",
                    target_version="2.3.1",
                    reason="JAXB removed from JDK"
                )
            ],
            current_java_version="8",
            pom_path="test/pom.xml"
        )
        
        # Generate recipe to temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            temp_path = f.name
        
        try:
            generator = RecipeGenerator(target_version=17)
            result = generator.generate_recipe(pattern_result, pom_result, temp_path)
            
            # Verify dependency update recipe is included
            assert 'org.openrewrite.maven.ChangeDependencyVersion' in result.recipes_included
            
            # Verify file content includes dependency details
            with open(temp_path, 'r') as f:
                content = f.read()
                assert 'javax.xml.bind' in content
                assert 'jaxb-api' in content
                assert '2.3.1' in content
        
        finally:
            # Clean up
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_generate_recipe_output_to_stdout(self, capsys):
        """Test that recipe path is output to stdout (via analyze_java_code.py)."""
        # This is tested at the integration level in analyze_java_code.py
        # The recipe_generator module itself doesn't write to stdout
        pass
    
    def test_file_write_error_handling(self):
        """Test that file write errors are handled gracefully."""
        pattern_result = PatternDetectionResult(
            patterns=[],
            files_scanned=0,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="8",
            pom_path="test/pom.xml"
        )
        
        generator = RecipeGenerator(target_version=17)
        
        # Try to write to an invalid path (empty string should cause an error)
        # Note: On some systems this might actually work, so we use a more reliable test
        # We'll test with a path that has invalid characters
        invalid_path = "\0invalid\0path.yml"  # Null characters are invalid in file paths
        
        with pytest.raises(Exception):
            generator.generate_recipe(pattern_result, pom_result, invalid_path)


class TestConvenienceFunction:
    """Test cases for the convenience function."""
    
    def test_generate_recipe_convenience_function(self):
        """Test the generate_recipe convenience function."""
        pattern_result = PatternDetectionResult(
            patterns=[],
            files_scanned=1,
            files_with_patterns=0,
            pattern_types_found=set()
        )
        
        pom_result = POMAnalysisResult(
            dependencies=[],
            current_java_version="8",
            pom_path="test/pom.xml"
        )
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            temp_path = f.name
        
        try:
            result = generate_recipe(
                pattern_result=pattern_result,
                pom_result=pom_result,
                target_version=17,
                output_path=temp_path
            )
            
            assert result.recipe_path == temp_path
            assert result.recipe_count > 0
            assert os.path.exists(temp_path)
        
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
