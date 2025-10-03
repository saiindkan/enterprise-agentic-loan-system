"""
Main Entry Point for Enterprise Agentic Loan Origination System
Orchestrates the complete loan processing workflow with multi-agent coordination
"""

import asyncio
import json
import logging
import sys
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid

from agents.base_agent import BaseAgent, AgentContext
from agents.document_processing_agent import DocumentProcessingAgent
from core.bedrock_client import BedrockClient
from compliance.los_compliance import MortgageComplianceEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('loan_origination_system.log')
    ]
)

logger = logging.getLogger(__name__)

class LoanOriginationOrchestrator:
    """
    Main orchestrator for the enterprise agentic loan origination system
    Manages the complete loan processing workflow
    """
    
    def __init__(self):
        self.agents = {}
        self.active_loans = {}
        self.compliance_engine = MortgageComplianceEngine()
        self.bedrock_client = BedrockClient()
        
        # Initialize agents
        self._initialize_agents()
        
        logger.info("Loan Origination System initialized")
    
    def _initialize_agents(self):
        """Initialize all agents in the system"""
        try:
            # Document Processing Agent
            self.agents["document_processing"] = DocumentProcessingAgent()
            
            # TODO: Initialize other agents as they are implemented
            # self.agents["risk_assessment"] = RiskAssessmentAgent()
            # self.agents["underwriting"] = UnderwritingAgent()
            # self.agents["compliance"] = ComplianceAgent()
            # self.agents["communication"] = CommunicationAgent()
            
            logger.info(f"Initialized {len(self.agents)} agents")
            
        except Exception as e:
            logger.error(f"Failed to initialize agents: {str(e)}")
            raise e
    
    async def process_loan_application(self, 
                                     application_data: Dict[str, Any],
                                     company_id: str = "mortgagecompany1") -> Dict[str, Any]:
        """
        Process a complete loan application through the origination workflow
        
        Args:
            application_data: Loan application data
            company_id: Company configuration to use
            
        Returns:
            Complete processing results
        """
        loan_id = application_data.get("loan_id", str(uuid.uuid4()))
        
        try:
            logger.info(f"Starting loan processing for loan ID: {loan_id}")
            
            # Create loan context
            loan_context = AgentContext(
                loan_id=loan_id,
                application_data=application_data,
                processing_stage="application_intake"
            )
            
            # Store active loan
            self.active_loans[loan_id] = {
                "context": loan_context,
                "status": "processing",
                "start_time": datetime.now(),
                "company_id": company_id
            }
            
            # Step 1: Document Processing
            logger.info(f"Step 1: Document Processing for loan {loan_id}")
            document_results = await self._process_documents(application_data, loan_context)
            
            # Step 2: Compliance Check
            logger.info(f"Step 2: Compliance Check for loan {loan_id}")
            compliance_results = await self._check_compliance(application_data, company_id)
            
            # Step 3: Risk Assessment (placeholder)
            logger.info(f"Step 3: Risk Assessment for loan {loan_id}")
            risk_results = await self._assess_risk(application_data, document_results)
            
            # Step 4: Underwriting Decision (placeholder)
            logger.info(f"Step 4: Underwriting Decision for loan {loan_id}")
            underwriting_results = await self._make_underwriting_decision(
                application_data, document_results, compliance_results, risk_results
            )
            
            # Compile final results
            final_results = {
                "loan_id": loan_id,
                "processing_status": "completed",
                "processing_stages": {
                    "document_processing": document_results,
                    "compliance_check": compliance_results,
                    "risk_assessment": risk_results,
                    "underwriting_decision": underwriting_results
                },
                "final_decision": underwriting_results.get("decision", "pending"),
                "processing_metadata": {
                    "total_processing_time": (datetime.now() - self.active_loans[loan_id]["start_time"]).total_seconds(),
                    "company_id": company_id,
                    "completion_timestamp": datetime.now().isoformat()
                }
            }
            
            # Update loan status
            self.active_loans[loan_id]["status"] = "completed"
            self.active_loans[loan_id]["results"] = final_results
            
            logger.info(f"Successfully completed loan processing for loan {loan_id}")
            return final_results
            
        except Exception as e:
            logger.error(f"Loan processing failed for loan {loan_id}: {str(e)}")
            
            # Update loan status
            if loan_id in self.active_loans:
                self.active_loans[loan_id]["status"] = "failed"
                self.active_loans[loan_id]["error"] = str(e)
            
            raise e
    
    async def _process_documents(self, 
                               application_data: Dict[str, Any],
                               context: AgentContext) -> Dict[str, Any]:
        """Process loan documents"""
        try:
            documents = application_data.get("documents", [])
            
            if not documents:
                logger.warning("No documents provided for processing")
                return {
                    "status": "no_documents",
                    "message": "No documents to process",
                    "processed_documents": [],
                    "aggregated_data": {}
                }
            
            # Prepare task data for document processing agent
            task_data = {
                "loan_id": context.loan_id,
                "documents": documents,
                "processing_options": {
                    "enable_llm_extraction": True,
                    "enable_ocr": True,
                    "enable_manual_review": True
                }
            }
            
            # Execute document processing
            doc_agent = self.agents["document_processing"]
            results = await doc_agent.execute_task(task_data, context)
            
            logger.info(f"Document processing completed for loan {context.loan_id}")
            return results
            
        except Exception as e:
            logger.error(f"Document processing failed: {str(e)}")
            raise e
    
    async def _check_compliance(self, 
                              application_data: Dict[str, Any],
                              company_id: str) -> Dict[str, Any]:
        """Check compliance requirements"""
        try:
            # Run compliance checks
            compliance_results = self.compliance_engine.check_compliance(
                application_data, company_id
            )
            
            # Generate compliance summary
            compliance_summary = self.compliance_engine.get_compliance_summary(compliance_results)
            
            # Generate compliance report
            compliance_report = self.compliance_engine.generate_compliance_report(compliance_results)
            
            results = {
                "status": "completed",
                "compliance_results": [
                    {
                        "rule_id": r.rule_id,
                        "passed": r.passed,
                        "severity": r.severity.value,
                        "message": r.message,
                        "details": r.details
                    }
                    for r in compliance_results
                ],
                "compliance_summary": compliance_summary,
                "compliance_report": compliance_report,
                "is_compliant": compliance_summary["failed_checks"] == 0
            }
            
            logger.info(f"Compliance check completed: {compliance_summary['compliance_rate']:.1f}% compliant")
            return results
            
        except Exception as e:
            logger.error(f"Compliance check failed: {str(e)}")
            raise e
    
    async def _assess_risk(self, 
                         application_data: Dict[str, Any],
                         document_results: Dict[str, Any]) -> Dict[str, Any]:
        """Assess loan risk (placeholder for future implementation)"""
        try:
            # This is a placeholder for the risk assessment agent
            # In the full implementation, this would use ML models and LLM reasoning
            
            risk_score = 0.5  # Placeholder risk score
            risk_level = "medium"
            
            if risk_score < 0.3:
                risk_level = "low"
            elif risk_score > 0.7:
                risk_level = "high"
            
            results = {
                "status": "completed",
                "risk_score": risk_score,
                "risk_level": risk_level,
                "risk_factors": ["placeholder_risk_factor"],
                "risk_mitigation": ["placeholder_mitigation"],
                "message": "Risk assessment completed (placeholder implementation)"
            }
            
            logger.info(f"Risk assessment completed: {risk_level} risk (score: {risk_score})")
            return results
            
        except Exception as e:
            logger.error(f"Risk assessment failed: {str(e)}")
            raise e
    
    async def _make_underwriting_decision(self,
                                        application_data: Dict[str, Any],
                                        document_results: Dict[str, Any],
                                        compliance_results: Dict[str, Any],
                                        risk_results: Dict[str, Any]) -> Dict[str, Any]:
        """Make underwriting decision (placeholder for future implementation)"""
        try:
            # This is a placeholder for the underwriting agent
            # In the full implementation, this would use comprehensive decision logic
            
            # Check compliance
            is_compliant = compliance_results.get("is_compliant", False)
            if not is_compliant:
                decision = "denied"
                reason = "Compliance violations"
            else:
                # Check risk
                risk_level = risk_results.get("risk_level", "medium")
                if risk_level == "high":
                    decision = "denied"
                    reason = "High risk"
                elif risk_level == "low":
                    decision = "approved"
                    reason = "Low risk"
                else:
                    decision = "conditional_approval"
                    reason = "Medium risk - requires additional conditions"
            
            results = {
                "status": "completed",
                "decision": decision,
                "reason": reason,
                "decision_factors": {
                    "compliance": is_compliant,
                    "risk_level": risk_results.get("risk_level"),
                    "document_quality": document_results.get("validation_results", {}).get("data_quality_score", 0)
                },
                "loan_terms": {
                    "interest_rate": 4.5,  # Placeholder
                    "loan_amount": application_data.get("requested_amount", 0),
                    "term_months": 360,  # Placeholder
                    "monthly_payment": 0  # Would be calculated
                },
                "conditions": [] if decision == "approved" else ["Additional documentation required"],
                "message": "Underwriting decision completed (placeholder implementation)"
            }
            
            logger.info(f"Underwriting decision completed: {decision} - {reason}")
            return results
            
        except Exception as e:
            logger.error(f"Underwriting decision failed: {str(e)}")
            raise e
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status"""
        return {
            "system_status": "operational",
            "active_agents": len(self.agents),
            "active_loans": len([loan for loan in self.active_loans.values() if loan["status"] == "processing"]),
            "completed_loans": len([loan for loan in self.active_loans.values() if loan["status"] == "completed"]),
            "failed_loans": len([loan for loan in self.active_loans.values() if loan["status"] == "failed"]),
            "agent_status": {
                agent_id: agent.get_status() for agent_id, agent in self.agents.items()
            },
            "system_metrics": {
                "uptime": "placeholder",  # Would calculate actual uptime
                "total_loans_processed": len(self.active_loans),
                "average_processing_time": "placeholder"  # Would calculate actual average
            }
        }
    
    def get_loan_status(self, loan_id: str) -> Dict[str, Any]:
        """Get status of a specific loan"""
        if loan_id not in self.active_loans:
            return {"error": "Loan not found"}
        
        loan_info = self.active_loans[loan_id]
        return {
            "loan_id": loan_id,
            "status": loan_info["status"],
            "processing_stage": loan_info["context"].processing_stage,
            "start_time": loan_info["start_time"].isoformat(),
            "company_id": loan_info["company_id"],
            "results": loan_info.get("results"),
            "error": loan_info.get("error")
        }

# Global orchestrator instance
orchestrator = None

def get_orchestrator() -> LoanOriginationOrchestrator:
    """Get global orchestrator instance"""
    global orchestrator
    if orchestrator is None:
        orchestrator = LoanOriginationOrchestrator()
    return orchestrator

async def main():
    """Main entry point"""
    try:
        # Initialize orchestrator
        orchestrator = get_orchestrator()
        
        # Load real documents
        import os
        documents = []
        doc_files = [
            ("Loan_Application_1.pdf", "loan_application"),
            ("Bank_Statement_1.pdf", "bank_statement"), 
            ("Pay_Stub_1.pdf", "pay_stub")
        ]
        
        for filename, doc_type in doc_files:
            pdf_path = f"sample_documents/{filename}"
            if os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    content = f.read()
                documents.append({
                    "document_id": f"DOC-{len(documents)+1}",
                    "filename": filename,
                    "format": "pdf",
                    "content": content
                })
                print(f"✅ Loaded {filename}: {len(content)} bytes")
        
        # Example loan application data with real documents
        sample_application = {
            "loan_id": "LOAN-001",
            "borrower_name": "John Doe",
            "property_address": "123 Main St, Anytown, ST 12345",
            "requested_amount": 300000,
            "loan_purpose": "purchase",
            "property_type": "single_family",
            "documents": documents,
            "application_date": "2024-01-15",
            "company_id": "mortgagecompany1"
        }
        
        # Process loan application
        logger.info("Starting loan application processing...")
        results = await orchestrator.process_loan_application(
            sample_application, 
            company_id="mortgagecompany1"
        )
        
        # Print results
        print("\n" + "="*50)
        print("LOAN PROCESSING RESULTS")
        print("="*50)
        print(json.dumps(results, indent=2, default=str))
        
        # Print system status
        print("\n" + "="*50)
        print("SYSTEM STATUS")
        print("="*50)
        system_status = orchestrator.get_system_status()
        print(json.dumps(system_status, indent=2, default=str))
        
    except Exception as e:
        logger.error(f"System error: {str(e)}")
        raise e

if __name__ == "__main__":
    # Run the main function
    asyncio.run(main())

