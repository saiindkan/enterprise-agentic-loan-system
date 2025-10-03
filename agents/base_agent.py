"""
Base Agent Class for Enterprise Agentic Loan Origination System
Implements common functionality for all agents in the system
"""

import json
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import uuid

from core.bedrock_client import BedrockClient, LLMResponse
from compliance.los_compliance import MortgageComplianceEngine

logger = logging.getLogger(__name__)

class AgentStatus(Enum):
    """Agent status states"""
    IDLE = "idle"
    PROCESSING = "processing"
    WAITING = "waiting"
    ERROR = "error"
    COMPLETED = "completed"

class MessageType(Enum):
    """Types of inter-agent messages"""
    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    STATUS_UPDATE = "status_update"
    ERROR_NOTIFICATION = "error_notification"
    COMPLIANCE_ALERT = "compliance_alert"
    DATA_QUERY = "data_query"
    DATA_RESPONSE = "data_response"

@dataclass
class AgentMessage:
    """Standardized message format for inter-agent communication"""
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    sender_id: str = ""
    recipient_id: str = ""
    message_type: MessageType = MessageType.TASK_REQUEST
    content: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    priority: int = 1  # 1=highest, 5=lowest
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AgentContext:
    """Shared context for agent operations"""
    loan_id: str
    application_data: Dict[str, Any]
    processing_stage: str
    compliance_results: List[Any] = field(default_factory=list)
    agent_history: List[AgentMessage] = field(default_factory=list)
    shared_memory: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

class BaseAgent(ABC):
    """
    Base class for all agents in the loan origination system
    Provides common functionality and interfaces
    """
    
    def __init__(self, 
                 agent_id: str,
                 agent_name: str,
                 agent_type: str,
                 description: str = ""):
        """
        Initialize base agent
        
        Args:
            agent_id: Unique identifier for the agent
            agent_name: Human-readable name
            agent_type: Type of agent (e.g., 'document_processing', 'risk_assessment')
            description: Description of agent's purpose
        """
        self.agent_id = agent_id
        self.agent_name = agent_name
        self.agent_type = agent_type
        self.description = description
        
        # Agent state
        self.status = AgentStatus.IDLE
        self.current_context: Optional[AgentContext] = None
        self.message_queue: List[AgentMessage] = []
        
        # Dependencies
        self.bedrock_client = BedrockClient()
        self.compliance_engine = MortgageComplianceEngine()
        
        # Performance tracking
        self.metrics = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "average_processing_time": 0.0,
            "total_processing_time": 0.0,
            "llm_requests": 0,
            "llm_tokens_used": 0,
            "compliance_checks": 0
        }
        
        # Configuration
        self.config = {
            "max_retries": 3,
            "timeout_seconds": 300,
            "enable_compliance_checking": True,
            "enable_llm_reasoning": True,
            "log_level": "INFO"
        }
        
        logger.info(f"Initialized agent: {self.agent_id} ({self.agent_name})")
    
    @abstractmethod
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a task - must be implemented by subclasses
        
        Args:
            task_data: Task-specific data
            
        Returns:
            Task results
        """
        pass
    
    @abstractmethod
    def get_required_inputs(self) -> List[str]:
        """
        Get list of required input fields for this agent
        
        Returns:
            List of required input field names
        """
        pass
    
    @abstractmethod
    def get_output_schema(self) -> Dict[str, Any]:
        """
        Get output schema for this agent
        
        Returns:
            JSON schema for agent output
        """
        pass
    
    async def execute_task(self, 
                          task_data: Dict[str, Any],
                          context: Optional[AgentContext] = None) -> Dict[str, Any]:
        """
        Execute a task with full agent lifecycle management
        
        Args:
            task_data: Task data
            context: Optional shared context
            
        Returns:
            Task execution results
        """
        start_time = datetime.now()
        
        try:
            # Update agent status
            self.status = AgentStatus.PROCESSING
            self.current_context = context
            
            # Validate inputs
            self._validate_inputs(task_data)
            
            # Pre-process task
            processed_task_data = await self._pre_process_task(task_data)
            
            # Execute main task
            result = await self.process_task(processed_task_data)
            
            # Post-process result
            final_result = await self._post_process_task(result)
            
            # Update metrics
            self._update_metrics(start_time, success=True)
            
            # Update status
            self.status = AgentStatus.COMPLETED
            
            logger.info(f"Agent {self.agent_id} completed task successfully")
            return final_result
            
        except Exception as e:
            # Update metrics
            self._update_metrics(start_time, success=False)
            
            # Update status
            self.status = AgentStatus.ERROR
            
            logger.error(f"Agent {self.agent_id} failed: {str(e)}")
            raise e
    
    def _validate_inputs(self, task_data: Dict[str, Any]) -> None:
        """Validate task inputs against required fields"""
        required_inputs = self.get_required_inputs()
        missing_inputs = []
        
        for field in required_inputs:
            if field not in task_data or not task_data[field]:
                missing_inputs.append(field)
        
        if missing_inputs:
            raise ValueError(f"Missing required inputs: {missing_inputs}")
    
    async def _pre_process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """Pre-process task data"""
        # Add common fields
        processed_data = task_data.copy()
        processed_data["agent_id"] = self.agent_id
        processed_data["processing_timestamp"] = datetime.now().isoformat()
        
        # Run compliance checks if enabled
        if self.config["enable_compliance_checking"]:
            compliance_results = self.compliance_engine.check_compliance(
                task_data, 
                task_data.get("company_id", "mortgagecompany1")
            )
            processed_data["compliance_results"] = [
                {
                    "rule_id": r.rule_id,
                    "passed": r.passed,
                    "severity": r.severity.value,
                    "message": r.message
                }
                for r in compliance_results
            ]
            self.metrics["compliance_checks"] += len(compliance_results)
        
        return processed_data
    
    async def _post_process_task(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """Post-process task results"""
        # Add metadata
        final_result = result.copy()
        final_result["agent_metadata"] = {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "agent_type": self.agent_type,
            "processing_time": self.metrics.get("current_processing_time", 0),
            "status": self.status.value,
            "timestamp": datetime.now().isoformat()
        }
        
        return final_result
    
    def _update_metrics(self, start_time: datetime, success: bool) -> None:
        """Update agent performance metrics"""
        processing_time = (datetime.now() - start_time).total_seconds()
        self.metrics["total_processing_time"] += processing_time
        
        if success:
            self.metrics["tasks_completed"] += 1
        else:
            self.metrics["tasks_failed"] += 1
        
        # Update average processing time
        total_tasks = self.metrics["tasks_completed"] + self.metrics["tasks_failed"]
        if total_tasks > 0:
            self.metrics["average_processing_time"] = (
                self.metrics["total_processing_time"] / total_tasks
            )
        
        self.metrics["current_processing_time"] = processing_time
    
    async def send_message(self, 
                          recipient_id: str,
                          message_type: MessageType,
                          content: Dict[str, Any],
                          priority: int = 1,
                          correlation_id: Optional[str] = None) -> str:
        """
        Send message to another agent
        
        Args:
            recipient_id: ID of recipient agent
            message_type: Type of message
            content: Message content
            priority: Message priority (1=highest, 5=lowest)
            correlation_id: Optional correlation ID for tracking
            
        Returns:
            Message ID
        """
        message = AgentMessage(
            sender_id=self.agent_id,
            recipient_id=recipient_id,
            message_type=message_type,
            content=content,
            priority=priority,
            correlation_id=correlation_id
        )
        
        # In a real implementation, this would use a message broker
        # For now, we'll simulate message sending
        logger.info(f"Agent {self.agent_id} sending message to {recipient_id}: {message_type.value}")
        
        return message.message_id
    
    async def receive_message(self, message: AgentMessage) -> None:
        """
        Receive and process a message from another agent
        
        Args:
            message: Incoming message
        """
        logger.info(f"Agent {self.agent_id} received message from {message.sender_id}: {message.message_type.value}")
        
        # Add to message queue
        self.message_queue.append(message)
        
        # Process message based on type
        await self._handle_message(message)
    
    async def _handle_message(self, message: AgentMessage) -> None:
        """Handle incoming messages"""
        if message.message_type == MessageType.TASK_REQUEST:
            await self._handle_task_request(message)
        elif message.message_type == MessageType.STATUS_UPDATE:
            await self._handle_status_update(message)
        elif message.message_type == MessageType.ERROR_NOTIFICATION:
            await self._handle_error_notification(message)
        elif message.message_type == MessageType.COMPLIANCE_ALERT:
            await self._handle_compliance_alert(message)
        else:
            logger.warning(f"Unknown message type: {message.message_type}")
    
    async def _handle_task_request(self, message: AgentMessage) -> None:
        """Handle task request message"""
        # This would typically trigger task execution
        logger.info(f"Processing task request from {message.sender_id}")
    
    async def _handle_status_update(self, message: AgentMessage) -> None:
        """Handle status update message"""
        logger.info(f"Status update from {message.sender_id}: {message.content}")
    
    async def _handle_error_notification(self, message: AgentMessage) -> None:
        """Handle error notification message"""
        logger.error(f"Error notification from {message.sender_id}: {message.content}")
    
    async def _handle_compliance_alert(self, message: AgentMessage) -> None:
        """Handle compliance alert message"""
        logger.warning(f"Compliance alert from {message.sender_id}: {message.content}")
    
    async def query_llm(self, 
                       prompt: str,
                       system_prompt: Optional[str] = None,
                       model_id: Optional[str] = None,
                       **kwargs) -> LLMResponse:
        """
        Query LLM using Bedrock client
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            model_id: Optional specific model to use
            **kwargs: Additional parameters
            
        Returns:
            LLM response
        """
        if not self.config["enable_llm_reasoning"]:
            raise RuntimeError("LLM reasoning is disabled for this agent")
        
        try:
            response = self.bedrock_client.invoke_model(
                prompt=prompt,
                system_prompt=system_prompt,
                model_id=model_id,
                **kwargs
            )
            
            # Update metrics
            self.metrics["llm_requests"] += 1
            self.metrics["llm_tokens_used"] += response.tokens_used
            
            return response
            
        except Exception as e:
            logger.error(f"LLM query failed: {str(e)}")
            raise e
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            "agent_id": self.agent_id,
            "agent_name": self.agent_name,
            "status": self.status.value,
            "current_context": self.current_context.loan_id if self.current_context else None,
            "message_queue_size": len(self.message_queue),
            "metrics": self.metrics.copy()
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get agent performance metrics"""
        return self.metrics.copy()
    
    def reset_metrics(self) -> None:
        """Reset agent metrics"""
        self.metrics = {
            "tasks_completed": 0,
            "tasks_failed": 0,
            "average_processing_time": 0.0,
            "total_processing_time": 0.0,
            "llm_requests": 0,
            "llm_tokens_used": 0,
            "compliance_checks": 0
        }
    
    def update_config(self, new_config: Dict[str, Any]) -> None:
        """Update agent configuration"""
        self.config.update(new_config)
        logger.info(f"Agent {self.agent_id} configuration updated")
    
    def __str__(self) -> str:
        return f"Agent(id={self.agent_id}, name={self.agent_name}, type={self.agent_type})"
    
    def __repr__(self) -> str:
        return self.__str__()

