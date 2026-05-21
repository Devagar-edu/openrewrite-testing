#!/usr/bin/env python3
"""
Pattern Detection Module for Java Code Analysis

This module scans Java source files and identifies patterns that require
migration when upgrading Java versions.
"""

import os
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Set
import logging

logger = logging.getLogger(__name__)


@dataclass
class DetectedPattern:
    """Represents a detected pattern requiring migration."""
    pattern_type: str
    file_path: str
    line_number: int
    matched_text: str
    description: str


@dataclass
class PatternDetectionResult:
    """Result of pattern detection across a codebase."""
    patterns: List[DetectedPattern] = field(default_factory=list)
    files_scanned: int = 0
    files_with_patterns: int = 0
    pattern_types_found: Set[str] = field(default_factory=set)


class JavaPatternDetector:
    """Detects Java patterns requiring migration."""
    
    # Pattern definitions
    JAVAX_IMPORT_PATTERN = re.compile(r'^\s*import\s+javax\.([a-zA-Z0-9_.]+)\s*;', re.MULTILINE)
    JAVA_UTIL_DATE_PATTERN = re.compile(r'\bjava\.util\.Date\b')
    DATE_INSTANTIATION_PATTERN = re.compile(r'\bnew\s+Date\s*\(')
    
    # Deprecated collection APIs
    VECTOR_PATTERN = re.compile(r'\b(Vector|java\.util\.Vector)\b')
    HASHTABLE_PATTERN = re.compile(r'\b(Hashtable|java\.util\.Hashtable)\b')
    STACK_PATTERN = re.compile(r'\b(Stack|java\.util\.Stack)\b')
    
    # Deprecated security APIs
    SECURITY_MANAGER_PATTERN = re.compile(r'\bSecurityManager\b')
    ACCESS_CONTROLLER_PATTERN = re.compile(r'\bAccessController\b')
    
    def __init__(self):
        """Initialize the pattern detector."""
        self.logger = logging.getLogger(__name__)
    
    def scan_directory(self, source_dir: str) -> PatternDetectionResult:
        """
        Scan a directory recursively for Java files and detect patterns.
        
        Safety constraints (Task 13.2):
        - Only scans files within the specified source directory
        - Does not follow symbolic links outside the source directory
        - Preserves file structure and package organization
        
        Args:
            source_dir: Path to the directory containing Java source files
            
        Returns:
            PatternDetectionResult containing all detected patterns
        """
        self.logger.info(f"Starting pattern detection in directory: {source_dir}")
        
        source_path = Path(source_dir)
        if not source_path.exists():
            self.logger.error(f"Source directory does not exist: {source_dir}")
            raise FileNotFoundError(f"Source directory not found: {source_dir}")
        
        if not source_path.is_dir():
            self.logger.error(f"Source path is not a directory: {source_dir}")
            raise NotADirectoryError(f"Source path is not a directory: {source_dir}")
        
        # Resolve to absolute path for safety checks
        source_path_resolved = source_path.resolve()
        self.logger.info(f"Resolved source directory: {source_path_resolved}")
        
        result = PatternDetectionResult()
        
        # Find all Java files recursively
        java_files = list(source_path.rglob("*.java"))
        self.logger.info(f"Found {len(java_files)} Java files to scan")
        
        files_with_patterns = set()
        
        for java_file in java_files:
            # Safety check: ensure file is within source directory
            try:
                java_file_resolved = java_file.resolve()
                # Verify the file is within the source directory
                java_file_resolved.relative_to(source_path_resolved)
            except ValueError:
                self.logger.warning(
                    f"Skipping file outside source directory: {java_file}"
                )
                continue
            
            result.files_scanned += 1
            try:
                patterns = self._scan_file(java_file)
                if patterns:
                    result.patterns.extend(patterns)
                    files_with_patterns.add(str(java_file))
                    for pattern in patterns:
                        result.pattern_types_found.add(pattern.pattern_type)
            except Exception as e:
                self.logger.warning(f"Error scanning file {java_file}: {e}")
                # Continue with other files
        
        result.files_with_patterns = len(files_with_patterns)
        
        self.logger.info(
            f"Pattern detection complete: {result.files_scanned} files scanned, "
            f"{result.files_with_patterns} files with patterns, "
            f"{len(result.patterns)} total patterns detected"
        )
        
        return result
    
    def _scan_file(self, file_path: Path) -> List[DetectedPattern]:
        """
        Scan a single Java file for patterns.
        
        Args:
            file_path: Path to the Java file
            
        Returns:
            List of detected patterns in the file
        """
        patterns = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
            
            # Detect javax imports
            patterns.extend(self._detect_javax_imports(file_path, content, lines))
            
            # Detect java.util.Date usage
            patterns.extend(self._detect_date_usage(file_path, content, lines))
            
            # Detect deprecated collection APIs
            patterns.extend(self._detect_deprecated_collections(file_path, content, lines))
            
            # Detect deprecated security APIs
            patterns.extend(self._detect_deprecated_security(file_path, content, lines))
            
        except UnicodeDecodeError:
            self.logger.warning(f"Unable to decode file {file_path}, skipping")
        except Exception as e:
            self.logger.warning(f"Error reading file {file_path}: {e}")
            raise
        
        return patterns
    
    def _detect_javax_imports(
        self, file_path: Path, content: str, lines: List[str]
    ) -> List[DetectedPattern]:
        """Detect javax.* imports that need migration to jakarta.*"""
        patterns = []
        
        for match in self.JAVAX_IMPORT_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            matched_text = match.group(0).strip()
            package_name = match.group(1)
            
            patterns.append(DetectedPattern(
                pattern_type="javax_to_jakarta",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=matched_text,
                description=f"javax.{package_name} import should migrate to jakarta.{package_name}"
            ))
        
        return patterns
    
    def _detect_date_usage(
        self, file_path: Path, content: str, lines: List[str]
    ) -> List[DetectedPattern]:
        """Detect java.util.Date usage that should migrate to java.time API"""
        patterns = []
        
        # Detect java.util.Date references
        for match in self.JAVA_UTIL_DATE_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            line_content = lines[line_number - 1].strip()
            
            patterns.append(DetectedPattern(
                pattern_type="date_to_time_api",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=match.group(0),
                description="java.util.Date usage should migrate to java.time API (LocalDate, LocalDateTime, Instant)"
            ))
        
        # Detect Date instantiation (new Date())
        for match in self.DATE_INSTANTIATION_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            line_content = lines[line_number - 1].strip()
            
            # Avoid duplicate detection if already caught by JAVA_UTIL_DATE_PATTERN
            if not any(p.line_number == line_number and p.pattern_type == "date_to_time_api" 
                      for p in patterns):
                patterns.append(DetectedPattern(
                    pattern_type="date_to_time_api",
                    file_path=str(file_path),
                    line_number=line_number,
                    matched_text=match.group(0),
                    description="Date instantiation should migrate to java.time API"
                ))
        
        return patterns
    
    def _detect_deprecated_collections(
        self, file_path: Path, content: str, lines: List[str]
    ) -> List[DetectedPattern]:
        """Detect deprecated collection APIs (Vector, Hashtable, Stack)"""
        patterns = []
        
        # Detect Vector usage
        for match in self.VECTOR_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            
            patterns.append(DetectedPattern(
                pattern_type="deprecated_collections",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=match.group(0),
                description="Vector is deprecated, use ArrayList or Collections.synchronizedList instead"
            ))
        
        # Detect Hashtable usage
        for match in self.HASHTABLE_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            
            patterns.append(DetectedPattern(
                pattern_type="deprecated_collections",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=match.group(0),
                description="Hashtable is deprecated, use HashMap or ConcurrentHashMap instead"
            ))
        
        # Detect Stack usage
        for match in self.STACK_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            
            patterns.append(DetectedPattern(
                pattern_type="deprecated_collections",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=match.group(0),
                description="Stack is deprecated, use Deque (ArrayDeque) instead"
            ))
        
        return patterns
    
    def _detect_deprecated_security(
        self, file_path: Path, content: str, lines: List[str]
    ) -> List[DetectedPattern]:
        """Detect deprecated security APIs"""
        patterns = []
        
        # Detect SecurityManager usage
        for match in self.SECURITY_MANAGER_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            
            patterns.append(DetectedPattern(
                pattern_type="deprecated_security",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=match.group(0),
                description="SecurityManager is deprecated for removal in Java 17+"
            ))
        
        # Detect AccessController usage
        for match in self.ACCESS_CONTROLLER_PATTERN.finditer(content):
            line_number = content[:match.start()].count('\n') + 1
            
            patterns.append(DetectedPattern(
                pattern_type="deprecated_security",
                file_path=str(file_path),
                line_number=line_number,
                matched_text=match.group(0),
                description="AccessController is deprecated for removal in Java 17+"
            ))
        
        return patterns


def scan_java_files(source_dir: str) -> PatternDetectionResult:
    """
    Convenience function to scan Java files for patterns.
    
    Args:
        source_dir: Path to the directory containing Java source files
        
    Returns:
        PatternDetectionResult containing all detected patterns
    """
    detector = JavaPatternDetector()
    return detector.scan_directory(source_dir)
