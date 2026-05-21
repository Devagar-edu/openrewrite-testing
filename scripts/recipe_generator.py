#!/usr/bin/env python3
"""
OpenRewrite Recipe Generation Module

This module generates OpenRewrite recipe YAML files based on pattern detection
and POM analysis results.
"""

import yaml
from pathlib import Path
from typing import List, Dict, Any
import logging
from dataclasses import dataclass

from pattern_detector import PatternDetectionResult
from pom_analyzer import POMAnalysisResult

logger = logging.getLogger(__name__)


@dataclass
class RecipeGenerationResult:
    """Result of recipe generation."""
    recipe_path: str
    recipes_included: List[str]
    recipe_count: int


class RecipeGenerator:
    """Generates OpenRewrite recipe YAML files."""
    
    # Base migration recipes
    BASE_RECIPES = {
        17: "org.openrewrite.java.migrate.UpgradeToJava17",
        21: "org.openrewrite.java.migrate.UpgradeToJava21"
    }
    
    # Pattern-specific recipes
    PATTERN_RECIPES = {
        "javax_to_jakarta": [
            "org.openrewrite.java.migrate.javax.AddJaxbDependencies",
            "org.openrewrite.java.migrate.javax.AddJaxwsDependencies",
        ],
        "date_to_time_api": [
            # OpenRewrite has recipes for migrating Date to java.time
            # These would be included in the base migration recipe
        ],
        "deprecated_collections": [
            # These are typically handled by the base migration recipe
        ],
        "deprecated_security": [
            # These are typically handled by the base migration recipe
        ]
    }
    
    def __init__(self, target_version: int):
        """
        Initialize the recipe generator.
        
        Args:
            target_version: Target Java version (17 or 21)
        """
        self.target_version = target_version
        self.logger = logging.getLogger(__name__)
        
        if target_version not in [17, 21]:
            raise ValueError(f"Unsupported target version: {target_version}")
    
    def generate_recipe(
        self,
        pattern_result: PatternDetectionResult,
        pom_result: POMAnalysisResult,
        output_path: str
    ) -> RecipeGenerationResult:
        """
        Generate an OpenRewrite recipe YAML file.
        
        Args:
            pattern_result: Result from pattern detection
            pom_result: Result from POM analysis
            output_path: Path where the recipe YAML should be written
            
        Returns:
            RecipeGenerationResult containing generation details
        """
        self.logger.info(f"Starting recipe generation for Java {self.target_version} upgrade")
        self.logger.info(f"Recipe output path: {output_path}")
        
        # Log detected patterns summary
        self.logger.info(f"Detected patterns summary:")
        self.logger.info(f"  - Total patterns detected: {len(pattern_result.patterns)}")
        self.logger.info(f"  - Files scanned: {pattern_result.files_scanned}")
        self.logger.info(f"  - Files with patterns: {pattern_result.files_with_patterns}")
        self.logger.info(f"  - Pattern types found: {', '.join(pattern_result.pattern_types_found) if pattern_result.pattern_types_found else 'none'}")
        
        # Log each pattern type detected
        for pattern_type in pattern_result.pattern_types_found:
            pattern_count = sum(1 for p in pattern_result.patterns if p.pattern_type == pattern_type)
            self.logger.info(f"  - {pattern_type}: {pattern_count} occurrences")
        
        # Build recipe structure
        self.logger.info("Building recipe structure...")
        recipe = self._build_recipe_structure(pattern_result, pom_result)
        
        # Write recipe to file
        self.logger.info(f"Writing recipe to file: {output_path}")
        self._write_recipe_file(recipe, output_path)
        
        # Extract recipe names for result
        recipe_names = [r if isinstance(r, str) else r.get('recipe', 'unknown') 
                       for r in recipe['recipeList']]
        
        # Log selected recipes summary
        self.logger.info("Selected recipes for migration:")
        for recipe_name in recipe_names:
            self.logger.info(f"  - {recipe_name}")
        
        self.logger.info(
            f"Recipe generation complete: {len(recipe_names)} recipes included in {output_path}"
        )
        
        return RecipeGenerationResult(
            recipe_path=output_path,
            recipes_included=recipe_names,
            recipe_count=len(recipe_names)
        )
    
    def _build_recipe_structure(
        self,
        pattern_result: PatternDetectionResult,
        pom_result: POMAnalysisResult
    ) -> Dict[str, Any]:
        """
        Build the OpenRewrite recipe YAML structure.
        
        Args:
            pattern_result: Result from pattern detection
            pom_result: Result from POM analysis
            
        Returns:
            Dictionary representing the recipe YAML structure
        """
        recipe_list = []
        
        # Always include base migration recipe
        base_recipe = self.BASE_RECIPES[self.target_version]
        recipe_list.append(base_recipe)
        self.logger.info(f"Added base migration recipe: {base_recipe}")
        
        # Add Java version configuration recipe
        recipe_list.append({
            'recipe': f'org.openrewrite.java.migrate.JavaVersion{self.target_version}',
            'options': {
                'version': self.target_version
            }
        })
        self.logger.info(f"Added Java version recipe: JavaVersion{self.target_version}")
        
        # Add pattern-specific recipes
        self.logger.info("Processing pattern-specific recipes...")
        for pattern_type in pattern_result.pattern_types_found:
            if pattern_type in self.PATTERN_RECIPES:
                pattern_recipes = self.PATTERN_RECIPES[pattern_type]
                self.logger.info(f"Pattern '{pattern_type}' detected, adding {len(pattern_recipes)} recipe(s)")
                for pattern_recipe in pattern_recipes:
                    if pattern_recipe and pattern_recipe not in recipe_list:
                        recipe_list.append(pattern_recipe)
                        self.logger.info(
                            f"  Added recipe for pattern '{pattern_type}': {pattern_recipe}"
                        )
            else:
                self.logger.info(
                    f"Pattern '{pattern_type}' detected but no specific recipes configured "
                    f"(will be handled by base migration recipe)"
                )
        
        # Add dependency update recipes
        if pom_result.dependencies:
            self.logger.info(
                f"Processing {len(pom_result.dependencies)} dependency update(s)..."
            )
            for dep_update in pom_result.dependencies:
                # Add recipe to update dependency version
                recipe_list.append({
                    'recipe': 'org.openrewrite.maven.ChangeDependencyVersion',
                    'options': {
                        'groupId': dep_update.group_id,
                        'artifactId': dep_update.artifact_id,
                        'newVersion': dep_update.target_version
                    }
                })
                self.logger.info(
                    f"  Added dependency update: {dep_update.group_id}:{dep_update.artifact_id} "
                    f"{dep_update.current_version} -> {dep_update.target_version} "
                    f"(Reason: {dep_update.reason})"
                )
        else:
            self.logger.info("No dependency updates required")
        
        # Add POM property update recipes for Java version
        self.logger.info("Adding POM property update recipes...")
        self._add_pom_property_updates(recipe_list, pom_result)
        
        # Build complete recipe structure
        recipe = {
            'type': 'specs.openrewrite.org/v1beta/recipe',
            'name': 'com.pipeline.JavaUpgradeRecipe',
            'displayName': f'Java {pom_result.current_java_version or "8"} to {self.target_version} Upgrade',
            'description': f'Automated migration recipe generated for Java {self.target_version} upgrade.',
            'recipeList': recipe_list
        }
        
        self.logger.info(f"Recipe structure built with {len(recipe_list)} total recipes")
        
        return recipe
    
    def _add_pom_property_updates(
        self,
        recipe_list: List[Any],
        pom_result: POMAnalysisResult
    ) -> None:
        """
        Add POM property update recipes for Java version.
        
        Args:
            recipe_list: List to append recipes to
            pom_result: Result from POM analysis
        """
        # Update maven.compiler.source
        recipe_list.append({
            'recipe': 'org.openrewrite.maven.ChangePropertyValue',
            'options': {
                'key': 'maven.compiler.source',
                'newValue': str(self.target_version)
            }
        })
        self.logger.info(
            f"Added POM property update: maven.compiler.source -> {self.target_version}"
        )
        
        # Update maven.compiler.target
        recipe_list.append({
            'recipe': 'org.openrewrite.maven.ChangePropertyValue',
            'options': {
                'key': 'maven.compiler.target',
                'newValue': str(self.target_version)
            }
        })
        self.logger.info(
            f"Added POM property update: maven.compiler.target -> {self.target_version}"
        )
        
        # Update java.version if it exists in the POM
        # Note: We add this unconditionally; OpenRewrite will only apply it if the property exists
        recipe_list.append({
            'recipe': 'org.openrewrite.maven.ChangePropertyValue',
            'options': {
                'key': 'java.version',
                'newValue': str(self.target_version)
            }
        })
        self.logger.info(
            f"Added POM property update: java.version -> {self.target_version}"
        )
    
    def _write_recipe_file(self, recipe: Dict[str, Any], output_path: str) -> None:
        """
        Write the recipe to a YAML file with comprehensive error handling.
        
        Args:
            recipe: Recipe dictionary to write
            output_path: Path where the YAML file should be written
            
        Raises:
            PermissionError: If the file cannot be written due to permissions
            OSError: If there's a file system error
            Exception: For other unexpected errors
        """
        self.logger.info(f"Preparing to write recipe file: {output_path}")
        
        try:
            output_file = Path(output_path)
            
            # Log parent directory creation if needed
            if not output_file.parent.exists():
                self.logger.info(f"Creating parent directory: {output_file.parent}")
            
            # Ensure parent directory exists
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Write YAML with proper formatting
            self.logger.info(f"Writing YAML content to {output_path}")
            with open(output_file, 'w', encoding='utf-8') as f:
                # Write YAML document separator
                f.write('---\n')
                # Write recipe content
                yaml.dump(
                    recipe,
                    f,
                    default_flow_style=False,
                    sort_keys=False,
                    allow_unicode=True
                )
            
            # Verify file was written
            if output_file.exists():
                file_size = output_file.stat().st_size
                self.logger.info(
                    f"Recipe file written successfully: {output_path} ({file_size} bytes)"
                )
            else:
                self.logger.error(f"Recipe file was not created: {output_path}")
                raise IOError(f"Failed to create recipe file: {output_path}")
            
        except PermissionError as e:
            error_msg = (
                f"Permission denied writing recipe file '{output_path}'. "
                f"Please check file permissions and ensure the directory is writable. "
                f"Error: {e}"
            )
            self.logger.error(error_msg)
            raise PermissionError(error_msg) from e
            
        except OSError as e:
            error_msg = (
                f"File system error writing recipe file '{output_path}'. "
                f"Please check disk space and path validity. "
                f"Error: {e}"
            )
            self.logger.error(error_msg)
            raise OSError(error_msg) from e
            
        except Exception as e:
            error_msg = (
                f"Unexpected error writing recipe file '{output_path}': {e}. "
                f"Error type: {type(e).__name__}"
            )
            self.logger.error(error_msg)
            raise Exception(error_msg) from e


def generate_recipe(
    pattern_result: PatternDetectionResult,
    pom_result: POMAnalysisResult,
    target_version: int,
    output_path: str
) -> RecipeGenerationResult:
    """
    Convenience function to generate an OpenRewrite recipe.
    
    Args:
        pattern_result: Result from pattern detection
        pom_result: Result from POM analysis
        target_version: Target Java version (17 or 21)
        output_path: Path where the recipe YAML should be written
        
    Returns:
        RecipeGenerationResult containing generation details
    """
    generator = RecipeGenerator(target_version)
    return generator.generate_recipe(pattern_result, pom_result, output_path)
