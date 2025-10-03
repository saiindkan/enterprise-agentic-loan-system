"""
AWS Bedrock Client for Enterprise Agentic Loan Origination System
Provides unified interface for multiple LLM models with fallback and retry logic
"""

import json
import time
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum

import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from anthropic import Anthropic
import openai
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

class ModelProvider(Enum):
    """Supported model providers"""
    ANTHROPIC = "anthropic"
    AMAZON = "amazon"
    META = "meta"
    OPENAI = "openai"

@dataclass
class ModelConfig:
    """Configuration for a specific model"""
    provider: ModelProvider
    model_id: str
    max_tokens: int = 4000
    temperature: float = 0.1
    top_p: float = 0.9
    timeout: int = 30
    retry_attempts: int = 3

@dataclass
class LLMResponse:
    """Standardized response from LLM"""
    content: str
    model_used: str
    tokens_used: int
    response_time: float
    cost: float
    metadata: Dict[str, Any]

class BedrockClient:
    """
    Unified client for AWS Bedrock models with enterprise features
    """
    
    def __init__(self, 
                 region: str = "us-east-1",
                 primary_model: str = "anthropic.claude-3-5-sonnet-20241022-v2:0",
                 fallback_models: Optional[List[str]] = None):
        """
        Initialize Bedrock client
        
        Args:
            region: AWS region
            primary_model: Primary model to use
            fallback_models: List of fallback models
        """
        self.region = region
        self.primary_model = primary_model
        self.fallback_models = fallback_models or [
            "amazon.titan-text-express-v1",
            "meta.llama-2-70b-chat-v1",
            "anthropic.claude-3-haiku-20240307-v1:0"
        ]
        
        # Initialize AWS clients
        self.bedrock_runtime = boto3.client(
            'bedrock-runtime',
            region_name=region
        )
        self.bedrock = boto3.client(
            'bedrock',
            region_name=region
        )
        
        # Model configurations
        self.model_configs = self._initialize_model_configs()
        
        # Usage tracking
        self.usage_stats = {
            "total_requests": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "model_usage": {}
        }
    
    def _initialize_model_configs(self) -> Dict[str, ModelConfig]:
        """Initialize model configurations"""
        configs = {
            # Claude models
            "anthropic.claude-3-5-sonnet-20241022-v2:0": ModelConfig(
                provider=ModelProvider.ANTHROPIC,
                model_id="anthropic.claude-3-5-sonnet-20241022-v2:0",
                max_tokens=4000,
                temperature=0.1
            ),
            "anthropic.claude-3-haiku-20240307-v1:0": ModelConfig(
                provider=ModelProvider.ANTHROPIC,
                model_id="anthropic.claude-3-haiku-20240307-v1:0",
                max_tokens=4000,
                temperature=0.1
            ),
            "anthropic.claude-3-opus-20240229-v1:0": ModelConfig(
                provider=ModelProvider.ANTHROPIC,
                model_id="anthropic.claude-3-opus-20240229-v1:0",
                max_tokens=4000,
                temperature=0.1
            ),
            
            # Amazon Titan models
            "amazon.titan-text-express-v1": ModelConfig(
                provider=ModelProvider.AMAZON,
                model_id="amazon.titan-text-express-v1",
                max_tokens=8000,
                temperature=0.1
            ),
            "amazon.titan-text-lite-v1": ModelConfig(
                provider=ModelProvider.AMAZON,
                model_id="amazon.titan-text-lite-v1",
                max_tokens=4000,
                temperature=0.1
            ),
            
            # Meta Llama models
            "meta.llama-2-70b-chat-v1": ModelConfig(
                provider=ModelProvider.META,
                model_id="meta.llama-2-70b-chat-v1",
                max_tokens=4000,
                temperature=0.1
            ),
            "meta.llama-2-13b-chat-v1": ModelConfig(
                provider=ModelProvider.META,
                model_id="meta.llama-2-13b-chat-v1",
                max_tokens=4000,
                temperature=0.1
            )
        }
        return configs
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    def invoke_model(self, 
                    prompt: str,
                    model_id: Optional[str] = None,
                    system_prompt: Optional[str] = None,
                    **kwargs) -> LLMResponse:
        """
        Invoke a model with retry logic and fallback
        
        Args:
            prompt: User prompt
            model_id: Specific model to use
            system_prompt: System prompt for context
            **kwargs: Additional parameters
            
        Returns:
            LLMResponse object
        """
        model_id = model_id or self.primary_model
        start_time = time.time()
        
        try:
            # Get model configuration
            config = self.model_configs.get(model_id)
            if not config:
                raise ValueError(f"Unknown model: {model_id}")
            
            # Prepare request based on provider
            if config.provider == ModelProvider.ANTHROPIC:
                response = self._invoke_anthropic_model(prompt, model_id, system_prompt, config, **kwargs)
            elif config.provider == ModelProvider.AMAZON:
                response = self._invoke_amazon_model(prompt, model_id, system_prompt, config, **kwargs)
            elif config.provider == ModelProvider.META:
                response = self._invoke_meta_model(prompt, model_id, system_prompt, config, **kwargs)
            else:
                raise ValueError(f"Unsupported provider: {config.provider}")
            
            # Update usage stats
            self._update_usage_stats(model_id, response)
            
            return response
            
        except Exception as e:
            logger.error(f"Error invoking model {model_id}: {str(e)}")
            
            # Try fallback models
            for fallback_model in self.fallback_models:
                if fallback_model != model_id:
                    try:
                        logger.info(f"Trying fallback model: {fallback_model}")
                        return self.invoke_model(prompt, fallback_model, system_prompt, **kwargs)
                    except Exception as fallback_error:
                        logger.error(f"Fallback model {fallback_model} failed: {str(fallback_error)}")
                        continue
            
            raise Exception(f"All models failed. Last error: {str(e)}")
    
    def _invoke_anthropic_model(self, 
                               prompt: str, 
                               model_id: str, 
                               system_prompt: Optional[str],
                               config: ModelConfig,
                               **kwargs) -> LLMResponse:
        """Invoke Anthropic Claude model"""
        start_time = time.time()
        
        # Prepare request body
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": config.max_tokens,
            "temperature": config.temperature,
            "top_p": config.top_p,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
        
        if system_prompt:
            request_body["system"] = system_prompt
        
        # Add any additional parameters
        request_body.update(kwargs)
        
        # Make request
        response = self.bedrock_runtime.invoke_model(
            modelId=model_id,
            body=json.dumps(request_body),
            contentType="application/json",
            accept="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        
        content = response_body['content'][0]['text']
        usage = response_body.get('usage', {})
        input_tokens = usage.get('input_tokens', 0)
        output_tokens = usage.get('output_tokens', 0)
        total_tokens = input_tokens + output_tokens
        
        response_time = time.time() - start_time
        
        # Calculate cost (approximate)
        cost = self._calculate_cost(model_id, input_tokens, output_tokens)
        
        return LLMResponse(
            content=content,
            model_used=model_id,
            tokens_used=total_tokens,
            response_time=response_time,
            cost=cost,
            metadata={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "stop_reason": response_body.get('stop_reason'),
                "finish_reason": response_body.get('finish_reason')
            }
        )
    
    def _invoke_amazon_model(self, 
                            prompt: str, 
                            model_id: str, 
                            system_prompt: Optional[str],
                            config: ModelConfig,
                            **kwargs) -> LLMResponse:
        """Invoke Amazon Titan model"""
        start_time = time.time()
        
        # Prepare request body
        request_body = {
            "inputText": prompt,
            "textGenerationConfig": {
                "maxTokenCount": config.max_tokens,
                "temperature": config.temperature,
                "topP": config.top_p,
                "stopSequences": []
            }
        }
        
        # Add any additional parameters
        request_body.update(kwargs)
        
        # Make request
        response = self.bedrock_runtime.invoke_model(
            modelId=model_id,
            body=json.dumps(request_body),
            contentType="application/json",
            accept="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        
        content = response_body['results'][0]['outputText']
        usage = response_body.get('inputTokenCount', 0)
        output_tokens = response_body.get('results', [{}])[0].get('tokenCount', 0)
        total_tokens = usage + output_tokens
        
        response_time = time.time() - start_time
        
        # Calculate cost
        cost = self._calculate_cost(model_id, usage, output_tokens)
        
        return LLMResponse(
            content=content,
            model_used=model_id,
            tokens_used=total_tokens,
            response_time=response_time,
            cost=cost,
            metadata={
                "input_tokens": usage,
                "output_tokens": output_tokens,
                "completion_reason": response_body['results'][0].get('completionReason')
            }
        )
    
    def _invoke_meta_model(self, 
                          prompt: str, 
                          model_id: str, 
                          system_prompt: Optional[str],
                          config: ModelConfig,
                          **kwargs) -> LLMResponse:
        """Invoke Meta Llama model"""
        start_time = time.time()
        
        # Prepare messages
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        # Prepare request body
        request_body = {
            "prompt": self._format_llama_prompt(messages),
            "max_gen_len": config.max_tokens,
            "temperature": config.temperature,
            "top_p": config.top_p,
            "stop": ["</s>", "[INST]", "[/INST]"]
        }
        
        # Add any additional parameters
        request_body.update(kwargs)
        
        # Make request
        response = self.bedrock_runtime.invoke_model(
            modelId=model_id,
            body=json.dumps(request_body),
            contentType="application/json",
            accept="application/json"
        )
        
        # Parse response
        response_body = json.loads(response['body'].read())
        
        content = response_body['generation']
        tokens_used = len(content.split())  # Approximate token count
        
        response_time = time.time() - start_time
        
        # Calculate cost
        cost = self._calculate_cost(model_id, tokens_used, 0)
        
        return LLMResponse(
            content=content,
            model_used=model_id,
            tokens_used=tokens_used,
            response_time=response_time,
            cost=cost,
            metadata={
                "stop_reason": response_body.get('stop_reason'),
                "generation_length": response_body.get('generation_length')
            }
        )
    
    def _format_llama_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Format messages for Llama model"""
        formatted_prompt = ""
        for message in messages:
            role = message["role"]
            content = message["content"]
            
            if role == "system":
                formatted_prompt += f"<s>[INST] <<SYS>>\n{content}\n<</SYS>>\n\n"
            elif role == "user":
                formatted_prompt += f"{content} [/INST] "
            elif role == "assistant":
                formatted_prompt += f"{content} </s>"
        
        return formatted_prompt
    
    def _calculate_cost(self, model_id: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate approximate cost for model usage"""
        # Pricing per 1M tokens (as of 2024)
        pricing = {
            "anthropic.claude-3-5-sonnet-20241022-v2:0": {"input": 3.0, "output": 15.0},
            "anthropic.claude-3-haiku-20240307-v1:0": {"input": 0.25, "output": 1.25},
            "anthropic.claude-3-opus-20240229-v1:0": {"input": 15.0, "output": 75.0},
            "amazon.titan-text-express-v1": {"input": 0.8, "output": 0.8},
            "amazon.titan-text-lite-v1": {"input": 0.3, "output": 0.3},
            "meta.llama-2-70b-chat-v1": {"input": 0.65, "output": 0.65},
            "meta.llama-2-13b-chat-v1": {"input": 0.45, "output": 0.45}
        }
        
        if model_id not in pricing:
            return 0.0
        
        input_cost = (input_tokens / 1_000_000) * pricing[model_id]["input"]
        output_cost = (output_tokens / 1_000_000) * pricing[model_id]["output"]
        
        return input_cost + output_cost
    
    def _update_usage_stats(self, model_id: str, response: LLMResponse):
        """Update usage statistics"""
        self.usage_stats["total_requests"] += 1
        self.usage_stats["total_tokens"] += response.tokens_used
        self.usage_stats["total_cost"] += response.cost
        
        if model_id not in self.usage_stats["model_usage"]:
            self.usage_stats["model_usage"][model_id] = {
                "requests": 0,
                "tokens": 0,
                "cost": 0.0
            }
        
        self.usage_stats["model_usage"][model_id]["requests"] += 1
        self.usage_stats["model_usage"][model_id]["tokens"] += response.tokens_used
        self.usage_stats["model_usage"][model_id]["cost"] += response.cost
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Get current usage statistics"""
        return self.usage_stats.copy()
    
    def reset_usage_stats(self):
        """Reset usage statistics"""
        self.usage_stats = {
            "total_requests": 0,
            "total_tokens": 0,
            "total_cost": 0.0,
            "model_usage": {}
        }
    
    def list_available_models(self) -> List[Dict[str, Any]]:
        """List available models in the current region"""
        try:
            response = self.bedrock.list_foundation_models()
            models = []
            
            for model in response['modelSummaries']:
                models.append({
                    "model_id": model['modelId'],
                    "provider": model['providerName'],
                    "model_name": model['modelName'],
                    "input_modalities": model.get('inputModalities', []),
                    "output_modalities": model.get('outputModalities', []),
                    "inference_types_supported": model.get('inferenceTypesSupported', [])
                })
            
            return models
            
        except ClientError as e:
            logger.error(f"Error listing models: {str(e)}")
            return []

# Global client instance
bedrock_client = None

def get_bedrock_client() -> BedrockClient:
    """Get global Bedrock client instance"""
    global bedrock_client
    if bedrock_client is None:
        bedrock_client = BedrockClient()
    return bedrock_client

