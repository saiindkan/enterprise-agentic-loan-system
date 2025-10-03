"""
Document Processing Agent for Enterprise Agentic Loan Origination System
Handles document intake, OCR, classification, and data extraction using LLM capabilities
"""

import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
import base64
import io

from PIL import Image
import pytesseract
from PyPDF2 import PdfReader
from docx import Document

from agents.base_agent import BaseAgent, AgentContext
from core.bedrock_client import LLMResponse

logger = logging.getLogger(__name__)

class DocumentType:
    """Document types in loan origination"""
    LOAN_APPLICATION = "loan_application"
    BANK_STATEMENT = "bank_statement"
    PAY_STUB = "pay_stub"
    TAX_RETURN = "tax_return"
    CREDIT_REPORT = "credit_report"
    APPRAISAL = "appraisal"
    TITLE_INSURANCE = "title_insurance"
    HOMEOWNERS_INSURANCE = "homeowners_insurance"
    EMPLOYMENT_VERIFICATION = "employment_verification"
    ASSET_VERIFICATION = "asset_verification"
    OTHER = "other"

@dataclass
class ExtractedData:
    """Structured data extracted from documents"""
    document_type: str
    confidence_score: float
    extracted_fields: Dict[str, Any]
    raw_text: str
    processing_metadata: Dict[str, Any]

class DocumentProcessingAgent(BaseAgent):
    """
    Advanced document processing agent with LLM-powered extraction
    Implements loan origination system standards for document handling
    """
    
    def __init__(self, agent_id: str = "doc_processing_agent"):
        super().__init__(
            agent_id=agent_id,
            agent_name="Document Processing Agent",
            agent_type="document_processing",
            description="Processes loan documents with OCR, classification, and LLM-powered data extraction"
        )
        
        # Document processing configuration
        self.document_config = {
            "supported_formats": ["pdf", "jpg", "jpeg", "png", "tiff", "docx", "txt"],
            "max_file_size_mb": 50,
            "ocr_confidence_threshold": 0.7,
            "llm_extraction_confidence_threshold": 0.8,
            "enable_manual_review": True
        }
        
        # Document classification prompts
        self.classification_prompts = {
            "system": """You are an expert document classifier for loan origination systems. 
            Classify documents into specific loan document types based on their content.
            
            Document Types:
            - loan_application: Loan application forms
            - bank_statement: Bank account statements
            - pay_stub: Pay stubs and income verification
            - tax_return: Tax returns (1040, W-2, 1099)
            - credit_report: Credit reports
            - appraisal: Property appraisals
            - title_insurance: Title insurance documents
            - homeowners_insurance: Homeowners insurance policies
            - employment_verification: Employment verification letters
            - asset_verification: Asset verification documents
            - other: Documents that don't fit other categories
            
            Provide classification with confidence score (0.0-1.0).""",
            
            "user": """Classify this document based on its content:

Document Text: {document_text}

Return JSON response:
{{
    "document_type": "classified_type",
    "confidence_score": 0.95,
    "reasoning": "explanation of classification"
}}"""
        }
        
        # Data extraction prompts by document type
        self.extraction_prompts = {
            DocumentType.LOAN_APPLICATION: {
                "system": """You are an expert loan application data extractor. Extract structured data from loan application documents.
                
                Extract the following fields:
                - borrower_name (first, last)
                - co_borrower_name (if applicable)
                - property_address (street, city, state, zip)
                - loan_amount
                - loan_purpose
                - property_type
                - occupancy_type
                - employment_info (employer, position, years_employed)
                - income_info (annual_income, monthly_income)
                - asset_info (checking_balance, savings_balance, other_assets)
                - debt_info (monthly_debt_payments, existing_loans)
                - contact_info (phone, email)
                
                Return structured JSON with extracted data.""",
                
                "user": """Extract data from this loan application document:

Document Text: {document_text}

Return JSON response with extracted fields. Use null for missing fields."""
            },
            
            DocumentType.BANK_STATEMENT: {
                "system": """You are an expert bank statement analyzer. Extract financial data from bank statements.
                
                Extract the following fields:
                - account_holder_name
                - account_number (masked: ****1234)
                - statement_period (start_date, end_date)
                - beginning_balance
                - ending_balance
                - average_balance
                - deposits (total_deposits, largest_deposit)
                - withdrawals (total_withdrawals, largest_withdrawal)
                - recurring_payments (list of recurring payments)
                - account_type (checking, savings, money_market)
                
                Return structured JSON with extracted financial data.""",
                
                "user": """Extract financial data from this bank statement:

Document Text: {document_text}

Return JSON response with extracted financial information."""
            },
            
            DocumentType.PAY_STUB: {
                "system": """You are an expert pay stub analyzer. Extract income and employment data from pay stubs.
                
                Extract the following fields:
                - employee_name
                - employer_name
                - pay_period (start_date, end_date)
                - gross_pay
                - net_pay
                - deductions (federal_tax, state_tax, social_security, medicare, other)
                - year_to_date (ytd_gross, ytd_net, ytd_deductions)
                - pay_frequency (weekly, bi-weekly, monthly, etc.)
                - employment_status (full_time, part_time, contractor)
                
                Return structured JSON with extracted pay stub data.""",
                
                "user": """Extract income data from this pay stub:

Document Text: {document_text}

Return JSON response with extracted pay stub information."""
            }
        }
    
    async def process_task(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process document processing task
        
        Args:
            task_data: Task data containing document information
            
        Returns:
            Processing results with extracted data
        """
        try:
            # Extract task parameters
            documents = task_data.get("documents", [])
            loan_id = task_data.get("loan_id")
            processing_options = task_data.get("processing_options", {})
            
            logger.info(f"Processing {len(documents)} documents for loan {loan_id}")
            
            # Process each document
            processed_documents = []
            for doc in documents:
                processed_doc = await self._process_single_document(doc, processing_options)
                processed_documents.append(processed_doc)
            
            # Aggregate results
            aggregated_data = self._aggregate_extracted_data(processed_documents)
            
            # Validate extracted data
            validation_results = await self._validate_extracted_data(aggregated_data)
            
            return {
                "loan_id": loan_id,
                "processing_status": "completed",
                "documents_processed": len(documents),
                "processed_documents": processed_documents,
                "aggregated_data": aggregated_data,
                "validation_results": validation_results,
                "processing_metadata": {
                    "processing_time": datetime.now().isoformat(),
                    "agent_id": self.agent_id,
                    "total_extracted_fields": len(aggregated_data),
                    "confidence_scores": [doc.confidence_score for doc in processed_documents]
                }
            }
            
        except Exception as e:
            logger.error(f"Document processing failed: {str(e)}")
            raise e
    
    async def _process_single_document(self, document: Dict[str, Any], options: Dict[str, Any]) -> ExtractedData:
        """Process a single document"""
        try:
            # Extract document information
            document_id = document.get("document_id")
            file_content = document.get("content")
            file_format = document.get("format", "pdf")
            filename = document.get("filename", "unknown")
            
            logger.info(f"Processing document: {filename} ({file_format})")
            
            # Step 1: Extract text from document
            raw_text = await self._extract_text_from_document(file_content, file_format)
            
            if not raw_text.strip():
                raise ValueError("No text extracted from document")
            
            # Step 2: Classify document type using LLM
            document_type, classification_confidence = await self._classify_document(raw_text)
            
            # Step 3: Extract structured data using LLM
            extracted_fields, extraction_confidence = await self._extract_document_data(
                raw_text, document_type
            )
            
            # Step 4: Calculate overall confidence
            overall_confidence = (classification_confidence + extraction_confidence) / 2
            
            # Step 5: Create extracted data object
            extracted_data = ExtractedData(
                document_type=document_type,
                confidence_score=overall_confidence,
                extracted_fields=extracted_fields,
                raw_text=raw_text,
                processing_metadata={
                    "document_id": document_id,
                    "filename": filename,
                    "file_format": file_format,
                    "classification_confidence": classification_confidence,
                    "extraction_confidence": extraction_confidence,
                    "processing_timestamp": datetime.now().isoformat(),
                    "text_length": len(raw_text)
                }
            )
            
            logger.info(f"Successfully processed document {filename}: {document_type} (confidence: {overall_confidence:.2f})")
            return extracted_data
            
        except Exception as e:
            logger.error(f"Failed to process document {document.get('filename', 'unknown')}: {str(e)}")
            raise e
    
    async def _extract_text_from_document(self, file_content: bytes, file_format: str) -> str:
        """Extract text from document based on format"""
        try:
            if file_format.lower() == "pdf":
                return self._extract_text_from_pdf(file_content)
            elif file_format.lower() in ["jpg", "jpeg", "png", "tiff"]:
                return self._extract_text_from_image(file_content)
            elif file_format.lower() == "docx":
                return self._extract_text_from_docx(file_content)
            elif file_format.lower() == "txt":
                return file_content.decode('utf-8')
            else:
                raise ValueError(f"Unsupported file format: {file_format}")
                
        except Exception as e:
            logger.error(f"Text extraction failed: {str(e)}")
            raise e
    
    def _extract_text_from_pdf(self, file_content: bytes) -> str:
        """Extract text from PDF using PyPDF2"""
        try:
            pdf_file = io.BytesIO(file_content)
            pdf_reader = PdfReader(pdf_file)
            
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"PDF text extraction failed: {str(e)}")
            raise e
    
    def _extract_text_from_image(self, file_content: bytes) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(io.BytesIO(file_content))
            
            # Use Tesseract OCR
            text = pytesseract.image_to_string(image)
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"OCR text extraction failed: {str(e)}")
            raise e
    
    def _extract_text_from_docx(self, file_content: bytes) -> str:
        """Extract text from DOCX file"""
        try:
            doc_file = io.BytesIO(file_content)
            doc = Document(doc_file)
            
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"DOCX text extraction failed: {str(e)}")
            raise e
    
    async def _classify_document(self, text: str) -> Tuple[str, float]:
        """Classify document type using LLM"""
        try:
            prompt = self.classification_prompts["user"].format(document_text=text[:2000])  # Limit text length
            
            response = await self.query_llm(
                prompt=prompt,
                system_prompt=self.classification_prompts["system"]
            )
            
            # Parse LLM response
            classification_result = json.loads(response.content)
            
            document_type = classification_result.get("document_type", DocumentType.OTHER)
            confidence_score = classification_result.get("confidence_score", 0.0)
            
            return document_type, confidence_score
            
        except Exception as e:
            logger.error(f"Document classification failed: {str(e)}")
            # Return default classification
            return DocumentType.OTHER, 0.0
    
    async def _extract_document_data(self, text: str, document_type: str) -> Tuple[Dict[str, Any], float]:
        """Extract structured data from document using LLM"""
        try:
            if document_type not in self.extraction_prompts:
                # Use generic extraction prompt
                prompt = f"""Extract relevant data from this {document_type} document:

Document Text: {text[:3000]}

Return JSON with extracted fields."""
                system_prompt = "Extract structured data from loan documents. Return valid JSON."
            else:
                prompt = self.extraction_prompts[document_type]["user"].format(
                    document_text=text[:3000]  # Limit text length
                )
                system_prompt = self.extraction_prompts[document_type]["system"]
            
            response = await self.query_llm(
                prompt=prompt,
                system_prompt=system_prompt
            )
            
            # Parse LLM response
            extracted_data = json.loads(response.content)
            
            # Calculate confidence based on response quality
            confidence = self._calculate_extraction_confidence(extracted_data, document_type)
            
            return extracted_data, confidence
            
        except Exception as e:
            logger.error(f"Data extraction failed: {str(e)}")
            return {}, 0.0
    
    def _calculate_extraction_confidence(self, extracted_data: Dict[str, Any], document_type: str) -> float:
        """Calculate confidence score for extracted data"""
        if not extracted_data:
            return 0.0
        
        # Define required fields by document type
        required_fields = {
            DocumentType.LOAN_APPLICATION: ["borrower_name", "property_address", "loan_amount"],
            DocumentType.BANK_STATEMENT: ["account_holder_name", "beginning_balance", "ending_balance"],
            DocumentType.PAY_STUB: ["employee_name", "employer_name", "gross_pay", "net_pay"]
        }
        
        if document_type in required_fields:
            required = required_fields[document_type]
            present_fields = sum(1 for field in required if extracted_data.get(field))
            field_coverage = present_fields / len(required)
        else:
            field_coverage = 0.5  # Default coverage for unknown document types
        
        # Check data quality indicators
        quality_indicators = 0
        total_indicators = 0
        
        # Check for non-null values
        non_null_values = sum(1 for v in extracted_data.values() if v is not None and v != "")
        total_indicators += 1
        if non_null_values > 0:
            quality_indicators += 1
        
        # Check for reasonable data types
        total_indicators += 1
        if self._validate_data_types(extracted_data):
            quality_indicators += 1
        
        quality_score = quality_indicators / total_indicators if total_indicators > 0 else 0.0
        
        # Combine field coverage and quality score
        confidence = (field_coverage * 0.6) + (quality_score * 0.4)
        
        return min(confidence, 1.0)
    
    def _validate_data_types(self, data: Dict[str, Any]) -> bool:
        """Validate data types in extracted data"""
        try:
            for key, value in data.items():
                if value is not None:
                    # Check for numeric fields
                    if key in ["loan_amount", "gross_pay", "net_pay", "beginning_balance", "ending_balance"]:
                        if not isinstance(value, (int, float)) and not (isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit()):
                            return False
                    
                    # Check for date fields
                    if key in ["pay_period_start", "pay_period_end", "statement_period_start", "statement_period_end"]:
                        if not isinstance(value, str):  # Should be date string
                            return False
            
            return True
            
        except Exception:
            return False
    
    def _aggregate_extracted_data(self, processed_documents: List[ExtractedData]) -> Dict[str, Any]:
        """Aggregate extracted data from all documents"""
        aggregated = {}
        
        # Group by document type
        by_type = {}
        for doc in processed_documents:
            if doc.document_type not in by_type:
                by_type[doc.document_type] = []
            by_type[doc.document_type].append(doc)
        
        # Merge data from same document types
        for doc_type, docs in by_type.items():
            if len(docs) == 1:
                aggregated[doc_type] = docs[0].extracted_fields
            else:
                # Merge multiple documents of same type
                merged_data = {}
                for doc in docs:
                    for key, value in doc.extracted_fields.items():
                        if key not in merged_data or value is not None:
                            merged_data[key] = value
                aggregated[doc_type] = merged_data
        
        return aggregated
    
    async def _validate_extracted_data(self, aggregated_data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate aggregated extracted data"""
        validation_results = {
            "is_valid": True,
            "validation_errors": [],
            "data_completeness": {},
            "data_quality_score": 0.0
        }
        
        try:
            # Check for required loan application data
            if "loan_application" in aggregated_data:
                app_data = aggregated_data["loan_application"]
                required_fields = ["borrower_name", "property_address", "loan_amount"]
                
                missing_fields = []
                for field in required_fields:
                    if not app_data.get(field):
                        missing_fields.append(field)
                
                if missing_fields:
                    validation_results["validation_errors"].append(
                        f"Missing required loan application fields: {missing_fields}"
                    )
                    validation_results["is_valid"] = False
            
            # Check for income verification
            income_sources = []
            if "pay_stub" in aggregated_data:
                income_sources.append("pay_stub")
            if "bank_statement" in aggregated_data:
                income_sources.append("bank_statement")
            
            if not income_sources:
                validation_results["validation_errors"].append(
                    "No income verification documents found"
                )
                validation_results["is_valid"] = False
            
            # Calculate data completeness score
            total_fields = sum(len(data) for data in aggregated_data.values())
            non_null_fields = sum(
                len([v for v in data.values() if v is not None and v != ""])
                for data in aggregated_data.values()
            )
            
            if total_fields > 0:
                validation_results["data_quality_score"] = non_null_fields / total_fields
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Data validation failed: {str(e)}")
            validation_results["is_valid"] = False
            validation_results["validation_errors"].append(f"Validation error: {str(e)}")
            return validation_results
    
    def get_required_inputs(self) -> List[str]:
        """Get required input fields for document processing"""
        return ["documents", "loan_id"]
    
    def get_output_schema(self) -> Dict[str, Any]:
        """Get output schema for document processing"""
        return {
            "type": "object",
            "properties": {
                "loan_id": {"type": "string"},
                "processing_status": {"type": "string"},
                "documents_processed": {"type": "integer"},
                "processed_documents": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "document_type": {"type": "string"},
                            "confidence_score": {"type": "number"},
                            "extracted_fields": {"type": "object"},
                            "raw_text": {"type": "string"},
                            "processing_metadata": {"type": "object"}
                        }
                    }
                },
                "aggregated_data": {"type": "object"},
                "validation_results": {"type": "object"},
                "processing_metadata": {"type": "object"}
            },
            "required": ["loan_id", "processing_status", "documents_processed", "aggregated_data"]
        }

