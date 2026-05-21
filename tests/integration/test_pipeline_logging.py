"""
Integration tests for Task 11: Comprehensive logging.

This test verifies:
- Pipeline log aggregation across all workflow steps
- Error logging with timestamps and component names
- Pipeline log artifact upload even on failure
"""

import pytest
import subprocess
import os
import re
from pathlib import Path


class TestPipelineLogging:
    """Integration tests for comprehensive pipeline logging (Task 11)."""
    
    def test_pipeline_log_structure(self):
        """Test that pipeline.log would contain all required components."""
        # This test verifies the workflow structure for logging
        # Read the workflow file and verify logging is configured
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Verify pipeline.log is initialized
        assert 'tee pipeline.log' in workflow_content, "Pipeline log initialization not found"
        
        # Verify all major steps append to pipeline.log
        assert 'tee -a pipeline.log' in workflow_content, "Pipeline log aggregation not found"
        
        # Count how many steps append to pipeline.log
        append_count = workflow_content.count('tee -a pipeline.log')
        assert append_count >= 6, f"Expected at least 6 steps to append to pipeline.log, found {append_count}"
        
        # Verify pipeline.log is uploaded as artifact
        assert 'name: pipeline-log' in workflow_content, "Pipeline log artifact upload not found"
        assert 'path: pipeline.log' in workflow_content, "Pipeline log path not configured"
        
        # Verify artifact upload has if: always() to ensure upload even on failure
        # Find the pipeline-log artifact section
        pipeline_log_section = workflow_content[workflow_content.find('name: pipeline-log'):]
        pipeline_log_section = pipeline_log_section[:pipeline_log_section.find('retention-days')]
        
        # Check if there's an if: always() before this section
        before_section = workflow_content[:workflow_content.find('name: pipeline-log')]
        last_if_always = before_section.rfind('if: always()')
        last_step = before_section.rfind('- name:')
        
        assert last_if_always > last_step, "Pipeline log upload should have 'if: always()' to ensure upload on failure"
    
    def test_timestamp_logging_format(self):
        """Test that timestamps are logged in ISO 8601 format."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Verify timestamp format is used
        timestamp_pattern = r'date -u \+"%Y-%m-%dT%H:%M:%SZ"'
        matches = re.findall(timestamp_pattern, workflow_content)
        
        assert len(matches) >= 8, f"Expected at least 8 timestamp logs, found {len(matches)}"
    
    def test_component_name_logging(self):
        """Test that component names are logged for each step."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Verify component names are logged
        required_components = [
            'Parameter Validation',
            'Analyzer Execution',
            'OpenRewrite Execution',
            'POM File Update Verification',
            'Build Validation',
            'Migration Report Generation'
        ]
        
        for component in required_components:
            assert component in workflow_content, f"Component '{component}' logging not found"
    
    def test_start_and_completion_time_logging(self):
        """Test that start and completion times are logged for major steps."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Verify start time logging
        assert workflow_content.count('Start time:') >= 4, "Not enough start time logs"
        
        # Verify completion time logging
        assert workflow_content.count('End time:') >= 4, "Not enough end time logs"
        
        # Verify completion messages
        assert 'Completed Successfully' in workflow_content or 'Completed ===' in workflow_content
    
    def test_error_logging_with_exit_codes(self):
        """Test that errors are logged with exit codes."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Verify error logging with exit codes
        assert 'ERROR:' in workflow_content, "Error logging not found"
        assert 'exit code' in workflow_content.lower(), "Exit code logging not found"
        
        # Verify critical errors cause workflow failure
        assert 'exit 1' in workflow_content, "Critical error handling not found"
    
    def test_log_aggregation_coverage(self):
        """Test that all major workflow steps contribute to pipeline.log."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Extract all step names
        step_pattern = r'- name: (.+)'
        steps = re.findall(step_pattern, workflow_content)
        
        # Steps that should log to pipeline.log
        logging_steps = [
            'Initialize pipeline log',
            'Validate parameters',
            'Execute analyzer',
            'Execute OpenRewrite transformations',
            'Verify POM file updates',
            'Build validation',
            'Generate migration report'
        ]
        
        for step in logging_steps:
            assert step in steps, f"Expected logging step '{step}' not found"
    
    def test_partial_results_preservation_on_error(self):
        """Test that partial analysis results are preserved on error."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Verify that artifacts are uploaded with if: always()
        artifact_sections = workflow_content.split('uses: actions/upload-artifact@v3')
        
        # Check that most artifact uploads have if: always()
        always_count = 0
        for section in artifact_sections[1:]:  # Skip first split (before first artifact)
            # Look backwards from this artifact to find if: always()
            before_artifact = workflow_content[:workflow_content.find(section)]
            if 'if: always()' in before_artifact[-200:]:  # Check last 200 chars before artifact
                always_count += 1
        
        assert always_count >= 4, f"Expected at least 4 artifacts with 'if: always()', found {always_count}"
    
    def test_workflow_yaml_syntax_valid(self):
        """Test that the workflow YAML syntax is valid."""
        import yaml
        
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            try:
                yaml.safe_load(f)
            except yaml.YAMLError as e:
                pytest.fail(f"Workflow YAML syntax is invalid: {e}")
    
    def test_logging_requirements_coverage(self):
        """Test that all logging requirements are met."""
        workflow_path = '.github/workflows/java-upgrade-pipeline.yml'
        
        with open(workflow_path, 'r') as f:
            workflow_content = f.read()
        
        # Requirement 7.1: Log error messages with timestamp and component name
        assert 'ERROR:' in workflow_content
        assert 'date -u' in workflow_content
        assert '===' in workflow_content  # Component name markers
        
        # Requirement 7.4: Log start and completion time of major steps
        assert 'Start time:' in workflow_content
        assert 'End time:' in workflow_content
        
        # Requirement 7.6: Aggregate all logs into pipeline.log
        assert 'pipeline.log' in workflow_content
        assert 'tee -a pipeline.log' in workflow_content
        
        # Requirement 7.7: Make pipeline log available as artifact
        assert 'name: pipeline-log' in workflow_content
        
        # Requirement 9.4: Upload artifacts even on failure
        assert 'if: always()' in workflow_content
