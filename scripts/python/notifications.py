"""
Notification Task for CumulusCI
Sends deployment notifications to external systems (Slack, Teams, JIRA)
"""
import os
import json
import requests
from datetime import datetime
from cumulusci.core.tasks import BaseTask
from cumulusci.core.exceptions import TaskOptionsError, CumulusCIException


class NotificationTask(BaseTask):
    """Custom CumulusCI task to send notifications to external systems"""
    
    task_options = {
        "message": {
            "description": "Notification message to send",
            "required": True
        },
        "webhook_url": {
            "description": "Slack/Teams webhook URL for notifications",
            "required": False
        },
        "channels": {
            "description": "Comma-separated list of notification channels",
            "required": False
        },
        "include_metadata": {
            "description": "Include deployment metadata in notification",
            "required": False,
            "default": True
        },
        "notification_type": {
            "description": "Type of notification (success, warning, error, info)",
            "required": False,
            "default": "info"
        },
        "jira_enabled": {
            "description": "Enable JIRA ticket updates",
            "required": False,
            "default": False
        }
    }
    
    def _init_options(self, kwargs):
        super()._init_options(kwargs)
        
        # Get webhook URL from environment if not provided
        if not self.options.get("webhook_url"):
            self.options["webhook_url"] = os.getenv("SLACK_WEBHOOK_URL") or os.getenv("TEAMS_WEBHOOK_URL")
    
    def _run_task(self):
        """Send notifications to configured channels"""
        message = self.options["message"]
        
        self.logger.info(f"Sending notification: {message}")
        
        # Prepare metadata if requested
        metadata = {}
        if self.options["include_metadata"]:
            metadata = self._gather_metadata()
        
        # Send to configured channels
        if self.options.get("webhook_url"):
            self._send_webhook_notification(message, metadata)
        
        if self.options["jira_enabled"]:
            self._update_jira_ticket(message, metadata)
        
        self.logger.info("✅ Notifications sent successfully")
    
    def _gather_metadata(self):
        """Gather deployment metadata"""
        metadata = {
            "timestamp": datetime.now().isoformat(),
            "project": self.project_config.project__name,
            "org": getattr(self, 'org_config', {}).get('name', 'unknown'),
            "branch": os.getenv("GITHUB_REF_NAME", "unknown"),
            "commit": os.getenv("GITHUB_SHA", "unknown"),
            "actor": os.getenv("GITHUB_ACTOR", "unknown"),
            "workflow": os.getenv("GITHUB_WORKFLOW", "unknown"),
            "run_id": os.getenv("GITHUB_RUN_ID", "unknown")
        }
        
        # Add org-specific metadata if available
        if hasattr(self, 'org_config') and self.org_config:
            metadata.update({
                "org_type": self.org_config.config.get('org_type', 'unknown'),
                "instance_url": self.org_config.config.get('instance_url', 'unknown')
            })
        
        return metadata
    
    def _send_webhook_notification(self, message, metadata):
        """Send notification via webhook (Slack/Teams)"""
        webhook_url = self.options["webhook_url"]
        
        if not webhook_url:
            self.logger.warning("No webhook URL configured, skipping webhook notification")
            return
        
        # Determine if it's a Slack or Teams webhook
        is_slack = "hooks.slack.com" in webhook_url
        is_teams = "webhook.office.com" in webhook_url
        
        try:
            if is_slack:
                self._send_slack_notification(webhook_url, message, metadata)
            elif is_teams:
                self._send_teams_notification(webhook_url, message, metadata)
            else:
                # Generic webhook
                self._send_generic_webhook(webhook_url, message, metadata)
                
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to send webhook notification: {str(e)}")
            # Don't fail the entire task for notification failures
    
    def _send_slack_notification(self, webhook_url, message, metadata):
        """Send Slack-formatted notification"""
        notification_type = self.options["notification_type"]
        
        # Color coding for different notification types
        color_map = {
            "success": "good",
            "warning": "warning", 
            "error": "danger",
            "info": "#36a64f"
        }
        
        # Emoji mapping
        emoji_map = {
            "success": "✅",
            "warning": "⚠️",
            "error": "❌",
            "info": "ℹ️"
        }
        
        color = color_map.get(notification_type, "#36a64f")
        emoji = emoji_map.get(notification_type, "ℹ️")
        
        payload = {
            "text": f"{emoji} CumulusCI Deployment Notification",
            "attachments": [{
                "color": color,
                "fields": [
                    {
                        "title": "Message",
                        "value": message,
                        "short": False
                    }
                ]
            }]
        }
        
        # Add metadata fields if available
        if metadata:
            attachment = payload["attachments"][0]
            attachment["fields"].extend([
                {
                    "title": "Project",
                    "value": metadata.get("project", "N/A"),
                    "short": True
                },
                {
                    "title": "Org",
                    "value": metadata.get("org", "N/A"),
                    "short": True
                },
                {
                    "title": "Branch",
                    "value": metadata.get("branch", "N/A"),
                    "short": True
                },
                {
                    "title": "Commit",
                    "value": metadata.get("commit", "N/A")[:8] if metadata.get("commit") != "unknown" else "N/A",
                    "short": True
                }
            ])
            
            if metadata.get("run_id", "unknown") != "unknown":
                run_url = f"https://github.com/{os.getenv('GITHUB_REPOSITORY', 'unknown')}/actions/runs/{metadata.get('run_id')}"
                attachment["fields"].append({
                    "title": "GitHub Actions Run",
                    "value": f"<{run_url}|View Run>",
                    "short": False
                })
        
        response = requests.post(webhook_url, json=payload, timeout=30)
        response.raise_for_status()
        self.logger.info("📱 Slack notification sent successfully")
    
    def _send_teams_notification(self, webhook_url, message, metadata):
        """Send Microsoft Teams-formatted notification"""
        notification_type = self.options["notification_type"]
        
        # Color coding for Teams
        color_map = {
            "success": "00FF00",
            "warning": "FFAA00",
            "error": "FF0000", 
            "info": "0078D4"
        }
        
        color = color_map.get(notification_type, "0078D4")
        
        payload = {
            "@type": "MessageCard",
            "@context": "http://schema.org/extensions",
            "themeColor": color,
            "summary": "CumulusCI Deployment Notification",
            "sections": [{
                "activityTitle": "CumulusCI Deployment Notification",
                "activitySubtitle": message,
                "facts": []
            }]
        }
        
        # Add metadata facts if available
        if metadata:
            facts = payload["sections"][0]["facts"]
            facts.extend([
                {"name": "Project", "value": metadata.get("project", "N/A")},
                {"name": "Org", "value": metadata.get("org", "N/A")},
                {"name": "Branch", "value": metadata.get("branch", "N/A")},
                {"name": "Commit", "value": metadata.get("commit", "N/A")[:8] if metadata.get("commit") != "unknown" else "N/A"},
                {"name": "Timestamp", "value": metadata.get("timestamp", "N/A")}
            ])
        
        response = requests.post(webhook_url, json=payload, timeout=30)
        response.raise_for_status()
        self.logger.info("📧 Teams notification sent successfully")
    
    def _send_generic_webhook(self, webhook_url, message, metadata):
        """Send generic webhook notification"""
        payload = {
            "message": message,
            "notification_type": self.options["notification_type"],
            "metadata": metadata,
            "source": "CumulusCI"
        }
        
        response = requests.post(webhook_url, json=payload, timeout=30)
        response.raise_for_status()
        self.logger.info("🌐 Generic webhook notification sent successfully")
    
    def _update_jira_ticket(self, message, metadata):
        """Update JIRA ticket with deployment information"""
        jira_url = os.getenv("JIRA_BASE_URL")
        jira_token = os.getenv("JIRA_API_TOKEN")
        jira_user = os.getenv("JIRA_USERNAME")
        
        if not all([jira_url, jira_token, jira_user]):
            self.logger.warning("JIRA credentials not configured, skipping JIRA update")
            return
        
        # Try to extract ticket ID from branch name or commit message
        ticket_id = self._extract_jira_ticket_id(metadata)
        
        if not ticket_id:
            self.logger.info("No JIRA ticket ID found, skipping JIRA update")
            return
        
        try:
            # Add comment to JIRA ticket
            comment_payload = {
                "body": f"*CumulusCI Deployment Update*\n\n{message}\n\n" +
                       f"Project: {metadata.get('project', 'N/A')}\n" +
                       f"Org: {metadata.get('org', 'N/A')}\n" +
                       f"Branch: {metadata.get('branch', 'N/A')}\n" +
                       f"Commit: {metadata.get('commit', 'N/A')}\n" +
                       f"Timestamp: {metadata.get('timestamp', 'N/A')}"
            }
            
            auth = (jira_user, jira_token)
            headers = {"Content-Type": "application/json"}
            
            response = requests.post(
                f"{jira_url}/rest/api/2/issue/{ticket_id}/comment",
                json=comment_payload,
                auth=auth,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            self.logger.info(f"🎫 JIRA ticket {ticket_id} updated successfully")
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Failed to update JIRA ticket {ticket_id}: {str(e)}")
    
    def _extract_jira_ticket_id(self, metadata):
        """Extract JIRA ticket ID from branch name or commit message"""
        import re
        
        # Common JIRA ticket patterns
        jira_pattern = r'[A-Z]{2,}-\d+'
        
        # Check branch name first
        branch = metadata.get("branch", "")
        match = re.search(jira_pattern, branch, re.IGNORECASE)
        if match:
            return match.group().upper()
        
        # Check commit message if available
        commit_message = os.getenv("GITHUB_EVENT_HEAD_COMMIT_MESSAGE", "")
        match = re.search(jira_pattern, commit_message, re.IGNORECASE)
        if match:
            return match.group().upper()
        
        return None


class SlackNotificationTask(NotificationTask):
    """Simplified Slack-only notification task"""
    
    def _run_task(self):
        webhook_url = self.options.get("webhook_url") or os.getenv("SLACK_WEBHOOK_URL")
        
        if not webhook_url:
            raise TaskOptionsError("Slack webhook URL must be provided via webhook_url option or SLACK_WEBHOOK_URL environment variable")
        
        self.options["webhook_url"] = webhook_url
        super()._run_task()


class TeamsNotificationTask(NotificationTask):
    """Simplified Teams-only notification task"""
    
    def _run_task(self):
        webhook_url = self.options.get("webhook_url") or os.getenv("TEAMS_WEBHOOK_URL")
        
        if not webhook_url:
            raise TaskOptionsError("Teams webhook URL must be provided via webhook_url option or TEAMS_WEBHOOK_URL environment variable")
        
        self.options["webhook_url"] = webhook_url
        super()._run_task()
