# Implementation Plan: Java Upgrade Pipeline

## Overview

This implementation plan covers the complete Java Upgrade Pipeline system, which automates Java version upgrades (from Java 8 to 17 or 21) using GitHub Actions, Python analysis, and OpenRewrite transformations. The implementation follows a component-by-component approach, building the Python analyzer first, then the GitHub Actions workflow orchestration, followed by integration and validation.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create directory structure: `scripts/`, `.github/workflows/`, `tests/unit/`, `tests/integration/`, `test/fixtures/`
  - Create Python requirements file with dependencies: `pytest`, `pytest-cov`, `pyyaml`, `lxml`
  - Create test fixture directories: `test/fixtures/java8-project/`, `test/fixtures/java11-project/`, `test/fixtures/already-java17/`
  - _Requirements: 8.1, 8.2, 8.3, 8.4, 9.1, 9.2_

- [x] 2. Implement Python analyzer core functionality
  - [x] 2.1 Create analyzer script with CLI interface
    - Create `scripts/analyze_java_code.py` with argument parser for `--target-version`, `--source-dir`, `--pom-file`, `--output-recipe`
    - Implement `--help` flag with usage information
    - Implement exit code handling (0=success, 1=invalid args, 2=source dir error, 3=POM error, 4=analysis error)
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8_
  
  - [ ]* 2.2 Write unit tests for CLI interface
    - Test missing required arguments
    - Test invalid target version (not 17 or 21)
    - Test success output format
    - Test help flag display
    - _Requirements: 8.1, 8.2, 8.3, 8.4, 8.5_
  
  - [x] 2.3 Implement parameter validation
    - Validate target version is exactly "17" or "21"
    - Validate source directory exists and is readable
    - Validate POM file exists and is valid XML
    - Log validation errors with descriptive messages
    - _Requirements: 1.1, 1.4, 1.6, 1.7, 7.1, 7.3_
  
  - [ ]* 2.4 Write unit tests for parameter validation
    - Test valid parameters pass validation
    - Test invalid target version rejection
    - Test missing source directory detection
    - Test missing POM file detection
    - Test malformed POM file handling
    - _Requirements: 1.1, 1.4, 1.6, 1.7_

- [x] 3. Implement Java code pattern detection
  - [x] 3.1 Create pattern detection module
    - Implement function to scan Java files in source directory recursively
    - Implement pattern detector for `javax.*` imports (migrate to `jakarta.*`)
    - Implement pattern detector for `java.util.Date` usage (migrate to `java.time`)
    - Implement pattern detector for deprecated collection APIs
    - Implement pattern detector for deprecated security APIs
    - Return list of detected patterns with file paths and line numbers
    - _Requirements: 2.1, 2.2, 2.5_
  
  - [ ]* 3.2 Write unit tests for pattern detection
    - Test detection of javax imports
    - Test detection of java.util.Date usage
    - Test no false positives on modern Java code
    - Test handling of empty source directory
    - Test handling of already-upgraded code
    - Test handling of malformed Java files
    - _Requirements: 2.1, 2.2_
  
  - [x] 3.3 Implement POM analysis for dependency updates
    - Parse POM file to extract current dependencies
    - Identify dependencies requiring version updates for target Java version
    - Create list of dependency updates with group ID, artifact ID, current version, target version
    - _Requirements: 2.6, 4.4_
  
  - [ ]* 3.4 Write unit tests for POM analysis
    - Test parsing valid POM files
    - Test identifying outdated dependencies
    - Test handling POM files without dependencies
    - Test handling invalid XML in POM
    - _Requirements: 2.6, 4.4_

- [x] 4. Checkpoint - Ensure analyzer core tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement OpenRewrite recipe generation
  - [x] 5.1 Create recipe generation module
    - Implement function to build OpenRewrite recipe YAML structure
    - Always include base migration recipe (`org.openrewrite.java.migrate.UpgradeToJava17` or `UpgradeToJava21`)
    - Add specific recipes based on detected patterns (JAXB, JAXWS, javax-to-jakarta)
    - Add dependency version update recipes
    - Add POM property update recipes for Java version
    - Write recipe YAML to output file
    - _Requirements: 2.3, 2.4, 2.5, 2.6, 2.7_
  
  - [ ]* 5.2 Write unit tests for recipe generation
    - Test recipe generation for Java 17 target
    - Test recipe generation for Java 21 target
    - Test recipe includes base migration recipe
    - Test recipe includes pattern-specific recipes
    - Test recipe YAML is valid
    - _Requirements: 2.3, 2.4, 2.5, 2.6_
  
  - [x] 5.3 Implement recipe output and logging
    - Output generated recipe file path to stdout on success
    - Log recipe generation progress to stderr
    - Log detected patterns and selected recipes
    - Handle file write errors gracefully
    - _Requirements: 2.7, 2.8, 7.1, 7.4, 8.8_
  
  - [ ]* 5.4 Write snapshot tests for recipe validation
    - Create snapshot test for Java 17 recipe structure
    - Create snapshot test for Java 21 recipe structure
    - Verify recipe matches expected YAML format
    - _Requirements: 2.3_

- [x] 6. Implement GitHub Actions workflow
  - [x] 6.1 Create workflow file with inputs and triggers
    - Create `.github/workflows/java-upgrade-pipeline.yml`
    - Define workflow_dispatch trigger
    - Define input parameters: `target_version` (choice: 17, 21), `source_directory` (string, default: src/main/java), `pom_file` (string, default: pom.xml)
    - _Requirements: 1.1, 1.2, 1.3, 1.5, 9.1, 9.2_
  
  - [x] 6.2 Implement environment setup steps
    - Add checkout step to clone repository
    - Add setup-java action to install JDK 8 (for initial build)
    - Add setup-java action to install target JDK (17 or 21)
    - Add setup-python action to install Python 3.9+
    - Install Python dependencies from requirements file
    - _Requirements: 9.2_
  
  - [x] 6.3 Implement parameter validation step
    - Validate source_directory exists
    - Validate pom_file exists
    - Validate target_version is 17 or 21
    - Fail workflow with descriptive error if validation fails
    - Log all parameter values at workflow start
    - _Requirements: 1.4, 1.6, 1.7, 7.1, 7.5_
  
  - [x] 6.4 Implement analyzer execution step
    - Execute Python analyzer script with workflow inputs
    - Capture analyzer stdout to get recipe file path
    - Capture analyzer stderr for error logging
    - Fail workflow if analyzer exits with non-zero status
    - Log analyzer execution start and completion time
    - _Requirements: 2.7, 2.8, 7.1, 7.4, 9.8_

- [x] 7. Implement OpenRewrite execution in workflow
  - [x] 7.1 Create OpenRewrite execution step
    - Execute Maven command: `mvn -U org.openrewrite.maven:rewrite-maven-plugin:run`
    - Pass recipe file location via `-Drewrite.configLocation` parameter
    - Pass active recipe name via `-Drewrite.activeRecipes` parameter
    - Capture OpenRewrite output for logging
    - Continue workflow on transformation errors (non-critical)
    - Log transformation warnings but don't fail pipeline
    - _Requirements: 3.1, 3.2, 3.3, 3.6, 7.2_
  
  - [x] 7.2 Implement POM file update verification
    - Verify maven.compiler.source property updated to target version
    - Verify maven.compiler.target property updated to target version
    - Verify java.version property updated if present
    - Verify POM maintains valid XML formatting
    - Log POM update status
    - _Requirements: 3.4, 4.1, 4.2, 4.3, 4.5, 4.6_

- [x] 8. Implement build validation
  - [x] 8.1 Create build validation step
    - Set JAVA_HOME to target JDK version
    - Execute Maven command: `mvn clean compile`
    - Capture Maven output to build log file
    - Include test compilation in build process
    - _Requirements: 5.1, 5.2, 5.6_
  
  - [x] 8.2 Implement build result handling
    - On build success: log success message with build duration
    - On build failure: capture and log compilation errors
    - On build failure: fail workflow with descriptive error message
    - Make build log file available as workflow artifact
    - _Requirements: 5.3, 5.4, 5.5, 5.7, 7.3, 9.4_

- [x] 9. Checkpoint - Ensure workflow core functionality complete
  - Ensure all tests pass, ask the user if questions arise.

- [x] 10. Implement migration report generation
  - [x] 10.1 Create report generator script
    - Create `scripts/generate_report.py` or bash script
    - Parse OpenRewrite output to extract transformation counts
    - Parse build log to extract build status and errors
    - Aggregate analyzer logs for patterns detected
    - _Requirements: 6.1, 6.2, 6.3, 6.4_
  
  - [x] 10.2 Generate Markdown report
    - Create report with sections: Summary, Files Modified, Transformations Applied, Build Validation, Artifacts
    - Include original and target Java versions
    - Include file modification counts
    - Include transformation counts per recipe
    - Include build validation status
    - Include compilation error summary if build failed
    - Write report to `migration-report.md`
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.8_
  
  - [x] 10.3 Integrate report generation into workflow
    - Add report generation step after build validation
    - Generate report even if build fails
    - Upload migration report as workflow artifact
    - _Requirements: 6.7, 9.3_

- [x] 11. Implement comprehensive logging
  - [x] 11.1 Add logging to all workflow steps
    - Log timestamp and component name for each step
    - Log start and completion time of major steps
    - Aggregate all logs into `pipeline.log` file
    - _Requirements: 7.1, 7.4, 7.6_
  
  - [x] 11.2 Implement error logging
    - Log error messages with timestamp and component name
    - Log critical errors with exit codes
    - Preserve partial analysis results on error
    - Upload pipeline log as workflow artifact even on failure
    - _Requirements: 7.1, 7.3, 7.6, 7.7, 9.4_

- [x] 12. Implement workflow artifact uploads
  - [x] 12.1 Add artifact upload steps
    - Upload migration report as artifact
    - Upload pipeline log as artifact
    - Upload generated OpenRewrite recipe as artifact
    - Upload build log as artifact
    - Set artifact retention to 90 days
    - _Requirements: 9.3, 9.4, 9.5_
  
  - [x] 12.2 Implement workflow status handling
    - Set workflow status to success when build succeeds
    - Set workflow status to failure with descriptive message when build fails
    - Display progress updates in GitHub Actions UI for each step
    - _Requirements: 9.6, 9.7, 9.8_

- [x] 13. Implement idempotency and safety features
  - [x] 13.1 Add idempotency checks to analyzer
    - Detect if source code is already at target Java version
    - Skip transformations if already upgraded
    - Report "no changes needed" in pipeline log
    - _Requirements: 10.1, 10.2, 10.3, 10.4_
  
  - [x] 13.2 Implement safety constraints
    - Ensure pipeline only modifies files in source directory
    - Validate paths don't escape repository root
    - Preserve file structure and package organization
    - _Requirements: 3.7, 10.5_
  
  - [ ]* 13.3 Write integration tests for idempotency
    - Test running pipeline twice on same codebase produces consistent results
    - Test running pipeline on already-upgraded code skips transformations
    - Test no duplicate transformations occur
    - _Requirements: 10.1, 10.2, 10.3, 10.4_

- [x] 14. Create test fixtures
  - [x] 14.1 Create Java 8 test project fixture
    - Create `test/fixtures/java8-project/` with sample Java 8 code
    - Include javax imports, java.util.Date usage, deprecated APIs
    - Include valid pom.xml with Java 8 configuration
    - _Requirements: 2.1, 2.2_
  
  - [x] 14.2 Create Java 11 test project fixture
    - Create `test/fixtures/java11-project/` with sample Java 11 code
    - Include pom.xml with Java 11 configuration
    - _Requirements: 10.3_
  
  - [x] 14.3 Create already-upgraded test project fixture
    - Create `test/fixtures/already-java17/` with Java 17 code
    - Include jakarta imports, java.time API usage
    - Include pom.xml with Java 17 configuration
    - _Requirements: 10.3, 10.4_
  
  - [x] 14.4 Create broken project fixture for error testing
    - Create `test/fixtures/broken-project/` with intentional compilation errors
    - Use for testing build failure handling
    - _Requirements: 5.4, 5.5_

- [ ] 15. Implement integration tests
  - [ ]* 15.1 Write end-to-end pipeline test for Java 8 to 17 upgrade
    - Create test workflow that runs pipeline on java8-project fixture
    - Verify build succeeds after upgrade
    - Verify POM updated to Java 17
    - Verify migration report generated
    - _Requirements: 1.1, 1.2, 1.3, 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 5.1, 5.2, 6.1, 6.7_
  
  - [ ]* 15.2 Write end-to-end pipeline test for Java 8 to 21 upgrade
    - Create test workflow that runs pipeline on java8-project fixture with target 21
    - Verify build succeeds after upgrade
    - Verify POM updated to Java 21
    - _Requirements: 1.1, 3.1, 3.2, 3.3, 3.4, 4.1, 4.2, 5.1, 5.2_
  
  - [ ]* 15.3 Write integration test for build failure handling
    - Run pipeline on broken-project fixture
    - Verify pipeline fails with descriptive error
    - Verify migration report generated with error details
    - Verify build log captured
    - _Requirements: 5.4, 5.5, 6.8, 7.3, 9.7_
  
  - [ ]* 15.4 Write integration test for idempotency
    - Run pipeline twice on same fixture
    - Verify second run detects no changes needed
    - Verify consistent results between runs
    - _Requirements: 10.1, 10.2, 10.3, 10.4_

- [x] 16. Final checkpoint - Complete system validation
  - Run all unit tests and verify 90%+ coverage for Python analyzer
  - Run all integration tests and verify end-to-end functionality
  - Test workflow manually with test fixtures
  - Verify all artifacts are uploaded correctly
  - Verify error handling works for all error scenarios
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- The Python analyzer is built first to enable independent testing before workflow integration
- Test fixtures are created early to support integration testing
- Checkpoints ensure incremental validation at key milestones
- The design document does not include Correctness Properties, so property-based tests are not included
- Unit tests and integration tests provide comprehensive coverage for this infrastructure automation feature
