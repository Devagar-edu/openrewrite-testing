#!/usr/bin/env python3
"""
Migration Report Generator

This script generates a comprehensive Markdown report for Java upgrade migrations.
It aggregates information from analyzer logs, OpenRewrite output, and build validation results.

Exit Codes:
    0: Success - report generated
    1: Invalid arguments or missing required files
    2: Error parsing input files
    3: Error writing report file
"""

import argparse
import sys
import re
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)

logger = logging.getLogger(__name__)


def parse_arguments():
    """
    Parse command-line arguments for the report generator.
    
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description='Generate migration report from pipeline artifacts',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --recipe generated-recipe.yml --build-log build.log --build-status success
  %(prog)s --recipe generated-recipe.yml --build-log build.log --build-status failed --output report.md

Exit Codes:
  0: Success - report generated
  1: Invalid arguments or missing files
  2: Error parsing input files
  3: Error writing report file
        """
    )
    
    parser.add_argument(
        '--recipe',
        required=True,
        help='Path to generated OpenRewrite recipe file'
    )
    
    parser.add_argument(
        '--build-log',
        required=True,
        help='Path to build log file'
    )
    
    parser.add_argument(
        '--build-status',
        required=True,
        choices=['success', 'failed'],
        help='Build validation status (success or failed)'
    )
    
    parser.add_argument(
        '--openrewrite-log',
        default='openrewrite.log',
        help='Path to OpenRewrite log file (default: openrewrite.log)'
    )
    
    parser.add_argument(
        '--target-version',
        help='Target Java version (extracted from recipe if not provided)'
    )
    
    parser.add_argument(
        '--source-version',
        default='8',
        help='Source Java version (default: 8)'
    )
    
    parser.add_argument(
        '--output',
        default='migration-report.md',
        help='Output path for migration report (default: migration-report.md)'
    )
    
    return parser.parse_args()


def validate_files(args) -> Tuple[bool, str]:
    """
    Validate that required files exist.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Tuple of (success: bool, error_message: str)
    """
    logger.info("Validating input files")
    
    # Check recipe file
    if not Path(args.recipe).exists():
        error_msg = f"Recipe file not found: {args.recipe}"
        logger.error(error_msg)
        return False, error_msg
    logger.info(f"✓ Recipe file exists: {args.recipe}")
    
    # Check build log
    if not Path(args.build_log).exists():
        error_msg = f"Build log file not found: {args.build_log}"
        logger.error(error_msg)
        return False, error_msg
    logger.info(f"✓ Build log exists: {args.build_log}")
    
    # OpenRewrite log is optional
    if Path(args.openrewrite_log).exists():
        logger.info(f"✓ OpenRewrite log exists: {args.openrewrite_log}")
    else:
        logger.warning(f"OpenRewrite log not found (optional): {args.openrewrite_log}")
    
    logger.info("All required files validated")
    return True, ""


def parse_recipe_file(recipe_path: str) -> Dict:
    """
    Parse the OpenRewrite recipe YAML file to extract recipe information.
    
    Args:
        recipe_path: Path to the recipe YAML file
        
    Returns:
        Dictionary containing recipe information
    """
    logger.info(f"Parsing recipe file: {recipe_path}")
    
    try:
        import yaml
        with open(recipe_path, 'r', encoding='utf-8') as f:
            recipe = yaml.safe_load(f)
        
        recipe_info = {
            'name': recipe.get('name', 'Unknown'),
            'display_name': recipe.get('displayName', 'Unknown'),
            'description': recipe.get('description', ''),
            'recipe_list': recipe.get('recipeList', []),
            'recipe_count': len(recipe.get('recipeList', []))
        }
        
        logger.info(f"Parsed recipe: {recipe_info['display_name']}")
        logger.info(f"Recipe count: {recipe_info['recipe_count']}")
        
        return recipe_info
        
    except Exception as e:
        logger.error(f"Error parsing recipe file: {e}")
        raise


def extract_target_version(recipe_info: Dict, args) -> str:
    """
    Extract target Java version from recipe or arguments.
    
    Args:
        recipe_info: Parsed recipe information
        args: Command-line arguments
        
    Returns:
        Target Java version as string
    """
    # Use explicit argument if provided
    if args.target_version:
        return args.target_version
    
    # Try to extract from recipe display name
    display_name = recipe_info.get('display_name', '')
    match = re.search(r'Java \d+ to (\d+)', display_name)
    if match:
        return match.group(1)
    
    # Try to extract from recipe name
    for recipe in recipe_info.get('recipe_list', []):
        recipe_name = recipe if isinstance(recipe, str) else recipe.get('recipe', '')
        if 'UpgradeToJava17' in recipe_name or 'JavaVersion17' in recipe_name:
            return '17'
        if 'UpgradeToJava21' in recipe_name or 'JavaVersion21' in recipe_name:
            return '21'
    
    return 'Unknown'


def parse_openrewrite_log(log_path: str) -> Dict:
    """
    Parse OpenRewrite log to extract transformation statistics.
    
    Args:
        log_path: Path to OpenRewrite log file
        
    Returns:
        Dictionary containing transformation statistics
    """
    logger.info(f"Parsing OpenRewrite log: {log_path}")
    
    stats = {
        'files_modified': 0,
        'files_scanned': 0,
        'transformations': [],
        'errors': []
    }
    
    if not Path(log_path).exists():
        logger.warning(f"OpenRewrite log not found: {log_path}")
        return stats
    
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract files modified count
        # OpenRewrite typically outputs: "Changes have been made to X files"
        match = re.search(r'Changes have been made to (\d+) files?', content, re.IGNORECASE)
        if match:
            stats['files_modified'] = int(match.group(1))
        
        # Try alternative pattern: "Modified X files"
        if stats['files_modified'] == 0:
            match = re.search(r'Modified (\d+) files?', content, re.IGNORECASE)
            if match:
                stats['files_modified'] = int(match.group(1))
        
        # Extract transformation counts per recipe
        # Pattern: "Recipe applied: <recipe_name> (X changes)"
        for match in re.finditer(r'Recipe applied:\s*(.+?)\s*\((\d+)\s+changes?\)', content, re.IGNORECASE):
            recipe_name = match.group(1).strip()
            change_count = int(match.group(2))
            stats['transformations'].append({
                'recipe': recipe_name,
                'count': change_count
            })
        
        # Extract errors
        for match in re.finditer(r'\[ERROR\]\s*(.+)', content):
            error_msg = match.group(1).strip()
            stats['errors'].append(error_msg)
        
        logger.info(f"OpenRewrite stats: {stats['files_modified']} files modified")
        
    except Exception as e:
        logger.warning(f"Error parsing OpenRewrite log: {e}")
    
    return stats


def parse_build_log(log_path: str, build_status: str) -> Dict:
    """
    Parse build log to extract compilation results.
    
    Args:
        log_path: Path to build log file
        build_status: Build status (success or failed)
        
    Returns:
        Dictionary containing build information
    """
    logger.info(f"Parsing build log: {log_path}")
    
    build_info = {
        'status': build_status,
        'duration': None,
        'errors': [],
        'error_count': 0
    }
    
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Extract build duration
        # Pattern: "Total time: X.XXX s" or "Total time: X min XX s"
        match = re.search(r'Total time:\s*(.+)', content, re.IGNORECASE)
        if match:
            build_info['duration'] = match.group(1).strip()
        
        # Extract compilation errors if build failed
        if build_status == 'failed':
            # Pattern: "[ERROR] /path/to/File.java:[line,col] error message"
            for match in re.finditer(r'\[ERROR\]\s*(.+?\.java:\[\d+,\d+\].+)', content):
                error_msg = match.group(1).strip()
                build_info['errors'].append(error_msg)
            
            # Alternative pattern: "[ERROR] /path/to/File.java:[line] error message"
            if not build_info['errors']:
                for match in re.finditer(r'\[ERROR\]\s*(.+?\.java:\d+:.+)', content):
                    error_msg = match.group(1).strip()
                    build_info['errors'].append(error_msg)
            
            # Count total compilation errors
            # Pattern: "X error" or "X errors"
            match = re.search(r'(\d+)\s+errors?', content, re.IGNORECASE)
            if match:
                build_info['error_count'] = int(match.group(1))
            else:
                build_info['error_count'] = len(build_info['errors'])
        
        logger.info(f"Build status: {build_status}")
        if build_info['duration']:
            logger.info(f"Build duration: {build_info['duration']}")
        if build_status == 'failed':
            logger.info(f"Compilation errors: {build_info['error_count']}")
        
    except Exception as e:
        logger.error(f"Error parsing build log: {e}")
        raise
    
    return build_info


def generate_markdown_report(
    recipe_info: Dict,
    openrewrite_stats: Dict,
    build_info: Dict,
    source_version: str,
    target_version: str,
    args
) -> str:
    """
    Generate the Markdown migration report.
    
    Args:
        recipe_info: Parsed recipe information
        openrewrite_stats: OpenRewrite transformation statistics
        build_info: Build validation information
        source_version: Source Java version
        target_version: Target Java version
        args: Command-line arguments
        
    Returns:
        Markdown report content as string
    """
    logger.info("Generating Markdown report")
    
    timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')
    
    # Build the report
    report = []
    report.append("# Java Upgrade Migration Report")
    report.append("")
    
    # Summary section
    report.append("## Summary")
    report.append("")
    report.append(f"- **Original Version**: Java {source_version}")
    report.append(f"- **Target Version**: Java {target_version}")
    report.append(f"- **Migration Date**: {timestamp}")
    report.append(f"- **Status**: {'✓ Success' if build_info['status'] == 'success' else '✗ Failed'}")
    if build_info['duration']:
        report.append(f"- **Build Duration**: {build_info['duration']}")
    report.append("")
    
    # Files Modified section
    report.append("## Files Modified")
    report.append("")
    if openrewrite_stats['files_modified'] > 0:
        report.append(f"- **Files Modified**: {openrewrite_stats['files_modified']}")
    else:
        report.append("- **Files Modified**: Information not available")
    report.append("")
    
    # Transformations Applied section
    report.append("## Transformations Applied")
    report.append("")
    report.append(f"**Recipe**: {recipe_info['display_name']}")
    report.append("")
    report.append(f"**Total Recipes**: {recipe_info['recipe_count']}")
    report.append("")
    
    if openrewrite_stats['transformations']:
        report.append("### Transformation Details")
        report.append("")
        for transform in openrewrite_stats['transformations']:
            report.append(f"- **{transform['recipe']}**: {transform['count']} changes")
        report.append("")
    
    report.append("### Recipes Included")
    report.append("")
    for recipe in recipe_info['recipe_list']:
        if isinstance(recipe, str):
            report.append(f"- {recipe}")
        elif isinstance(recipe, dict):
            recipe_name = recipe.get('recipe', 'Unknown')
            report.append(f"- {recipe_name}")
            if 'options' in recipe:
                for key, value in recipe['options'].items():
                    report.append(f"  - {key}: {value}")
    report.append("")
    
    # Build Validation section
    report.append("## Build Validation")
    report.append("")
    report.append(f"- **Status**: {build_info['status'].upper()}")
    
    if build_info['status'] == 'failed':
        report.append(f"- **Compilation Errors**: {build_info['error_count']}")
        report.append("")
        
        if build_info['errors']:
            report.append("### Error Details")
            report.append("")
            report.append("```")
            for error in build_info['errors'][:10]:  # Limit to first 10 errors
                report.append(error)
            if len(build_info['errors']) > 10:
                report.append(f"... and {len(build_info['errors']) - 10} more errors")
            report.append("```")
            report.append("")
            report.append("See `build.log` artifact for complete error details.")
            report.append("")
    else:
        report.append("- **Compilation Errors**: 0")
        report.append("")
        report.append("✓ Project compiled successfully with Java " + target_version)
        report.append("")
    
    # Artifacts section
    report.append("## Artifacts")
    report.append("")
    report.append("The following artifacts are available for download:")
    report.append("")
    report.append(f"- **Recipe File**: `{args.recipe}`")
    report.append(f"- **Build Log**: `{args.build_log}`")
    if Path(args.openrewrite_log).exists():
        report.append(f"- **OpenRewrite Log**: `{args.openrewrite_log}`")
    report.append(f"- **Migration Report**: `{args.output}`")
    report.append("")
    
    # Warnings section (if any)
    if openrewrite_stats['errors']:
        report.append("## Warnings")
        report.append("")
        report.append("The following warnings were encountered during transformation:")
        report.append("")
        for error in openrewrite_stats['errors'][:5]:  # Limit to first 5
            report.append(f"- {error}")
        if len(openrewrite_stats['errors']) > 5:
            report.append(f"- ... and {len(openrewrite_stats['errors']) - 5} more warnings")
        report.append("")
    
    return "\n".join(report)


def write_report(report_content: str, output_path: str) -> None:
    """
    Write the report to a file.
    
    Args:
        report_content: Markdown report content
        output_path: Path where the report should be written
    """
    logger.info(f"Writing report to: {output_path}")
    
    try:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        logger.info(f"✓ Report written successfully: {output_path}")
        
    except Exception as e:
        logger.error(f"Error writing report file: {e}")
        raise


def main():
    """
    Main entry point for the report generator.
    """
    try:
        # Parse arguments
        logger.info("Migration Report Generator starting")
        args = parse_arguments()
        
        # Validate files
        valid, error_msg = validate_files(args)
        if not valid:
            print(error_msg, file=sys.stderr)
            return 1
        
        # Parse recipe file
        try:
            recipe_info = parse_recipe_file(args.recipe)
        except Exception as e:
            print(f"Error parsing recipe file: {e}", file=sys.stderr)
            return 2
        
        # Extract target version
        target_version = extract_target_version(recipe_info, args)
        logger.info(f"Target version: {target_version}")
        
        # Parse OpenRewrite log
        try:
            openrewrite_stats = parse_openrewrite_log(args.openrewrite_log)
        except Exception as e:
            logger.warning(f"Error parsing OpenRewrite log: {e}")
            openrewrite_stats = {'files_modified': 0, 'transformations': [], 'errors': []}
        
        # Parse build log
        try:
            build_info = parse_build_log(args.build_log, args.build_status)
        except Exception as e:
            print(f"Error parsing build log: {e}", file=sys.stderr)
            return 2
        
        # Generate report
        report_content = generate_markdown_report(
            recipe_info,
            openrewrite_stats,
            build_info,
            args.source_version,
            target_version,
            args
        )
        
        # Write report
        try:
            write_report(report_content, args.output)
        except Exception as e:
            print(f"Error writing report: {e}", file=sys.stderr)
            return 3
        
        logger.info("Report generation complete")
        print(args.output)  # Output report path for pipeline consumption
        return 0
        
    except KeyboardInterrupt:
        logger.warning("Report generation interrupted by user")
        print("\nReport generation interrupted by user", file=sys.stderr)
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        print(f"Report generation error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
