"""
AccelQ Integration Task for CumulusCI
Triggers test suites in AccelQ and waits for completion
"""
import os
import time
import requests
from cumulusci.core.tasks import BaseTask
from cumulusci.core.exceptions import TaskOptionsError, CumulusCIException


class AccelQTask(BaseTask):
    """Custom CumulusCI task to integrate with AccelQ test automation platform"""
    
    task_options = {
        "suite_name": {
            "description": "Name of the AccelQ test suite to execute",
            "required": True
        },
        "environment": {
            "description": "Target environment for test execution",
            "required": True
        },
        "wait_for_completion": {
            "description": "Wait for test execution to complete before proceeding",
            "required": False,
            "default": True
        },
        "timeout": {
            "description": "Maximum time to wait for test completion (in minutes)",
            "required": False,
            "default": 60
        },
        "api_url": {
            "description": "AccelQ API base URL",
            "required": False
        },
        "api_key": {
            "description": "AccelQ API key for authentication",
            "required": False
        }
    }
    
    def _init_options(self, kwargs):
        super()._init_options(kwargs)
        
        # Get API configuration from environment variables if not provided
        if not self.options.get("api_url"):
            self.options["api_url"] = os.getenv("ACCELQ_API_URL")
        if not self.options.get("api_key"):
            self.options["api_key"] = os.getenv("ACCELQ_API_KEY")
            
        # Validate required configuration
        if not self.options.get("api_url"):
            raise TaskOptionsError("AccelQ API URL must be provided via api_url option or ACCELQ_API_URL environment variable")
        if not self.options.get("api_key"):
            raise TaskOptionsError("AccelQ API key must be provided via api_key option or ACCELQ_API_KEY environment variable")
    
    def _run_task(self):
        """Execute the AccelQ test suite"""
        self.logger.info(f"Triggering AccelQ test suite: {self.options['suite_name']}")
        self.logger.info(f"Target environment: {self.options['environment']}")
        
        # Prepare API headers
        headers = {
            "Authorization": f"Bearer {self.options['api_key']}",
            "Content-Type": "application/json"
        }
        
        # Trigger test suite execution
        execution_id = self._trigger_test_suite(headers)
        
        if self.options["wait_for_completion"]:
            self._wait_for_completion(headers, execution_id)
        else:
            self.logger.info(f"Test suite triggered. Execution ID: {execution_id}")
            self.logger.info("Not waiting for completion as wait_for_completion is False")
    
    def _trigger_test_suite(self, headers):
        """Trigger the AccelQ test suite execution"""
        payload = {
            "suiteName": self.options["suite_name"],
            "environment": self.options["environment"],
            "triggerSource": "CumulusCI",
            "metadata": {
                "org_name": getattr(self, 'org_config', {}).get('name', 'unknown'),
                "project_name": self.project_config.project__name,
                "branch": os.getenv("GITHUB_REF_NAME", "unknown")
            }
        }
        
        try:
            response = requests.post(
                f"{self.options['api_url']}/api/v1/suites/execute",
                json=payload,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            execution_id = result.get("executionId")
            
            if not execution_id:
                raise CumulusCIException("Failed to get execution ID from AccelQ response")
                
            self.logger.info(f"✅ Test suite execution started. Execution ID: {execution_id}")
            return execution_id
            
        except requests.exceptions.RequestException as e:
            raise CumulusCIException(f"Failed to trigger AccelQ test suite: {str(e)}")
    
    def _wait_for_completion(self, headers, execution_id):
        """Wait for test suite execution to complete"""
        self.logger.info("Waiting for test execution to complete...")
        
        timeout_seconds = self.options["timeout"] * 60
        start_time = time.time()
        
        while time.time() - start_time < timeout_seconds:
            try:
                response = requests.get(
                    f"{self.options['api_url']}/api/v1/executions/{execution_id}",
                    headers=headers,
                    timeout=30
                )
                response.raise_for_status()
                
                result = response.json()
                status = result.get("status")
                
                if status == "COMPLETED":
                    self._handle_completion(result)
                    return
                elif status == "FAILED":
                    raise CumulusCIException(f"AccelQ test suite execution failed: {result.get('errorMessage', 'Unknown error')}")
                elif status in ["RUNNING", "QUEUED"]:
                    self.logger.info(f"Test execution status: {status}")
                    time.sleep(30)  # Wait 30 seconds before checking again
                else:
                    self.logger.warning(f"Unknown execution status: {status}")
                    time.sleep(30)
                    
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Error checking execution status: {str(e)}")
                time.sleep(30)
        
        # Timeout reached
        raise CumulusCIException(f"AccelQ test execution timed out after {self.options['timeout']} minutes")
    
    def _handle_completion(self, result):
        """Handle completed test execution"""
        total_tests = result.get("totalTests", 0)
        passed_tests = result.get("passedTests", 0)
        failed_tests = result.get("failedTests", 0)
        
        self.logger.info("🎉 AccelQ test suite execution completed!")
        self.logger.info(f"📊 Test Results:")
        self.logger.info(f"   Total Tests: {total_tests}")
        self.logger.info(f"   Passed: {passed_tests}")
        self.logger.info(f"   Failed: {failed_tests}")
        
        # Get report URL if available
        report_url = result.get("reportUrl")
        if report_url:
            self.logger.info(f"📋 Detailed Report: {report_url}")
        
        # Fail the task if there are test failures
        if failed_tests > 0:
            raise CumulusCIException(f"AccelQ test suite failed with {failed_tests} failing tests")
        
        self.logger.info("✅ All AccelQ tests passed successfully!")


class AccelQTriggerTask(AccelQTask):
    """Simplified version that just triggers tests without waiting"""
    
    def _init_options(self, kwargs):
        super()._init_options(kwargs)
        self.options["wait_for_completion"] = False


class AccelQStatusTask(BaseTask):
    """Task to check the status of an AccelQ execution"""
    
    task_options = {
        "execution_id": {
            "description": "AccelQ execution ID to check",
            "required": True
        },
        "api_url": {
            "description": "AccelQ API base URL",
            "required": False
        },
        "api_key": {
            "description": "AccelQ API key for authentication",
            "required": False
        }
    }
    
    def _init_options(self, kwargs):
        super()._init_options(kwargs)
        
        # Get API configuration from environment variables if not provided
        if not self.options.get("api_url"):
            self.options["api_url"] = os.getenv("ACCELQ_API_URL")
        if not self.options.get("api_key"):
            self.options["api_key"] = os.getenv("ACCELQ_API_KEY")
    
    def _run_task(self):
        """Check the status of an AccelQ execution"""
        headers = {
            "Authorization": f"Bearer {self.options['api_key']}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.get(
                f"{self.options['api_url']}/api/v1/executions/{self.options['execution_id']}",
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            status = result.get("status")
            
            self.logger.info(f"AccelQ Execution Status: {status}")
            
            if status == "COMPLETED":
                total_tests = result.get("totalTests", 0)
                passed_tests = result.get("passedTests", 0)
                failed_tests = result.get("failedTests", 0)
                
                self.logger.info(f"Total Tests: {total_tests}")
                self.logger.info(f"Passed: {passed_tests}")
                self.logger.info(f"Failed: {failed_tests}")
                
                report_url = result.get("reportUrl")
                if report_url:
                    self.logger.info(f"Report URL: {report_url}")
            
        except requests.exceptions.RequestException as e:
            raise CumulusCIException(f"Failed to check AccelQ execution status: {str(e)}")
