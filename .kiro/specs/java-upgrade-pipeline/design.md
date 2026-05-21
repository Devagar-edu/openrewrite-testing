# Design Document: Java Upgrade Pipeline

## Overview

The Java Upgrade Pipeline is a GitHub Actions-based automation system that orchestrates the migration of Java projects from legacy versions (Java 8) to modern versions (Java 17 or 21). The system consists of three primary components working in concert:

1. **GitHub Actions Workflow**: Orchestrates the entire pipeline, manages parameters, and coordinates component execution
2. **Python Analyzer**: Examines Java source code and dynamically generates OpenRewrite migration recipes tailored to the specific codebase
3. **OpenRewrite Executor**: Applies the generated recipes to transform Java source code and update build configurations

The pipeline follows a linear execution model: parameter validation → code analysis → recipe generation → code transformation → build validation → report generation. Each stage produces artifacts that feed into subsequent stages, with comprehensive error handling and logging throughout.

**Key Design Principles:**
- **Idempotency**: Safe to run multiple times on the same codebase
- **Transparency**: Comprehensive logging and reporting at each stage
- **Fail-fast validation**: Early parameter and environment validation to prevent wasted execution
- **Artifact preservation**: All intermediate outputs (recipes, logs, reports) are preserved for debugging

## Architecture

### System Architecture

The pipeline follows a **sequential pipeline architecture** where each component completes before the next begins:

```mermaid
graph TD
    A[GitHub Actions Trigger] --> B[Parameter Validation]
    B --> C[Environment Setup]
    C --> D[Python Analyzer]
    D --> E[Recipe Generation]
    E --> F[OpenRewrite Execution]
    F --> G[POM Updates]
    G --> H[Build Validation]
    H --> I[Report Generation]
    I --> J[Artifact Upload]
    
    D -.->|Scans| K[Java Source Files]
    F -.->|Transforms| K
    G -.->|Updates| L[pom.xml]
    H -.->|Compiles| M[Maven Project]
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant GHA as GitHub Actions
    participant Validator as Parameter Validator
    participant Analyzer as Python Analyzer
    participant OR as OpenRewrite
    participant Maven as Maven Build
    participant Reporter as Report Generator
    
    GHA->>Validator: Validate inputs
    Validator->>GHA: Parameters OK
    GHA->>Analyzer: Analyze(source_dir, target_version)
    Analyzer->>Analyzer: Scan Java files
    Analyzer->>Analyzer: Identify patterns
    Analyzer->>GHA: Recipe file path
    GHA->>OR: Execute recipe
    OR->>OR: Transform source files
    OR->>OR: Update POM
    OR->>GHA: Transformation complete
    GHA->>Maven: mvn clean compile
    Maven->>GHA: Build result
    GHA->>Reporter: Generate report
    Reporter->>GHA: Migration report
    GHA->>GHA: Upload artifacts
```

### Deployment Architecture

The pipeline executes entirely within GitHub Actions infrastructure:

- **Runner Environment**: Ubuntu-latest (GitHub-hosted runner)
- **Java Runtime**: Multiple JDK versions installed (8, 17, 21) via `actions/setup-java`
- **Python Runtime**: Python 3.9+ for analyzer script
- **Maven**: Pre-installed on GitHub runners
- **Artifacts Storage**: GitHub Actions artifact storage (90-day retention)

## Components and Interfaces

### 1. GitHub Actions Workflow

**File**: `.github/workflows/java-upgrade-pipeline.yml`

**Responsibilities:**
- Accept and validate workflow dispatch parameters
- Orchestrate component execution in correct sequence
- Manage environment setup (JDK versions, Python dependencies)
- Handle error propagation and workflow failure
- Upload artifacts to GitHub Actions storage
- Provide progress feedback in GitHub UI

**Interface (Workflow Inputs):**
```yaml
inputs:
  target_version:
    description: 'Target Java version (17 or 21)'
    required: true
    type: choice
    options:
      - '17'
      - '21'
  source_directory:
    description: 'Path to Java source files'
    required: true
    type: string
    default: 'src/main/java'
  pom_file:
    description: 'Path to pom.xml'
    required: true
    type: string
    default: 'pom.xml'
```

**Key Steps:**
1. **Checkout**: Clone repository code
2. **Setup Java**: Install JDK 8 (for initial build) and target JDK (17 or 21)
3. **Setup Python**: Install Python 3.9+ and dependencies
4. **Validate Parameters**: Check paths exist, version is valid
5. **Run Analyzer**: Execute Python script with parameters
6. **Execute OpenRewrite**: Run Maven plugin with generated recipe
7. **Validate Build**: Compile with target JDK
8. **Generate Report**: Create migration summary
9. **Upload Artifacts**: Store recipe, logs, and report

### 2. Python Analyzer

**File**: `scripts/analyze_java_code.py`

**Responsibilities:**
- Scan Java source files in specified directory
- Identify Java 8-specific patterns requiring migration
- Detect deprecated APIs and libraries
- Generate OpenRewrite recipe YAML dynamically
- Output recipe file path for pipeline consumption

**Interface (Command-Line):**
```python
python analyze_java_code.py \
  --target-version {17|21} \
  --source-dir <path> \
  --pom-file <path> \
  --output-recipe <path>  # Optional, defaults to 'generated-recipe.yml'
```

**Exit Codes:**
- `0`: Success, recipe generated
- `1`: Invalid arguments
- `2`: Source directory not found or inaccessible
- `3`: POM file not found or invalid
- `4`: Analysis error (e.g., file read failure)

**Output:**
- **stdout**: Path to generated recipe file
- **stderr**: Error messages and warnings
- **File**: Generated OpenRewrite recipe YAML

**Analysis Patterns Detected:**
- Java 8 lambda syntax requiring updates
- `java.util.Date` usage (migrate to `java.time`)
- Deprecated `javax.*` packages (migrate to `jakarta.*` for Java 17+)
- Legacy collection APIs
- Deprecated security APIs
- Library dependencies requiring version updates

**Recipe Generation Logic:**
The analyzer builds a composite OpenRewrite recipe by:
1. Always including base migration recipe (`org.openrewrite.java.migrate.UpgradeToJava17` or `UpgradeToJava21`)
2. Adding specific recipes based on detected patterns
3. Including dependency version updates from POM analysis
4. Configuring POM property updates for Java version

### 3. OpenRewrite Executor

**Execution Method**: Maven plugin invocation

**Command:**
```bash
mvn -U org.openrewrite.maven:rewrite-maven-plugin:run \
  -Drewrite.configLocation=generated-recipe.yml \
  -Drewrite.activeRecipes=com.pipeline.JavaUpgradeRecipe
```

**Responsibilities:**
- Parse generated recipe YAML
- Load Java source files into LST (Lossless Semantic Tree)
- Apply transformation recipes in sequence
- Update POM file with new Java version properties
- Write transformed files back to disk
- Generate transformation report

**Configuration:**
OpenRewrite is invoked without modifying the project's `pom.xml`. The recipe is provided externally via `-Drewrite.configLocation`.

### 4. Build Validator

**Execution Method**: Maven compile goal

**Command:**
```bash
mvn clean compile -DskipTests=false
```

**Responsibilities:**
- Compile upgraded source code with target JDK
- Compile test sources
- Report compilation errors with file and line numbers
- Fail pipeline if compilation fails
- Generate build log for artifact storage

**Environment:**
- Uses target JDK version (17 or 21) set via `JAVA_HOME`
- Respects updated POM compiler settings
- Includes test compilation to catch test-specific issues

### 5. Report Generator

**Implementation**: Bash script or Python script

**Responsibilities:**
- Aggregate information from all pipeline stages
- Parse OpenRewrite output for transformation counts
- Extract build results (success/failure, error messages)
- Generate Markdown-formatted migration report
- Include metadata (timestamps, versions, file counts)

**Report Structure:**
```markdown
# Java Upgrade Migration Report

## Summary
- **Original Version**: Java 8
- **Target Version**: Java {17|21}
- **Migration Date**: {timestamp}
- **Status**: {Success|Failed}

## Files Modified
- **Total Files Scanned**: {count}
- **Files Modified**: {count}
- **Files Unchanged**: {count}

## Transformations Applied
### Recipe: {recipe_name}
- **Transformations**: {count}
- **Files Affected**: {count}

## Build Validation
- **Status**: {Success|Failed}
- **Compilation Errors**: {count}
- **Error Details**: {if failed}

## Artifacts
- Recipe File: `generated-recipe.yml`
- Pipeline Log: `pipeline.log`
- Build Log: `build.log`
```

## Data Models

### 1. Pipeline Configuration

**Structure**: GitHub Actions workflow inputs (YAML)

```yaml
target_version: string  # "17" or "21"
source_directory: string  # Path relative to repo root
pom_file: string  # Path relative to repo root
```

**Validation Rules:**
- `target_version` must be exactly "17" or "21"
- `source_directory` must exist and be readable
- `pom_file` must exist and be valid XML
- Paths must not escape repository root (security)

### 2. OpenRewrite Recipe

**Format**: YAML (OpenRewrite declarative recipe format)

**Schema** ([source](https://docs.openrewrite.org/reference/yaml-format-reference)):
```yaml
type: specs.openrewrite.org/v1beta/recipe
name: string  # Fully qualified recipe name
displayName: string  # Human-readable name
description: string  # Recipe description
recipeList:
  - recipeName: string
    configuration:
      key: value
```

**Example Generated Recipe:**
```yaml
---
type: specs.openrewrite.org/v1beta/recipe
name: com.pipeline.JavaUpgradeRecipe
displayName: Java 8 to 17 Upgrade
description: Automated migration recipe generated for Java 17 upgrade.
recipeList:
  - org.openrewrite.java.migrate.UpgradeToJava17
  - org.openrewrite.java.migrate.JavaVersion17:
      version: 17
  - org.openrewrite.java.migrate.javax.AddJaxbDependencies
  - org.openrewrite.java.migrate.javax.AddJaxwsDependencies
```

### 3. Analysis Result

**Internal Data Structure** (Python analyzer)

```python
@dataclass
class AnalysisResult:
    patterns_detected: List[str]  # Pattern identifiers
    files_scanned: int
    deprecated_apis: List[DeprecatedAPI]
    dependency_updates: List[DependencyUpdate]
    recipe_components: List[str]  # OpenRewrite recipe names
```

```python
@dataclass
class DeprecatedAPI:
    api_name: str  # e.g., "java.util.Date"
    file_path: str
    line_number: int
    replacement: str  # e.g., "java.time.LocalDate"
```

```python
@dataclass
class DependencyUpdate:
    group_id: str
    artifact_id: str
    current_version: str
    target_version: str
    reason: str  # Why update is needed
```

### 4. Migration Report

**Format**: Markdown

**Data Elements:**
- **Metadata**: Timestamp, versions, status
- **Statistics**: File counts, transformation counts
- **Recipe Details**: Applied recipes and their effects
- **Build Results**: Success/failure, error messages
- **Artifact References**: Links to generated files

### 5. Pipeline Log

**Format**: Plain text with structured entries

**Log Entry Structure:**
```
[TIMESTAMP] [COMPONENT] [LEVEL] Message
```

**Example:**
```
[2025-01-15T10:30:45Z] [VALIDATOR] [INFO] Validating parameters
[2025-01-15T10:30:45Z] [VALIDATOR] [INFO] Source directory exists: src/main/java
[2025-01-15T10:30:46Z] [ANALYZER] [INFO] Starting code analysis
[2025-01-15T10:30:50Z] [ANALYZER] [INFO] Detected pattern: javax_to_jakarta
[2025-01-15T10:30:51Z] [ANALYZER] [INFO] Recipe generated: generated-recipe.yml
```

## Error Handling

### Error Categories and Handling Strategy

#### 1. Parameter Validation Errors (Critical - Fail Immediately)

**Errors:**
- Invalid target version (not 17 or 21)
- Source directory does not exist
- POM file does not exist or is not valid XML
- Paths escape repository root

**Handling:**
- Log error with descriptive message
- Exit workflow with failure status
- Do not proceed to analysis stage

**Example:**
```bash
if [[ ! -d "$SOURCE_DIR" ]]; then
  echo "ERROR: Source directory not found: $SOURCE_DIR"
  exit 1
fi
```

#### 2. Analysis Errors (Critical - Fail Immediately)

**Errors:**
- Python script execution failure
- File read permission errors
- Recipe generation failure
- Invalid recipe YAML produced

**Handling:**
- Capture stderr from analyzer
- Log error details with file paths
- Exit workflow with failure status
- Preserve partial analysis results as artifact

**Example:**
```python
try:
    recipe = generate_recipe(analysis_result)
    validate_recipe_yaml(recipe)
except Exception as e:
    logger.error(f"Recipe generation failed: {e}")
    sys.exit(4)
```

#### 3. Transformation Errors (Non-Critical - Continue with Warnings)

**Errors:**
- OpenRewrite cannot parse specific files
- Transformation fails for specific patterns
- Some files cannot be written

**Handling:**
- Log warnings for each failure
- Continue with remaining transformations
- Include failure summary in migration report
- Do not fail pipeline (allow build validation to determine success)

**Rationale:** Partial transformations may still result in a buildable project. Build validation is the authoritative check.

#### 4. Build Validation Errors (Critical - Fail with Details)

**Errors:**
- Compilation errors in upgraded code
- Test compilation failures
- Maven execution failure

**Handling:**
- Capture full Maven output
- Parse and extract compilation errors
- Include error details in migration report
- Fail workflow with descriptive message
- Preserve build log as artifact

**Example:**
```bash
if ! mvn clean compile 2>&1 | tee build.log; then
  echo "ERROR: Build validation failed. See build.log for details."
  # Still generate report with failure details
  generate_report --status=failed --build-log=build.log
  exit 1
fi
```

#### 5. Report Generation Errors (Non-Critical - Warn Only)

**Errors:**
- Report generation script failure
- Artifact upload failure

**Handling:**
- Log warning
- Continue workflow
- Attempt to upload partial artifacts
- Do not fail pipeline if migration succeeded

### Error Logging Strategy

**Log Levels:**
- **INFO**: Normal operation progress
- **WARN**: Non-critical issues, partial failures
- **ERROR**: Critical failures requiring intervention

**Log Aggregation:**
All component logs are aggregated into `pipeline.log`:
```bash
{
  validate_parameters
  run_analyzer
  execute_openrewrite
  validate_build
  generate_report
} 2>&1 | tee pipeline.log
```

**Artifact Preservation:**
Even on failure, upload available artifacts:
- Partial recipe files
- Analysis logs
- Build logs
- Partial migration report

## Testing Strategy

### Testing Approach

This feature is **not suitable for property-based testing** because it involves:
- Infrastructure orchestration (GitHub Actions)
- External tool integration (OpenRewrite, Maven)
- File system operations and side effects
- Configuration and workflow automation

Instead, the testing strategy focuses on:
1. **Unit tests** for the Python analyzer logic
2. **Integration tests** for end-to-end pipeline execution
3. **Snapshot tests** for generated recipe validation
4. **Mock-based tests** for component interfaces

### 1. Unit Tests (Python Analyzer)

**Framework**: `pytest`

**Test Coverage:**

#### Pattern Detection Tests
```python
def test_detect_javax_imports():
    """Test detection of javax.* imports requiring migration"""
    source_code = """
    import javax.xml.bind.JAXBContext;
    import javax.ws.rs.GET;
    """
    patterns = detect_patterns(source_code)
    assert "javax_to_jakarta" in patterns

def test_detect_date_api_usage():
    """Test detection of java.util.Date usage"""
    source_code = "Date now = new Date();"
    patterns = detect_patterns(source_code)
    assert "date_to_time_api" in patterns

def test_no_patterns_in_modern_code():
    """Test that modern Java code doesn't trigger false positives"""
    source_code = """
    import java.time.LocalDate;
    LocalDate now = LocalDate.now();
    """
    patterns = detect_patterns(source_code)
    assert len(patterns) == 0
```

#### Recipe Generation Tests
```python
def test_generate_recipe_for_java_17():
    """Test recipe generation for Java 17 target"""
    analysis = AnalysisResult(
        patterns_detected=["javax_to_jakarta"],
        files_scanned=10,
        deprecated_apis=[],
        dependency_updates=[],
        recipe_components=[]
    )
    recipe = generate_recipe(analysis, target_version=17)
    assert "org.openrewrite.java.migrate.UpgradeToJava17" in recipe
    assert "org.openrewrite.java.migrate.javax.AddJaxbDependencies" in recipe

def test_generate_recipe_for_java_21():
    """Test recipe generation for Java 21 target"""
    analysis = AnalysisResult(
        patterns_detected=[],
        files_scanned=5,
        deprecated_apis=[],
        dependency_updates=[],
        recipe_components=[]
    )
    recipe = generate_recipe(analysis, target_version=21)
    assert "org.openrewrite.java.migrate.UpgradeToJava21" in recipe
```

#### CLI Interface Tests
```python
def test_cli_missing_required_args():
    """Test CLI fails with missing required arguments"""
    result = subprocess.run(
        ["python", "analyze_java_code.py"],
        capture_output=True
    )
    assert result.returncode == 1
    assert "required" in result.stderr.decode().lower()

def test_cli_invalid_target_version():
    """Test CLI rejects invalid target version"""
    result = subprocess.run(
        ["python", "analyze_java_code.py", 
         "--target-version", "11",
         "--source-dir", "src",
         "--pom-file", "pom.xml"],
        capture_output=True
    )
    assert result.returncode == 1
    assert "17 or 21" in result.stderr.decode()

def test_cli_success_output():
    """Test CLI outputs recipe path on success"""
    result = subprocess.run(
        ["python", "analyze_java_code.py",
         "--target-version", "17",
         "--source-dir", "test/fixtures/java8-project/src",
         "--pom-file", "test/fixtures/java8-project/pom.xml"],
        capture_output=True
    )
    assert result.returncode == 0
    assert "generated-recipe.yml" in result.stdout.decode()
```

#### Edge Case Tests
```python
def test_empty_source_directory():
    """Test handling of empty source directory"""
    result = analyze_directory("test/fixtures/empty-dir", "pom.xml", 17)
    assert result.files_scanned == 0
    assert len(result.patterns_detected) == 0

def test_already_upgraded_code():
    """Test detection of already-upgraded code"""
    # Code already at Java 17
    source_code = """
    import jakarta.xml.bind.JAXBContext;
    import java.time.LocalDate;
    """
    patterns = detect_patterns(source_code)
    assert len(patterns) == 0

def test_malformed_java_file():
    """Test handling of malformed Java files"""
    source_code = "public class Broken { // missing closing brace"
    # Should not crash, should log warning
    patterns = detect_patterns(source_code)
    # Patterns may or may not be detected, but should not raise exception
```

### 2. Integration Tests (End-to-End Pipeline)

**Framework**: GitHub Actions workflow testing with test fixtures

**Test Fixtures:**
- `test/fixtures/java8-project/`: Sample Java 8 project with known patterns
- `test/fixtures/java11-project/`: Sample Java 11 project
- `test/fixtures/already-java17/`: Project already at Java 17

**Test Scenarios:**

#### Test 1: Successful Java 8 to 17 Upgrade
```yaml
# .github/workflows/test-pipeline.yml
name: Test Pipeline - Java 8 to 17
on: [push]
jobs:
  test-upgrade:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run pipeline on test fixture
        uses: ./.github/workflows/java-upgrade-pipeline.yml
        with:
          target_version: '17'
          source_directory: 'test/fixtures/java8-project/src/main/java'
          pom_file: 'test/fixtures/java8-project/pom.xml'
      - name: Verify build success
        run: |
          cd test/fixtures/java8-project
          mvn clean compile
      - name: Verify POM updated
        run: |
          grep '<maven.compiler.source>17</maven.compiler.source>' \
            test/fixtures/java8-project/pom.xml
```

#### Test 2: Idempotency Check
```yaml
- name: Run pipeline twice
  run: |
    # First run
    python scripts/analyze_java_code.py \
      --target-version 17 \
      --source-dir test/fixtures/java8-project/src \
      --pom-file test/fixtures/java8-project/pom.xml
    
    # Second run on already-upgraded code
    python scripts/analyze_java_code.py \
      --target-version 17 \
      --source-dir test/fixtures/java8-project/src \
      --pom-file test/fixtures/java8-project/pom.xml
    
    # Should detect no changes needed
    grep "no changes needed" pipeline.log
```

#### Test 3: Build Failure Handling
```yaml
- name: Test build failure handling
  run: |
    # Use fixture with intentional compilation error
    python scripts/analyze_java_code.py \
      --target-version 17 \
      --source-dir test/fixtures/broken-project/src \
      --pom-file test/fixtures/broken-project/pom.xml
    
    # Pipeline should fail but generate report
    ! mvn clean compile
    test -f migration-report.md
    grep "Build validation failed" migration-report.md
```

### 3. Snapshot Tests (Recipe Validation)

**Framework**: `pytest` with snapshot plugin

**Purpose**: Ensure generated recipes match expected structure

```python
def test_recipe_snapshot_java17(snapshot):
    """Test generated recipe matches expected structure for Java 17"""
    analysis = create_sample_analysis()
    recipe_yaml = generate_recipe(analysis, target_version=17)
    snapshot.assert_match(recipe_yaml, "recipe_java17.yml")

def test_recipe_snapshot_java21(snapshot):
    """Test generated recipe matches expected structure for Java 21"""
    analysis = create_sample_analysis()
    recipe_yaml = generate_recipe(analysis, target_version=21)
    snapshot.assert_match(recipe_yaml, "recipe_java21.yml")
```

### 4. Mock-Based Tests (Component Interfaces)

**Framework**: `pytest` with `unittest.mock`

**Purpose**: Test component interactions without external dependencies

```python
@mock.patch('subprocess.run')
def test_openrewrite_execution(mock_run):
    """Test OpenRewrite is invoked with correct parameters"""
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=0, stdout=b"", stderr=b""
    )
    
    execute_openrewrite("generated-recipe.yml", "pom.xml")
    
    mock_run.assert_called_once()
    call_args = mock_run.call_args[0][0]
    assert "org.openrewrite.maven:rewrite-maven-plugin:run" in call_args
    assert "-Drewrite.configLocation=generated-recipe.yml" in call_args

@mock.patch('subprocess.run')
def test_maven_build_validation(mock_run):
    """Test Maven build is invoked with correct parameters"""
    mock_run.return_value = subprocess.CompletedProcess(
        args=[], returncode=0, stdout=b"BUILD SUCCESS", stderr=b""
    )
    
    result = validate_build("pom.xml", java_version=17)
    
    assert result.success is True
    mock_run.assert_called_once()
    call_args = mock_run.call_args[0][0]
    assert "mvn" in call_args
    assert "clean" in call_args
    assert "compile" in call_args
```

### Test Execution

**Local Development:**
```bash
# Run Python unit tests
pytest tests/unit/ -v

# Run integration tests (requires Docker for isolation)
pytest tests/integration/ -v

# Run all tests with coverage
pytest --cov=scripts --cov-report=html
```

**CI/CD:**
- Unit tests run on every pull request
- Integration tests run on merge to main
- Pipeline test fixtures run weekly to catch regressions

### Test Coverage Goals

- **Python Analyzer**: 90%+ line coverage
- **CLI Interface**: 100% coverage of argument combinations
- **Error Handling**: All error paths tested
- **Integration**: All 10 requirements validated end-to-end

