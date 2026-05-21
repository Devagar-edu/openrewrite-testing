#!/usr/bin/env python3
"""
POM Analysis Module for Dependency Updates

This module parses Maven POM files and identifies dependencies that require
version updates when upgrading to Java 17 or 21.
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class DependencyUpdate:
    """Represents a dependency requiring a version update."""
    group_id: str
    artifact_id: str
    current_version: str
    target_version: str
    reason: str


@dataclass
class POMAnalysisResult:
    """Result of POM file analysis."""
    dependencies: List[DependencyUpdate]
    current_java_version: Optional[str]
    pom_path: str


class POMAnalyzer:
    """Analyzes Maven POM files for dependency updates."""
    
    # Dependency update mappings for Java 17/21
    # Maps (groupId, artifactId) -> (target_version, reason)
    JAVA_17_DEPENDENCY_UPDATES = {
        ('javax.xml.bind', 'jaxb-api'): ('2.3.1', 'JAXB removed from JDK in Java 11+, requires explicit dependency'),
        ('javax.activation', 'activation'): ('1.1.1', 'Activation framework removed from JDK in Java 11+'),
        ('javax.activation', 'javax.activation-api'): ('1.2.0', 'Activation framework removed from JDK in Java 11+'),
        ('javax.annotation', 'javax.annotation-api'): ('1.3.2', 'Annotations removed from JDK in Java 11+'),
        ('javax.ws.rs', 'javax.ws.rs-api'): ('2.1.1', 'JAX-RS API compatibility with Java 17'),
        ('com.sun.xml.bind', 'jaxb-impl'): ('2.3.3', 'JAXB implementation for Java 11+'),
        ('com.sun.xml.bind', 'jaxb-core'): ('2.3.0.1', 'JAXB core for Java 11+'),
        ('org.glassfish.jaxb', 'jaxb-runtime'): ('2.3.3', 'JAXB runtime for Java 11+'),
    }
    
    JAVA_21_DEPENDENCY_UPDATES = {
        # Java 21 includes all Java 17 updates plus additional ones
        **JAVA_17_DEPENDENCY_UPDATES,
        ('javax.xml.bind', 'jaxb-api'): ('2.3.1', 'JAXB removed from JDK, requires explicit dependency for Java 21'),
        ('org.springframework', 'spring-core'): ('6.0.0', 'Spring Framework 6.0+ required for Java 17+ baseline'),
        ('org.springframework.boot', 'spring-boot-starter-parent'): ('3.0.0', 'Spring Boot 3.0+ required for Java 17+ baseline'),
    }
    
    # Maven namespace
    MAVEN_NS = {'mvn': 'http://maven.apache.org/POM/4.0.0'}
    
    def __init__(self, target_version: int):
        """
        Initialize the POM analyzer.
        
        Args:
            target_version: Target Java version (17 or 21)
        """
        self.target_version = target_version
        self.logger = logging.getLogger(__name__)
        
        # Select appropriate dependency update map
        if target_version == 17:
            self.dependency_updates = self.JAVA_17_DEPENDENCY_UPDATES
        elif target_version == 21:
            self.dependency_updates = self.JAVA_21_DEPENDENCY_UPDATES
        else:
            raise ValueError(f"Unsupported target version: {target_version}")
    
    def analyze_pom(self, pom_path: str) -> POMAnalysisResult:
        """
        Analyze a POM file for dependency updates.
        
        Args:
            pom_path: Path to the pom.xml file
            
        Returns:
            POMAnalysisResult containing dependency update information
            
        Raises:
            FileNotFoundError: If POM file doesn't exist
            ET.ParseError: If POM file is not valid XML
        """
        self.logger.info(f"Analyzing POM file: {pom_path}")
        
        pom_file = Path(pom_path)
        if not pom_file.exists():
            raise FileNotFoundError(f"POM file not found: {pom_path}")
        
        # Parse POM XML
        tree = ET.parse(pom_file)
        root = tree.getroot()
        
        # Extract current Java version
        current_java_version = self._extract_java_version(root)
        self.logger.info(f"Current Java version in POM: {current_java_version}")
        
        # Extract dependencies
        dependencies = self._extract_dependencies(root)
        self.logger.info(f"Found {len(dependencies)} dependencies in POM")
        
        # Identify dependencies requiring updates
        updates = []
        for dep in dependencies:
            group_id = dep['groupId']
            artifact_id = dep['artifactId']
            current_version = dep.get('version', 'unknown')
            
            # Check if this dependency needs an update
            key = (group_id, artifact_id)
            if key in self.dependency_updates:
                target_version, reason = self.dependency_updates[key]
                
                # Only add if version is different
                if current_version != target_version:
                    updates.append(DependencyUpdate(
                        group_id=group_id,
                        artifact_id=artifact_id,
                        current_version=current_version,
                        target_version=target_version,
                        reason=reason
                    ))
                    self.logger.info(
                        f"Dependency update needed: {group_id}:{artifact_id} "
                        f"{current_version} -> {target_version}"
                    )
        
        self.logger.info(f"Identified {len(updates)} dependencies requiring updates")
        
        return POMAnalysisResult(
            dependencies=updates,
            current_java_version=current_java_version,
            pom_path=pom_path
        )
    
    def _extract_java_version(self, root: ET.Element) -> Optional[str]:
        """
        Extract the current Java version from POM properties.
        
        Args:
            root: Root element of the POM XML
            
        Returns:
            Java version string or None if not found
        """
        # Try maven.compiler.source
        source = root.find('.//mvn:properties/mvn:maven.compiler.source', self.MAVEN_NS)
        if source is not None and source.text:
            return source.text.strip()
        
        # Try without namespace (for POMs without namespace)
        source = root.find('.//properties/maven.compiler.source')
        if source is not None and source.text:
            return source.text.strip()
        
        # Try maven.compiler.target
        target = root.find('.//mvn:properties/mvn:maven.compiler.target', self.MAVEN_NS)
        if target is not None and target.text:
            return target.text.strip()
        
        target = root.find('.//properties/maven.compiler.target')
        if target is not None and target.text:
            return target.text.strip()
        
        # Try java.version
        java_version = root.find('.//mvn:properties/mvn:java.version', self.MAVEN_NS)
        if java_version is not None and java_version.text:
            return java_version.text.strip()
        
        java_version = root.find('.//properties/java.version')
        if java_version is not None and java_version.text:
            return java_version.text.strip()
        
        return None
    
    def _extract_dependencies(self, root: ET.Element) -> List[dict]:
        """
        Extract all dependencies from the POM.
        
        Args:
            root: Root element of the POM XML
            
        Returns:
            List of dependency dictionaries with groupId, artifactId, version
        """
        dependencies = []
        
        # Try with namespace
        dep_elements = root.findall('.//mvn:dependencies/mvn:dependency', self.MAVEN_NS)
        
        # Try without namespace if no results
        if not dep_elements:
            dep_elements = root.findall('.//dependencies/dependency')
        
        for dep in dep_elements:
            # Extract with namespace
            group_id_elem = dep.find('mvn:groupId', self.MAVEN_NS)
            artifact_id_elem = dep.find('mvn:artifactId', self.MAVEN_NS)
            version_elem = dep.find('mvn:version', self.MAVEN_NS)
            
            # Try without namespace if not found
            if group_id_elem is None:
                group_id_elem = dep.find('groupId')
            if artifact_id_elem is None:
                artifact_id_elem = dep.find('artifactId')
            if version_elem is None:
                version_elem = dep.find('version')
            
            if group_id_elem is not None and artifact_id_elem is not None:
                dependencies.append({
                    'groupId': group_id_elem.text.strip() if group_id_elem.text else '',
                    'artifactId': artifact_id_elem.text.strip() if artifact_id_elem.text else '',
                    'version': version_elem.text.strip() if version_elem is not None and version_elem.text else None
                })
        
        return dependencies


def analyze_pom_file(pom_path: str, target_version: int) -> POMAnalysisResult:
    """
    Convenience function to analyze a POM file.
    
    Args:
        pom_path: Path to the pom.xml file
        target_version: Target Java version (17 or 21)
        
    Returns:
        POMAnalysisResult containing dependency update information
    """
    analyzer = POMAnalyzer(target_version)
    return analyzer.analyze_pom(pom_path)
