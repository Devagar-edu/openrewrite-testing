#!/usr/bin/env python3
"""
Java Code Analyzer for OpenRewrite Recipe Generation

This script analyzes Java source code to identify patterns requiring migration
and generates OpenRewrite recipe files for Java version upgrades.

Exit Codes:
    0: Success - recipe generated
    1: Invalid arguments
    2: Source directory error (not found or inaccessible)
    3: POM file error (not found or invalid)
    4: Analysis error (file read failure or other analysis issues)
"""

import argparse
import sys
import os
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)


def validate_path_safety(path_str: str, base_dir: str = None) -> tuple:
    """
    Validate that a path is safe and doesn't escape the repository root.
    
    This implements safety constraints by ensuring:
    1. Path doesn't contain directory traversal sequences (../)
    2. Path doesn't escape the repository root
    3. Path is within the expected base directory
    
    Args:
        path_str: Path string to validate
        base_dir: Optional base directory to restrict paths to (defaults to current working directory)
        
    Returns:
        tuple: (is_safe: bool, error_message: str, resolved_path: Path or None)
    """
    logger = logging.getLogger(__name__)
    
    if base_dir is None:
        base_dir = os.getcwd()
    
    try:
        # Resolve the base directory to absolute path
        base_path = Path(base_dir).resolve()
        
        # Resolve the target path to absolute path
        target_path = Path(path_str).resolve()
        
        # Check if target path is within base directory
        try:
            # This will raise ValueError if target_path is not relative to base_path
            relative = target_path.relative_to(base_path)
            
            # Additional check: ensure no parent directory references in the relative path
            if '..' in relative.parts:
                error_msg = (
                    f"Path contains directory traversal: '{path_str}'. "
                    f"Paths must not escape the repository root."
                )
                logger.error(error_msg)
                return False, error_msg, None
            
            logger.info(f"Path safety validated: '{path_str}' is within repository root")
            return True, "", target_path
            
        except ValueError:
            error_msg = (
                f"Path escapes repository root: '{path_str}'. "
                f"All paths must be within the repository directory. "
                f"Repository root: '{base_path}'"
            )
            logger.error(error_msg)
            return False, error_msg, None
            
    except Exception as e:
        error_msg = f"Error validating path safety: {e}"
        logger.error(error_msg)
        return False, error_msg, None


def parse_arguments():
    """
    Parse command-line arguments for the analyzer.
    
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description='Analyze Java code and generate OpenRewrite migration recipes',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --target-version 17 --source-dir src/main/java --pom-file pom.xml
  %(prog)s --target-version 21 --source-dir src --pom-file pom.xml --output-recipe custom-recipe.yml

Exit Codes:
  0: Success - recipe generated
  1: Invalid arguments
  2: Source directory error
  3: POM file error
  4: Analysis error
        """
    )
    
    parser.add_argument(
        '--target-version',
        required=True,
        choices=['17', '21'],
        help='Target Java version (17 or 21)'
    )
    
    parser.add_argument(
        '--source-dir',
        required=True,
        help='Path to Java source files directory'
    )
    
    parser.add_argument(
        '--pom-file',
        required=True,
        help='Path to pom.xml file'
    )
    
    parser.add_argument(
        '--output-recipe',
        default='generated-recipe.yml',
        help='Path for generated recipe file (default: generated-recipe.yml)'
    )
    
    return parser.parse_args()


def validate_arguments(args):
    """
    Validate command-line arguments with comprehensive checks and logging.
    
    Validates:
    - Target version is exactly "17" or "21"
    - Source directory exists and is readable
    - POM file exists and is valid XML
    - Paths don't escape repository root (safety constraint)
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        tuple: (success: bool, error_message: str, exit_code: int)
    """
    logger = logging.getLogger(__name__)
    logger.info("Starting parameter validation")
    
    # Get repository root (current working directory)
    repo_root = os.getcwd()
    logger.info(f"Repository root: {repo_root}")
    
    # Validate target version is exactly "17" or "21"
    logger.info(f"Validating target version: {args.target_version}")
    if args.target_version not in ['17', '21']:
        error_msg = (
            f"Invalid target version '{args.target_version}'. "
            f"Target version must be exactly '17' or '21'."
        )
        logger.error(error_msg)
        return False, error_msg, 1
    logger.info(f"Target version '{args.target_version}' is valid")
    
    # Validate source directory path safety (Task 13.2)
    logger.info(f"Validating source directory path safety: {args.source_dir}")
    is_safe, error_msg, resolved_source = validate_path_safety(args.source_dir, repo_root)
    if not is_safe:
        return False, error_msg, 2
    
    # Validate source directory exists and is readable
    logger.info(f"Validating source directory: {args.source_dir}")
    source_path = Path(args.source_dir)
    
    if not source_path.exists():
        error_msg = (
            f"Source directory does not exist: '{args.source_dir}'. "
            f"Please provide a valid path to the Java source files directory."
        )
        logger.error(error_msg)
        return False, error_msg, 2
    
    if not source_path.is_dir():
        error_msg = (
            f"Source path is not a directory: '{args.source_dir}'. "
            f"The source-dir parameter must point to a directory containing Java source files."
        )
        logger.error(error_msg)
        return False, error_msg, 2
    
    if not os.access(source_path, os.R_OK):
        error_msg = (
            f"Source directory is not readable: '{args.source_dir}'. "
            f"Please check file permissions and ensure the directory is accessible."
        )
        logger.error(error_msg)
        return False, error_msg, 2
    
    logger.info(f"Source directory '{args.source_dir}' exists and is readable")
    
    # Validate POM file path safety (Task 13.2)
    logger.info(f"Validating POM file path safety: {args.pom_file}")
    is_safe, error_msg, resolved_pom = validate_path_safety(args.pom_file, repo_root)
    if not is_safe:
        return False, error_msg, 3
    
    # Validate POM file exists and is valid XML
    logger.info(f"Validating POM file: {args.pom_file}")
    pom_path = Path(args.pom_file)
    
    if not pom_path.exists():
        error_msg = (
            f"POM file does not exist: '{args.pom_file}'. "
            f"Please provide a valid path to the pom.xml file."
        )
        logger.error(error_msg)
        return False, error_msg, 3
    
    if not pom_path.is_file():
        error_msg = (
            f"POM path is not a file: '{args.pom_file}'. "
            f"The pom-file parameter must point to a valid pom.xml file."
        )
        logger.error(error_msg)
        return False, error_msg, 3
    
    if not os.access(pom_path, os.R_OK):
        error_msg = (
            f"POM file is not readable: '{args.pom_file}'. "
            f"Please check file permissions and ensure the file is accessible."
        )
        logger.error(error_msg)
        return False, error_msg, 3
    
    # Validate POM file is valid XML
    logger.info("Validating POM file XML structure")
    try:
        import xml.etree.ElementTree as ET
        tree = ET.parse(pom_path)
        root = tree.getroot()
        
        # Additional validation: check if it looks like a Maven POM
        # Maven POMs should have a root element with namespace or be named 'project'
        if not (root.tag.endswith('project') or root.tag == 'project'):
            logger.warning(
                f"POM file root element is '{root.tag}', expected 'project'. "
                f"This may not be a valid Maven POM file."
            )
        
        logger.info("POM file is valid XML")
        
    except ET.ParseError as e:
        error_msg = (
            f"POM file is not valid XML: {e}. "
            f"The file '{args.pom_file}' contains XML syntax errors. "
            f"Please ensure the POM file is well-formed."
        )
        logger.error(error_msg)
        return False, error_msg, 3
    except Exception as e:
        error_msg = (
            f"Error reading POM file: {e}. "
            f"An unexpected error occurred while parsing '{args.pom_file}'."
        )
        logger.error(error_msg)
        return False, error_msg, 3
    
    # Validate output recipe path safety (Task 13.2)
    logger.info(f"Validating output recipe path safety: {args.output_recipe}")
    is_safe, error_msg, resolved_output = validate_path_safety(args.output_recipe, repo_root)
    if not is_safe:
        return False, error_msg, 1
    
    logger.info("All parameter validations passed successfully")
    return True, "", 0


def check_idempotency(args, pom_result, detection_result):
    """
    Check if the source code is already at the target Java version.
    
    This implements idempotency by detecting if:
    1. POM file already specifies the target Java version
    2. No migration patterns are detected in the source code
    
    Args:
        args: Parsed command-line arguments
        pom_result: POM analysis result
        detection_result: Pattern detection result
        
    Returns:
        tuple: (is_already_upgraded: bool, reason: str)
    """
    logger = logging.getLogger(__name__)
    target_version = args.target_version
    
    logger.info("Checking idempotency: determining if code is already at target version")
    
    # Check if POM already has target version
    pom_at_target = False
    if pom_result.current_java_version:
        # Handle version strings like "1.8", "8", "17", "21"
        current_version = pom_result.current_java_version
        
        # Normalize version strings (convert "1.8" to "8")
        if current_version.startswith("1."):
            current_version = current_version[2:]
        
        if current_version == target_version:
            pom_at_target = True
            logger.info(f"POM file already specifies Java {target_version}")
        else:
            logger.info(f"POM file specifies Java {current_version}, target is {target_version}")
    else:
        logger.info("POM file does not specify Java version")
    
    # Check if any migration patterns were detected
    patterns_detected = len(detection_result.patterns) > 0
    if patterns_detected:
        logger.info(f"Detected {len(detection_result.patterns)} migration patterns in source code")
    else:
        logger.info("No migration patterns detected in source code")
    
    # Determine if already upgraded
    if pom_at_target and not patterns_detected:
        reason = (
            f"Source code is already at Java {target_version}. "
            f"POM file specifies Java {target_version} and no migration patterns detected."
        )
        logger.info(f"Idempotency check: {reason}")
        return True, reason
    
    # Not already upgraded
    if not pom_at_target and patterns_detected:
        reason = f"Upgrade needed: POM at Java {pom_result.current_java_version or 'unknown'}, {len(detection_result.patterns)} patterns detected"
    elif not pom_at_target:
        reason = f"Upgrade needed: POM at Java {pom_result.current_java_version or 'unknown'}"
    else:  # pom_at_target but patterns_detected
        reason = f"Upgrade needed: {len(detection_result.patterns)} migration patterns detected despite POM at Java {target_version}"
    
    logger.info(f"Idempotency check: {reason}")
    return False, reason


def main():
    """
    Main entry point for the analyzer script.
    """
    logger = logging.getLogger(__name__)
    
    try:
        # Parse arguments
        logger.info("Java Code Analyzer starting")
        args = parse_arguments()
        
        # Log input parameters (for transparency)
        logger.info(f"Parameters: target_version={args.target_version}, "
                   f"source_dir={args.source_dir}, pom_file={args.pom_file}, "
                   f"output_recipe={args.output_recipe}")
        
        # Validate arguments
        valid, error_message, exit_code = validate_arguments(args)
        if not valid:
            # Error already logged in validate_arguments
            print(error_message, file=sys.stderr)
            return exit_code
        
        # Perform pattern detection (Task 3.1)
        logger.info("Starting pattern detection")
        from pattern_detector import scan_java_files
        
        try:
            detection_result = scan_java_files(args.source_dir)
            
            logger.info(f"Pattern detection complete: {len(detection_result.patterns)} patterns found")
            logger.info(f"Files scanned: {detection_result.files_scanned}")
            logger.info(f"Files with patterns: {detection_result.files_with_patterns}")
            logger.info(f"Pattern types found: {', '.join(detection_result.pattern_types_found)}")
            
            # Log detected patterns
            for pattern in detection_result.patterns:
                logger.info(
                    f"  [{pattern.pattern_type}] {pattern.file_path}:{pattern.line_number} - "
                    f"{pattern.matched_text}"
                )
            
        except Exception as e:
            logger.error(f"Pattern detection failed: {e}", exc_info=True)
            print(f"Pattern detection error: {e}", file=sys.stderr)
            return 4
        
        # Perform POM analysis for dependency updates (Task 3.3)
        logger.info("Starting POM analysis")
        from pom_analyzer import analyze_pom_file
        
        try:
            target_version_int = int(args.target_version)
            pom_result = analyze_pom_file(args.pom_file, target_version_int)
            
            logger.info(f"POM analysis complete: {len(pom_result.dependencies)} dependency updates identified")
            logger.info(f"Current Java version in POM: {pom_result.current_java_version}")
            
            # Log dependency updates
            for dep_update in pom_result.dependencies:
                logger.info(
                    f"  Dependency update: {dep_update.group_id}:{dep_update.artifact_id} "
                    f"{dep_update.current_version} -> {dep_update.target_version} "
                    f"({dep_update.reason})"
                )
            
        except Exception as e:
            logger.error(f"POM analysis failed: {e}", exc_info=True)
            print(f"POM analysis error: {e}", file=sys.stderr)
            return 4
        
        # Check idempotency (Task 13.1)
        logger.info("Checking idempotency")
        try:
            is_already_upgraded, reason = check_idempotency(args, pom_result, detection_result)
            
            if is_already_upgraded:
                logger.info(f"No changes needed: {reason}")
                print(f"No changes needed: {reason}", file=sys.stderr)
                # Still output a minimal recipe file for pipeline consistency
                # but mark it as no-op
                logger.info("Generating no-op recipe file")
                with open(args.output_recipe, 'w') as f:
                    f.write("# No changes needed - code already at target version\n")
                    f.write(f"# {reason}\n")
                print(args.output_recipe)
                return 0
        except Exception as e:
            logger.error(f"Idempotency check failed: {e}", exc_info=True)
            print(f"Idempotency check error: {e}", file=sys.stderr)
            return 4
        
        # Generate OpenRewrite recipe (Task 5.1)
        logger.info("Starting recipe generation")
        from recipe_generator import generate_recipe
        
        try:
            target_version_int = int(args.target_version)
            recipe_result = generate_recipe(
                pattern_result=detection_result,
                pom_result=pom_result,
                target_version=target_version_int,
                output_path=args.output_recipe
            )
            
            logger.info(f"Recipe generation complete: {recipe_result.recipe_count} recipes included")
            logger.info(f"Recipe file written to: {recipe_result.recipe_path}")
            
            # Log included recipes
            for recipe_name in recipe_result.recipes_included:
                logger.info(f"  Recipe: {recipe_name}")
            
            # Output recipe path to stdout for pipeline consumption
            print(recipe_result.recipe_path)
            return 0
            
        except Exception as e:
            logger.error(f"Recipe generation failed: {e}", exc_info=True)
            print(f"Recipe generation error: {e}", file=sys.stderr)
            return 4
        
    except KeyboardInterrupt:
        logger.warning("Analysis interrupted by user")
        print("\nAnalysis interrupted by user", file=sys.stderr)
        return 4
    except Exception as e:
        logger.error(f"Unexpected analysis error: {e}", exc_info=True)
        print(f"Analysis error: {e}", file=sys.stderr)
        return 4


if __name__ == '__main__':
    sys.exit(main())
