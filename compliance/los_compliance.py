"""
Loan Origination System (LOS) Compliance Framework
Implements industry-standard compliance rules for mortgage lending
"""

import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime, date
import re

logger = logging.getLogger(__name__)

class ComplianceLevel(Enum):
    """Compliance severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

class RegulationType(Enum):
    """Types of regulations"""
    TRID = "trid"  # TILA-RESPA Integrated Disclosure
    HMDA = "hmda"  # Home Mortgage Disclosure Act
    CRA = "cra"    # Community Reinvestment Act
    ECOA = "ecoa"  # Equal Credit Opportunity Act
    FCRA = "fcra"  # Fair Credit Reporting Act
    GLBA = "glba"  # Gramm-Leach-Bliley Act
    AML = "aml"    # Anti-Money Laundering
    FAIR_LENDING = "fair_lending"

@dataclass
class ComplianceRule:
    """Individual compliance rule"""
    rule_id: str
    name: str
    description: str
    regulation_type: RegulationType
    severity: ComplianceLevel
    required: bool
    check_function: str
    error_message: str
    remediation: str

@dataclass
class ComplianceResult:
    """Result of compliance check"""
    rule_id: str
    passed: bool
    message: str
    severity: ComplianceLevel
    details: Dict[str, Any]
    timestamp: datetime

class MortgageComplianceEngine:
    """
    Comprehensive compliance engine for loan origination systems
    Implements industry-standard compliance rules and regulations
    """
    
    def __init__(self):
        self.compliance_rules = self._initialize_compliance_rules()
        self.compliance_history = []
        
        # Company-specific compliance configurations
        self.company_configs = {
            "mortgagecompany1": {
                "name": "Mortgage Company 1",
                "compliance_standards": ["trid", "hmda", "ecoa", "cra"],
                "additional_requirements": ["state_licensing", "fair_lending"],
                "reporting_frequency": "monthly"
            },
            "mortgagecompany2": {
                "name": "Mortgage Company 2", 
                "compliance_standards": ["trid", "hmda", "ecoa", "glba", "aml"],
                "additional_requirements": ["enhanced_monitoring", "risk_assessment"],
                "reporting_frequency": "weekly"
            }
        }
    
    def _initialize_compliance_rules(self) -> Dict[str, ComplianceRule]:
        """Initialize all compliance rules based on LOS standards"""
        rules = {}
        
        # TRID (TILA-RESPA Integrated Disclosure) Rules
        rules["trid_001"] = ComplianceRule(
            rule_id="trid_001",
            name="Loan Estimate Timing",
            description="Loan Estimate must be provided within 3 business days of application",
            regulation_type=RegulationType.TRID,
            severity=ComplianceLevel.CRITICAL,
            required=True,
            check_function="check_loan_estimate_timing",
            error_message="Loan Estimate not provided within required timeframe",
            remediation="Provide Loan Estimate immediately and document delay reason"
        )
        
        rules["trid_002"] = ComplianceRule(
            rule_id="trid_002",
            name="Closing Disclosure Timing",
            description="Closing Disclosure must be provided 3 business days before closing",
            regulation_type=RegulationType.TRID,
            severity=ComplianceLevel.CRITICAL,
            required=True,
            check_function="check_closing_disclosure_timing",
            error_message="Closing Disclosure not provided within required timeframe",
            remediation="Reschedule closing or provide Closing Disclosure immediately"
        )
        
        rules["trid_003"] = ComplianceRule(
            rule_id="trid_003",
            name="Tolerance Thresholds",
            description="Final costs must be within tolerance thresholds",
            regulation_type=RegulationType.TRID,
            severity=ComplianceLevel.HIGH,
            required=True,
            check_function="check_tolerance_thresholds",
            error_message="Final costs exceed tolerance thresholds",
            remediation="Provide revised Loan Estimate or Closing Disclosure"
        )
        
        # HMDA (Home Mortgage Disclosure Act) Rules
        rules["hmda_001"] = ComplianceRule(
            rule_id="hmda_001",
            name="HMDA Data Collection",
            description="Required HMDA data must be collected for all applications",
            regulation_type=RegulationType.HMDA,
            severity=ComplianceLevel.CRITICAL,
            required=True,
            check_function="check_hmda_data_collection",
            error_message="Required HMDA data missing",
            remediation="Collect missing HMDA data before loan processing"
        )
        
        rules["hmda_002"] = ComplianceRule(
            rule_id="hmda_002",
            name="HMDA Reporting",
            description="HMDA data must be reported annually",
            regulation_type=RegulationType.HMDA,
            severity=ComplianceLevel.HIGH,
            required=True,
            check_function="check_hmda_reporting",
            error_message="HMDA reporting not completed",
            remediation="Complete HMDA reporting within required timeframe"
        )
        
        # ECOA (Equal Credit Opportunity Act) Rules
        rules["ecoa_001"] = ComplianceRule(
            rule_id="ecoa_001",
            name="Prohibited Basis Discrimination",
            description="No discrimination based on prohibited bases",
            regulation_type=RegulationType.ECOA,
            severity=ComplianceLevel.CRITICAL,
            required=True,
            check_function="check_prohibited_basis_discrimination",
            error_message="Potential discrimination based on prohibited basis",
            remediation="Review decision criteria and ensure fair lending practices"
        )
        
        rules["ecoa_002"] = ComplianceRule(
            rule_id="ecoa_002",
            name="Adverse Action Notice",
            description="Adverse action notice must be provided when required",
            regulation_type=RegulationType.ECOA,
            severity=ComplianceLevel.HIGH,
            required=True,
            check_function="check_adverse_action_notice",
            error_message="Adverse action notice not provided",
            remediation="Provide adverse action notice immediately"
        )
        
        # CRA (Community Reinvestment Act) Rules
        rules["cra_001"] = ComplianceRule(
            rule_id="cra_001",
            name="CRA Assessment Area",
            description="Loans must be properly categorized for CRA assessment",
            regulation_type=RegulationType.CRA,
            severity=ComplianceLevel.MEDIUM,
            required=True,
            check_function="check_cra_assessment_area",
            error_message="CRA assessment area not properly categorized",
            remediation="Update CRA categorization for proper assessment"
        )
        
        # FCRA (Fair Credit Reporting Act) Rules
        rules["fcra_001"] = ComplianceRule(
            rule_id="fcra_001",
            name="Credit Report Authorization",
            description="Proper authorization must be obtained for credit reports",
            regulation_type=RegulationType.FCRA,
            severity=ComplianceLevel.HIGH,
            required=True,
            check_function="check_credit_report_authorization",
            error_message="Credit report authorization missing or invalid",
            remediation="Obtain proper credit report authorization"
        )
        
        rules["fcra_002"] = ComplianceRule(
            rule_id="fcra_002",
            name="Credit Report Dispute Handling",
            description="Credit report disputes must be handled properly",
            regulation_type=RegulationType.FCRA,
            severity=ComplianceLevel.MEDIUM,
            required=True,
            check_function="check_credit_report_dispute_handling",
            error_message="Credit report dispute not handled properly",
            remediation="Follow proper dispute resolution procedures"
        )
        
        # GLBA (Gramm-Leach-Bliley Act) Rules
        rules["glba_001"] = ComplianceRule(
            rule_id="glba_001",
            name="Privacy Notice",
            description="Privacy notice must be provided to customers",
            regulation_type=RegulationType.GLBA,
            severity=ComplianceLevel.HIGH,
            required=True,
            check_function="check_privacy_notice",
            error_message="Privacy notice not provided",
            remediation="Provide privacy notice to customer"
        )
        
        # AML (Anti-Money Laundering) Rules
        rules["aml_001"] = ComplianceRule(
            rule_id="aml_001",
            name="Customer Identification Program",
            description="Customer identity must be verified",
            regulation_type=RegulationType.AML,
            severity=ComplianceLevel.CRITICAL,
            required=True,
            check_function="check_customer_identification",
            error_message="Customer identity not properly verified",
            remediation="Complete customer identification verification"
        )
        
        rules["aml_002"] = ComplianceRule(
            rule_id="aml_002",
            name="Suspicious Activity Monitoring",
            description="Suspicious activities must be monitored and reported",
            regulation_type=RegulationType.AML,
            severity=ComplianceLevel.HIGH,
            required=True,
            check_function="check_suspicious_activity_monitoring",
            error_message="Suspicious activity detected",
            remediation="File SAR (Suspicious Activity Report) if required"
        )
        
        return rules
    
    def check_compliance(self, 
                        loan_data: Dict[str, Any],
                        company_id: str = "mortgagecompany1") -> List[ComplianceResult]:
        """
        Check compliance for a loan application
        
        Args:
            loan_data: Loan application data
            company_id: Company configuration to use
            
        Returns:
            List of compliance results
        """
        results = []
        company_config = self.company_configs.get(company_id, self.company_configs["mortgagecompany1"])
        
        # Get applicable rules for the company
        applicable_rules = self._get_applicable_rules(company_config)
        
        for rule in applicable_rules:
            try:
                # Execute compliance check
                check_function = getattr(self, rule.check_function)
                passed, details = check_function(loan_data, rule)
                
                result = ComplianceResult(
                    rule_id=rule.rule_id,
                    passed=passed,
                    message=rule.error_message if not passed else f"{rule.name} - Compliant",
                    severity=rule.severity,
                    details=details,
                    timestamp=datetime.now()
                )
                
                results.append(result)
                
            except Exception as e:
                logger.error(f"Error checking compliance rule {rule.rule_id}: {str(e)}")
                results.append(ComplianceResult(
                    rule_id=rule.rule_id,
                    passed=False,
                    message=f"Error checking compliance: {str(e)}",
                    severity=ComplianceLevel.HIGH,
                    details={"error": str(e)},
                    timestamp=datetime.now()
                ))
        
        # Store compliance history
        self.compliance_history.append({
            "loan_id": loan_data.get("loan_id", "unknown"),
            "company_id": company_id,
            "results": results,
            "timestamp": datetime.now()
        })
        
        return results
    
    def _get_applicable_rules(self, company_config: Dict[str, Any]) -> List[ComplianceRule]:
        """Get compliance rules applicable to the company"""
        applicable_rules = []
        
        for rule in self.compliance_rules.values():
            # Check if rule is required for this company
            if rule.regulation_type.value in company_config["compliance_standards"]:
                applicable_rules.append(rule)
        
        return applicable_rules
    
    # TRID Compliance Checks
    def check_loan_estimate_timing(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if Loan Estimate was provided within 3 business days"""
        application_date = loan_data.get("application_date")
        loan_estimate_date = loan_data.get("loan_estimate_date")
        
        if not application_date or not loan_estimate_date:
            return False, {"error": "Missing application or loan estimate date"}
        
        # Calculate business days between application and loan estimate
        days_diff = self._calculate_business_days(application_date, loan_estimate_date)
        
        return days_diff <= 3, {"days_difference": days_diff, "limit": 3}
    
    def check_closing_disclosure_timing(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if Closing Disclosure was provided 3 business days before closing"""
        closing_date = loan_data.get("closing_date")
        closing_disclosure_date = loan_data.get("closing_disclosure_date")
        
        if not closing_date or not closing_disclosure_date:
            return False, {"error": "Missing closing or closing disclosure date"}
        
        # Calculate business days between closing disclosure and closing
        days_diff = self._calculate_business_days(closing_disclosure_date, closing_date)
        
        return days_diff >= 3, {"days_difference": days_diff, "minimum": 3}
    
    def check_tolerance_thresholds(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if final costs are within tolerance thresholds"""
        loan_estimate_costs = loan_data.get("loan_estimate_costs", {})
        closing_disclosure_costs = loan_data.get("closing_disclosure_costs", {})
        
        if not loan_estimate_costs or not closing_disclosure_costs:
            return False, {"error": "Missing cost information"}
        
        violations = []
        
        # Check tolerance categories
        tolerance_categories = {
            "no_tolerance": 0.0,  # Cannot increase
            "10_percent_tolerance": 0.10,  # Can increase up to 10%
            "unlimited_tolerance": float('inf')  # No limit
        }
        
        for category, tolerance in tolerance_categories.items():
            le_cost = loan_estimate_costs.get(category, 0)
            cd_cost = closing_disclosure_costs.get(category, 0)
            
            if tolerance == 0.0 and cd_cost > le_cost:
                violations.append(f"{category}: Cannot increase from ${le_cost} to ${cd_cost}")
            elif tolerance > 0 and cd_cost > le_cost * (1 + tolerance):
                violations.append(f"{category}: Exceeds {tolerance*100}% tolerance")
        
        return len(violations) == 0, {"violations": violations}
    
    # HMDA Compliance Checks
    def check_hmda_data_collection(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if required HMDA data is collected"""
        required_fields = [
            "applicant_race", "applicant_ethnicity", "applicant_sex",
            "co_applicant_race", "co_applicant_ethnicity", "co_applicant_sex",
            "loan_purpose", "property_type", "occupancy_type"
        ]
        
        missing_fields = []
        for field in required_fields:
            if not loan_data.get(field):
                missing_fields.append(field)
        
        return len(missing_fields) == 0, {"missing_fields": missing_fields}
    
    def check_hmda_reporting(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if HMDA reporting is up to date"""
        # This would typically check against a reporting database
        # For now, we'll simulate the check
        last_reporting_date = loan_data.get("last_hmda_reporting_date")
        current_date = datetime.now().date()
        
        if not last_reporting_date:
            return False, {"error": "No HMDA reporting date found"}
        
        # Check if reporting is within required timeframe (annually)
        days_since_reporting = (current_date - last_reporting_date).days
        
        return days_since_reporting <= 365, {"days_since_reporting": days_since_reporting}
    
    # ECOA Compliance Checks
    def check_prohibited_basis_discrimination(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check for potential prohibited basis discrimination"""
        prohibited_bases = ["race", "color", "religion", "national_origin", "sex", "marital_status", "age"]
        
        # Check if any prohibited basis is used in decision making
        decision_factors = loan_data.get("decision_factors", {})
        
        violations = []
        for basis in prohibited_bases:
            if basis in decision_factors:
                violations.append(f"Prohibited basis '{basis}' found in decision factors")
        
        return len(violations) == 0, {"violations": violations}
    
    def check_adverse_action_notice(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if adverse action notice was provided when required"""
        loan_decision = loan_data.get("loan_decision")
        adverse_action_notice_date = loan_data.get("adverse_action_notice_date")
        
        if loan_decision in ["denied", "withdrawn", "incomplete"]:
            if not adverse_action_notice_date:
                return False, {"error": "Adverse action notice required but not provided"}
        
        return True, {"notice_provided": bool(adverse_action_notice_date)}
    
    # CRA Compliance Checks
    def check_cra_assessment_area(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check CRA assessment area categorization"""
        property_address = loan_data.get("property_address", {})
        cra_assessment_area = loan_data.get("cra_assessment_area")
        
        if not property_address or not cra_assessment_area:
            return False, {"error": "Missing property address or CRA assessment area"}
        
        # This would typically involve geocoding and CRA assessment area lookup
        # For now, we'll simulate the check
        return True, {"assessment_area": cra_assessment_area}
    
    # FCRA Compliance Checks
    def check_credit_report_authorization(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if proper credit report authorization was obtained"""
        credit_authorization_date = loan_data.get("credit_authorization_date")
        credit_authorization_method = loan_data.get("credit_authorization_method")
        
        if not credit_authorization_date or not credit_authorization_method:
            return False, {"error": "Credit report authorization missing"}
        
        valid_methods = ["written", "electronic", "verbal"]
        if credit_authorization_method not in valid_methods:
            return False, {"error": f"Invalid authorization method: {credit_authorization_method}"}
        
        return True, {
            "authorization_date": credit_authorization_date,
            "authorization_method": credit_authorization_method
        }
    
    def check_credit_report_dispute_handling(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if credit report disputes are handled properly"""
        disputes = loan_data.get("credit_disputes", [])
        
        if not disputes:
            return True, {"message": "No disputes to handle"}
        
        for dispute in disputes:
            if not dispute.get("dispute_resolution_date"):
                return False, {"error": "Unresolved credit dispute found"}
        
        return True, {"disputes_resolved": len(disputes)}
    
    # GLBA Compliance Checks
    def check_privacy_notice(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check if privacy notice was provided"""
        privacy_notice_date = loan_data.get("privacy_notice_date")
        privacy_notice_method = loan_data.get("privacy_notice_method")
        
        if not privacy_notice_date:
            return False, {"error": "Privacy notice not provided"}
        
        return True, {
            "notice_date": privacy_notice_date,
            "notice_method": privacy_notice_method
        }
    
    # AML Compliance Checks
    def check_customer_identification(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check customer identification program compliance"""
        customer_id_verified = loan_data.get("customer_id_verified")
        id_verification_method = loan_data.get("id_verification_method")
        
        if not customer_id_verified:
            return False, {"error": "Customer identity not verified"}
        
        valid_methods = ["government_id", "utility_bill", "bank_statement", "other"]
        if id_verification_method not in valid_methods:
            return False, {"error": f"Invalid ID verification method: {id_verification_method}"}
        
        return True, {"verification_method": id_verification_method}
    
    def check_suspicious_activity_monitoring(self, loan_data: Dict[str, Any], rule: ComplianceRule) -> Tuple[bool, Dict[str, Any]]:
        """Check for suspicious activity monitoring"""
        suspicious_activity_flags = loan_data.get("suspicious_activity_flags", [])
        sar_filed = loan_data.get("sar_filed", False)
        
        if suspicious_activity_flags and not sar_filed:
            return False, {"error": "Suspicious activity detected but SAR not filed"}
        
        return True, {
            "flags_detected": len(suspicious_activity_flags),
            "sar_filed": sar_filed
        }
    
    def _calculate_business_days(self, start_date: date, end_date: date) -> int:
        """Calculate business days between two dates"""
        if isinstance(start_date, str):
            start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        if isinstance(end_date, str):
            end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        business_days = 0
        current_date = start_date
        
        while current_date <= end_date:
            # Monday = 0, Sunday = 6
            if current_date.weekday() < 5:  # Monday to Friday
                business_days += 1
            current_date = datetime.combine(current_date, datetime.min.time()).date() + timedelta(days=1)
        
        return business_days
    
    def get_compliance_summary(self, results: List[ComplianceResult]) -> Dict[str, Any]:
        """Get summary of compliance results"""
        total_checks = len(results)
        passed_checks = sum(1 for r in results if r.passed)
        failed_checks = total_checks - passed_checks
        
        severity_counts = {}
        for level in ComplianceLevel:
            severity_counts[level.value] = sum(1 for r in results if r.severity == level)
        
        return {
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "failed_checks": failed_checks,
            "compliance_rate": (passed_checks / total_checks * 100) if total_checks > 0 else 0,
            "severity_breakdown": severity_counts,
            "critical_failures": [r for r in results if r.severity == ComplianceLevel.CRITICAL and not r.passed]
        }
    
    def generate_compliance_report(self, results: List[ComplianceResult]) -> str:
        """Generate human-readable compliance report"""
        summary = self.get_compliance_summary(results)
        
        report = f"""
COMPLIANCE REPORT
================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

SUMMARY
-------
Total Checks: {summary['total_checks']}
Passed: {summary['passed_checks']}
Failed: {summary['failed_checks']}
Compliance Rate: {summary['compliance_rate']:.1f}%

SEVERITY BREAKDOWN
------------------
Critical: {summary['severity_breakdown']['critical']}
High: {summary['severity_breakdown']['high']}
Medium: {summary['severity_breakdown']['medium']}
Low: {summary['severity_breakdown']['low']}
Info: {summary['severity_breakdown']['info']}

FAILED CHECKS
-------------
"""
        
        for result in results:
            if not result.passed:
                report += f"""
Rule: {result.rule_id}
Severity: {result.severity.value.upper()}
Message: {result.message}
Details: {json.dumps(result.details, indent=2)}
"""
        
        if summary['critical_failures']:
            report += f"""
CRITICAL FAILURES (IMMEDIATE ACTION REQUIRED)
---------------------------------------------
"""
            for failure in summary['critical_failures']:
                report += f"- {failure.rule_id}: {failure.message}\n"
        
        return report

